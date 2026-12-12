"""
Recipe v3 experiments on one machine (`heteroes.v3.local`, the CLI and the SDK) with a tiny Qwen2 built offline: the real
coordinator, workers, HTTP protocol, ledger and scoring. Every run is checked independently of the code that ran it: the
stored texts are scored again into the committed rewards, and the recorded updates, replayed by hand on a fresh copy of the
model, give the final weights bit for bit. With a subset or LoRA, the rest of the model never moves.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import torch

from heteroes.es.update import apply_coefficients_
from heteroes.eval.candidate import model_weights_sha256
from heteroes.generation_record import GenerationRecord
from heteroes.ledger import Ledger
from heteroes.v3 import data as v3data
from heteroes.v3.local import run_local
from heteroes.v3.model import file_manifest, load, trainable_schema
from heteroes.v3.scoring import code_sha256, score
from tinylm import build_tiny_lm, write_rows

SCORER = """
def distinct_characters(completions, rows):
    return [len(set(text)) / 50 for text in completions]
"""


@pytest.fixture(scope="module")
def assets(tmp_path_factory):
    base = tmp_path_factory.mktemp("tiny")
    build_tiny_lm(base / "model")
    write_rows(base / "rows.jsonl")
    (base / "scorer.py").write_text(SCORER, encoding="utf-8")
    return base


def config_for(assets, **changes):
    config = {
        "model": {"path": str(assets / "model"), "id": "tiny/qwen2"},
        "data": {"path": str(assets / "rows.jsonl"), "promptField": "question", "batchSize": 4, "batchSeed": 3},
        "weightSpace": {"kind": "full"},
        "sigma": {"initial": 0.5},
        "maxNewTokens": 8,
        "population": 4,
        "generations": 2,
        "alpha": 0.5,
        "scorer": {
            "kind": "python",
            "name": "distinct-characters",
            "version": 1,
            "path": str(assets / "scorer.py"),
            "function": "distinct_characters",
        },
    }
    config.update(changes)
    return config


def check_run(out, assets, experiment_id="local"):
    """Re-score the stored texts and replay the recorded updates on a fresh model; returns the replayed child."""
    recipe = json.loads((out / "recipe.json").read_text())
    plan = json.loads((out / "plan.json").read_text())
    dataset = json.loads((out / "dataset.json").read_text())
    assert plan["scorer"]["codeSha256"] == code_sha256(assets / "scorer.py")
    model, _ = load(assets / "model", file_manifest(assets / "model"))
    adapter = out / "initial-adapter.bin"
    schema = trainable_schema(model, recipe["weightSpace"], adapter if adapter.exists() else None)
    assert schema.hash == recipe["schemaHash"]
    namespace = {}
    exec(SCORER, namespace)
    with Ledger(out / "ledger.sqlite") as ledger:
        children = []
        for generation in range(plan["generations"]):
            rows = v3data.batch(dataset, generation, recipe["data"]["batch"]["size"], recipe["data"]["batch"]["seed"])[
                "rows"
            ]
            for candidate in ledger.list_candidates(experiment_id, generation):
                _, texts = ledger.get_completions(candidate.descriptor.candidate_id)
                assert len(texts) == len(rows)
                assert (
                    candidate.result.reward == score(plan["scorer"], texts, rows, namespace["distinct_characters"])[0]
                )
            stored = ledger.get_update(experiment_id, generation)
            assert isinstance(stored.record, GenerationRecord) and stored.record.coefficient_rule == "zscore@1"
            stored.record.verify_coefficients(plan["coefficientRule"]["eta"])
            seeds, coefficients = stored.record.update_inputs()
            apply_coefficients_(
                model,
                schema,
                seeds,
                coefficients,
                stored.record.alpha,
                recipe["noise"]["chunkElements"],
                engine=recipe["noise"]["engine"],
            )
            assert model_weights_sha256(model, schema) == stored.child_weights_sha256
            children.append(stored.child_weights_sha256)
    return model, schema, children


@pytest.mark.parametrize(
    "space, antithetic",
    [
        ({"kind": "full"}, True),
        ({"kind": "subset", "include": [r"layers\.1\."]}, False),
        ({"kind": "lora", "rank": 2, "alpha": 4, "targetModules": ["q_proj", "v_proj"], "adapterSeed": 5}, True),
    ],
)
def test_a_local_run_replays_bit_for_bit_and_scores_its_stored_texts(assets, tmp_path, space, antithetic):
    out = tmp_path / "run"
    summaries = run_local(
        config_for(assets, weightSpace=space, antithetic=antithetic), out, workers=2, timeout_seconds=30
    )
    assert [s["generation"] for s in summaries] == [0, 1]
    assert not all(s["noop"] for s in summaries)  # premise: the weights did move
    model, schema, children = check_run(out, assets)
    assert children == [s["child_sha256"] for s in summaries]
    with Ledger(out / "ledger.sqlite") as ledger:
        signs = ledger.get_generation_results("local", 0).signs
    assert signs == ((1, -1, 1, -1) if antithetic else (1, 1, 1, 1))
    if space["kind"] != "full":  # the base never moves: compare with a fresh load, outside the trainable schema
        fresh, _ = load(assets / "model", file_manifest(assets / "model"))
        trained = set(entry.canonical_name for entry in schema.entries)
        base = dict(fresh.named_parameters())
        for name, parameter in model.named_parameters():
            if name not in trained and name in base:
                assert torch.equal(parameter.view(torch.int16), base[name].view(torch.int16)), name


def test_a_declarative_scorer_needs_no_code(assets, tmp_path):
    scorer = {
        "kind": "declarative",
        "name": "exact-string",
        "config": {"answerField": "answer", "strip": True, "casefold": True},
    }
    summaries = run_local(config_for(assets, scorer=scorer, generations=1), tmp_path / "run", timeout_seconds=30)
    plan = json.loads((tmp_path / "run" / "plan.json").read_text())
    assert plan["scorer"]["codeSha256"] is None and len(summaries) == 1


@pytest.mark.parametrize("module", ["heteroes.v3", "heteroes"])
def test_the_command_line_runs_a_spec_with_relative_paths(assets, tmp_path, module):
    spec = config_for(assets, generations=1)
    spec["data"]["path"] = "rows.jsonl"
    (tmp_path / "rows.jsonl").write_text((assets / "rows.jsonl").read_text())
    (tmp_path / "spec.json").write_text(json.dumps(spec))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            module,
            "run",
            str(tmp_path / "spec.json"),
            "--out",
            str(tmp_path / "run"),
            "--timeout-seconds",
            "30",
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.startswith("generation 0: mean reward")


def test_the_sdk_trains_with_a_reward_function_from_a_file(assets, tmp_path, monkeypatch):
    from heteroes.sdk import ESConfig, ESTrainer

    module = tmp_path / "my_reward.py"
    module.write_text(
        "from heteroes.sdk import reward\n\n\n@reward('distinct@2')\ndef distinct(completions, rows):\n"
        "    return [len(set(text)) / 50 for text in completions]\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    import my_reward

    args = ESConfig(
        model_path=str(assets / "model"),
        model_id="tiny/qwen2",
        train_dataset=str(assets / "rows.jsonl"),
        prompt_field="question",
        population=4,
        generations=1,
        sigma=0.5,
        alpha=0.5,
        batch_size=4,
        max_new_tokens=8,
        decoder="hf_generate",  # on the CPU: the default vLLM decoder needs a GPU
    )
    trainer = ESTrainer(args, reward_func=my_reward.distinct)
    assert trainer.scorer["name"] == "distinct" and trainer.scorer["version"] == 2
    trainer.train(tmp_path / "run", timeout_seconds=30)
    plan = json.loads((tmp_path / "run" / "plan.json").read_text())
    assert plan["scorer"]["codeSha256"] == code_sha256(module) and plan["scorer"]["name"] == "distinct"


def test_the_sdk_refuses_rewards_it_cannot_pin(assets):
    from heteroes.sdk import ESConfig, ESTrainer, reward

    args = ESConfig(model_path="m", model_id="x", train_dataset="d")
    with pytest.raises(ValueError):
        ESTrainer(args, reward_func=lambda completions, rows: [0.0] * len(rows))
    with pytest.raises(ValueError):
        ESTrainer(args)
    with pytest.raises(ValueError):
        ESTrainer(args, reward_func=check_run, scorer={"name": "exact-string"})
    with pytest.raises(ValueError):
        reward("no-version")


def test_every_candidate_can_be_audited_on_another_worker_before_updates(assets, tmp_path):
    import sqlite3

    out = tmp_path / "audited"
    summaries = run_local(config_for(assets), out, workers=2, timeout_seconds=30, audit_rate=1.0)
    with sqlite3.connect(out / "ledger.sqlite") as db:
        rows = db.execute(
            "SELECT u.worker_id,a.worker_id,u.matched FROM audit u JOIN result r USING(candidate_id) JOIN attempt a ON a.candidate_id=r.candidate_id AND a.attempt_number=r.attempt_number"
        ).fetchall()
        assert len(rows) == 8
        assert all(auditor != original and matched == 1 for auditor, original, matched in rows)
    # each generation's summary says how many re-executions were chosen and done (ADR-009)
    assert sum(row["audits"]["selected"] for row in summaries) == 8
    assert all(row["audits"]["completed"] == row["audits"]["selected"] for row in summaries)
    assert not all(row["noop"] for row in summaries)
    _, _, children = check_run(out, assets)
    assert children == [row["child_sha256"] for row in summaries]


def test_audits_that_could_not_run_show_in_the_summary(assets, tmp_path):
    # one worker cannot re-execute its own candidates: chosen, not completed, and the run still finishes (ADR-009, F9)
    summaries = run_local(config_for(assets), tmp_path / "alone", workers=1, timeout_seconds=30, audit_rate=1.0)
    assert all(
        row["audits"]
        == {
            "enabled": True,
            "selected": 4,
            "completed": 0,
            "matched": 0,
            "mismatched": 0,
            "pending": 0,
            "timed_out": 0,
            "skipped": 4,
            "incomplete": 4,
            "drain_reason": "insufficient_workers",
        }
        for row in summaries
    )


def test_installed_entrypoint_loads_without_numerical_dependencies():
    import tomllib

    project = tomllib.loads((Path(__file__).resolve().parents[2] / "pyproject.toml").read_text())
    target = project["project"]["scripts"]["heteroes"]
    # A fresh process proves --help does not import Torch, unlike this test module.
    script = "import importlib.metadata, sys; entry=importlib.metadata.EntryPoint(name='heteroes',value=sys.argv[1],group='console_scripts').load(); assert 'torch' not in sys.modules; entry(['--help'])"
    result = subprocess.run([sys.executable, "-c", script, target], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0 and "run" in result.stdout


def test_a_pinned_initial_adapter_is_loaded_instead_of_made_from_a_seed(assets, tmp_path, monkeypatch):
    # An adapter seed is not portable across operating systems (evidence/2026-10-19-v3-lora-cross-os): a pinned file is.
    import heteroes.model.lora as lora
    from heteroes.model.lora import create_initial_adapter
    from heteroes.v3.local import prepare

    space = {"kind": "lora", "rank": 2, "alpha": 4, "targetModules": ["q_proj", "v_proj"]}
    donor, _ = load(assets / "model", file_manifest(assets / "model"))
    pinned = tmp_path / "pinned.bin"
    pinned_sha = create_initial_adapter(donor, space, 123, pinned)

    def refuse(*args, **kwargs):
        raise AssertionError("a pinned adapter must not be regenerated")

    monkeypatch.setattr(lora, "create_initial_adapter", refuse)
    config = config_for(assets, weightSpace={**space, "adapterSeed": 0})
    ready = prepare(config, tmp_path / "run", initial_adapter=pinned)
    assert ready["run"].recipe["weightSpace"]["initialAdapterSha256"] == pinned_sha
    assert (tmp_path / "run" / "initial-adapter.bin").read_bytes() == pinned.read_bytes()
    assert model_weights_sha256(ready["model"], ready["schema"]) == model_weights_sha256(
        donor, lora.trainable_schema(donor)
    )
    worker, _, schema = ready["worker_model"]()
    assert model_weights_sha256(worker, schema) == model_weights_sha256(ready["model"], ready["schema"])
    with pytest.raises(ValueError, match="only for a LoRA"):
        prepare(config_for(assets), tmp_path / "full", initial_adapter=pinned)
    from heteroes.model.weights_io import WeightsFileError

    with pytest.raises(WeightsFileError, match="wrong size"):  # the file does not fit another rank
        prepare(config_for(assets, weightSpace={**space, "rank": 4}), tmp_path / "rank", initial_adapter=pinned)
