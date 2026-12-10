"""The HeteroES vLLM decoder on one model: python m2_vllm_attach.py MODEL_DIR out.json  (vLLM 0.32, one model per process)

Loads the model in vLLM through heteroes.eval.vllm_backend (Hugging Face names as views of vLLM's tensors) and in
Hugging Face transformers on the CPU, both FP16, then checks: same parameter schema, same weight SHA, same SHA after a
HeteroES perturbation of both (noise engine v2), and that vLLM's greedy answers change with the perturbation (so vLLM
really reads the viewed tensors). A model vLLM_backend refuses is recorded with its reason.
"""

import json
import os
import sys
import time
import traceback

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from heteroes.es.perturb import perturb_model_
from heteroes.eval import vllm_backend
from heteroes.eval.candidate import model_weights_sha256
from heteroes.model.schema import build_parameter_schema
from heteroes.noise.contracts import ENGINE_V2


def main():
    path, out = sys.argv[1:3]
    row = {"path": path, "gpu": torch.cuda.get_device_name(0)}
    try:
        t = time.perf_counter()
        memory = float(os.environ.get("M2_GPU_MEMORY", "0.6"))  # 10/12: 0.85 for Qwen3.5-4B (0.6 left no KV room)
        row["gpuMemoryUtilization"] = memory
        model, tokenizer = vllm_backend.load(path, gpu_memory_utilization=memory)
        row["loadSeconds"] = time.perf_counter() - t
        hf = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).eval()  # on the CPU: the noise must not depend on the device
        schema, reference = build_parameter_schema(model), build_parameter_schema(hf)
        row["schemaSame"] = schema.hash == reference.hash
        row["parameters"] = sum(p.numel() for p in hf.parameters())
        row["baseShaVllm"], row["baseShaHf"] = model_weights_sha256(model, schema), model_weights_sha256(hf, reference)
        prompts = [tokenizer("Using the numbers 3, 5, 7, make 26. Answer:")["input_ids"], tokenizer("2 + 2 =")["input_ids"]]
        before = vllm_backend.generate_ids(model, prompts, 24)
        mirrors = getattr(model, "heteroes_vllm_mirrors", ())
        pointers = {m[0].data_ptr() for m in mirrors}
        names = [n for n, p in model.named_parameters() if p.data_ptr() in pointers]
        row["mirrorNames"] = sorted({n.split(".")[-1] for n in names}) + names[:2]
        row["mirrorCount"], row["mirrorElements"] = len(mirrors), sum(m[0].numel() for m in mirrors)
        if mirrors:  # 10/12: does vLLM compute with the mirrored values, and does restoring them restore its answers?
            saved = [m[0].clone() for m in mirrors]
            with torch.no_grad():
                for source, _ in mirrors:
                    source.add_(1.0)  # FP16, only the mirrored tensors (Qwen3.5: A_log)
            row["answersChangedWithMirrorsOnly"] = vllm_backend.generate_ids(model, prompts, 24) != before
            with torch.no_grad():
                for (source, _), value in zip(mirrors, saved):
                    source.copy_(value)
            row["answersBackAfterMirrorRestore"] = vllm_backend.generate_ids(model, prompts, 24) == before
            row["vllmHoldsWidenedFp16"] = all(torch.equal(w, s.float()) for s, w in mirrors)
        perturb_model_(model, schema, 7, 0.02, engine=ENGINE_V2)
        perturb_model_(hf, reference, 7, 0.02, engine=ENGINE_V2)
        row["perturbedShaVllm"], row["perturbedShaHf"] = model_weights_sha256(model, schema), model_weights_sha256(hf, reference)
        after = vllm_backend.generate_ids(model, prompts, 24)
        row["answersChangedWithWeights"] = before != after
        row["ok"] = row["schemaSame"] and row["baseShaVllm"] == row["baseShaHf"] and row["perturbedShaVllm"] == row["perturbedShaHf"]
        if mirrors:
            row["ok"] = row["ok"] and row["answersChangedWithMirrorsOnly"] and row["answersBackAfterMirrorRestore"] and row["vllmHoldsWidenedFp16"]
    except Exception as error:
        row["ok"] = False
        row["error"] = repr(error)[:400]
        row["trace"] = traceback.format_exc()[-1500:]
    print(json.dumps({k: (v[:16] if isinstance(v, str) and k != "error" else v) for k, v in row.items() if k != "trace"}), flush=True)
    json.dump(row, open(out, "w"), indent=1)


main()
