"""strict_generic SPIKE: run a Hugging Face model's own eager code with bit-identical arithmetic on CPU and any GPU.

Experimental, opt-in, not a managed recipe. Idea ("exact because integer, not because of order"):

* Every dot product and every reduction is done in EXACT integer arithmetic. Each row is quantized to signed 22-bit
  integers with one power-of-two scale (the B22 row contract), so the integer sum is the same in any order, on any
  hardware, at any batch size or padding. Linear layers use int8 limbs with torch._int_mm (int32 accumulation, no
  overflow); attention bmm uses 11-bit limbs in FP64, where every partial sum is an integer below 2**53 and therefore
  exact in any summation order. The exact integer is turned into FP32 by one specified recipe (FP64 RNE, then FP32 RNE).
* Transcendentals (exp, sin/cos, rsqrt, silu) use the versioned reference sequences of reference_ops, built only from
  IEEE add/multiply, never from a vendor math library.
* IEEE-basic elementwise ops (add, sub, mul, true division by a device tensor, sqrt, comparisons, data movement) are
  correctly rounded on every IEEE device and pass through.
* Any other floating-point op is REFUSED (fail closed): a model that needs it is not supported yet.

Correctness across devices is still to be enforced by qualification and audits, never assumed from this table.
"""

from decimal import Decimal, getcontext
import hashlib
from pathlib import Path

import torch
from torch.utils._python_dispatch import TorchDispatchMode, _disable_current_modes

from heteroes.strict import reference_ops as ref

aten = torch.ops.aten
GENERIC_VERSION = "strict_generic_spike_v1"
ATTENTION = "strict_generic"
BITS = 22  # magnitude bits of the row quantization


class UnsupportedOp(RuntimeError):
    """The model executes a floating-point operation this decoder has no deterministic recipe for."""


# ----------------------------------------------------------------------------------------------- exact integer core
def _fields(value):
    """Sign, zero/subnormal mask, unbiased exponent and 24-bit significand of finite float32 values (integer ops only)."""
    if value.dtype != torch.float32:
        raise UnsupportedOp(f"quantize expects float32, got {value.dtype}")
    bits = value.contiguous().view(torch.int32).to(torch.int64)
    absolute = bits & 0x7FFFFFFF
    if bool((absolute >= 0x7F800000).any()):
        raise UnsupportedOp("nonfinite value entered an exact reduction")
    zero = (absolute & 0x7F800000) == 0  # zero or subnormal: maps to zero
    return bits < 0, zero, (absolute >> 23) - 127, (absolute & 0x7FFFFF) | 0x800000


_NO_EXPONENT = -(1 << 40)


def _quantize_fields(negative, zero, exponent, mantissa):
    """Row contract on (sign, exponent, significand) fields; exponents may lie outside the float32 range."""
    row = torch.where(zero, torch.full_like(exponent, _NO_EXPONENT), exponent).amax(dim=-1)
    row = torch.where(row == _NO_EXPONENT, torch.zeros_like(row), row)
    shift = row[..., None] - exponent + 24 - BITS
    safe = shift.clamp(min=1, max=40)
    whole = mantissa >> safe
    remainder = mantissa & ((torch.ones_like(safe) << safe) - 1)
    halfway = torch.ones_like(safe) << (safe - 1)
    increment = (remainder > halfway) | ((remainder == halfway) & ((whole & 1) != 0))
    quantized = whole + increment.to(torch.int64)
    quantized = torch.where(zero | (shift > 40), torch.zeros_like(quantized), quantized)
    return torch.where(negative, -quantized, quantized), row


def quantize_last(value):
    """Signed integers |q| <= 2**BITS along the last dim and the floor-log2 row maximum, integer RNE only.

    value ~= q * 2**(exponent - (BITS - 1)). Subnormals map to zero. Works on any device (integer ops only).
    """
    return _quantize_fields(*_fields(value))


def _pow2_f64(exponent):
    """Exact 2**exponent as float64, built from bits (no pow/ldexp library call)."""
    exponent = exponent.to(torch.int64)
    if bool(((exponent < -1022) | (exponent > 1023)).any()):
        raise UnsupportedOp("scale outside the float64 normal range")
    return ((exponent + 1023) << 52).view(torch.float64)


def encode(integer, exponent):
    """FP32 of integer * 2**exponent by one fixed recipe: exact split, FP64 RNE add, exact scale, FP32 RNE."""
    high = integer >> 26  # floor; |high| < 2**37, exact in float64
    low = integer - (high << 26)  # in [0, 2**26), exact
    approximate = high.to(torch.float64) * 67108864.0 + low.to(torch.float64)  # one IEEE double rounding
    result = (approximate * _pow2_f64(exponent)).to(torch.float32)
    if not bool(torch.isfinite(result).all()):
        raise UnsupportedOp("exact result overflows float32")
    return result


def exact_sum_last(value):
    """Order-independent sum along the last dim: exact integer sum of the quantized row, then encode."""
    q, e = quantize_last(value)
    return encode(q.sum(dim=-1), e - (BITS - 1))


def _limbs8(q):
    """Three balanced int8 limbs, q = l0 + 2**8 l1 + 2**16 l2, |l2| <= 64."""
    limbs, remaining = [], q
    for _ in range(3):
        digit = ((remaining + 128) & 255) - 128
        limbs.append(digit.to(torch.int8))
        remaining = (remaining - digit) >> 8
    return limbs


def _int_mm_padded(a, b):
    """torch._int_mm(a[M,K], b[K,N]) with zero padding to the CUDA shape rules (M > 16, K and N multiples of 8).

    On CUDA, a is passed row-major and b column-major: the one layout cuBLASLt's int8 kernels take for every shape on
    Ampere and Ada as on Blackwell. Row-major b failed with CUBLAS_STATUS_NOT_SUPPORTED on the RTX 3060 and RTX 4070 Ti
    (for example M = 17 or 24) while the RTX 5070 Ti took it (09/12). The integers are the same in every layout.
    """
    m, k = a.shape
    n = b.shape[1]
    if a.device.type == "cuda":
        pm, pk, pn = max(m, 17), -(-k // 8) * 8, -(-n // 8) * 8
        if (pm, pk) != (m, k):
            a = torch.nn.functional.pad(a, (0, pk - k, 0, pm - m))
        if (pk, pn) != (k, n):
            b = torch.nn.functional.pad(b, (0, pn - n, 0, pk - k))
        a = a.contiguous()
        if b.stride(0) != 1:
            b = b.t().contiguous().t()
        return torch._int_mm(a, b)[:m, :n]
    return torch._int_mm(a.contiguous(), b.contiguous())


class WeightCache:
    """Quantized limbs of model parameters, keyed by storage and version (in-place updates invalidate)."""

    def __init__(self, model):
        self.storages = {p.untyped_storage().data_ptr() for p in model.parameters()}
        self.cache = {}

    def get(self, matrix_t):
        """matrix_t is the [N, K] operand (rows = outputs). Return (limbs as [K, N] int8 list, exponent[N])."""
        storage = matrix_t.untyped_storage().data_ptr()
        key = (storage, matrix_t.storage_offset(), tuple(matrix_t.shape), tuple(matrix_t.stride()), matrix_t._version)
        if storage in self.storages and key in self.cache:
            return self.cache[key]
        limbs, exponents = [[], [], []], []
        for first in range(0, matrix_t.shape[0], 8192):  # bounded int64 temporaries (lm_head has 151,936 rows)
            q, e = quantize_last(matrix_t[first : first + 8192])
            for store, limb in zip(limbs, _limbs8(q)):
                store.append(limb)
            exponents.append(e)
        entry = ([torch.cat(store).t() for store in limbs], torch.cat(exponents))  # [K, N] column-major views
        if storage in self.storages:
            self.cache = {k: v for k, v in self.cache.items() if k[:4] != key[:4]}
            self.cache[key] = entry
        return entry


def exact_mm(a, b, weights=None):
    """Exact integer a[M,K] @ b[K,N] under the row contract, int8 limbs, int32 MMA accumulation."""
    qa, ea = quantize_last(a)
    if weights is not None:
        limbs_b, eb = weights.get(b.t())
    else:
        qb, eb = quantize_last(b.t())
        limbs_b = [limb.t() for limb in _limbs8(qb)]  # [K, N] column-major views
    limbs_a = _limbs8(qa)
    total = None
    for i, la in enumerate(limbs_a):
        for j, lb in enumerate(limbs_b):
            part = _int_mm_padded(la, lb).to(torch.int64) << (8 * (i + j))
            total = part if total is None else total + part
    return encode(total, ea[:, None] + eb[None, :] - 2 * (BITS - 1))


def _limbs11_f64(q):
    low = ((q + 1024) & 2047) - 1024
    high = (q - low) >> 11
    return high.to(torch.float64), low.to(torch.float64)


def _int_bmm_exact(qa, qb):
    """Exact integer qa[B,M,K] @ qb[B,K,N] for |q| <= 2**BITS: 11-bit limbs in FP64, every partial sum below 2**53."""
    if qa.shape[-1] > 2**15:
        raise UnsupportedOp("bmm reduction longer than 32768")
    ah, al = _limbs11_f64(qa)
    bh, bl = _limbs11_f64(qb)
    hh = torch.bmm(ah, bh).to(torch.int64)
    mid = torch.bmm(ah, bl).to(torch.int64) + torch.bmm(al, bh).to(torch.int64)
    ll = torch.bmm(al, bl).to(torch.int64)
    return (hh << 22) + (mid << 11) + ll


def exact_bmm(a, b):
    """Exact a[B,M,K] @ b[B,K,N], scales per row of a and per COLUMN of b (q @ k^T: one scale per query, per key).

    Invariant to the other rows of a and columns of b; NOT to entries added along K (use exact_bmm_k for that).
    """
    if a.shape[-1] == 1:  # outer product: one IEEE product per element (HF RoPE frequencies)
        return ref.mul(a, b)
    qa, ea = quantize_last(a)
    qb, eb = quantize_last(b.transpose(-1, -2))
    total = _int_bmm_exact(qa, qb.transpose(-1, -2))
    return encode(total, ea[..., :, None] + eb[..., None, :] - 2 * (BITS - 1))


def exact_bmm_k(a, b):
    """Exact a[B,M,K] @ b[B,K,N] with one scale per ROW k of b (probabilities @ values: one scale per key).

    The power-of-two scale of b's row k is folded exactly into column k of a (integer exponent arithmetic), then each
    row of the folded a gets one scale. Result (m, n) depends only on a[m, :] and the rows of b; a key with weight
    exactly zero (masked, padded or not yet generated) changes nothing, so prefill, step decoding and padded batches
    give the same bits.
    """
    qb, eb = quantize_last(b)
    negative, zero, exponent, mantissa = _fields(a)
    qa, ea = _quantize_fields(negative, zero, exponent + eb[..., None, :], mantissa)
    return encode(_int_bmm_exact(qa, qb), ea[..., :, None] - 2 * (BITS - 1))


# ------------------------------------------------------------------------------------------ deterministic op recipes
def _true_divide(a, b):
    """IEEE division with a DEVICE tensor divisor (PyTorch CUDA turns a CPU-scalar divisor into a reciprocal multiply)."""
    a = torch.as_tensor(a, dtype=torch.float32)
    device = a.device
    b = torch.as_tensor(b, dtype=torch.float32, device=device)
    if b.ndim == 0:
        b = b.reshape(1)
    return (a.to(torch.float64) / b.to(torch.float64)).to(torch.float32)


def _mean(value, dims, keepdim):
    dims = sorted(d % value.ndim for d in dims)
    moved = value.movedim(dims, list(range(value.ndim - len(dims), value.ndim)))
    count = 1
    for d in dims:
        count *= value.shape[d]
    flat = moved.reshape(*moved.shape[: value.ndim - len(dims)], count)
    q, e = quantize_last(flat)
    total = q.sum(dim=-1)
    high = total >> 26
    low = total - (high << 26)
    approximate = high.to(torch.float64) * 67108864.0 + low.to(torch.float64)
    scaled = approximate * _pow2_f64(e - (BITS - 1))
    divisor = torch.full_like(scaled, float(count))
    result = (scaled / divisor).to(torch.float32)
    if keepdim:
        for d in dims:
            result = result.unsqueeze(d)
    return result


def _sum(value, dims, keepdim):
    dims = sorted(d % value.ndim for d in (dims if dims else range(value.ndim)))
    moved = value.movedim(dims, list(range(value.ndim - len(dims), value.ndim)))
    flat = moved.reshape(*moved.shape[: value.ndim - len(dims)], -1)
    result = exact_sum_last(flat)
    if keepdim:
        for d in dims:
            result = result.unsqueeze(d)
    return result


def _softmax(value, dim):
    moved = value.movedim(dim, -1)
    finite = torch.isfinite(moved)
    floor = torch.full_like(moved, -3.0e38)
    clean = torch.where(finite, moved, floor)
    maximum = clean.amax(dim=-1, keepdim=True)
    shifted = torch.clamp(clean - maximum, min=-80.0)  # exact IEEE subtraction; exp(<-80) is 0 below
    numerators = torch.where(shifted <= -80.0, torch.zeros_like(shifted), ref.exp(shifted))
    numerators = torch.where(finite, numerators, torch.zeros_like(numerators))
    denominator = exact_sum_last(numerators)[..., None]
    result = (numerators.to(torch.float64) / denominator.to(torch.float64)).to(torch.float32)
    return result.movedim(-1, dim)


def _float_tensors(args, kwargs):
    found = []

    def visit(x):
        if isinstance(x, torch.Tensor) and x.is_floating_point():
            found.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                visit(y)

    visit(args)
    visit(list((kwargs or {}).values()))
    return found


# Ops that only move, select, compare or create data, or are IEEE correctly rounded on every IEEE-754 device.
EXACT_PASS = {
    "view", "_unsafe_view", "reshape", "expand", "transpose", "t", "permute", "unsqueeze", "squeeze", "slice", "select",
    "index", "index_select", "gather", "cat", "stack", "clone", "contiguous", "copy_", "_to_copy", "to", "detach",
    "alias", "lift_fresh", "embedding", "where", "masked_fill", "masked_fill_", "eq", "ne", "lt", "le", "gt", "ge",
    "logical_and", "logical_or", "logical_not", "bitwise_and", "bitwise_or", "bitwise_not", "neg", "abs", "add", "sub",
    "mul", "rsub", "sqrt", "maximum", "minimum", "clamp", "clamp_min", "clamp_max", "amax", "amin", "max", "min",
    "argmax", "argmin", "full", "full_like", "zeros", "zeros_like", "ones", "ones_like", "empty", "empty_like",
    "empty_strided", "new_empty", "new_zeros", "new_ones", "new_full", "fill_", "zero_", "arange", "isfinite", "isinf",
    "isnan", "any", "all", "triu", "tril", "_local_scalar_dense", "split", "split_with_sizes", "chunk", "narrow",
    "flip", "roll", "repeat", "repeat_interleave", "index_put_", "index_copy_", "scatter", "slice_scatter",
    "select_scatter", "_reshape_alias", "as_strided", "unbind", "is_nonzero", "set_", "resize_", "sort", "topk",
    "unfold", "diagonal", "masked_select", "nonzero", "bitwise_xor", "floor", "ceil", "trunc", "round", "sign",
    "_assert_tensor_metadata", "sym_size", "sym_stride", "dim", "item", "unsqueeze_", "squeeze_", "transpose_",
    "add_", "sub_", "mul_", "copy", "expand_as", "view_as", "_has_compatible_shallow_copy_type", "equal",
    "scalar_tensor", "_assert_async", "masked_scatter", "cumsum", "_to_dense", "pad", "constant_pad_nd", "detach_",
    "lift_fresh_copy", "_index_put_impl_", "index_put", "masked_fill_", "fill", "zero",
}


COMPOSITE = {"matmul", "linear", "einsum", "baddbmm", "dot", "mv", "tensordot"}


class StrictGenericMode(TorchDispatchMode):
    """Dispatch mode that routes every floating-point aten op through a deterministic recipe, or refuses it."""

    def __init__(self, model=None):
        super().__init__()
        self.weights = WeightCache(model) if model is not None else None
        self.seen = {}

    def _linear(self, value, weight, bias=None):
        flat = value.reshape(-1, value.shape[-1])
        out = exact_mm(flat, weight.t(), self.weights)
        if bias is not None:
            out = ref.add(out, bias)
        return out.reshape(*value.shape[:-1], weight.shape[0])

    def _matmul(self, a, b):
        if a.ndim == 2 and b.ndim == 2:
            return exact_mm(a, b, self.weights)
        if a.ndim >= 3 and b.ndim == 2:
            return exact_mm(a.reshape(-1, a.shape[-1]), b, self.weights).reshape(*a.shape[:-1], b.shape[-1])
        if a.ndim >= 2 and b.ndim >= 2:
            batch = torch.broadcast_shapes(a.shape[:-2], b.shape[:-2])
            left = a.expand(*batch, *a.shape[-2:]).reshape(-1, *a.shape[-2:])
            right = b.expand(*batch, *b.shape[-2:]).reshape(-1, *b.shape[-2:])
            return exact_bmm(left, right).reshape(*batch, a.shape[-2], b.shape[-1])
        raise UnsupportedOp(f"matmul of shapes {tuple(a.shape)} and {tuple(b.shape)}")

    def __torch_dispatch__(self, func, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        name = func._overloadpacket.__name__
        self.seen[name] = self.seen.get(name, 0) + 1
        floats = _float_tensors(args, kwargs)
        if not floats:
            return func(*args, **kwargs)
        if name == "linear":
            return self._linear(*args, **kwargs)
        if name == "matmul":
            return self._matmul(args[0], args[1])
        if name in COMPOSITE:
            # A decomposition here would run with this mode inactive, i.e. on vendor kernels: refuse instead.
            raise UnsupportedOp(f"composite op {name} has no recipe")
        for tensor in floats:
            if tensor.dtype not in (torch.float32, torch.float64) and name not in ("_to_copy", "copy_", "to", "clone",
                                                                                     "view", "_unsafe_view", "embedding",
                                                                                     "detach", "alias", "slice"):
                raise UnsupportedOp(f"{name} on {tensor.dtype}: the spike computes in float32 only")
        if name == "dropout":
            if (args[2] if len(args) > 2 else kwargs.get("train")) or (args[1] if len(args) > 1 else kwargs.get("p")):
                raise UnsupportedOp("dropout during training")
            return args[0]
        if name == "mm":
            return exact_mm(args[0], args[1], self.weights)
        if name == "addmm":
            bias, a, b = args[:3]
            if kwargs.get("beta", 1) != 1 or kwargs.get("alpha", 1) != 1:
                raise UnsupportedOp("addmm with beta/alpha")
            return ref.add(exact_mm(a, b, self.weights), bias)
        if name == "bmm":
            return exact_bmm(args[0], args[1])
        if name in ("sum",):
            dims = args[1] if len(args) > 1 else kwargs.get("dim")
            keepdim = args[2] if len(args) > 2 else kwargs.get("keepdim", False)
            if args[0].dtype != torch.float32 or kwargs.get("dtype") not in (None, torch.float32):
                raise UnsupportedOp("sum outside float32")
            return _sum(args[0], dims, keepdim)
        if name == "mean":
            dims = args[1] if len(args) > 1 else kwargs.get("dim")
            keepdim = args[2] if len(args) > 2 else kwargs.get("keepdim", False)
            if dims is None:
                dims = list(range(args[0].ndim))
            return _mean(args[0], dims, keepdim)
        if name in ("_softmax", "softmax"):
            return _softmax(args[0].to(torch.float32), args[1])
        if name == "pow":
            base, exponent = args[0], args[1]
            if isinstance(exponent, (int, float)) and exponent == 2:
                return ref.mul(base, base)
            raise UnsupportedOp(f"pow with exponent {exponent}")
        if name == "rsqrt":
            return ref.rsqrt(args[0])
        if name == "silu":
            return ref.silu(args[0])
        if name == "exp":
            return ref.exp(args[0])
        if name == "sin":
            return ref.sin_cos(args[0])[0]
        if name == "cos":
            return ref.sin_cos(args[0])[1]
        if name == "div":
            if kwargs.get("rounding_mode") is not None:
                raise UnsupportedOp("div with rounding mode")
            return _true_divide(args[0], args[1])
        if name in ("add", "sub", "rsub") and kwargs.get("alpha", 1) != 1:
            raise UnsupportedOp(f"{name} with alpha")
        if name in ("addbmm", "addmv", "tanh", "sigmoid",
                    "gelu", "erf", "log", "log_softmax", "_log_softmax", "var", "std", "norm", "layer_norm",
                    "native_layer_norm", "_fused_rms_norm", "rms_norm", "scaled_dot_product_attention",
                    "_scaled_dot_product_efficient_attention", "_scaled_dot_product_flash_attention", "cumsum", "prod",
                    "logsumexp", "reciprocal", "sort", "topk"):
            if name in ("cumsum", "sort", "topk") and all(not t.is_floating_point() for t in floats):
                return func(*args, **kwargs)
            raise UnsupportedOp(f"no deterministic recipe yet for {name}")
        if name in EXACT_PASS:
            return func(*args, **kwargs)
        raise UnsupportedOp(f"unknown floating-point op {name} (refused, fail closed)")


# ------------------------------------------------------------------------------------------------------ attention
_ATTENTION_KWARGS_IGNORED = {"position_ids", "cache_position", "is_causal", "sliding_window", "output_attentions",
                             "cu_seq_lens_q", "cu_seq_lens_k", "max_length_q", "max_length_k", "use_cache"}


def strict_generic_attention(module, query, key, value, attention_mask, scaling, dropout=0.0, **kwargs):
    """Attention for HF models (attn_implementation="strict_generic"), exact and invariant to the set of keys.

    Scores use one scale per query and per key (exact_bmm); probabilities @ values use one scale per key
    (exact_bmm_k), so masked, padded and future keys change no bit. Sliding windows arrive through the eager mask.
    """
    for name in ("softcap", "s_aux", "sinks"):
        if kwargs.get(name) is not None:
            raise UnsupportedOp(f"attention with {name} has no recipe yet")
    unknown = {k for k, v in kwargs.items() if v is not None and k not in _ATTENTION_KWARGS_IGNORED}
    if unknown:
        raise UnsupportedOp(f"attention arguments without a recipe: {sorted(unknown)}")
    if dropout and module.training:
        raise UnsupportedOp("attention dropout during training")
    with _disable_current_modes():
        for tensor in (query, key, value):
            if tensor.dtype != torch.float32:
                raise UnsupportedOp(f"attention on {tensor.dtype}: float32 only")
        batch, heads, queries, width = query.shape
        groups = heads // key.shape[1]
        key = key.repeat_interleave(groups, dim=1)  # head h reads key/value head h // groups, as repeat_kv
        value = value.repeat_interleave(groups, dim=1)
        keys = key.shape[2]
        scores = exact_bmm(query.reshape(batch * heads, queries, width),
                           key.reshape(batch * heads, keys, width).transpose(1, 2))
        scores = ref.mul(scores, torch.tensor(scaling, dtype=torch.float32, device=scores.device))
        scores = scores.reshape(batch, heads, queries, keys)
        if attention_mask is not None:
            if attention_mask.dtype == torch.bool:
                scores = torch.where(attention_mask, scores, torch.full_like(scores, torch.finfo(torch.float32).min))
            else:
                scores = ref.add(scores, attention_mask[..., :keys].to(torch.float32))
        probabilities = _softmax(scores, -1)
        out = exact_bmm_k(probabilities.reshape(batch * heads, queries, keys), value.reshape(batch * heads, keys, width))
        return out.reshape(batch, heads, queries, width).transpose(1, 2).contiguous(), None


def register_attention():
    """Make attn_implementation="strict_generic" available to transformers (eager additive masks)."""
    from transformers import AttentionInterface
    from transformers.masking_utils import AttentionMaskInterface, eager_mask

    AttentionInterface.register(ATTENTION, strict_generic_attention)
    AttentionMaskInterface.register(ATTENTION, eager_mask)


# --------------------------------------------------------------------------------------- model preparation helpers
def deterministic_inv_freq(base, dim):
    """RoPE inverse frequencies from decimal arithmetic (no CPU pow, whose last bit depends on the math library)."""
    getcontext().prec = 60
    values = []
    for i in range(0, dim, 2):
        exponent = -Decimal(i) / Decimal(dim)
        values.append(float((Decimal(base).ln() * exponent).exp()))
    return torch.tensor(values, dtype=torch.float64).to(torch.float32)


def prepare(model):
    """Recompute RoPE frequencies deterministically, check float32 weights, switch to strict_generic attention."""
    for module in model.modules():
        if hasattr(module, "inv_freq") and isinstance(module.inv_freq, torch.Tensor):
            config = model.config
            base = getattr(config, "rope_theta", None)
            if base is None:
                base = (getattr(config, "rope_parameters", None) or {}).get("rope_theta")
            dim = module.inv_freq.numel() * 2
            fresh = deterministic_inv_freq(base, dim).to(module.inv_freq.device)
            module.inv_freq.copy_(fresh)
            if hasattr(module, "original_inv_freq"):
                module.original_inv_freq = fresh.clone()
    for p in model.parameters():
        if p.dtype != torch.float32:
            raise UnsupportedOp("load the model in float32 (weights widen exactly from FP16/BF16)")
    register_attention()
    model.set_attn_implementation(ATTENTION)
    if model.config._attn_implementation != ATTENTION:
        raise UnsupportedOp(f"model kept attention {model.config._attn_implementation!r}")
    return model


def identity():
    return {
        "decoder": GENERIC_VERSION,
        "rowBits": BITS,
        "sourceSha256": hashlib.sha256(Path(__file__).read_bytes() + Path(ref.__file__).read_bytes()).hexdigest(),
        "hardwareQualified": False,
    }
