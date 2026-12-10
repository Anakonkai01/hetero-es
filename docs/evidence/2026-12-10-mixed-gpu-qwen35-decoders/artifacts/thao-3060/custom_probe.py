"""Self-made models (plain PyTorch, no Hugging Face) through both HeteroES layers.

    python custom_probe.py make weights.pt            # once: the three models' FP16 weights, from torch.manual_seed(0)
    python custom_probe.py run weights.pt out.json DEVICE

Models:
  ParallelGPT  causal LM: learned positions, multi-query attention (1 K/V head), parallel attention + MLP blocks,
               hand-written RMSNorm and SwiGLU, untied head
  MixerLM      no attention: an MLP across the 32 positions + an MLP across channels, mean pooling, 10-class head
  GeluLN       GPT-2 style block: nn.LayerNorm + GELU (ops strict_generic has no recipe for: it must refuse)

Layer 1 (repo code, noise engine v2, FP16 weights on DEVICE): SHA of the base, after a perturbation (seed 11), after
the restore (must equal the base) and after one update of 30 candidates. Layer 2 (strict_generic, branch
spike/strict-generic): the perturbed candidate widened exactly to FP32, run under StrictGenericMode; SHA of the logits,
and for ParallelGPT 16 greedy tokens with each step's logit SHA. Weights come from one file, so every machine starts
from the same bits (CPU weight init itself is not guaranteed identical across platforms).
"""

import hashlib
import json
import platform
import sys
import traceback

import numpy as np
import torch
from torch import nn

VOCAB, D, LAYERS, HEADS, SEQ = 512, 256, 4, 4, 32


class RMSNorm(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-6) * self.weight


class ParallelBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = RMSNorm(D)
        self.q = nn.Linear(D, D, bias=False)
        self.kv = nn.Linear(D, 2 * (D // HEADS), bias=False)  # multi-query: one K/V head shared by all query heads
        self.o = nn.Linear(D, D, bias=False)
        self.gate = nn.Linear(D, 2 * D, bias=False)
        self.up = nn.Linear(D, 2 * D, bias=False)
        self.down = nn.Linear(2 * D, D, bias=False)

    def forward(self, x):
        b, t, _ = x.shape
        h = self.norm(x)
        q = self.q(h).view(b, t, HEADS, D // HEADS).transpose(1, 2)
        k, v = self.kv(h).split(D // HEADS, dim=-1)
        k, v = k.unsqueeze(1), v.unsqueeze(1)
        scores = torch.matmul(q, k.transpose(-1, -2)) / float(np.sqrt(D // HEADS))
        mask = torch.ones(t, t, dtype=torch.bool, device=x.device).triu(1)
        scores = scores.masked_fill(mask, torch.finfo(scores.dtype).min)
        attn = torch.matmul(torch.softmax(scores, dim=-1), v).transpose(1, 2).reshape(b, t, D)
        mlp = self.down(nn.functional.silu(self.gate(h)) * self.up(h))
        return x + self.o(attn) + mlp


class ParallelGPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, D)
        self.pos = nn.Embedding(128, D)
        self.blocks = nn.ModuleList(ParallelBlock() for _ in range(LAYERS))
        self.norm = RMSNorm(D)
        self.head = nn.Linear(D, VOCAB, bias=False)

    def forward(self, ids):
        x = self.tok(ids) + self.pos(torch.arange(ids.shape[1], device=ids.device))
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x))


class MixerLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, D)
        self.token_mix = nn.ModuleList(nn.Sequential(nn.Linear(SEQ, 2 * SEQ), nn.SiLU(), nn.Linear(2 * SEQ, SEQ)) for _ in range(LAYERS))
        self.channel_mix = nn.ModuleList(nn.Sequential(nn.Linear(D, 2 * D), nn.SiLU(), nn.Linear(2 * D, D)) for _ in range(LAYERS))
        self.norms = nn.ModuleList(RMSNorm(D) for _ in range(2 * LAYERS))
        self.head = nn.Linear(D, 10)

    def forward(self, ids):
        x = self.tok(ids)
        for i in range(LAYERS):
            x = x + self.token_mix[i](self.norms[2 * i](x).transpose(1, 2)).transpose(1, 2)
            x = x + self.channel_mix[i](self.norms[2 * i + 1](x))
        return self.head(x.mean(dim=1))


class GeluLN(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, D)
        self.ln = nn.LayerNorm(D)
        self.fc = nn.Linear(D, 4 * D)
        self.proj = nn.Linear(4 * D, D)
        self.head = nn.Linear(D, VOCAB)

    def forward(self, ids):
        x = self.tok(ids)
        x = x + self.proj(nn.functional.gelu(self.fc(self.ln(x))))
        return self.head(x)


MODELS = {"ParallelGPT": ParallelGPT, "MixerLM": MixerLM, "GeluLN": GeluLN}


def sha(tensor):
    return hashlib.sha256(tensor.detach().contiguous().cpu().numpy().tobytes()).hexdigest()


def make(path):
    torch.manual_seed(0)
    torch.save({name: {k: v.half() for k, v in cls().state_dict().items()} for name, cls in MODELS.items()}, path)
    print(path, hashlib.sha256(open(path, "rb").read()).hexdigest())


def run(path, out, device):
    from heteroes.es.perturb import perturb_model_
    from heteroes.es.snapshot import restore_from_snapshot_, take_snapshot
    from heteroes.es.update import apply_coefficients_
    from heteroes.eval.candidate import model_weights_sha256
    from heteroes.model.schema import build_parameter_schema
    from heteroes.noise.contracts import ENGINE_V2
    from heteroes.strict import generic_mode as gm

    torch.backends.cuda.matmul.allow_tf32 = False
    states = torch.load(path)
    ids = torch.tensor([[(7 * i + 3 * j) % VOCAB for j in range(SEQ)] for i in range(4)], device=device)
    report = {"device": torch.cuda.get_device_name(0) if device != "cpu" else platform.processor() or platform.machine(),
              "torch": torch.__version__, "weightsFileSha256": hashlib.sha256(open(path, "rb").read()).hexdigest(),
              "models": {}}
    coefficients = [float(np.float32(x)) for x in np.random.default_rng(20261209).standard_normal(30)]
    for name, cls in MODELS.items():
        row = {}
        model = cls().half()
        model.load_state_dict(states[name])
        model.to(device).eval()
        try:
            schema = build_parameter_schema(model)
            row["parameters"] = sum(p.numel() for p in model.parameters())
            row["base"] = model_weights_sha256(model, schema)
            snap = take_snapshot(model, schema)
            perturb_model_(model, schema, 11, 1e-3, engine=ENGINE_V2)
            row["perturb11"] = model_weights_sha256(model, schema)
            candidate = {k: v.detach().clone() for k, v in model.state_dict().items()}
            restore_from_snapshot_(model, schema, snap)
            row["restore11"] = model_weights_sha256(model, schema)
            apply_coefficients_(model, schema, list(range(1000, 1030)), coefficients, 5e-4, 262144, engine=ENGINE_V2)
            row["update30"] = model_weights_sha256(model, schema)
            row["restoreEqualsBase"] = row["restore11"] == row["base"]
        except Exception as error:
            row["layer1Error"] = repr(error)[:300]
            candidate = {k: v.detach().clone() for k, v in model.state_dict().items()}
        scorer = cls().float().to(device).eval()
        scorer.load_state_dict({k: v.float() for k, v in candidate.items()})  # FP16 -> FP32 is exact
        try:
            mode = gm.StrictGenericMode(scorer)
            with torch.inference_mode(), mode:
                logits = scorer(ids).to(torch.float32)
            row["logitsSha256"] = sha(logits)
            if name == "ParallelGPT":
                seq, tokens, step_sha = ids[:1, :8], [], []
                with torch.inference_mode():
                    for _ in range(16):
                        with mode:
                            last = scorer(seq)[:, -1, :].to(torch.float32)
                            token = int(torch.argmax(last, dim=-1)[0])
                        step_sha.append(sha(last)[:16])
                        tokens.append(token)
                        seq = torch.cat([seq, torch.tensor([[token]], device=device)], dim=1)
                row["greedyTokens"], row["greedyStepSha"] = tokens, step_sha
            row["opsSeen"] = mode.seen
        except gm.UnsupportedOp as error:
            row["strictGenericRefused"] = str(error)
        except Exception as error:
            row["layer2Error"] = repr(error)[:300]
            row["trace"] = traceback.format_exc()[-800:]
        with torch.inference_mode():  # plain FP32 for reference (vendor kernels: may differ across devices)
            row["plainLogitsSha256"] = sha(scorer(ids).to(torch.float32))
        report["models"][name] = row
        print(json.dumps({"model": name, "update30": row.get("update30", row.get("layer1Error", ""))[:16],
                          "restoreOk": row.get("restoreEqualsBase"), "strictLogits": row.get("logitsSha256", "")[:16],
                          "refused": row.get("strictGenericRefused"), "error": row.get("layer2Error"),
                          "plainLogits": row["plainLogitsSha256"][:16]}), flush=True)
    json.dump(report, open(out, "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(sys.argv[2])
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4])
