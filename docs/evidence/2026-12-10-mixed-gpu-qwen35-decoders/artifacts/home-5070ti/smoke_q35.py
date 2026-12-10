"""Size one HeteroES candidate of Qwen3.5-4B with the vLLM decoder: python smoke_q35.py MODEL_DIR out.json

Loads through heteroes.eval.vllm_backend (caps from HETEROES_VLLM_* env), then times: snapshot to CPU, one
perturbation (engine v2), greedy answers to the first 200 Countdown prompts (512 tokens), restore, and a second
generate after the restore (must equal the first: same GPU, same batch)."""
import json, sys, time
import torch
from transformers import AutoTokenizer
from heteroes.es.perturb import perturb_model_
from heteroes.es.snapshot import restore_from_snapshot_, take_snapshot
from heteroes.eval import vllm_backend
from heteroes.model.schema import build_parameter_schema
from heteroes.noise.contracts import ENGINE_V2

path, out = sys.argv[1:3]
row = {"gpu": torch.cuda.get_device_name(0)}
t = time.perf_counter(); model, tok = vllm_backend.load(path); row["loadSeconds"] = time.perf_counter() - t
schema = build_parameter_schema(model)
prompts = [tok(json.loads(l)["prompt"])["input_ids"] for l in open("hinputs/train.jsonl")][:200]
row["promptTokensMean"] = sum(map(len, prompts)) / len(prompts)
t = time.perf_counter(); snap = take_snapshot(model, schema); row["snapshotSeconds"] = time.perf_counter() - t
t = time.perf_counter(); perturb_model_(model, schema, 101, 0.001, engine=ENGINE_V2); torch.cuda.synchronize(); row["perturbSeconds"] = time.perf_counter() - t
t = time.perf_counter(); a = vllm_backend.generate_ids(model, prompts, 512); row["generateSeconds"] = time.perf_counter() - t
row["answerTokens"] = sum(map(len, a))
t = time.perf_counter(); restore_from_snapshot_(model, schema, snap); torch.cuda.synchronize(); row["restoreSeconds"] = time.perf_counter() - t
t = time.perf_counter(); b = vllm_backend.generate_ids(model, prompts, 512); row["generate2Seconds"] = time.perf_counter() - t
c = vllm_backend.generate_ids(model, prompts, 512)
row["sameAnswersTwiceOnBase"] = b == c
row["answersDifferPerturbedVsBase"] = sum(x != y for x, y in zip(a, b))
row["sample"] = tok.decode(b[0])[:300]
row["peakGpuGiB"] = torch.cuda.max_memory_allocated() / 2**30
print(json.dumps(row), flush=True); json.dump(row, open(out, "w"), indent=1)
