"""What the exact weight layer of HeteroES costs, next to the original ES way, on one GPU, for Qwen2.5-0.5B-Instruct.

HeteroES (the repo code, noise engine v2 as the lab uses it):
    perturb_model_ (noise made on the GPU, fp16(fp32(p) + fp32(sigma) * eps)), restore_from_snapshot_ (copy back from a CPU
    copy of the parent, then a bit-by-bit check), apply_coefficients_ (the update of one generation, 30 candidates, FP32 sum
    in candidate order, one rounding).
Original ES (es-at-scale utils/worker_extension.py, same tensors): perturb p.add_(sigma * randn(seed)), restore
    p.add_(-sigma * randn(seed)), update sum of 30 fp32(randn) * z on the GPU then p.add_.

Usage: PYTHONPATH=<repo>/runtime/src python layer1_cost.py <model dir> <out.json> [candidates]
"""

import json
import statistics
import sys
import time

import numpy as np
import torch
from transformers import AutoModelForCausalLM

from heteroes.es.perturb import perturb_model_
from heteroes.es.snapshot import restore_from_snapshot_, take_snapshot
from heteroes.es.update import apply_coefficients_
from heteroes.model.schema import build_parameter_schema
from heteroes.noise.contracts import ENGINE_V2

N, SIGMA, ALPHA = 30, 1e-3, 5e-4


def timed(fn, *args, **kwargs):
    torch.cuda.synchronize()
    start = time.perf_counter()
    fn(*args, **kwargs)
    torch.cuda.synchronize()
    return time.perf_counter() - start


def esgoc_add(model, seed, scale):
    for p in model.parameters():
        gen = torch.Generator(device=p.device)
        gen.manual_seed(int(seed))
        p.data.add_(scale * torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen))


def esgoc_update(model, seeds, coeffs):
    for p in model.parameters():
        acc = torch.zeros_like(p.data, dtype=torch.float32)
        for seed, c in zip(seeds, coeffs):
            gen = torch.Generator(device=p.device)
            gen.manual_seed(int(seed))
            acc.add_(torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen).to(torch.float32) * c)
        acc.mul_(float(ALPHA) / float(N))
        p.data.add_(acc.to(p.dtype))


def main():
    path, out = sys.argv[1], sys.argv[2]
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).cuda().eval()
    torch.set_grad_enabled(False)
    schema = build_parameter_schema(model)
    snapshot_seconds = time.perf_counter()
    snapshot = take_snapshot(model, schema)
    snapshot_seconds = time.perf_counter() - snapshot_seconds
    seeds = [1_000_003 + 7919 * i for i in range(N)]
    z = np.random.default_rng(7).standard_normal(N)
    z = [float(np.float32(x)) for x in (z - z.mean()) / z.std()]  # coefficients must be float32 values

    timed(perturb_model_, model, schema, seeds[0], SIGMA, engine=ENGINE_V2)  # warm-up (kernel compile, self-test)
    timed(restore_from_snapshot_, model, schema, snapshot)
    perturb = [timed(perturb_model_, model, schema, s, SIGMA, engine=ENGINE_V2) for s in seeds[1 : k + 1] for _ in [0]]
    restore = []
    for s in seeds[1 : k + 1]:
        perturb_model_(model, schema, s, SIGMA, engine=ENGINE_V2)
        restore.append(timed(restore_from_snapshot_, model, schema, snapshot))
    update = timed(apply_coefficients_, model, schema, seeds, z, ALPHA, engine=ENGINE_V2)
    restore_from_snapshot_(model, schema, snapshot)

    timed(esgoc_add, model, seeds[0], SIGMA)  # warm-up
    timed(esgoc_add, model, seeds[0], -SIGMA)
    e_perturb = [timed(esgoc_add, model, s, SIGMA) for s in seeds[1 : k + 1]]
    e_restore = [timed(esgoc_add, model, s, -SIGMA) for s in seeds[1 : k + 1]]
    e_update = timed(esgoc_update, model, seeds, z)

    med = statistics.median
    report = {
        "device": torch.cuda.get_device_name(0), "torch": str(torch.__version__), "parameters": sum(p.numel() for p in model.parameters()),
        "candidatesTimed": k, "population": N,
        "heteroes": {"perturbSeconds": med(perturb), "restoreAndCheckSeconds": med(restore), "updateSeconds": update,
                     "snapshotSeconds": snapshot_seconds,
                     "snapshotBytesCpu": sum(t.numel() * t.element_size() for t in snapshot.tensors)},
        "esgoc": {"perturbSeconds": med(e_perturb), "restoreSeconds": med(e_restore), "updateSeconds": e_update},
        "samples": {"heteroesPerturb": perturb, "heteroesRestore": restore, "esgocPerturb": e_perturb, "esgocRestore": e_restore},
    }
    json.dump(report, open(out, "w"), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=1))


if __name__ == "__main__":
    main()
