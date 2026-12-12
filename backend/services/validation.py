from .policies import (
    DEFAULT_BACKUP_POLICY,
    backup_policy as validated_backup_policy,
    strict_layout,
    vllm_layout,
    VLLM_DECODER,
    v2_qualification,
    v3_qualification,
)

from ..core.errors import ServiceError
from ..core.constants import V3_CODE_KEYS, V3_KEYS, V3_UPDATE_KEYS
from heteroes.catalog import DECODE_ENGINES
from heteroes.product.cpu_coordinator import coordinator_only


def freeze_python_code(body):
    """
    Pin uploaded researcher code (owner 2026-10-20: Python rewards are open on the web lab). Each file gets its SHA-256,
    which also completes a Python scorer spec and a `python@1` coefficient rule; validate_options then checks that the plan
    pins exactly these files. The code runs only on the coordinator device, in a child process with a time limit.
    """
    from heteroes.v3.scoring import source_sha256

    entries = body.get("pythonCode") or []
    if not entries:
        body.pop("pythonCode", None)
        return
    frozen = []
    for entry in entries:
        if set(entry) - {"codeSha256"} != {"role", "name", "function", "source"} or not isinstance(
            entry["source"], str
        ):
            raise ValueError("A Python code file has a role, name, function and source")
        frozen.append({**entry, "codeSha256": source_sha256(str(entry["name"]), entry["source"].encode())})
    for entry in frozen:
        if entry["role"] == "scorer" and body["scorer"].get("kind") == "python":
            body["scorer"] = {**body["scorer"], "codeSha256": entry["codeSha256"]}
        if entry["role"] == "coefficients" and body["coefficientRule"].startswith("python@1"):  # also a re-upload
            body["coefficientRule"] = "python@1:" + entry["codeSha256"]
        if entry["role"] == "sampler" and str(body.get("sampler", "")).startswith("python@1"):
            body["sampler"] = "python@1:" + entry["codeSha256"]
    body["pythonCode"] = frozen


def freeze_continuation(reference, body, current, store, runtime):
    source = store.get(reference["runId"])
    if not source or source.get("workspaceId") != current["workspaceId"]:
        raise ServiceError(404, "Source experiment not found")
    if (
        source.get("recipeVersion") != 3
        or source.get("modelManifest") != body["modelManifest"]
        or source.get("weightSpace") != body["weightSpace"]
        or body["weightSpace"]["kind"] not in ("full", "subset")
    ):
        raise ServiceError(422, "Continuation needs the source model and full or subset weight space")
    storage = getattr(runtime, "storage", None)
    if storage is None:
        raise ServiceError(409, "Verified recovery storage is unavailable")
    try:
        point = storage.manifest(reference["pointId"])
    except ValueError:
        raise ServiceError(409, "Recovery point is not verified") from None
    if point["runId"] != reference["runId"]:
        raise ServiceError(404, "Recovery point not found in the source experiment")
    child = point["childWeightsSha256"]
    meta = point["files"].get(f"weights/{child}.bin")
    if not meta or meta["sha256"] != child:
        raise ServiceError(409, "Verified recovery point has no matching weight file")
    body["continueFrom"] = {
        **reference,
        "generation": point["generation"],
        "parentWeightsSha256": child,
        "sizeBytes": meta["sizeBytes"],
    }


def validate_configuration(config, current, *, store, runtime, registry, scoped, capabilities):
    current = scoped(current, current["workspaceId"])
    cap = capabilities()
    body = config.model_dump()
    continuation = body.pop("continueFrom")
    if continuation and body["recipeVersion"] != 3:
        raise ServiceError(422, "Continuation requires Recipe v3")
    if body.get("recipeVersion") == 3:
        from heteroes.noise.contracts import ENGINE_V2

        body["noiseEngineVersion"] = body.get("noiseEngineVersion") or ENGINE_V2
    else:
        body.pop("noiseEngineVersion", None)
    if body.get("candidateSeedNamespace") is None:
        body.pop("candidateSeedNamespace", None)
    if body.get("promptFormat") is None:
        body.pop("promptFormat", None)
    co = next((d for d in runtime.devices() if d["deviceId"] == body["coordinatorDeviceId"]), None)
    if (
        not co
        or co["approvalStatus"] != "APPROVED"
        or co["workspaceId"] != current["workspaceId"]
        or not co["selfTest"]["coordinator"]
    ):
        raise ServiceError(422, "Select an approved coordinator in this workspace")
    if coordinator_only(co["selfTest"]) and body.get("recipeVersion") != 3:
        raise ServiceError(422, "CPU coordinators require Recipe v3")
    # Windows draws another initial LoRA adapter from the same seed (torch uniform_), so it never creates one
    if (
        body.get("recipeVersion") == 3
        and (body.get("weightSpace") or {}).get("kind") == "lora"
        and co["selfTest"].get("platform") == "windows"
    ):
        raise ServiceError(422, "A Windows coordinator cannot create the LoRA adapter; choose a Linux coordinator")
    try:
        body["backupPolicy"] = validated_backup_policy(body.get("backupPolicy") or DEFAULT_BACKUP_POLICY)
    except ValueError as error:
        raise ServiceError(422, str(error)) from None
    if body["recipeVersion"] in (2, 3):
        model = registry.get(body["modelArtifactId"], current["workspaceId"], "model")
        if model["status"] not in ("READY", "REGISTERED") or model["reference"] != body["modelName"]:
            raise ServiceError(422, "Model is unavailable or its name differs")
        if len(body["datasetIds"]) != 1:
            raise ServiceError(422, "Select one frozen dataset")
        data = registry.get(body["datasetIds"][0], current["workspaceId"], "dataset")
        if (
            body["batchSize"] > data["counts"]["train"]
            or body["sigmaSchedule"] not in ("constant", "cosine")
            or body["sigmaMinimum"] > body["sigma"]
        ):
            raise ServiceError(422, "Invalid batch size or sigma schedule")
        version = body["recipeVersion"]
        if version == 2:
            from heteroes.study.models import validate as validate_model

            try:
                validate_model(model["manifest"])
            except ValueError as error:
                raise ServiceError(422, str(error)) from None
        if data.get("recipeVersion", 2) != version:
            raise ServiceError(422, "Dataset format differs from the selected recipe")
        if version == 3:
            from heteroes.v3.options import validate_options

            # Earlier managed runs carry no evalDtype and keep their documents; the strict and vLLM decoders set FP16
            if body.get("evalDtype") is not None and body["decodeEngine"] not in ("strict_b22_v1", VLLM_DECODER):
                raise ServiceError(422, "evalDtype is set only for the strict and vLLM decoders")
            if body.get("evalDtype") is None:
                body.pop("evalDtype", None)
            try:
                freeze_python_code(body)
                validate_options(body, allow_python=True)
                config = body["scorer"]["config"]
                fields = [config[k] for k in sorted(config) if k.endswith("Field")] or ["answer"]
                # a Python scorer reads the rows itself; a declarative one names its columns
                if body["scorer"]["kind"] == "declarative" and not set(fields) <= set(data.get("columns", [])):
                    raise ValueError("Scorer fields must exist in every dataset row")
            except (ValueError, TypeError, KeyError) as error:
                raise ServiceError(422, str(error)) from None
        # Recipe v3 may choose the compacting decoder (validate_options above); Recipe v2 keeps generate()
        if body["task"] != ("text_v3" if version == 3 else "text_math_v2") or (
            version == 2 and body["decodeEngine"] != "hf_generate"
        ):
            raise ServiceError(422, "Recipe v2 uses exact math and the HF decoder")
        selected = [
            d
            for d in runtime.devices()
            if d["deviceId"] == body["coordinatorDeviceId"] or d["workerId"] in body["workerIds"]
        ]
        coordinator = next((d for d in selected if d["deviceId"] == body["coordinatorDeviceId"]), None)
        workers = [d for d in selected if d["workerId"] in body["workerIds"]]
        memory = None
        if version == 3 and coordinator is not None and body["decodeEngine"] == "strict_b22_v1":
            from .model_qualification import measured_memory

            with store.db() as db:
                memory = measured_memory(
                    db, body["modelArtifactId"], coordinator["deviceId"], body["noiseEngineVersion"]
                )
        if version == 3 and (
            reason := strict_layout(body, coordinator, workers, memory) or vllm_layout(body, coordinator, workers)
        ):
            raise ServiceError(422, reason)
        for d in selected:
            profile = d["selfTest"]
            if version == 3 and coordinator_only(profile) and d["deviceId"] == body["coordinatorDeviceId"]:
                continue  # coordination proves update arithmetic, not GPU-compatible texts for every model
            qualification = (
                v3_qualification(profile, model["manifestHash"], body["noiseEngineVersion"], body["decodeEngine"])
                if version == 3
                else v2_qualification(profile, model["manifestHash"])
            )
            if qualification == "recipe":
                raise ServiceError(
                    422, f"Selected device requires Recipe v{version} qualification; Windows remains v1 worker-only"
                )
            if qualification == "model":
                raise ServiceError(
                    422,
                    "Qualify every selected device for this pinned model with the strict decoder"
                    if body["decodeEngine"] == "strict_b22_v1"
                    else "Qualify every selected device for this pinned model",
                )
        body.update(
            modelManifest=model["manifest"],
            modelSource=model["source"],
            datasetObjectSha256=data["objectSha256"],
            datasetIdentity=data["identity"],
        )
        if continuation:
            freeze_continuation(continuation, body, current, store, runtime)
        if data.get("splitObjects"):  # a file-backed dataset: its split files may be transferred too
            body["datasetSplitObjects"] = data["splitObjects"]
    else:
        if body["modelName"] != cap["modelId"] or body["modelArtifactId"] != "qwen-pinned":
            raise ServiceError(422, "Only the pinned Qwen model is supported for Recipe v1")
        if body["task"] not in cap["workloads"] or body["decodeEngine"] not in DECODE_ENGINES or body["datasetIds"]:
            raise ServiceError(422, "Select a built-in workload and decoder for Recipe v1")
        for key in (
            "recipeVersion",
            "batchSize",
            "batchSeed",
            "sigmaSchedule",
            "sigmaMinimum",
            "maxNewTokens",
            "validationInterval",
        ):
            body.pop(key)
    if body.get("recipeVersion") != 3:
        for key in (*V3_KEYS, *V3_UPDATE_KEYS, *V3_CODE_KEYS):
            body.pop(key, None)
    if body["schedulerPolicy"] not in cap["schedulerPolicies"] or body["syncMode"] not in cap["syncModes"]:
        raise ServiceError(422, "Unsupported scheduling policy or synchronization mode")
    if len(set(body["workerIds"])) != len(body["workerIds"]) or not set(body["workerIds"]) <= set(cap["workerIds"]):
        raise ServiceError(422, "Select configured workers without duplicates")
    if set(body["workerIds"]) & set(cap.get("quarantinedWorkerIds", [])):
        raise ServiceError(422, "Selected worker is quarantined after a restore mismatch")
    store.ensure_workers(cap["workerIds"])
    if not set(body["workerIds"]) <= set(store.assignments(current["workspaceId"])):
        raise ServiceError(422, "Select GPUs assigned to this workspace")
    return body
