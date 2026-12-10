"""SPIKE probe for strict_generic: greedy decoding of a Hugging Face model's own eager code under StrictGenericMode.

Writes tokens, a SHA-256 of every step's float32 logits, per-step time and the op census to a JSON receipt, so two
devices (CPU, GPUs) can be compared bit for bit. Experimental; GPU runs need HETEROES_GPU_ACCEPTANCE=1.

    python runtime/scripts/probe_strict_generic.py --model Qwen/Qwen3-0.6B --device cpu --out receipt.json
"""

import argparse
import hashlib
import json
import os
import platform
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

from heteroes.strict import generic_mode as gm

PROMPTS = [
    "Using the numbers 3, 7, 25 and 50, create an equation that equals 81. Show your reasoning briefly.",
    "What is 128 multiplied by 37? Answer with the number only.",
    "Write one sentence about why reproducible experiments matter.",
    "List three prime numbers greater than 100.",
]


def decode(model, tokenizer, prompt, steps, device, mode, date_string=None):
    if tokenizer.chat_template:
        messages = [{"role": "user", "content": prompt}]
        kwargs = {"enable_thinking": False} if "qwen3" in model.config.model_type else {}
        if date_string:  # Llama 3.x templates write today's date into the prompt: pin it to compare across days
            kwargs["date_string"] = date_string
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **kwargs)
    else:  # base models (GPT-2, Pythia, OPT, Phi-1.5): the prompt as plain text
        text = prompt
    ids = tokenizer(text, return_tensors="pt").input_ids.to(device)
    cache = DynamicCache(config=model.config)
    tokens, hashes, seconds = [], [], []
    current = ids
    with torch.inference_mode():
        for _ in range(steps):
            start = time.perf_counter()
            with mode:
                out = model(input_ids=current, past_key_values=cache, use_cache=True)
                logits = out.logits[:, -1, :].to(torch.float32)
                token = int(torch.argmax(logits, dim=-1)[0])
            if device != "cpu":
                torch.cuda.synchronize()
            seconds.append(time.perf_counter() - start)
            hashes.append(hashlib.sha256(logits.contiguous().cpu().numpy().tobytes()).hexdigest())
            tokens.append(token)
            if token == tokenizer.eos_token_id:
                break
            current = torch.tensor([[token]], device=device)
    return {
        "promptTokens": int(ids.shape[1]),
        "promptSha256": hashlib.sha256(ids.cpu().numpy().tobytes()).hexdigest(),
        "tokens": tokens,
        "logitSha256": hashes,
        "text": tokenizer.decode(tokens),
        "secondsPerStep": seconds,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--steps", type=int, default=32)
    parser.add_argument("--prompts", type=int, default=len(PROMPTS))
    parser.add_argument("--plain", action="store_true", help="run plain HF float32 eager (no mode) for comparison")
    parser.add_argument("--out", required=True)
    parser.add_argument(
        "--date-string", default=None, help='date for chat templates that print one, e.g. "09 Dec 2026"'
    )
    args = parser.parse_args()
    if args.device != "cpu" and os.environ.get("HETEROES_GPU_ACCEPTANCE") != "1":
        raise SystemExit("GPU probe needs HETEROES_GPU_ACCEPTANCE=1")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32, attn_implementation="eager")
    model.eval()
    gm.prepare(model)
    model.to(args.device)
    mode = gm.StrictGenericMode(model) if not args.plain else torch.no_grad()
    results = []
    started = time.perf_counter()
    for prompt in PROMPTS[: args.prompts]:
        results.append(decode(model, tokenizer, prompt, args.steps, args.device, mode, args.date_string))
        print(json.dumps({"tokens": len(results[-1]["tokens"]), "text": results[-1]["text"][:80]}), flush=True)
    receipt = {
        "model": args.model,
        "revision": getattr(model.config, "_commit_hash", None),
        "device": torch.cuda.get_device_name(0) if args.device != "cpu" else platform.processor() or platform.machine(),
        "plain": args.plain,
        "torch": torch.__version__,
        "identity": gm.identity(),
        "wallSeconds": time.perf_counter() - started,
        "opCensus": getattr(mode, "seen", {}),
        "results": results,
    }
    with open(args.out, "w") as handle:
        json.dump(receipt, handle, indent=1)


if __name__ == "__main__":
    main()
