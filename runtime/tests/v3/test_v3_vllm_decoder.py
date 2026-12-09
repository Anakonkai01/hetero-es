"""
Recipe rules of the experimental vLLM decoder: Recipe v3 only, FP16, full or subset weight space (no LoRA), dataset
workloads, never on the lab, and no audits (its texts differ between GPUs by design, so an exact audit would fail).
"""

import pytest

from heteroes.catalog import VLLM_DECODER
from heteroes.v3.options import audit_rate_for
from test_v3_local import assets, config_for  # noqa: F401 - fixtures


def vllm_config(assets, **changes):  # noqa: F811
    return config_for(assets, **{"decoder": VLLM_DECODER, "evalDtype": "float16"} | changes)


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


def test_its_runs_have_no_audits():
    assert audit_rate_for({"decoder": VLLM_DECODER}) == 0.0
    assert audit_rate_for({"decoder": VLLM_DECODER, "auditRate": 0}) == 0.0
    for given in (0.05, 1, True):
        with pytest.raises(ValueError, match="cannot be audited"):
            audit_rate_for({"decoder": VLLM_DECODER}, given)
    for config_rate in (0.5, None):  # an explicit null is no rate either
        with pytest.raises(ValueError, match="cannot be audited"):
            audit_rate_for({"decoder": VLLM_DECODER, "auditRate": config_rate})
    # the other decoders keep their rule: the historical default, and the explicit rate wins over the config's
    assert audit_rate_for({"decoder": "strict_b22_v1"}) == 0.05
    assert audit_rate_for({"auditRate": 0.25}, 0.5) == 0.5
    with pytest.raises(ValueError, match="between zero and one"):
        audit_rate_for({}, 2)


def test_a_local_run_has_one_vllm_worker(assets, tmp_path):  # noqa: F811
    from heteroes.v3.local import run_local

    with pytest.raises(ValueError, match="one worker"):
        run_local(vllm_config(assets), tmp_path / "run", workers=2)
    assert not (tmp_path / "run").exists()


def test_the_lab_does_not_offer_it():
    from heteroes.v3.lab_cli import managed_configuration

    spec = {
        "model": {"id": "m"},
        "data": {"batchSize": 4},
        "sigma": {"initial": 0.1},
        "generations": 1,
        "population": 2,
        "alpha": 0.1,
        "scorer": {"name": "last-integer"},
        "decoder": VLLM_DECODER,
        "evalDtype": "float16",
    }
    with pytest.raises(ValueError, match="standalone on Linux"):
        managed_configuration(spec, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
