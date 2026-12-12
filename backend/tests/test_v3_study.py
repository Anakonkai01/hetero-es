"""v3 assets, declarative configuration and qualification fences use no torch or NumPy."""

import json

import pytest

from test_study import study as study_fixture, manifest
from test_devices import pair, enable


@pytest.fixture
def v3_study(tmp_path):
    yield from study_fixture.__wrapped__(tmp_path)


def assets(study):
    c, admin, storage = study
    model_manifest, _ = manifest()
    model_manifest["modelId"] = "research/custom-causal-lm"
    model_manifest["revision"] = model_manifest["tokenizerRevision"] = "e" * 40
    response = c.post(
        "/api/v1/models/register",
        headers=admin,
        json={
            "recipeVersion": 3,
            "name": "Custom model",
            "manifest": model_manifest,
        },
    )
    assert response.status_code == 201, response.text
    model = response.json()
    imported = c.post(
        "/api/v1/datasets/import",
        headers=admin,
        json={
            "recipeVersion": 3,
            "name": "Arbitrary columns",
            "mapping": {"prompt": "question"},
            "files": {
                "all": {
                    "format": "json",
                    "content": json.dumps(
                        [{"question": f"Question {i}", "label": "A", "level": i, "optional": None} for i in range(20)]
                    ),
                }
            },
        },
    )
    assert imported.status_code == 201, imported.text
    return model, imported.json()


def qualify_v3(c, device_auth, profile, model):
    from heteroes.noise.contracts import CPU_NOISE_FINGERPRINTS, ENGINE_V2

    profile.update(
        recipeVersions=[3],
        qualifiedModelHashes=[model["manifestHash"]],
        supportedNoiseEngines=dict(CPU_NOISE_FINGERPRINTS),
        noiseVersion=ENGINE_V2,
        qualifiedModelsByNoiseEngine={ENGINE_V2: [model["manifestHash"]]},
    )
    profile["compatibility"]["recipeV3"] = {
        "passed": True,
        "repeatIdentical": True,
        "modelManifestHash": model["manifestHash"],
        "recipeHash": "a" * 64,
        "parentSha256": "b" * 64,
        "restoredSha256": "b" * 64,
        "perturbedSha256": "c" * 64,
        "outputsHash": "d" * 64,
    }
    result = c.patch(
        "/api/v1/device/qualification", headers=device_auth, json={"bootId": "boot-1", "selfTest": profile}
    )
    assert result.status_code == 200, result.text


UPDATE_OPTIONS = {
    "auditRate": 0,
    "candidateSeedNamespace": "baseline-5070",
    "sampler": "epoch-shuffle@1",
    "coefficientRule": "centered-rank@1",
    "alphaSchedule": "cosine",
    "alphaMinimum": 0.0002,
    "momentumBeta": 0.875,
    "momentumWindow": 3,
    "evalChunk": 64,
    "decodeEngine": "hf_compact",
}


@pytest.mark.parametrize("value", [0, 0.05, 1])
def test_audit_rate_request_and_template_contracts_accept_zero_and_bounds(value):
    from backend.core.request_models import Configuration
    from backend.api.templates import clean_config

    config = Configuration(name="Audit settings", modelName="fixture", workerIds=["worker"], auditRate=value)
    assert config.auditRate == value
    assert clean_config({"auditRate": value}) == {"auditRate": value}


@pytest.mark.parametrize("value", [True, False, -0.01, 1.01, "0.05", None, float("nan"), float("inf")])
def test_bad_audit_rate_is_rejected_by_request_and_template_contracts(value):
    from backend.core.request_models import Configuration
    from backend.api.templates import clean_config
    from fastapi import HTTPException
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Configuration(name="Audit settings", modelName="fixture", workerIds=["worker"], auditRate=value)
    with pytest.raises(HTTPException):
        clean_config({"auditRate": value})


@pytest.mark.parametrize("rate,selected", [(0, 0), (1, 4)])
def test_experiment_view_uses_frozen_rate_instead_of_assuming_five_percent(rate, selected):
    from backend.services.experiment_view import experiment_view

    run_id = "a" * 32
    body = {"experimentId": run_id, "recipeVersion": 3, "auditRate": rate, "auditSummary": {"completed": 0}}
    snapshot = {
        "generations": [
            {"generationId": run_id + ".g0", "candidateCount": 4, "committedCandidateCount": 4, "status": "COMPLETED"}
        ]
    }
    assert experiment_view(body, snapshot)["auditSummary"]["selected"] == selected


def configuration(d, model, data):
    return {
        "name": "V3 custom run",
        "recipeVersion": 3,
        "modelName": model["reference"],
        "modelArtifactId": model["id"],
        "workerIds": [d["workerId"]],
        "coordinatorDeviceId": d["deviceId"],
        "datasetIds": [data["datasetId"]],
        "task": "text_v3",
        "decodeEngine": "hf_generate",  # fixture devices have no vLLM (the ADR-015 default needs it)
        "batchSize": 4,
        "antithetic": True,
        "coefficientRule": "zscore@1",
        "systemPrompt": None,
        "weightSpace": {"kind": "subset", "include": [r"layers\.1\."]},
        "scorer": {
            "kind": "declarative",
            "name": "choice-letter",
            "version": 1,
            "codeSha256": None,
            "config": {"answerField": "label"},
        },
    }


def test_continuation_only_uses_a_ready_matching_workspace_checkpoint(v3_study):
    from labkit import enable as enable_device, pair as pair_device
    from test_recovery_storage import manifest as point_manifest

    client, admin, _ = v3_study
    store = client.app.state.store
    storage = client.app.state.storage
    lab = client, store, store.runtime, admin
    model, data = assets(v3_study)
    coordinator, coordinator_auth = pair_device(lab, "continue-coordinator")
    worker, worker_auth = pair_device(lab, "continue-worker", coordinator=False)
    for device, auth in ((coordinator, coordinator_auth), (worker, worker_auth)):
        profile = next(d["selfTest"] for d in store.runtime.devices() if d["deviceId"] == device["deviceId"])
        qualify_v3(client, auth, profile, model)
        enable_device(lab, device, auth)
    config = {
        **configuration(coordinator, model, data),
        "coordinatorDeviceId": coordinator["deviceId"],
        "workerIds": [worker["workerId"]],
    }
    source = client.post("/api/v1/experiments", headers=admin, json=config)
    assert source.status_code == 200, source.text
    source_id = source.json()["experimentId"]
    checkpoint = {**point_manifest(), "runId": source_id, "generation": 17}
    uploads = storage.begin(checkpoint)
    ref = {"runId": source_id, "pointId": checkpoint["pointId"]}
    continued = {**config, "name": "Continued run", "alpha": 0.01, "continueFrom": ref}

    def create(**change):
        return client.post("/api/v1/experiments", headers=admin, json={**continued, **change})

    assert create().status_code == 409  # uploading is not READY
    for upload in uploads["objects"]:
        storage.backend.put(upload["key"], b"weights")
    storage.verify(checkpoint["pointId"])
    assert create(weightSpace={"kind": "full"}).status_code == 422
    with store.db() as db:
        store.save(db, {**store.get(source_id), "workspaceId": "elsewhere"})
    assert create().status_code == 404
    with store.db() as db:
        store.save(db, {**store.get(source_id), "workspaceId": "lab"})
    response = create()
    assert response.status_code == 200, response.text
    run = response.json()
    sha = checkpoint["childWeightsSha256"]
    assert run["continueFrom"] == {**ref, "generation": 17, "parentWeightsSha256": sha, "sizeBytes": 7}
    assert run["alpha"] == 0.01
    run_id = run["experimentId"]
    assert client.post(f"/api/v1/experiments/{run_id}/submit", headers=admin).status_code == 200
    store.dispatch_once()
    assert store.get(run_id)["status"] == "STARTING"
    assignment = next(row for row in store.runtime.runs() if row["runId"] == run_id)
    request = {"assignmentId": assignment["assignmentId"], "epoch": assignment["epoch"], "sha256": sha}
    transfer = "/api/v1/device/study-transfer"
    assert client.post(transfer, headers=worker_auth, json=request).status_code == 403
    grant = client.post(transfer, headers=coordinator_auth, json=request)
    assert grant.status_code == 200, grant.text
    assert grant.json()["sha256"] == sha and "publicUrl" not in grant.json()
    storage.delete_point(checkpoint["pointId"])
    assert client.post(transfer, headers=coordinator_auth, json=request).status_code == 409


def test_v3_import_keeps_columns_and_rejects_leakage(v3_study):
    from heteroes.v3.data import verify

    c, admin, storage = v3_study
    model, imported = assets(v3_study)
    raw = json.loads(b"".join(storage.get("objects/" + imported["objectSha256"])))
    verify(raw)
    assert imported["recipeVersion"] == 3
    assert set(raw["splits"]["train"][0]) == {"prompt", "question", "label", "level", "optional"}
    response = c.post(
        "/api/v1/datasets/import",
        headers=admin,
        json={
            "recipeVersion": 3,
            "name": "bad",
            "files": {"all": {"format": "json", "content": json.dumps([{"prompt": "duplicate"}] * 20)}},
        },
    )
    assert response.status_code == 422


def test_v3_config_and_worker_command_preserve_the_frozen_options(v3_study):
    c, admin, _ = v3_study
    store = c.app.state.store
    lab = (c, store, store.runtime, admin)
    d, device_auth = pair(lab)
    model, data = assets(v3_study)
    body = {**configuration(d, model, data), **UPDATE_OPTIONS}
    assert c.post("/api/v1/experiments", headers=admin, json=body).status_code == 422
    profile = c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"]
    qualify_v3(c, device_auth, profile, model)
    result = c.post("/api/v1/experiments", headers=admin, json=body)
    assert result.status_code == 200, result.text
    run = result.json()
    assert run["modelVersion"] == model["revision"]
    enable(lab, d, device_auth)
    assert c.post(f"/api/v1/experiments/{run['experimentId']}/submit", headers=admin).status_code == 200
    store.dispatch_once()
    ar = store.runtime.runs()[0]
    with store.db() as db:
        _, assignment = store.runtime._assignment(db, ar["assignmentId"])
    for key in (
        "recipeVersion",
        "weightSpace",
        "antithetic",
        "scorer",
        "coefficientRule",
        "systemPrompt",
        *UPDATE_OPTIONS,
    ):
        assert assignment["config"][key] == body[key]
    assert assignment["config"]["datasetIdentity"] == data["identity"]
    result = c.post(
        "/api/v1/device/worker-command",
        headers=device_auth,
        json={
            "assignmentId": ar["assignmentId"],
            "epoch": ar["epoch"],
            "workerId": d["workerId"],
            "action": "start",
        },
    )
    assert result.status_code == 200, result.text
    command = next(cmd for cmd in store.runtime.commands(d["deviceId"]) if cmd["kind"] == "START_WORKER")
    assert command["studyConfig"] == assignment["config"]

    query = {"assignmentId": ar["assignmentId"], "epoch": ar["epoch"], "sha256": data["objectSha256"]}
    assert c.post("/api/v1/device/study-transfer", headers=device_auth, json=query).status_code == 200
    assert c.post("/api/v1/device/study-transfer", headers=device_auth, json={**query, "epoch": 99}).status_code == 403
    from test_devices import boot

    metrics = {
        "best": {"validationReward": 0.75},
        "testLocked": False,
        "testReward": 0.5,
        "validation": [{"generation": 0, "meanReward": 0.75}],
    }
    boot(
        c,
        device_auth,
        "boot-1",
        contribution=True,
        reports=[
            {
                "assignmentId": ar["assignmentId"],
                "epoch": ar["epoch"],
                "sequence": 1,
                "snapshot": {
                    "state": {"status": "RUNNING"},
                    "generations": [],
                    "candidates": [],
                    "attempts": [],
                    "events": [],
                    "artifacts": [],
                    "studyMetrics": metrics,
                },
            }
        ],
    )
    store.dispatch_once()
    shown = c.get(f"/api/v1/experiments/{run['experimentId']}", headers=admin).json()
    assert shown["validationScore"] == 0.75 and shown["testScore"] == 0.5
    assert shown["studyMetrics"]["validation"] == metrics["validation"]


@pytest.mark.parametrize(
    "change",
    [
        {
            "scorer": {
                "kind": "python",
                "name": "code",
                "version": 1,
                "codeSha256": "a" * 64,
                "config": {"answerField": "label"},
            }
        },
        {"coefficientRule": "unknown@1"},
        {"antithetic": True, "candidatesPerGeneration": 3},
        {"weightSpace": {"kind": "subset", "include": ["["]}},
        {"weightSpace": {"kind": "lora", "rank": True, "alpha": 4, "targetModules": ["q_proj"]}},
        {
            "scorer": {
                "kind": "declarative",
                "name": "choice-letter",
                "version": 1,
                "codeSha256": None,
                "config": {"answerField": "absent"},
            }
        },
        {
            "scorer": {
                "kind": "declarative",
                "name": "countdown",
                "version": 1,
                "codeSha256": None,
                "config": {"numbersField": "label", "targetField": "absent"},
            }
        },
        {"coefficientRule": "python@1:" + "a" * 64},
        {"alphaSchedule": "step"},
        {"alphaSchedule": "cosine", "alphaMinimum": 0.5},
        {"momentumBeta": 0.9},
        {"momentumBeta": 0.5, "momentumWindow": 9},
        {"evalChunk": 8},
        {"candidateSeedNamespace": ""},
        {"candidateSeedNamespace": "x" * 129},
        {"candidateSeedNamespace": "name with spaces"},
        {"decodeEngine": "vllm"},
    ],
)
def test_v3_invalid_options_never_become_a_draft(v3_study, change):
    c, admin, _ = v3_study
    store = c.app.state.store
    d, device_auth = pair((c, store, store.runtime, admin))
    model, data = assets(v3_study)
    profile = c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"]
    qualify_v3(c, device_auth, profile, model)
    response = c.post("/api/v1/experiments", headers=admin, json={**configuration(d, model, data), **change})
    assert response.status_code == 422, response.text


def test_v3_scorer_columns_are_every_field_of_its_config(v3_study):
    c, admin, _ = v3_study
    store = c.app.state.store
    d, device_auth = pair((c, store, store.runtime, admin))
    model, data = assets(v3_study)
    profile = c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"]
    qualify_v3(c, device_auth, profile, model)
    scorer = {
        "kind": "declarative",
        "name": "countdown",
        "version": 1,
        "codeSha256": None,
        "config": {"numbersField": "question", "targetField": "level"},
    }
    response = c.post("/api/v1/experiments", headers=admin, json={**configuration(d, model, data), "scorer": scorer})
    assert response.status_code == 200, response.text


def test_v3_qualification_cannot_be_inferred_from_the_model_hash():
    from backend.services.policies import v3_qualification
    from backend.core.device_models import SelfTest
    from pydantic import ValidationError

    digest = "a" * 64
    assert v3_qualification({"recipeVersions": [1], "qualifiedModelHashes": [digest]}, digest) == "recipe"
    assert v3_qualification({"recipeVersions": [3], "qualifiedModelHashes": []}, digest) == "model"
    assert v3_qualification({"recipeVersions": [3], "qualifiedModelHashes": [digest]}, digest) is None
    with pytest.raises(ValidationError, match="compatibility"):
        SelfTest(
            passed=True,
            coordinator=True,
            gpuName="fixture",
            vramTotalMb=1024,
            noiseVersion="numpy_pcg64_normal_f32_to_f16_v1",
            recipeVersions=[3],
        )


def test_queued_v3_work_stops_when_a_device_loses_v3_qualification(v3_study):
    c, admin, _ = v3_study
    store = c.app.state.store
    d, device_auth = pair((c, store, store.runtime, admin))
    model, data = assets(v3_study)
    profile = c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"]
    qualify_v3(c, device_auth, profile, model)
    run = c.post("/api/v1/experiments", headers=admin, json=configuration(d, model, data)).json()
    profile["recipeVersions"] = [1]
    assert (
        c.patch(
            "/api/v1/device/qualification", headers=device_auth, json={"bootId": "boot-1", "selfTest": profile}
        ).status_code
        == 200
    )
    assert store.runtime.waiting_reason(run) == "Recipe v3 qualification required"


def test_v3_templates_validate_and_keep_nullable_prompt():
    from backend.api.templates import clean_config
    from fastapi import HTTPException

    options = {
        "recipeVersion": 3,
        "weightSpace": {"kind": "full"},
        "antithetic": False,
        "systemPrompt": None,
        "coefficientRule": "zscore@1",
        "validationInterval": 2,
        **UPDATE_OPTIONS,
        "alphaMinimum": None,
        "momentumBeta": None,
        "evalChunk": None,
        "scorer": {
            "kind": "declarative",
            "name": "choice-letter",
            "version": 1,
            "codeSha256": None,
            "config": {"answerField": "label"},
        },
    }
    assert clean_config(options) == options
    for bad in ("", " ", "x" * 129, 1, False):
        with pytest.raises(HTTPException):
            clean_config({**options, "candidateSeedNamespace": bad})
    with pytest.raises(HTTPException):
        clean_config({**options, "sampler": "random@9"})
    with pytest.raises(HTTPException):
        clean_config({**options, "weightSpace": {"kind": "subset", "include": ["["]}})


def test_editing_a_v3_draft_replaces_its_old_recipe_fields(v3_study):
    c, admin, _ = v3_study
    store = c.app.state.store
    d, device_auth = pair((c, store, store.runtime, admin))
    model, data = assets(v3_study)
    profile = c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"]
    qualify_v3(c, device_auth, profile, model)
    config = configuration(d, model, data)
    run = c.post("/api/v1/experiments", headers=admin, json=config).json()
    cap = c.get("/api/v1/capabilities", headers=admin).json()
    legacy = {
        key: value
        for key, value in config.items()
        if key not in ("weightSpace", "scorer", "antithetic", "systemPrompt", "coefficientRule", "datasetIds")
    }
    legacy.update(recipeVersion=1, task="arith16", modelArtifactId="qwen-pinned", modelName=cap["modelId"])
    result = c.patch(f"/api/v1/experiments/{run['experimentId']}", headers=admin, json=legacy)
    assert result.status_code == 200, result.text
    shown = result.json()
    assert shown.get("recipeVersion", 1) == 1
    assert shown["modelVersion"] == cap["modelRevision"]
    assert not set(shown) & {"weightSpace", "scorer", "antithetic", "modelManifest", "datasetIdentity"}


def test_only_current_v3_coordinator_can_quarantine_its_selected_worker(v3_study):
    import hashlib
    from test_devices import boot

    c, admin, _ = v3_study
    store = c.app.state.store
    lab = (c, store, store.runtime, admin)
    original, original_auth = pair(lab, "original")
    auditor, auditor_auth = pair(lab, "auditor", coordinator=False)
    outsider, _ = pair(lab, "outsider", coordinator=False)
    model, data = assets(v3_study)
    for device, auth in ((original, original_auth), (auditor, auditor_auth)):
        profile = next(
            d["selfTest"] for d in c.get("/api/v1/devices", headers=admin).json() if d["deviceId"] == device["deviceId"]
        )
        qualify_v3(c, auth, profile, model)
        enable(lab, device, auth)
    config = configuration(original, model, data)
    config["workerIds"].append(auditor["workerId"])
    run = c.post("/api/v1/experiments", headers=admin, json=config).json()
    c.post(f"/api/v1/experiments/{run['experimentId']}/submit", headers=admin)
    store.dispatch_once()
    ar = store.runtime.runs()[0]

    def report(auth, worker, epoch=1):
        event = {"event": "audit_worker_quarantined", "worker_id": worker, "reason": "AUDIT_MISMATCH", "t": 100}
        eid = hashlib.sha256(
            (ar["assignmentId"] + json.dumps(event, sort_keys=True, separators=(",", ":"))).encode()
        ).hexdigest()
        boot(
            c,
            auth,
            "boot-1",
            contribution=True,
            events=[{"eventId": eid, "assignmentId": ar["assignmentId"], "epoch": epoch, "event": event}],
        )

    def status(device):
        return next(d["approvalStatus"] for d in store.runtime.devices() if d["deviceId"] == device["deviceId"])

    report(auditor_auth, original["workerId"])
    report(original_auth, auditor["workerId"], epoch=99)
    report(original_auth, outsider["workerId"])
    assert status(original) == status(auditor) == status(outsider) == "APPROVED"
    report(original_auth, auditor["workerId"])
    assert status(auditor) == "QUARANTINED"
    report(original_auth, original["workerId"])
    assert status(original) == "QUARANTINED"
    assert status(outsider) == "APPROVED"

    # Replayed monitoring events must not undo a later administrator decision.
    with store.db() as db:
        db.execute("UPDATE devices SET status='APPROVED' WHERE id=?", (auditor["deviceId"],))
    report(original_auth, auditor["workerId"])
    assert status(auditor) == "APPROVED"


REWARD = "def reward(texts, rows):\n    return [float(t.strip() == r['label']) for t, r in zip(texts, rows)]\n"
RULE = "def coefficients(rewards):\n    m = sum(rewards) / len(rewards)\n    return [r - m for r in rewards]\n"


def test_v3_python_code_is_frozen_and_reaches_only_the_coordinator(v3_study):
    from heteroes.v3.scoring import source_sha256

    c, admin, _ = v3_study
    store = c.app.state.store
    lab = (c, store, store.runtime, admin)
    d, device_auth = pair(lab)
    model, data = assets(v3_study)
    qualify_v3(c, device_auth, c.get("/api/v1/devices", headers=admin).json()[0]["selfTest"], model)
    body = {
        **configuration(d, model, data),
        "scorer": {"kind": "python", "name": "label-match", "version": 1, "codeSha256": None, "config": {}},
        "coefficientRule": "python@1",
        "pythonCode": [
            {"role": "scorer", "name": "reward.py", "function": "reward", "source": REWARD},
            {"role": "coefficients", "name": "rule.py", "function": "coefficients", "source": RULE},
        ],
    }
    result = c.post("/api/v1/experiments", headers=admin, json=body)
    assert result.status_code == 200, result.text
    run = result.json()
    scorer_sha, rule_sha = source_sha256("reward.py", REWARD.encode()), source_sha256("rule.py", RULE.encode())
    assert run["scorer"]["codeSha256"] == scorer_sha and run["coefficientRule"] == "python@1:" + rule_sha
    with store.db() as db:
        audited = [r[0] for r in db.execute("SELECT target FROM audit WHERE action='PYTHON_CODE_FROZEN'")]
    assert sorted(audited) == sorted(
        f"{run['experimentId']}:{r}" for r in (f"scorer:{scorer_sha}", f"coefficients:{rule_sha}")
    )
    enable(lab, d, device_auth)
    assert c.post(f"/api/v1/experiments/{run['experimentId']}/submit", headers=admin).status_code == 200
    store.dispatch_once()
    ar = store.runtime.runs()[0]
    [coordinate] = [cmd for cmd in store.runtime.commands(d["deviceId"]) if cmd["kind"] == "COORDINATE"]
    assert [e["source"] for e in coordinate["config"]["pythonCode"]] == [REWARD, RULE]
    start = {"assignmentId": ar["assignmentId"], "epoch": ar["epoch"], "workerId": d["workerId"], "action": "start"}
    assert c.post("/api/v1/device/worker-command", headers=device_auth, json=start).status_code == 200
    worker = next(cmd for cmd in store.runtime.commands(d["deviceId"]) if cmd["kind"] == "START_WORKER")
    assert "pythonCode" not in worker["studyConfig"] and worker["studyConfig"]["scorer"]["codeSha256"] == scorer_sha
    tampered = {**body, "pythonCode": body["pythonCode"][:1]}  # the rule names Python code that is not there
    assert c.post("/api/v1/experiments", headers=admin, json=tampered).status_code == 422


def test_a_windows_coordinator_is_admitted_but_never_creates_a_lora_adapter(v3_study):
    import pathlib

    from labkit import boot

    c, admin, _ = v3_study
    evidence = pathlib.Path(__file__).parent / "fixtures/archive/docs/evidence/2026-10-19-v3-qualification-reference"
    windows = {**json.loads((evidence / "windows-3060-first.json").read_text())["result"], "coordinator": True}
    code = c.post("/api/v1/devices/pairing-codes", headers=admin).json()["code"]
    enrolled = c.post(
        "/api/v1/device/enroll",
        json={
            "code": code,
            "workerId": "win3060",
            "displayName": "Windows 3060",
            "selfTest": windows,
            "computeUrl": "http://100.64.0.9:8765",
        },  # fmt: skip
    )
    assert enrolled.status_code == 201, enrolled.text  # a Windows v3 profile may now coordinate
    d = enrolled.json()
    approve = {"approved": True, "workspaceId": "lab"}
    assert c.patch("/api/v1/platform/devices/" + d["deviceId"], json=approve, headers=admin).status_code == 200
    boot(c, {"Authorization": "Bearer " + d["deviceToken"]}, "boot-1")
    model, data = assets(v3_study)
    body = {**configuration({**d, "workerId": "win3060"}, model, data), "coordinatorDeviceId": d["deviceId"]}
    lora = {"kind": "lora", "rank": 2, "alpha": 4, "targetModules": ["q_proj", "v_proj"]}
    refused = c.post("/api/v1/experiments", headers=admin, json={**body, "weightSpace": lora})
    assert refused.status_code == 422 and "Windows coordinator" in refused.text
