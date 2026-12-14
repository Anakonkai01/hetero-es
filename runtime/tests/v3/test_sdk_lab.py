"""The researcher's notebook path to a shared lab: functions from a cell, frozen rows, a suggested batch and chunks."""

import json
import linecache

import pytest

from heteroes.sdk import ESConfig, ESTrainer
from heteroes.sdk_lab import Dataset, Device, Model, suggest


def cell(source, name):
    """A function defined the way a notebook defines it: its file name is not a file on disk."""
    filename = f"<ipython-input-{abs(hash(source))}>"
    linecache.cache[filename] = (len(source), None, source.splitlines(True), filename)
    namespace = {"__name__": "__main__"}
    exec(compile(source, filename, "exec"), namespace)
    return namespace[name]


REWARD = """
def exact(completions, rows):
    import re
    found = [re.findall(r"-?[0-9]+", text) for text in completions]
    return [float(bool(f) and f[-1] == row["answer"]) for f, row in zip(found, rows)]
"""
LEAKY = """
import re
def leaky(completions, rows):
    return [float(bool(re.findall("1", t))) for t in completions]
"""


def rows(n, prefix="q"):
    return [{"prompt": f"{prefix}{i} what is {i}+1?", "answer": str(i + 1)} for i in range(n)]


def test_a_reward_written_in_a_notebook_cell_is_frozen_from_its_own_source(tmp_path):
    data = Dataset.from_rows(rows(20), directory=tmp_path / "data")
    args = ESConfig(model_path="m", model_id="x", dataset=data)
    trainer = ESTrainer(args, reward_func=cell(REWARD, "exact"), code_dir=tmp_path / "code")
    frozen = trainer.config()["scorer"]
    assert frozen["function"] == "exact" and open(frozen["path"]).read().strip() == REWARD.strip()
    # a name read from the notebook would not exist on the coordinator: said before anything is sent
    with pytest.raises(ValueError, match="reads 're' from the notebook"):
        ESTrainer(args, reward_func=cell(LEAKY, "leaky"), code_dir=tmp_path / "code")


DECORATED = """
@reward("tail-hit@2")
def tail_hit(completions, rows):
    return [float(text.endswith(row["answer"])) for text, row in zip(completions, rows)]
"""


def test_a_named_reward_from_a_cell_is_frozen_without_its_decorator(tmp_path):
    """The coordinator runs the frozen file alone, where `reward` is not defined: the decorator stays in the notebook."""
    source = "from heteroes.sdk import reward\n" + DECORATED
    filename = f"<ipython-input-{abs(hash(source))}>"
    linecache.cache[filename] = (len(source), None, source.splitlines(True), filename)
    namespace = {"__name__": "__main__"}
    exec(compile(source, filename, "exec"), namespace)
    data = Dataset.from_rows(rows(4), directory=tmp_path / "data")
    trainer = ESTrainer(
        ESConfig(model_path="m", model_id="x", dataset=data), reward_func=namespace["tail_hit"], code_dir=tmp_path
    )
    frozen = trainer.config()["scorer"]
    assert (frozen["name"], frozen["version"], frozen["function"]) == ("tail-hit", 2, "tail_hit")
    text = open(frozen["path"]).read()
    assert "@reward" not in text and text.startswith("def tail_hit(")
    alone = {}
    exec(compile(text, frozen["path"], "exec"), alone)  # what the coordinator's sandbox does: no notebook names
    assert alone["tail_hit"](["is 2", "is 9"], rows(2)) == [0.0, 0.0] and alone["tail_hit"](["1"], rows(1)) == [1.0]


def test_a_hub_cache_with_an_earlier_full_download_gives_a_view_of_only_the_safe_files(tmp_path):
    from heteroes.sdk_lab import safe_view

    snapshot = tmp_path / "models--org--m" / "snapshots" / ("c" * 40)
    (snapshot / "onnx").mkdir(parents=True)
    for name in ("config.json", "model.safetensors", "merges.txt", "training_args.bin", "onnx/model.onnx"):
        (snapshot / name).write_text(name)
    view = safe_view(snapshot)
    assert view != snapshot and view.name == "c" * 40
    assert sorted(p.relative_to(view).as_posix() for p in view.rglob("*") if p.is_file()) == [
        "config.json",
        "merges.txt",
        "model.safetensors",
    ]
    assert (view / "config.json").read_text() == "config.json" and safe_view(snapshot) == view  # idempotent
    (snapshot / "training_args.bin").unlink()
    __import__("shutil").rmtree(snapshot / "onnx")
    assert safe_view(snapshot) == snapshot  # a clean snapshot is used as it is


def test_rows_from_any_loader_are_frozen_with_their_counts_and_a_content_hash(tmp_path):
    data = Dataset.from_rows(train=rows(8), validation=rows(2, "v"), test=rows(3, "t"), directory=tmp_path / "a")
    assert data.counts == {"train": 8, "validation": 2, "test": 3}
    assert [json.loads(line)["answer"] for line in open(data.files["test"])] == ["1", "2", "3"]
    again = Dataset.from_rows(train=rows(8), validation=rows(2, "v"), test=rows(3, "t"), directory=tmp_path / "b")
    assert again.sha256 == data.sha256
    assert Dataset.from_rows(rows(8), directory=tmp_path / "c").sha256 != data.sha256
    with pytest.raises(ValueError, match="non-empty text 'prompt'"):
        Dataset.from_rows([{"question": "no prompt"}], directory=tmp_path / "d")
    with pytest.raises(ValueError, match="give rows"):
        Dataset.from_rows(rows(3), train=rows(3), directory=tmp_path / "e")


def test_a_lab_spec_carries_the_pinned_hub_model_the_frozen_splits_and_the_chosen_chunks(tmp_path):
    model = Model("org/m", str(tmp_path), "c" * 40, "REFERENCE", {"files": {}})
    data = Dataset.from_rows(train=rows(8), validation=rows(2, "v"), test=rows(2, "t"), directory=tmp_path / "d")
    args = ESConfig(
        model=model,
        dataset=data,
        decoder="hf_generate",
        batch_size=4,
        eval_chunk=16,
        eval_chunks=[16, 32],
        validation_interval=5,
    )
    spec = ESTrainer(args, scorer={"name": "answer-line-last-number"}).lab_spec("first")
    assert spec["model"] == {"path": str(tmp_path), "id": "org/m", "revision": "c" * 40, "source": "REFERENCE"}
    assert spec["data"]["splits"] == data.files and "path" not in spec["data"]
    assert (spec["evalChunk"], spec["evalChunks"], spec["validationInterval"], spec["name"]) == (
        16,
        [16, 32],
        5,
        "first",
    )
    with pytest.raises(ValueError, match="give a model"):
        ESConfig(dataset=data)


def device(worker, vram_gb):
    return Device(worker, worker, "d-" + worker, "GPU", vram_gb, True, True, False, True, False)


def measured(total_gb, peaks_gb, base_gb=2.0):
    chunks = [
        {"chunk": c, "ran": peak is not None, "peakBytes": None if peak is None else int(peak * 1e9), "seconds": 1.0}
        for c, peak in peaks_gb.items()
    ]
    return {"formatVersion": 1, "promptTokens": 200, "newTokens": 256, "baseBytes": int(base_gb * 1e9),
            "totalBytes": int(total_gb * 1e9), "chunks": chunks}  # fmt: skip


def test_each_gpu_gets_the_largest_exact_chunk_its_own_numbers_allow_scaled_to_the_recipe_length():
    exact = (16, 32, 64)
    devices = [device("big", 32), device("small", 6), device("new", 12)]
    measurements = {
        "big": measured(32, {16: 3, 32: 4, 64: 6, 128: 10}),  # 128 measured but not an exact chunk: never offered
        "small": measured(6, {16: 3.5, 32: 5.2, 64: None}),
    }
    at_measured = suggest(devices, measurements, exact, 456)
    assert at_measured.per_device == {"big": 64, "small": 32, "new": 32}
    assert at_measured.batch_size == 64 and at_measured.eval_chunks == [32, 64] and at_measured.eval_chunk == 32
    assert any("new: not measured" in n for n in at_measured.notes)
    # twice the tokens: the excess above the weights doubles (small: 2 + 2 * 3.2 > 0.9 * 6 at chunk 32)
    longer = suggest(devices, measurements, exact, 912)
    assert longer.per_device["small"] == 16 and longer.eval_chunks == [16, 32, 64]
    few = suggest(devices, measurements, exact, 456, train_rows=40)
    assert few.batch_size == 40 and few.eval_chunks == [32] and "batch limited" in few.notes[-1]


def test_small_gpus_alone_still_get_a_batch_of_64_questions_in_several_calls():
    # tier 3, 2026-10-22: 32 questions made the ranking of candidates mostly luck (learning audit)
    only_small = suggest([device("small", 6)], {"small": measured(6, {16: 3.5, 32: 5.2})}, (16, 32, 64), 456)
    assert (only_small.batch_size, only_small.eval_chunks) == (64, [32])


def test_a_reported_chunk_measurement_keeps_its_small_numeric_shape_only():
    from heteroes.product.chunk_memory import check

    good = measured(16, {16: 3, 32: 4, 64: None})
    assert check(good) == good
    for broken in (
        {**good, "extra": 1},
        {**good, "formatVersion": 2},
        {**good, "totalBytes": -1},
        {**good, "chunks": [{"chunk": 16, "ran": True, "peakBytes": "3GB", "seconds": 1.0}]},
        {**good, "chunks": [{"chunk": 16, "ran": True, "peakBytes": 3, "seconds": 1.0, "note": "x"}]},
    ):
        with pytest.raises(ValueError):
            check(broken)


def test_the_device_table_leaves_out_revoked_devices():
    from heteroes.sdk_lab import Lab

    lab = Lab.__new__(Lab)
    lab.request = lambda method, path, *a, **k: [
        {"workerId": "w-ok", "deviceId": "d-ok", "approvalStatus": "APPROVED"},
        {"workerId": "w-old", "deviceId": "d-old", "approvalStatus": "REVOKED"},
    ]
    assert [d.worker_id for d in lab.devices()] == ["w-ok"]


def test_notebook_qualification_never_reuses_v1_for_a_v2_run_and_deduplicates_devices():
    from types import SimpleNamespace
    from heteroes.noise.contracts import ENGINE_VERSION, ENGINE_V2
    from heteroes.sdk_lab import Lab, Device

    digest = "d" * 64
    model = SimpleNamespace(manifest_hash=digest, id="fixture/model")
    device = Device.of(
        {
            "workerId": "w",
            "deviceId": "a" * 32,
            "selfTest": {
                "noiseVersion": ENGINE_VERSION,
                "qualifiedModelHashes": [digest],
                "qualifiedModelsByNoiseEngine": {ENGINE_VERSION: [digest]},
            },
        }
    )
    lab = Lab("https://lab.example", "fixture", "lab")
    lab.model_asset = lambda model: {"id": "model"}
    requests = []

    def request(method, path, body=None):
        requests.append((method, body))
        return {"jobId": "job", "status": "COMPLETED"}

    lab.request = request
    lab.qualify(model, [device, device], log=lambda *_: None)
    assert requests == [("POST", {"deviceId": "a" * 32, "noiseEngineVersion": ENGINE_V2})]
    requests.clear()
    lab.qualify(model, [device], engine=ENGINE_VERSION, log=lambda *_: None)
    assert requests == []


def test_a_strict_lab_run_qualifies_its_devices_for_the_strict_decoder():
    from types import SimpleNamespace
    from heteroes.noise.contracts import ENGINE_V2
    from heteroes.sdk_lab import Lab, Device

    digest, strict = "d" * 64, "strict_b22_v1"
    model = SimpleNamespace(manifest_hash=digest, id="fixture/model")
    plain = {"noiseVersion": ENGINE_V2, "qualifiedModelsByNoiseEngine": {ENGINE_V2: [digest]}}
    both = {
        "noiseVersion": ENGINE_V2,
        "qualifiedModelsByNoiseEngine": {ENGINE_V2: [digest], f"{ENGINE_V2}+{strict}": [digest]},
    }
    devices = [
        Device.of({"workerId": name, "deviceId": name * 32, "selfTest": profile})
        for name, profile in (("a", plain), ("b", both))
    ]
    lab = Lab("https://lab.example", "fixture", "lab")
    lab.model_asset = lambda model: {"id": "model"}
    requests = []
    lab.request = lambda method, path, body=None: (requests.append(body), {"jobId": "job", "status": "COMPLETED"})[1]
    lab.qualify(model, devices, log=lambda *_: None, engine=ENGINE_V2, decoder=strict)
    assert requests == [{"deviceId": "a" * 32, "noiseEngineVersion": ENGINE_V2, "decoder": strict}]
    requests.clear()
    lab.qualify(model, devices, log=lambda *_: None, engine=ENGINE_V2)  # the plain decoder sends no decoder field
    assert requests == []


def test_sdk_runs_reach_the_lab_with_the_vllm_default_and_their_precision():
    from heteroes.sdk import ESConfig, ESTrainer
    from heteroes.v3.lab_cli import managed_configuration

    def request(**changes):
        config = ESConfig(model_path="model", model_id="org/model", train_dataset="rows", **changes)
        spec = ESTrainer(config, scorer={"name": "last-integer"}).lab_spec()
        return managed_configuration(spec, "coordinator", ["worker"], {"id": "model"}, {"datasetId": "data"})

    default = request()  # ADR-015: the vLLM decoder, which reads the live FP16 weights
    assert default["decodeEngine"] == "vllm_greedy_v1" and default["evalDtype"] == "float16"
    strict = request(decoder="strict_b22_v1")
    assert strict["decodeEngine"] == "strict_b22_v1" and strict["evalDtype"] == "float16"
    plain = request(decoder="hf_generate")
    assert plain["decodeEngine"] == "hf_generate"
    assert "evalDtype" not in plain  # earlier managed runs carry no evalDtype and keep their documents
    import pytest

    for wrong in (
        {"decoder": "strict_b22_v1", "eval_dtype": "float32"},
        {"decoder": "hf_compact", "eval_dtype": "float16"},
    ):
        with pytest.raises(ValueError, match="FP16 evaluation for the vLLM and strict decoders"):
            request(**wrong)


def test_a_spec_may_name_its_recovery_point_policy_and_otherwise_leaves_it_to_the_lab():
    from heteroes.v3.lab_cli import managed_configuration

    spec = {
        "model": {"id": "m"},
        "data": {"batchSize": 4},
        "generations": 2,
        "population": 4,
        "alpha": 1e-3,
        "sigma": {"initial": 1e-3},
        "scorer": {"kind": "declarative", "name": "last-integer"},
    }
    assert "backupPolicy" not in managed_configuration(spec, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    from heteroes.sdk import ESConfig, ESTrainer

    config = ESConfig(model_path="model", model_id="org/model", train_dataset="rows", backup_interval=10)
    assert ESTrainer(config, scorer={"name": "last-integer"}).lab_spec()["backupPolicy"] == {
        "interval": 10,
        "retain": 3,
    }
    chosen = {**spec, "backupPolicy": {"interval": 5, "retain": 2}}
    request = managed_configuration(chosen, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert request["backupPolicy"] == {"interval": 5, "retain": 2}


@pytest.mark.parametrize(
    "body, shown",
    [
        ({"message": "A strict run keeps one weight set per GPU unless two fit"}, "one weight set per GPU"),
        ({"detail": [{"loc": ["body", "workerIds"], "msg": "Field required"}]}, "workerIds"),
        ({"detail": "not yours"}, "not yours"),
    ],
)
def test_a_refused_lab_request_says_why_in_the_error(monkeypatch, body, shown):
    import io
    import urllib.error

    from heteroes import sdk_lab

    class Refusing:
        def open(self, request, timeout):
            raise urllib.error.HTTPError(
                request.full_url, 422, "Unprocessable", {}, io.BytesIO(json.dumps(body).encode())
            )

    monkeypatch.setattr(sdk_lab, "opener", lambda proxy: Refusing())
    with pytest.raises(sdk_lab.LabError, match="Lab HTTP 422") as refused:
        sdk_lab._http("https://lab.example/api/v1/experiments", "POST", {})
    assert shown in str(refused.value)


def test_a_long_run_keeps_its_validations_after_the_lab_trims_its_event_list():
    # Seen 2026-11-25 (E4 Countdown 1.5B, 123 generations): the lab keeps a run's newest 500 events, so the early
    # validation events were gone and the notebook found no validation to choose a checkpoint by.
    from heteroes.sdk_lab import Lab, Run

    lab = Lab("https://lab.example", "fixture", "lab")
    kept = [{"generation": -1, "meanReward": 0.1}, {"generation": 24, "meanReward": 0.2}]
    replies = {
        "/api/v1/experiments/r": {
            "status": "CANCELLED",
            "completedGenerations": 2,
            "studyMetrics": {"validation": kept},
        },
        "/api/v1/experiments/r/timeline": {"generations": [], "jobs": []},
        "/api/v1/events?experimentId=r": [{"experimentId": "r", "eventType": "replay", "details": {}}],
    }
    lab.request = lambda method, path, body=None: replies[path]
    assert Run(lab, "r").results()["validation"] == [
        {"generation": -1, "reward": 0.1},
        {"generation": 24, "reward": 0.2},
    ]


def test_a_notebook_keeps_working_after_signing_in_again_when_its_session_expires(monkeypatch, tmp_path):
    # Seen 2026-11-25 10:32: a lab session lasts 12 hours; the notebook kernel kept the expired token and failed with
    # 401 although `scripts/lab-login.py` had saved a fresh session.
    from heteroes import sdk_lab

    saved = tmp_path / "session.json"
    saved.write_text(json.dumps({"url": "https://lab.example", "token": "old", "workspace": "w"}))
    lab = sdk_lab.Lab.from_session(saved)
    seen = []

    def http(url, method, body=None, headers=None):
        seen.append(headers["Authorization"])
        if headers["Authorization"] != "Bearer new":
            raise sdk_lab.LabError("Lab HTTP 401: session expired")
        return {"ok": True}

    monkeypatch.setattr(sdk_lab, "_http", http)
    with pytest.raises(sdk_lab.LabError, match="401"):  # nobody signed in again: the expiry still shows
        lab.request("POST", "/api/v1/experiments", {})
    saved.write_text(json.dumps({"url": "https://lab.example", "token": "new", "workspace": "w"}))
    assert lab.request("POST", "/api/v1/experiments", {}) == {"ok": True}
    assert seen == ["Bearer old", "Bearer old", "Bearer new"]


@pytest.mark.parametrize("decoder", ["vllm_greedy_v1", "strict_b22_v1", "hf_compact", "hf_generate"])
def test_notebook_suggestion_survives_managed_validation(decoder, tmp_path):
    from heteroes.sdk_lab import Lab
    from heteroes.v3.lab_cli import managed_configuration
    from heteroes.v3.options import validate_options

    lab = Lab("https://example.invalid", "", "lab")
    lab.measurements = lambda _: {}
    data = Dataset.from_rows(rows(50), directory=tmp_path)
    model = Model("org/m", str(tmp_path), "c" * 40, "REFERENCE", {})
    choices = {} if decoder == "vllm_greedy_v1" else {"decoder": decoder}
    hint = lab.suggest(model, data, devices=[device("gpu", 12)], **choices)
    args = ESConfig(
        model=model,
        dataset=data,
        batch_size=hint.batch_size,
        eval_chunk=hint.eval_chunk,
        eval_chunks=hint.eval_chunks,
        **choices,
    )
    spec = ESTrainer(args, scorer={"name": "last-integer"}).lab_spec()
    payload = managed_configuration(spec, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    validate_options(payload)
    assert hint.batch_size == 40
    if decoder == "vllm_greedy_v1":
        assert "evalChunk" not in payload and "evalChunks" not in payload
    else:
        assert hint.eval_chunk == 32


@pytest.mark.parametrize(
    "field,value",
    [
        ("population", 257),
        ("population", 1),
        ("population", True),
        ("generations", 1001),
        ("max_new_tokens", 2049),
        ("batch_size", 1025),
        ("backup_interval", 0),
        ("validation_interval", 0),
        ("batch_seed", -1),
        ("alpha", 0),
        ("sigma", 1.1),
        ("eval_chunk", 16),
    ],
)
def test_invalid_lab_submission_stops_before_device_lookup(tmp_path, field, value):
    from heteroes.sdk_lab import Lab

    lab = Lab("https://example.invalid", "", "lab")
    lab.request = lambda *_: pytest.fail("must not reach the lab")
    args = ESConfig(
        model=Model("org/m", str(tmp_path), "c" * 40, "REFERENCE", {}),
        dataset=Dataset.from_rows(rows(30), directory=tmp_path),
        **{field: value},
    )
    with pytest.raises(ValueError, match="prompts" if field == "eval_chunk" else field):
        ESTrainer(args, scorer={"name": "last-integer"}).submit(lab, "c", ["w"])


def test_duplicate_error_locates_both_rows_before_writing(tmp_path):
    with pytest.raises(ValueError, match="train.*2.*test.*1.*a b"):
        Dataset.from_rows(
            train=[{"q": "z"}, {"q": "a b"}],
            validation=[{"q": "x"}],
            test=[{"q": "  a\nb "}],
            prompt_field="q",
            directory=tmp_path,
        )
    with pytest.raises(ValueError, match="all.*1.*all.*2"):
        Dataset.from_rows([{"prompt": "a"}, {"prompt": "a"}], directory=tmp_path)
    assert not list(tmp_path.iterdir())


def test_reference_to_verified_lab_point_never_downloads_it():
    from heteroes.sdk_lab import Lab
    from heteroes.v3.lab_cli import managed_configuration

    lab = Lab("https://example.invalid", "", "lab")
    calls = []

    def request(method, path):
        calls.append((method, path))
        return [
            {"status": "READY", "pointId": "a" * 32, "generation": 1},
            {"status": "PENDING", "pointId": "b" * 32, "generation": 2},
        ]

    lab.request = request
    run = lab.run("source")
    with pytest.raises(ValueError, match="not READY"):
        run.checkpoint("b" * 32)
    args = ESConfig(model_path="m", model_id="m", train_dataset="rows", continue_from=run.checkpoint("a" * 32))
    spec = ESTrainer(args, scorer={"name": "last-integer"}).lab_spec()
    payload = managed_configuration(spec, "c", ["w"], {"id": "m"}, {"datasetId": "d"})
    assert payload["continueFrom"] == {"runId": "source", "pointId": "a" * 32}
    assert calls == [("GET", "/api/v1/experiments/source/recovery-points")] * 2


def test_unreachable_checkpoint_explains_route_without_leaking_url(tmp_path, monkeypatch):
    from heteroes.v3 import derive
    from heteroes import http_safety

    def refuse(*args, **kwargs):
        raise TimeoutError("private link")

    monkeypatch.setattr(http_safety, "opener", lambda **_: type("Client", (), {"open": refuse})())
    with pytest.raises(RuntimeError, match="LAN/Tailscale") as error:
        derive._download("http://lab.invalid/private", tmp_path / "model", "a" * 64, 12)
    assert "private link" not in str(error.value) and not list(tmp_path.iterdir())


def test_sample_notebook_prepares_a_small_valid_lab_run(tmp_path, monkeypatch):
    from pathlib import Path
    from heteroes.sdk_lab import Lab

    monkeypatch.chdir(tmp_path)
    cells = json.loads((Path(__file__).resolve().parents[2] / "notebooks/researcher.ipynb").read_text())["cells"]
    ns = {}
    seen = []
    model = Model("org/m", "m", "c" * 40, "REFERENCE", {"example": 1})
    lab = Lab("https://lab.invalid", "", "lab")
    monkeypatch.setattr(lab, "devices", lambda: [])
    monkeypatch.setattr(Lab, "connect", lambda *a, **kw: lab)
    monkeypatch.setattr(Model, "from_hf", lambda *a, **kw: model)

    def suggest(*a, **kw):
        seen.append(kw["decoder"])
        return Lab.suggest(lab, *a, **kw)

    monkeypatch.setattr(lab, "suggest", suggest)
    for idx, c in enumerate(cells):
        if c["cell_type"] == "code":
            source = "".join(c["source"])
            if "GUI = False" in source:
                break
            source = source.replace("TAI_MO_HINH = False", "TAI_MO_HINH = True")
            source = source.replace("DUNG_LAB = False", "DUNG_LAB = True").replace(
                'WORKSPACE = ""', 'WORKSPACE = "test"'
            )
            filename = f"<ipython-input-{idx}>"
            linecache.cache[filename] = (len(source), None, source.splitlines(True), filename)
            exec(compile(source, filename, "exec"), ns)
    assert seen == ["vllm_greedy_v1"] and ns["trainer"].args.model is model
    spec = ns["trainer"].lab_spec()
    assert (spec["population"], spec["generations"]) == (8, 3)
    assert "evalChunk" not in spec
    assert any("completedPerDevice" in "".join(c["source"]) for c in cells)


def test_lab_reference_is_never_silently_ignored_by_local_training():
    config = ESConfig(
        model_path="m", model_id="m", train_dataset="rows", continue_from={"runId": "source", "pointId": "a" * 32}
    )
    with pytest.raises(ValueError, match="submit"):
        ESTrainer(config, scorer={"name": "last-integer"}).train("unused", device="cpu")


def test_rebuilding_the_distributed_notebook_preserves_every_cell(tmp_path):
    from pathlib import Path
    import shutil
    import subprocess
    import sys

    notebooks = Path(__file__).resolve().parents[2] / "notebooks"
    shutil.copytree(notebooks / "lessons", tmp_path / "lessons", ignore=shutil.ignore_patterns("__pycache__"))
    builder = shutil.copyfile(notebooks / "build_researcher.py", tmp_path / "build_researcher.py")
    subprocess.run([sys.executable, "-I", str(builder)], check=True, cwd=tmp_path)
    assert (tmp_path / "researcher.ipynb").read_bytes() == (notebooks / "researcher.ipynb").read_bytes()


@pytest.mark.parametrize("partial", [True, False])
def test_gpu_history_can_be_partial_even_when_all_scores_are_present(partial):
    from heteroes.sdk_lab import Lab, Run

    lab = Lab("https://lab.invalid", "fixture", "lab")
    replies = {
        "/api/v1/experiments/r": {"status": "COMPLETED", "completedGenerations": 2},
        "/api/v1/experiments/r/timeline": {
            "generations": [{"index": i, "doneMs": 1 + i, "rewardMean": 0.5, "rewardBest": 1} for i in range(2)],
            "jobs": [{"status": "SUCCEEDED", "workerId": "gpu"}] * (1 if partial else 2),
            "history": {"partial": partial},
        },
        "/api/v1/events?experimentId=r": [],
    }
    lab.request = lambda method, path: replies[path]
    results = Run(lab, "r").results()
    assert len(results["generations"]) == 2
    assert results["partialTimeline"] is partial
    assert results["completedPerDevice"] == {"gpu": 1 if partial else 2}
