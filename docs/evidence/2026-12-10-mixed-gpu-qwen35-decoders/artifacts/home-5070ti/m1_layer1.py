"""Weight layer on several models and GPUs: python m1_layer1.py out.json MODEL_DIR [MODEL_DIR ...]

For each model, on this GPU:
  HeteroES (the repo code, noise engine v2 as runs use it, FP16 weights): the SHA-256 of the base weights, after
  perturbing with two seeds, after each restore (must equal the base), and after one update of 30 candidates with fixed
  float32 coefficients. These SHAs must be the same on every GPU.
  Original ES (its perturb/restore code, BF16 weights): the SHA after perturbing with the same seed through
  torch.Generator(device).manual_seed + randn on the GPU, and how many weights differ from the base after 1 and after
  30 perturb + restore cycles (add sigma*noise, add -sigma*noise).
"""

import gc
import hashlib
import json
import platform
import sys
import time
import traceback

import numpy as np
import torch
from transformers import AutoConfig, AutoModelForCausalLM

from heteroes.es.perturb import perturb_model_
from heteroes.es.snapshot import restore_from_snapshot_, take_snapshot
from heteroes.es.update import apply_coefficients_
from heteroes.eval.candidate import model_weights_sha256
from heteroes.model.schema import build_parameter_schema
from heteroes.noise.contracts import ENGINE_V2

SIGMA, ALPHA = 1e-3, 5e-4
SEEDS = [11, 12]
UPDATE_SEEDS = list(range(1000, 1030))
COEFFICIENTS = [float(np.float32(x)) for x in np.random.default_rng(20261209).standard_normal(30)]


def sha_of(model):
    digest = hashlib.sha256()
    for name, p in model.named_parameters():
        digest.update(name.encode())
        digest.update(p.detach().contiguous().view(torch.int16).cpu().numpy().tobytes())
    return digest.hexdigest()


def heteroes_part(path):
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).cuda().eval()
    schema = build_parameter_schema(model)
    out = {"schemaHash": schema.hash, "parameters": sum(p.numel() for p in model.parameters()),
           "base": model_weights_sha256(model, schema)}
    snap = take_snapshot(model, schema)
    t = time.perf_counter()
    for seed in SEEDS:
        perturb_model_(model, schema, seed, SIGMA, engine=ENGINE_V2)
        out[f"perturb{seed}"] = model_weights_sha256(model, schema)
        restore_from_snapshot_(model, schema, snap)
        out[f"restore{seed}"] = model_weights_sha256(model, schema)
    apply_coefficients_(model, schema, UPDATE_SEEDS, COEFFICIENTS, ALPHA, 262144, engine=ENGINE_V2)
    out["update30"] = model_weights_sha256(model, schema)
    out["seconds"] = time.perf_counter() - t
    out["restoreEqualsBase"] = all(out[f"restore{s}"] == out["base"] for s in SEEDS)
    del model, snap
    gc.collect()
    torch.cuda.empty_cache()
    return out


def esgoc_part(path):
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).cuda().eval()
    base = {n: p.detach().clone() for n, p in model.named_parameters()}
    out = {"base": sha_of(model)}

    def add(seed, scale):  # the original ES's perturb_self_weights / restore_self_weights, per parameter
        for _, p in model.named_parameters():
            gen = torch.Generator(device=p.device)
            gen.manual_seed(int(seed))
            noise = torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen)
            p.data.add_(scale * noise)

    def differing():
        return sum(int((p.detach() != base[n]).sum()) for n, p in model.named_parameters())

    add(SEEDS[0], SIGMA)
    out[f"perturb{SEEDS[0]}"] = sha_of(model)
    add(SEEDS[0], -SIGMA)
    out["differAfter1Cycle"] = differing()
    for cycle in range(29):
        seed = 5000 + cycle
        add(seed, SIGMA)
        add(seed, -SIGMA)
    out["differAfter30Cycles"] = differing()
    out["parameters"] = sum(p.numel() for p in model.parameters())
    del model, base
    gc.collect()
    torch.cuda.empty_cache()
    return out


def main():
    out_path, paths = sys.argv[1], sys.argv[2:]
    report = {"gpu": torch.cuda.get_device_name(0), "sm": torch.cuda.get_device_properties(0).multi_processor_count,
              "torch": torch.__version__, "host": platform.node(), "models": {}}
    for path in paths:
        config = AutoConfig.from_pretrained(path)
        name = getattr(config, "_name_or_path", path) or path
        entry = {"path": path, "modelType": config.model_type, "architectures": getattr(config, "architectures", None)}
        for part, fn in (("heteroes", heteroes_part), ("esgoc", esgoc_part)):
            try:
                entry[part] = fn(path)
            except Exception as error:  # recorded, not hidden
                entry[part] = {"error": repr(error)[:400], "trace": traceback.format_exc()[-1500:]}
                gc.collect()
                torch.cuda.empty_cache()
        report["models"][path.rstrip("/").split("/snapshots/")[0].split("models--")[-1]] = entry
        h, e = entry["heteroes"], entry["esgoc"]
        print(json.dumps({"model": name, "type": config.model_type, "heteroesUpdate": h.get("update30", h.get("error", ""))[:16],
                          "restoreOk": h.get("restoreEqualsBase"), "esgocPerturb": e.get(f"perturb{SEEDS[0]}", e.get("error", ""))[:16],
                          "esgocDiffer1": e.get("differAfter1Cycle"), "esgocDiffer30": e.get("differAfter30Cycles")}), flush=True)
    json.dump(report, open(out_path, "w"), indent=1)


main()
