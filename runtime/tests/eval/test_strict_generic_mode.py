"""strict_generic spike: exact-integer reductions must be order-, batch- and padding-invariant, and fail closed."""

import os

import pytest
import torch

from heteroes.strict import generic_mode as gm
from heteroes.strict import integer_reference


def _rows(rows, width, seed):
    generator = torch.Generator().manual_seed(seed)
    value = torch.randn(rows, width, generator=generator)
    value[0, :3] = torch.tensor([0.0, -0.0, 1e-40])  # zero, signed zero, subnormal (flushed)
    if rows > 1:
        value[1] *= 1e-20
    return value


def _python_mm(a, b):
    """Reference: Python big integers on the quantized rows, then the same specified encoding."""
    qa, ea = gm.quantize_last(a)
    qb, eb = gm.quantize_last(b.t().contiguous())
    exact = torch.tensor([[sum(x * y for x, y in zip(ra, rb)) for rb in qb.tolist()] for ra in qa.tolist()])
    return gm.encode(exact, ea[:, None] + eb[None, :] - 2 * (gm.BITS - 1))


def test_quantization_matches_b22_reference_contract():
    value = _rows(6, 40, 1)
    q, e = gm.quantize_last(value)
    q_ref, e_ref = integer_reference.quantize_rows(value, magnitude_bits=22)
    assert torch.equal(q.to(torch.int32), q_ref)
    assert torch.equal(e.to(torch.int32), e_ref)


def test_exact_mm_equals_big_integer_reference():
    a, b = _rows(5, 70, 2), _rows(9, 70, 3).t()
    assert torch.equal(gm.exact_mm(a, b).view(torch.int32), _python_mm(a, b).view(torch.int32))


def test_exact_mm_is_invariant_to_reduction_order_and_batch():
    a, b = _rows(7, 96, 4), _rows(11, 96, 5).t()
    full = gm.exact_mm(a, b)
    order = torch.randperm(96, generator=torch.Generator().manual_seed(6))
    assert torch.equal(gm.exact_mm(a[:, order], b[order]).view(torch.int32), full.view(torch.int32))
    for row in range(a.shape[0]):
        alone = gm.exact_mm(a[row : row + 1], b)
        assert torch.equal(alone.view(torch.int32), full[row : row + 1].view(torch.int32))


def test_exact_bmm_uses_the_same_contract_as_exact_mm():
    a, b = torch.stack([_rows(4, 64, 7), _rows(4, 64, 8)]), torch.stack([_rows(6, 64, 9).t(), _rows(6, 64, 10).t()])
    batched = gm.exact_bmm(a, b)
    for i in range(2):
        assert torch.equal(batched[i].view(torch.int32), gm.exact_mm(a[i], b[i]).view(torch.int32))


def test_softmax_and_sum_ignore_padding_and_position():
    scores = _rows(3, 10, 11)
    padded = torch.cat([torch.full((3, 5), torch.finfo(torch.float32).min), scores], dim=-1)
    plain = gm._softmax(scores, -1)
    left = gm._softmax(padded, -1)[:, 5:]
    assert torch.equal(plain.view(torch.int32), left.view(torch.int32))
    assert torch.equal(gm._softmax(padded, -1)[:, :5], torch.zeros(3, 5))
    zeros = torch.cat([torch.zeros(3, 7), scores, torch.zeros(3, 2)], dim=-1)
    assert torch.equal(gm.exact_sum_last(zeros).view(torch.int32), gm.exact_sum_last(scores).view(torch.int32))


def test_mean_is_permutation_invariant():
    value = _rows(4, 33, 12)
    order = torch.randperm(33, generator=torch.Generator().manual_seed(13))
    first = gm._mean(value, [-1], True)
    second = gm._mean(value[:, order], [-1], True)
    assert first.shape == (4, 1)
    assert torch.equal(first.view(torch.int32), second.view(torch.int32))


def test_mode_routes_matmul_and_linear_through_exact_integer_paths():
    a, w, bias = _rows(3, 16, 14), _rows(5, 16, 15), _rows(1, 5, 16)[0]
    with gm.StrictGenericMode():
        product = a @ w.t()
        linear = torch.nn.functional.linear(a, w, bias)
    assert torch.equal(product.view(torch.int32), gm.exact_mm(a, w.t()).view(torch.int32))
    expected = gm.ref.add(gm.exact_mm(a, w.t()), bias)
    assert torch.equal(linear.view(torch.int32), expected.view(torch.int32))
    with gm.StrictGenericMode():
        contracted = torch.einsum("ij,kj->ik", a, w)  # decomposes to bmm before reaching the mode
    assert torch.equal(contracted.view(torch.int32), gm.exact_mm(a, w.t()).view(torch.int32))


@pytest.mark.parametrize("call", [
    lambda x: torch.tanh(x),
    lambda x: torch.sigmoid(x),
    lambda x: torch.log_softmax(x, -1),
    lambda x: torch.nn.functional.dropout(x, 0.1, training=True),
    lambda x: torch.pow(x, 3),
    lambda x: torch.div(x, 2.0, rounding_mode="floor"),
    lambda x: torch.nn.functional.layer_norm(x, (x.shape[-1],)),
    lambda x: x.half() + x.half(),
])
def test_mode_refuses_operations_without_a_recipe(call):
    with pytest.raises(gm.UnsupportedOp):
        with gm.StrictGenericMode():
            call(_rows(3, 8, 17))


def test_integer_only_and_data_movement_ops_pass():
    with gm.StrictGenericMode():
        index = torch.arange(6).reshape(2, 3)
        moved = _rows(2, 3, 18).transpose(0, 1).contiguous()
        chosen = torch.argmax(moved, dim=1)
    assert index.sum().item() == 15 and chosen.shape == (3,)


def test_rope_frequencies_do_not_use_library_pow():
    frequencies = gm.deterministic_inv_freq(1_000_000.0, 64)
    assert frequencies.dtype == torch.float32 and frequencies[0] == 1.0
    reference = 1.0 / (1_000_000.0 ** (torch.arange(0, 64, 2, dtype=torch.float64) / 64))
    assert torch.allclose(frequencies.double(), reference, rtol=1e-6, atol=0)


@pytest.mark.skipif(os.environ.get("HETEROES_GPU_ACCEPTANCE") != "1" or not torch.cuda.is_available(),
                    reason="GPU acceptance is opt-in")
def test_gpu_bits_equal_cpu_bits():
    a, b = _rows(40, 896, 19), _rows(300, 896, 20).t()
    scores, values = torch.stack([_rows(9, 64, 21)] * 3), torch.stack([_rows(9, 64, 22).t()] * 3)
    cpu = [gm.exact_mm(a, b), gm.exact_bmm(scores, values), gm._softmax(_rows(5, 77, 23), -1), gm._mean(a, [-1], True)]
    gpu = [gm.exact_mm(a.cuda(), b.cuda()), gm.exact_bmm(scores.cuda(), values.cuda()),
           gm._softmax(_rows(5, 77, 23).cuda(), -1), gm._mean(a.cuda(), [-1], True)]
    for left, right in zip(cpu, gpu):
        assert torch.equal(left.view(torch.int32), right.cpu().view(torch.int32))


def _python_bmm_k(a, b):
    """Reference for exact_bmm_k: Python big integers, one scale per row k of b folded into a."""
    qb, eb = gm.quantize_last(b)
    negative, zero, exponent, mantissa = gm._fields(a)
    qa, ea = gm._quantize_fields(negative, zero, exponent + eb[None, :], mantissa)
    exact = torch.tensor([[sum(x * y for x, y in zip(row, col)) for col in qb.t().tolist()] for row in qa.tolist()])
    return gm.encode(exact, ea[:, None] - 2 * (gm.BITS - 1))


def _attention_like(keys, seed):
    generator = torch.Generator().manual_seed(seed)
    probabilities = torch.softmax(torch.randn(4, keys, generator=generator) * 3, dim=-1)
    values = torch.randn(keys, 16, generator=generator) * torch.logspace(-3, 2, keys)[:, None]
    return probabilities, values


def test_exact_bmm_k_equals_big_integer_reference():
    probabilities, values = _attention_like(37, 24)
    got = gm.exact_bmm_k(probabilities[None], values[None])[0]
    assert torch.equal(got.view(torch.int32), _python_bmm_k(probabilities, values).view(torch.int32))


def test_keys_with_zero_weight_change_no_bit_only_with_per_key_scales():
    probabilities, values = _attention_like(20, 25)
    extra = torch.randn(9, 16, generator=torch.Generator().manual_seed(26)) * 1e4  # padded or future keys
    longer_p = torch.cat([probabilities, torch.zeros(4, 9)], dim=-1)
    longer_v = torch.cat([values, extra])
    short = gm.exact_bmm_k(probabilities[None], values[None])
    longer = gm.exact_bmm_k(longer_p[None], longer_v[None])
    assert torch.equal(short.view(torch.int32), longer.view(torch.int32))
    # Premise: the column-scale contract (right for q @ k^T) does see the extra keys, so the test can fail.
    column_short = gm.exact_bmm(probabilities[None], values[None])
    column_longer = gm.exact_bmm(longer_p[None], longer_v[None])
    assert not torch.equal(column_short.view(torch.int32), column_longer.view(torch.int32))


def _tiny_model(family):
    import transformers

    common = dict(vocab_size=96, hidden_size=64, intermediate_size=96, num_hidden_layers=2, num_attention_heads=4,
                  num_key_value_heads=2, max_position_embeddings=64, rms_norm_eps=1e-6)
    config = {
        "qwen2": lambda: transformers.Qwen2Config(**common),
        "qwen3": lambda: transformers.Qwen3Config(head_dim=16, **common),
        "llama": lambda: transformers.LlamaConfig(head_dim=16, **common),
    }[family]()
    torch.manual_seed(27)
    model = transformers.AutoModelForCausalLM.from_config(config, dtype=torch.float32).eval()
    with torch.no_grad():
        for parameter in model.parameters():  # random checkpoints have zero biases and unit norms: make them matter
            parameter.add_(torch.randn_like(parameter) * 0.05)
    return gm.prepare(model)


def _step_decode(model, prompt, steps):
    from transformers import DynamicCache

    cache, current, tokens, logits = DynamicCache(config=model.config), prompt, [], []
    for _ in range(steps):
        with gm.StrictGenericMode(model):
            last = model(input_ids=current, past_key_values=cache, use_cache=True).logits[:, -1, :]
        logits.append(last[0].clone())
        tokens.append(int(last.argmax()))
        current = torch.tensor([[tokens[-1]]])
    return tokens, logits


@pytest.mark.parametrize("family", ["qwen2", "qwen3", "llama"])
def test_model_prefill_step_decode_and_padded_batch_give_the_same_bits(family):
    model = _tiny_model(family)
    assert model.config._attn_implementation == gm.ATTENTION
    prompt, other = torch.tensor([[5, 17, 33, 2, 61, 8, 40]]), torch.tensor([[70, 3, 12]])
    with torch.inference_mode():
        tokens, logits = _step_decode(model, prompt, 5)
        sequence = torch.cat([prompt, torch.tensor([tokens[:-1]])], dim=1)
        with gm.StrictGenericMode(model):
            prefill = model(input_ids=sequence, use_cache=False).logits[0]
        for step, expected in enumerate(logits):
            assert torch.equal(prefill[prompt.shape[1] - 1 + step].view(torch.int32), expected.view(torch.int32))
        width = prompt.shape[1]
        batch = torch.cat([torch.cat([torch.zeros(1, width - other.shape[1], dtype=torch.long), other], 1), prompt])
        mask = torch.cat([torch.cat([torch.zeros(1, width - other.shape[1], dtype=torch.long),
                                     torch.ones_like(other)], 1), torch.ones_like(prompt)])
        with gm.StrictGenericMode(model):
            padded = model(input_ids=batch, attention_mask=mask, position_ids=(mask.cumsum(-1) - 1).clamp(min=0),
                           use_cache=False).logits[:, -1, :]
            alone = model(input_ids=other, use_cache=False).logits[0, -1, :]
        assert torch.equal(padded[0].view(torch.int32), alone.view(torch.int32))
        assert torch.equal(padded[1].view(torch.int32), logits[0].view(torch.int32))


def test_attention_refuses_unknown_arguments():
    query = torch.randn(1, 2, 3, 8)
    module = torch.nn.Module()
    with pytest.raises(gm.UnsupportedOp):
        gm.strict_generic_attention(module, query, query, query, None, 0.5, softcap=30.0)
    with pytest.raises(gm.UnsupportedOp):
        gm.strict_generic_attention(module, query, query, query, None, 0.5, some_new_feature=1)


@pytest.mark.parametrize("family", ["qwen2", "qwen3", "llama"])
def test_strict_logits_stay_close_to_plain_float32_eager(family):
    """Invariance alone would accept a consistently wrong model: compare values with the model's own eager code."""
    model = _tiny_model(family)
    prompt = torch.tensor([[5, 17, 33, 2, 61, 8, 40, 11, 90]])
    with torch.inference_mode():
        with gm.StrictGenericMode(model):
            strict = model(input_ids=prompt, use_cache=False).logits
        model.set_attn_implementation("eager")
        plain = model(input_ids=prompt, use_cache=False).logits
    error = float((strict - plain).abs().max() / plain.abs().max())
    assert 0 < error < 1e-4, error
