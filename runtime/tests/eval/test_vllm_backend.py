"""
The experimental vLLM decoder keeps the weight layer bit-exact: the Hugging Face names are views of vLLM's own (fused)
tensors, so perturb, restore, update and the weight hash give the same bits as on the Hugging Face model.

The CPU tests use a stand-in with vLLM's parameter layout (q/k/v and gate/up fused along the rows); the GPU test, opt-in,
uses vLLM itself.
"""

import importlib.util
import os

import numpy as np
import pytest
import torch
from transformers import AutoModelForCausalLM, Qwen2Config

from heteroes.catalog import VLLM_DECODER
from heteroes.es.perturb import perturb_model_
from heteroes.es.snapshot import restore_from_snapshot_, take_snapshot
from heteroes.es.update import apply_coefficients_
from heteroes.eval import vllm_backend
from heteroes.eval.candidate import tensors_sha256
from heteroes.model.schema import build_parameter_schema
from heteroes.noise.contracts import ENGINE_V2

PACKED = {"qkv_proj": ["q_proj", "k_proj", "v_proj"], "gate_up_proj": ["gate_proj", "up_proj"]}


def _config(**changes):
    values = dict(
        vocab_size=96,
        hidden_size=32,
        intermediate_size=48,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=64,
        tie_word_embeddings=True,
    )
    return Qwen2Config(**(values | changes))


@pytest.fixture
def tiny(tmp_path):
    torch.manual_seed(0)
    model = AutoModelForCausalLM.from_config(_config()).to(torch.float16).eval()
    model.generation_config.repetition_penalty = 1.1
    model.generation_config.eos_token_id = [5, 7]
    model.save_pretrained(tmp_path / "model")
    return tmp_path / "model", model


def _set(root, name, tensor):
    *path, leaf = name.split(".")
    module = root
    for part in path:
        if not hasattr(module, part):
            module.add_module(part, torch.nn.Module())
        module = getattr(module, part)
    module.register_parameter(leaf, torch.nn.Parameter(tensor, requires_grad=False))


def fake_vllm(hf, drop=(), extra_row=None, dtype=torch.float16, wide=(), wide_dtype=torch.float32):
    """A module with vLLM's layout for the same weights: fused q/k/v and gate/up, the tied head not repeated.

    Tensors named in `wide` are kept in `wide_dtype`, as vLLM keeps Qwen3.5's A_log in FP32."""
    params = dict(hf.named_parameters())
    root = torch.nn.Module()
    root.packed_modules_mapping = PACKED
    names = []
    for name in params:
        fused = next((f for f, parts in PACKED.items() if any(f".{p}." in name for p in parts)), None)
        if fused is None:
            names.append((name, [name]))
            continue
        target = next(name.replace(f".{p}.", f".{fused}.") for p in PACKED[fused] if f".{p}." in name)
        if all(target != n for n, _ in names):
            names.append((target, [target.replace(f".{fused}.", f".{p}.") for p in PACKED[fused]]))
    for target, parts in names:
        if target in drop:
            continue
        tensor = torch.cat([params[p].detach().clone() for p in parts]).to(wide_dtype if target in wide else dtype)
        tensor = tensor.contiguous()
        if target == extra_row:
            tensor = torch.cat([tensor, tensor[:1]])
        _set(root, target, tensor)
    return root


def attached(path, hf, **fake):
    vllm_model = fake_vllm(hf, **fake)
    return vllm_backend.attach(vllm_backend._hf_skeleton(path), vllm_model), vllm_model


def weights_hash(model):
    return tensors_sha256(take_snapshot(model, build_parameter_schema(model)).tensors)


def test_the_decoder_is_a_recipe_v3_value_only():
    from heteroes.catalog import DECODE_ENGINES, V3_DECODE_ENGINES

    assert VLLM_DECODER == "vllm_greedy_v1"
    assert VLLM_DECODER in V3_DECODE_ENGINES and VLLM_DECODER not in DECODE_ENGINES


def test_views_carry_the_hugging_face_schema_and_bits(tiny):
    path, hf = tiny
    model, vllm_model = attached(path, hf)
    assert build_parameter_schema(model).hash == build_parameter_schema(hf).hash
    assert weights_hash(model) == weights_hash(hf)
    # tied weights stay one object, and every name is a view of the vLLM storage
    assert model.lm_head.weight is model.model.embed_tokens.weight
    fused = vllm_model.get_parameter("model.layers.0.self_attn.qkv_proj.weight")
    k = model.model.layers[0].self_attn.k_proj.weight
    assert k.data_ptr() == fused.data_ptr() + model.model.layers[0].self_attn.q_proj.weight.numel() * 2


def test_the_weight_layer_gives_the_same_bits_through_the_views(tiny):
    path, hf = tiny
    model, vllm_model = attached(path, hf)
    schema, reference = build_parameter_schema(model), build_parameter_schema(hf)
    parent = take_snapshot(model, schema)
    before = {n: t.clone() for n, t in vllm_model.named_parameters()}
    perturb_model_(model, schema, 12345, 0.05, engine=ENGINE_V2)
    perturb_model_(hf, reference, 12345, 0.05, engine=ENGINE_V2)
    assert weights_hash(model) == weights_hash(hf)
    assert all(not torch.equal(t, before[n]) for n, t in vllm_model.named_parameters() if t.numel() > 8)
    restore_from_snapshot_(model, schema, parent)
    assert all(torch.equal(t, before[n]) for n, t in vllm_model.named_parameters())
    restore_from_snapshot_(hf, reference, take_snapshot(model, schema))
    seeds, z = [11, 12, 13, 14], [float(np.float32(x)) for x in (-1.5, -0.5, 0.5, 1.5)]
    apply_coefficients_(model, schema, seeds, z, 0.01, engine=ENGINE_V2)
    apply_coefficients_(hf, reference, seeds, z, 0.01, engine=ENGINE_V2)
    assert weights_hash(model) == weights_hash(hf)


@pytest.mark.parametrize(
    "fake, message",
    [
        ({"drop": ("model.layers.1.self_attn.o_proj.weight",)}, "without a vLLM tensor"),
        ({"extra_row": "model.layers.0.mlp.gate_up_proj.weight"}, "is not the rows of"),
        ({"dtype": torch.float32}, "contiguous FP16"),  # large FP32 matrices: not mirrored
        ({"wide": ("model.norm.weight",), "wide_dtype": torch.bfloat16}, "cannot be mirrored"),  # FP16 -> BF16 loses
        ({"wide": ("model.layers.0.self_attn.qkv_proj.weight",)}, "cannot be mirrored"),  # fused rows: no mirror
    ],
)
def test_a_layout_that_is_not_exactly_the_hugging_face_one_is_refused(tiny, fake, message):
    path, hf = tiny
    with pytest.raises(vllm_backend.UnsupportedVllmModel, match=message):
        attached(path, hf, **fake)


def test_a_small_wider_vllm_tensor_is_an_exact_mirror(tiny):
    """vLLM keeps some small tensors in FP32 (Qwen3.5's A_log): the FP16 value stays the model, vLLM gets it widened."""
    path, hf = tiny
    wide = ("model.norm.weight", "model.layers.0.input_layernorm.weight")
    model, vllm_model = attached(path, hf, wide=wide)
    vllm = dict(vllm_model.named_parameters())
    params = dict(model.named_parameters())
    for name in wide:
        assert params[name].dtype == torch.float16 and vllm[name].dtype == torch.float32
        assert params[name].data_ptr() != vllm[name].data_ptr()  # its own tensor, not a view
        assert torch.equal(vllm[name], params[name].float())
    schema, reference = build_parameter_schema(model), build_parameter_schema(hf)
    assert schema.hash == reference.hash and weights_hash(model) == weights_hash(hf)
    parent, base = take_snapshot(model, schema), {name: params[name].detach().clone() for name in wide}
    perturb_model_(model, schema, 777, 0.05, engine=ENGINE_V2)
    perturb_model_(hf, reference, 777, 0.05, engine=ENGINE_V2)
    assert weights_hash(model) == weights_hash(hf)
    # Premise: before the sync vLLM still holds the old value, so a missing sync would be visible here.
    assert not any(torch.equal(vllm[name], params[name].float()) for name in wide)
    vllm_backend.sync_mirrors(model)
    assert all(torch.equal(vllm[name], params[name].float()) for name in wide)
    restore_from_snapshot_(model, schema, parent)
    vllm_backend.sync_mirrors(model)
    assert all(torch.equal(vllm[name], base[name].float()) for name in wide)


def test_only_small_tensors_are_mirrored(tiny, monkeypatch):
    """A mirror is copied before every generate call: past MIRROR_LIMIT elements it is refused, not copied."""
    path, hf = tiny
    monkeypatch.setattr(vllm_backend, "MIRROR_LIMIT", 31)  # model.norm.weight has 32
    with pytest.raises(vllm_backend.UnsupportedVllmModel, match="cannot be mirrored"):
        attached(path, hf, wide=("model.norm.weight",))
    monkeypatch.setattr(vllm_backend, "MIRROR_LIMIT", 32)
    attached(path, hf, wide=("model.norm.weight",))


def test_attach_starts_vllm_from_the_fp16_value(tiny):
    """A checkpoint value that FP16 cannot hold is rounded once, as the Hugging Face FP16 load rounds it."""
    path, hf = tiny
    vllm_model = fake_vllm(hf, wide=("model.norm.weight",))
    vllm_model.model.norm.weight.data[:3] = torch.tensor([0.1, 1 / 3, 1e-7])  # not FP16 values
    model = vllm_backend.attach(vllm_backend._hf_skeleton(path), vllm_model)
    expected = torch.tensor([0.1, 1 / 3, 1e-7]).to(torch.float16)
    assert torch.equal(model.model.norm.weight[:3], expected)
    assert torch.equal(vllm_model.model.norm.weight[:3], expected.float())


def test_generate_ids_syncs_the_mirrors_before_vllm_runs(tiny, monkeypatch):
    import sys
    import types

    path, hf = tiny
    model, vllm_model = attached(path, hf, wide=("model.norm.weight",))
    seen = []

    class FakeLlm:
        def generate(self, prompts, params, use_tqdm=False):
            seen.append(vllm_model.model.norm.weight.detach().clone())
            return [types.SimpleNamespace(outputs=[types.SimpleNamespace(token_ids=[5])]) for _ in prompts]

    monkeypatch.setitem(sys.modules, "vllm", types.SimpleNamespace(SamplingParams=lambda **kwargs: kwargs))
    monkeypatch.setitem(sys.modules, "vllm.inputs", types.SimpleNamespace(TokensPrompt=lambda **kwargs: kwargs))
    model.heteroes_vllm = FakeLlm()
    schema = build_parameter_schema(model)
    perturb_model_(model, schema, 99, 0.05, engine=ENGINE_V2)
    assert vllm_backend.generate_ids(model, [[3, 4]], 4) == [[5]]
    assert torch.equal(seen[-1], model.model.norm.weight.float())


def test_a_language_model_wrapper_prefix_maps_to_the_causal_lm_names(tiny):
    """vLLM runs Qwen3.5's language part as `language_model.*`: the same tensors, one prefix more."""
    path, hf = tiny
    flat = fake_vllm(hf)
    wrapped = torch.nn.Module()
    wrapped.packed_modules_mapping = PACKED
    wrapped.add_module("language_model", flat)
    model = vllm_backend.attach(vllm_backend._hf_skeleton(path), wrapped)
    assert weights_hash(model) == weights_hash(hf)
    # Premise and limit: only that one prefix, and only when the Hugging Face names lack it.
    other = torch.nn.Module()
    other.packed_modules_mapping = PACKED
    other.add_module("text_model", fake_vllm(hf))
    with pytest.raises(vllm_backend.UnsupportedVllmModel, match="text_model"):
        vllm_backend.attach(vllm_backend._hf_skeleton(path), other)


def test_an_unknown_vllm_parameter_is_refused(tiny):
    path, hf = tiny
    vllm_model = fake_vllm(hf)
    _set(vllm_model, "model.extra.weight", torch.zeros(2, dtype=torch.float16))
    with pytest.raises(vllm_backend.UnsupportedVllmModel, match="no Hugging Face counterpart"):
        vllm_backend.attach(vllm_backend._hf_skeleton(path), vllm_model)


def test_without_a_generation_config_file_the_skeleton_derives_it_as_from_pretrained_does(tiny):
    """Qwen3.5-4B ships no generation_config.json: the worker's check against the pinned recipe (built by
    from_pretrained on the coordinator) refused the vLLM decoder until the skeleton derived it the same way."""
    from heteroes.manifest import generation_config_sha256

    path, _ = tiny
    (path / "generation_config.json").unlink()
    expected = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).generation_config.to_dict()
    assert generation_config_sha256(vllm_backend._hf_skeleton(path).generation_config.to_dict()) == (
        generation_config_sha256(expected)
    )


def test_greedy_settings_come_from_the_generation_config(tiny):
    path, hf = tiny
    model, _ = attached(path, hf)
    assert vllm_backend.sampling_settings(model, 8) == ([5, 7], pytest.approx(1.1))


def test_generate_ids_needs_a_model_loaded_with_vllm(tiny):
    path, hf = tiny
    model, _ = attached(path, hf)
    with pytest.raises(vllm_backend.UnsupportedVllmModel, match="not loaded"):
        vllm_backend.generate_ids(model, [[1, 2]], 4)


def test_rows_are_generated_in_one_vllm_call_and_scored_like_the_others(tiny, monkeypatch):
    from transformers import PreTrainedTokenizerFast
    from tokenizers import Tokenizer, models, pre_tokenizers

    from heteroes.study.evaluation import generate_rows

    path, hf = tiny
    model, _ = attached(path, hf)
    vocab = {f"t{i}": i for i in range(96)}
    raw = Tokenizer(models.WordLevel(vocab, unk_token="t0"))
    raw.pre_tokenizer = pre_tokenizers.Whitespace()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=raw, unk_token="t0", pad_token="t1", eos_token="t5")
    calls = []

    def fake_generate(m, prompt_ids, max_new_tokens):
        calls.append((len(prompt_ids), max_new_tokens))
        assert m is model and all(isinstance(ids, list) and 1 not in ids for ids in prompt_ids)  # no padding
        return [[9, 10, 5], [11, 12, 13, 14]][: len(prompt_ids)]

    monkeypatch.setattr(vllm_backend, "generate_ids", fake_generate)
    rows = [{"prompt": "t3 t4", "answer": "x"}, {"prompt": "t6", "answer": "y"}]
    evaluation = {"systemPrompt": None, "promptFormat": "raw", "decoder": VLLM_DECODER, "maxNewTokens": 4}
    out = generate_rows(model, tokenizer, rows, evaluation, chunk=1, count_tokens=True)
    assert calls == [(2, 4)]  # chunk 1 asked, one call made
    assert [r["output"] for r in out] == ["t9 t10", "t11 t12 t13 t14"]
    assert [r["truncated"] for r in out] == [False, True]
    assert [r["generatedTokens"] for r in out] == [3, 4]
    with pytest.raises(ValueError, match="greedy only"):
        generate_rows(model, tokenizer, rows, evaluation, chunk=1, sample=True)


gpu = pytest.mark.skipif(
    os.environ.get("HETEROES_GPU_ACCEPTANCE") != "1"
    or not torch.cuda.is_available()
    or importlib.util.find_spec("vllm") is None,
    reason="GPU opt-in, needs vLLM",
)


class _Stop(Exception):
    pass


@pytest.mark.parametrize("name", ["max_model_len", "max_num_seqs"])
@pytest.mark.parametrize(
    "argument, environment, expected",
    [
        (None, None, None),  # unset: vLLM's own default, as before
        (4096, None, 4096),
        (None, "2048", 2048),
        (4096, "2048", 2048),  # the environment wins, as for the GPU memory share
    ],
)
def test_capacity_limits_reach_vllm_only_when_asked(monkeypatch, name, argument, environment, expected):
    import sys
    import types

    seen = {}

    def fake_llm(**kwargs):
        seen.update(kwargs)
        raise _Stop

    monkeypatch.setitem(sys.modules, "vllm", types.SimpleNamespace(LLM=fake_llm))
    monkeypatch.setattr(vllm_backend, "_hf_skeleton", lambda path: None)
    for other in ("max_model_len", "max_num_seqs"):
        monkeypatch.delenv(f"HETEROES_VLLM_{other.upper()}", raising=False)
    if environment is not None:
        monkeypatch.setenv(f"HETEROES_VLLM_{name.upper()}", environment)
    with pytest.raises(_Stop):
        vllm_backend.load("/nonexistent", **{name: argument})
    assert seen.get(name) == expected and (name in seen) == (expected is not None)
    other = "max_num_seqs" if name == "max_model_len" else "max_model_len"
    assert other not in seen


@pytest.mark.parametrize(
    "config, expected",
    [
        ({"model_type": "qwen2"}, False),
        ({"model_type": "qwen3_5", "vision_config": {"depth": 2}}, True),
        ({"model_type": "x", "audio_config": {"layers": 1}}, True),
        ({"model_type": "x", "vision_config": None}, False),
        (None, False),  # no config.json
    ],
)
def test_only_multimodal_checkpoints_load_language_model_only(monkeypatch, tmp_path, config, expected):
    import json
    import sys
    import types

    seen = {}

    def fake_llm(**kwargs):
        seen.update(kwargs)
        raise _Stop

    if config is not None:
        (tmp_path / "config.json").write_text(json.dumps(config))
    monkeypatch.setitem(sys.modules, "vllm", types.SimpleNamespace(LLM=fake_llm))
    monkeypatch.setattr(vllm_backend, "_hf_skeleton", lambda path: None)
    with pytest.raises(_Stop):
        vllm_backend.load(tmp_path)
    assert seen.get("language_model_only", False) is expected


@gpu
def test_vllm_itself_gives_the_hugging_face_bits_and_answers_change_with_the_views(tmp_path):
    torch.manual_seed(0)
    config = _config(
        hidden_size=256, intermediate_size=512, num_attention_heads=4, num_key_value_heads=2, vocab_size=512
    )
    hf = AutoModelForCausalLM.from_config(config).to(torch.float16).eval()
    hf.generation_config.eos_token_id = 2
    hf.save_pretrained(tmp_path / "model")
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast

    raw = Tokenizer(models.WordLevel({f"t{i}": i for i in range(512)}, unk_token="t0"))
    raw.pre_tokenizer = pre_tokenizers.Whitespace()
    PreTrainedTokenizerFast(tokenizer_object=raw, unk_token="t0", pad_token="t1", eos_token="t2").save_pretrained(
        tmp_path / "model"
    )
    model, _ = vllm_backend.load(
        tmp_path / "model", gpu_memory_utilization=0.1
    )  # compiled + CUDA graphs, as runs use it
    hf = hf.cuda()
    schema, reference = build_parameter_schema(model), build_parameter_schema(hf)
    assert schema.hash == reference.hash and weights_hash(model) == weights_hash(hf)
    perturb_model_(model, schema, 7, 0.01, engine=ENGINE_V2)
    perturb_model_(hf, reference, 7, 0.01, engine=ENGINE_V2)
    assert weights_hash(model) == weights_hash(hf)
    prompts = [[3, 4, 5], [6, 7]]
    first = vllm_backend.generate_ids(model, prompts, 8)
    perturb_model_(model, schema, 8, 0.5, engine=ENGINE_V2)
    assert vllm_backend.generate_ids(model, prompts, 8) != first


def _fake_load(monkeypatch, tmp_path, role, environment=None, total=16 * 2**30, weights=2**30):
    """The utilization `load` hands vLLM for this role, with the GPU's total memory and the checkpoint size faked."""
    import sys
    import types

    seen = {}

    def fake_llm(**kwargs):
        seen.update(kwargs)
        raise _Stop

    with (tmp_path / "model.safetensors").open("wb") as stream:
        stream.truncate(weights)  # sparse: the size without the bytes
    monkeypatch.setitem(sys.modules, "vllm", types.SimpleNamespace(LLM=fake_llm))
    monkeypatch.setattr(vllm_backend, "_hf_skeleton", lambda path: None)
    monkeypatch.setattr(torch.cuda, "get_device_properties", lambda device: types.SimpleNamespace(total_memory=total))
    for name in ("HETEROES_VLLM_GPU_MEMORY", "HETEROES_VLLM_COORDINATOR_GPU_MEMORY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in (environment or {}).items():
        monkeypatch.setenv(name, value)
    with pytest.raises(_Stop):
        vllm_backend.load(tmp_path, role=role)
    return seen["gpu_memory_utilization"]


def test_a_worker_takes_its_share_and_a_coordinator_leaves_room_for_one(monkeypatch, tmp_path):
    assert _fake_load(monkeypatch, tmp_path, "worker") == vllm_backend.WORKER_MEMORY == 0.6
    # 1 GiB of weights on 16 GiB: twice the weights plus 1.5 GiB, 3.5/16 of the GPU
    assert _fake_load(monkeypatch, tmp_path, "coordinator") == round(3.5 / 16, 3)
    assert _fake_load(monkeypatch, tmp_path, "coordinator") + vllm_backend.WORKER_MEMORY < 0.9
    # a large model is capped at the worker's share (a worker then needs another GPU), a tiny one at a tenth
    assert _fake_load(monkeypatch, tmp_path, "coordinator", weights=8 * 2**30) == 0.6
    assert _fake_load(monkeypatch, tmp_path, "coordinator", weights=1, total=2**40) == 0.1
    overrides = {"HETEROES_VLLM_GPU_MEMORY": "0.3", "HETEROES_VLLM_COORDINATOR_GPU_MEMORY": "0.2"}
    assert _fake_load(monkeypatch, tmp_path, "worker", overrides) == 0.3
    assert _fake_load(monkeypatch, tmp_path, "coordinator", overrides) == 0.2


def test_an_unknown_role_is_refused(monkeypatch, tmp_path):
    with pytest.raises(ValueError, match="role"):
        _fake_load(monkeypatch, tmp_path, "auditor")


def test_the_scoring_class_names_gpu_builds_and_settings(monkeypatch):
    import sys
    import types

    monkeypatch.setitem(sys.modules, "vllm", types.SimpleNamespace(__version__="0.32.0"))
    shown = vllm_backend.scoring_class("RTX 5070 Ti", {"max_num_seqs": 64, "gpu_memory_utilization": 0.6})
    assert shown.startswith("RTX 5070 Ti|vllm 0.32.0|torch " + torch.__version__ + "|cuda ")
    assert shown.endswith("|gpu_memory_utilization=0.6,max_num_seqs=64")  # sorted: equal settings, equal text
    other = vllm_backend.scoring_class("RTX 3060", {"gpu_memory_utilization": 0.6, "max_num_seqs": 64})
    assert other != shown and other.split("|", 1)[1] == shown.split("|", 1)[1]
