"""
Recipe and lab rules of the vLLM decoder, the default Recipe v3 decoder (ADR-015): FP16, full or subset weight space (no
LoRA), dataset workloads; offered by the lab; audited, but only between workers of the same scoring class (its answers
differ between GPU models, so an audit across classes would only report that).
"""

import pytest

from heteroes.catalog import DEFAULT_V3_DECODER, V3_DECODE_ENGINES, VLLM_DECODER
from heteroes.v3.options import audit_rate_for
from test_v3_audit import lease, result, setup  # noqa: F401 - fixtures
from test_v3_local import assets, config_for  # noqa: F401 - fixtures
from test_v3_product import product_assets, product_config  # noqa: F401 - fixtures


def vllm_config(assets, **changes):  # noqa: F811
    return config_for(assets, **{"decoder": VLLM_DECODER, "evalDtype": "float16"} | changes)


def test_it_is_the_default_and_the_cpu_guard_is_gone():
    assert VLLM_DECODER == DEFAULT_V3_DECODER == V3_DECODE_ENGINES[0] == "vllm_greedy_v1"
    assert "hf_fp32_cpu_guard_v1" not in V3_DECODE_ENGINES and "vllm_greedy_experimental" not in V3_DECODE_ENGINES
    assert {"strict_b22_v1", "hf_compact", "hf_generate"} <= set(V3_DECODE_ENGINES)  # the others stay selectable


def test_a_valid_recipe_pins_the_decoder(assets, tmp_path):  # noqa: F811
    from heteroes.v3.local import prepare

    ready = prepare(vllm_config(assets), tmp_path / "run")
    assert ready["run"].recipe["evaluation"]["decoder"] == VLLM_DECODER


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"evalDtype": "float32"}, "FP16"),
        ({"weightSpace": {"kind": "lora", "rank": 2, "alpha": 4, "targetModules": ["q_proj"]}}, "LoRA"),
    ],
)
def test_the_decoder_needs_fp16_and_the_base_weights(assets, tmp_path, changes, message):  # noqa: F811
    from heteroes.v3.local import prepare

    with pytest.raises(ValueError, match=message):
        prepare(vllm_config(assets, **changes), tmp_path / "run")


def test_its_runs_are_audited_at_the_usual_rate():
    assert audit_rate_for({"decoder": VLLM_DECODER}) == 0.05
    assert audit_rate_for({"decoder": VLLM_DECODER, "auditRate": 0}) == 0.0
    assert audit_rate_for({"decoder": VLLM_DECODER}, 1) == 1.0
    with pytest.raises(ValueError, match="between zero and one"):
        audit_rate_for({"decoder": VLLM_DECODER}, 2)


def test_a_local_run_has_one_vllm_worker(assets, tmp_path):  # noqa: F811
    from heteroes.v3.local import run_local

    with pytest.raises(ValueError, match="one worker"):
        run_local(vllm_config(assets), tmp_path / "run", workers=2)
    assert not (tmp_path / "run").exists()


SPEC = {
    "model": {"id": "m"},
    "data": {"batchSize": 4},
    "sigma": {"initial": 0.1},
    "generations": 1,
    "population": 2,
    "alpha": 0.1,
    "scorer": {"kind": "declarative", "name": "last-integer"},
}


def test_the_lab_offers_it_by_default_in_fp16():
    from heteroes.v3.lab_cli import managed_configuration

    config = managed_configuration(SPEC, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert config["decodeEngine"] == VLLM_DECODER and config["evalDtype"] == "float16"
    named = managed_configuration({**SPEC, "decoder": VLLM_DECODER}, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert named == config
    with pytest.raises(ValueError, match="FP16 evaluation for the vLLM"):
        managed_configuration({**SPEC, "evalDtype": "float32"}, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    # another decoder is still a choice: the Hugging Face ones in FP32 without evalDtype, the strict one in FP16
    hf = managed_configuration({**SPEC, "decoder": "hf_compact"}, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert hf["decodeEngine"] == "hf_compact" and "evalDtype" not in hf
    strict = managed_configuration({**SPEC, "decoder": "strict_b22_v1"}, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert strict["decodeEngine"] == "strict_b22_v1" and strict["evalDtype"] == "float16"


def test_product_documents_of_a_vllm_run_evaluate_in_fp16():
    from heteroes.product.v3 import strict_options

    assert strict_options({"decodeEngine": VLLM_DECODER}) == {"evalDtype": "float16"}
    assert strict_options({"decodeEngine": "hf_generate"}) == {}


def test_the_lab_qualification_of_a_vllm_run_is_the_weight_layer_one():
    from heteroes.product.model_qualification import VLLM_DECODER as literal, qualification_key

    assert literal == VLLM_DECODER  # kept literal for the CPU lab
    assert qualification_key("engine", VLLM_DECODER) == qualification_key("engine") == "engine"
    assert qualification_key("engine", "strict_b22_v1") == "engine+strict_b22_v1"
    with pytest.raises(ValueError):
        qualification_key("engine", "hf_fp32_cpu_guard_v1")


# ---- audits pair workers of one scoring class only -------------------------------------------------------------------


def classed(api, worker, scoring_class, request_id="r"):
    request = {"worker_id": worker, "generation": 0, "request_id": request_id}
    if scoring_class is not None:
        request["scoring_class"] = scoring_class
    return api.handle("lease", request, authenticated_worker_id=worker)


def test_matching_audits_wait_for_a_worker_of_the_same_class(setup):  # noqa: F811
    _, api, _ = setup
    api.match_scoring_class = True
    classed(api, "original", "RTX 5070 Ti|vllm 0.32.0")
    assert classed(api, "auditor", "RTX 3060|vllm 0.32.0")["work"] is None
    assert api.unpairable()  # both admitted workers reported a class, and they differ: nothing can be audited
    work = classed(api, "auditor", "RTX 5070 Ti|vllm 0.32.0", "r2")["work"]
    assert work is not None and not api.unpairable()
    assert result(api, work)["outcome"] == "COMMITTED"


def test_a_worker_without_a_class_is_never_paired_when_classes_matter(setup):  # noqa: F811
    _, api, _ = setup
    api.match_scoring_class = True
    classed(api, "original", None)
    assert classed(api, "auditor", None)["work"] is None
    assert api.unpairable()


def test_unknown_classes_keep_the_usual_wait(setup):  # noqa: F811
    _, api, _ = setup
    api.match_scoring_class = True
    classed(api, "auditor", "RTX 3060|vllm 0.32.0")  # the original has not asked in this generation
    assert not api.unpairable()


def test_exact_decoders_ignore_the_class(setup):  # noqa: F811
    _, api, _ = setup
    classed(api, "original", "RTX 5070 Ti|vllm 0.32.0")
    assert not api.unpairable()
    assert classed(api, "auditor", "RTX 3060|vllm 0.32.0")["work"] is not None


def test_the_lease_carries_a_short_class_only(setup):  # noqa: F811
    _, api, _ = setup
    assert classed(api, "auditor", "x" * 301)["error"]["code"] == "bad_request"
    assert classed(api, "auditor", "")["error"]["code"] == "bad_request"
    assert classed(api, "auditor", 5)["error"]["code"] == "bad_request"


def test_a_worker_reports_its_class_with_each_lease():
    from heteroes.worker import WorkerClient

    sent = []

    def transport(operation, payload):
        sent.append(payload)
        return {"ok": True, "work": None, "generation_state": "OPEN"}

    client = WorkerClient("w", transport)
    client.lease(0)
    client.scoring_class = "RTX 5070 Ti|vllm 0.32.0"
    client.lease(0)
    assert "scoring_class" not in sent[0] and sent[1]["scoring_class"] == "RTX 5070 Ti|vllm 0.32.0"


@pytest.mark.parametrize("decoder,expected", [(VLLM_DECODER, "RTX 5070 Ti|vllm 0.32.0"), ("hf_generate", None)])
def test_the_executor_takes_the_class_of_a_vllm_model_only(product_assets, tmp_path, decoder, expected):  # noqa: F811
    import copy

    from heteroes.executor import CandidateExecutor
    from heteroes.product.v3 import prepare_run

    loaded, run, dataset = prepare_run(product_config(product_assets, tmp_path), tmp_path, device="cpu")
    loaded.model.heteroes_vllm_class = "RTX 5070 Ti|vllm 0.32.0"  # what vllm_backend.load sets
    run = copy.copy(run)
    run.evaluation = {**run.evaluation, "decoder": decoder}
    executor = CandidateExecutor(loaded.model, loaded.tokenizer, loaded.schema, run, dataset=dataset)
    assert executor.scoring_class == expected


@pytest.mark.parametrize("declared,role", [(None, "coordinator"), ({"noise": {"engine": "x"}}, "worker")])
def test_a_run_loads_a_small_coordinator_engine_and_a_worker_engine(
    product_assets, tmp_path, monkeypatch, declared, role
):  # noqa: F811
    from heteroes.eval import vllm_backend
    from heteroes.product.v3 import prepare_run

    asked = []

    class Stop(Exception):
        pass

    def fake_load(path, device, role):
        asked.append(role)
        raise Stop

    monkeypatch.setattr(vllm_backend, "load", fake_load)
    config = product_config(product_assets, tmp_path, decodeEngine=VLLM_DECODER, evalDtype="float16")
    with pytest.raises(Stop):
        prepare_run(config, tmp_path, device="cpu", declared=declared)
    assert asked == [role]
