"""Same seed, different GPU: does the original ES (es-at-scale) noise come out the same?

The original ES makes the noise of a candidate on the GPU that scores it (utils/worker_extension.py):
    gen = torch.Generator(device=p.device); gen.manual_seed(seed)
    noise = torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen)
once per parameter, in the parameter order of the vLLM model. This script does exactly that for every
parameter shape of Qwen2.5-0.5B as vLLM holds it (q/k/v and gate/up fused), in BF16, and writes one SHA-256
per tensor plus the full noise of a few tensors, so two machines can be compared element by element.

Usage: python rng_probe.py <out.pt>
"""

import hashlib
import sys

import torch

H, I, L, V = 896, 4864, 24, 151936
Q, KV = 896, 128  # 14 query heads and 2 key/value heads of 64
SEEDS = [12345, 987654321]
SAMPLES = ["model.layers.0.self_attn.qkv_proj.weight", "model.layers.0.mlp.down_proj.weight",
           "model.layers.0.input_layernorm.weight", "model.embed_tokens.weight"]


def shapes():
    yield "model.embed_tokens.weight", (V, H)
    for n in range(L):
        p = f"model.layers.{n}."
        yield p + "self_attn.qkv_proj.weight", (Q + 2 * KV, H)
        yield p + "self_attn.qkv_proj.bias", (Q + 2 * KV,)
        yield p + "self_attn.o_proj.weight", (H, Q)
        yield p + "mlp.gate_up_proj.weight", (2 * I, H)
        yield p + "mlp.down_proj.weight", (H, I)
        yield p + "input_layernorm.weight", (H,)
        yield p + "post_attention_layernorm.weight", (H,)
    yield "model.norm.weight", (H,)


def main():
    out = sys.argv[1]
    props = torch.cuda.get_device_properties(0)
    report = {"device": props.name, "multiProcessorCount": props.multi_processor_count,
              "maxThreadsPerMultiProcessor": props.max_threads_per_multi_processor,
              "torch": str(torch.__version__), "seeds": {}}
    for seed in SEEDS:
        rows, samples = {}, {}
        for name, shape in shapes():
            gen = torch.Generator(device="cuda")
            gen.manual_seed(int(seed))
            noise = torch.randn(shape, dtype=torch.bfloat16, device="cuda", generator=gen)
            rows[name] = {"numel": noise.numel(),
                          "sha256": hashlib.sha256(noise.view(torch.int16).cpu().numpy().tobytes()).hexdigest()}
            if name in SAMPLES:
                samples[name] = noise.cpu() if noise.numel() <= 2**23 else noise.flatten()[: 2**23].cpu()
            del noise
        report["seeds"][seed] = {"tensors": rows, "samples": samples}
    torch.save(report, out)
    print(report["device"], report["multiProcessorCount"], "SMs", sum(r["numel"] for r in rows.values()), "elements")


if __name__ == "__main__":
    main()
