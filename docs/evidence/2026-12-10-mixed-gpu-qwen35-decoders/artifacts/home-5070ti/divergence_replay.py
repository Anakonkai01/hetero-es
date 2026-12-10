"""How far two HeteroES runs drift apart, generation by generation, rebuilt from their ledgers.

usage: PYTHONPATH=<repo>/runtime/src python divergence_replay.py <model dir> <run A dir> <run B dir> <out.json>

Both runs start from the same weights. Each generation record of each ledger is applied with the code the coordinator
uses (apply_coefficients_, the recipe's noise engine and chunk). After each generation, the SHA must equal the child
SHA the ledger records, else the script stops. Then it reports: the L2 distance and the share of different FP16
elements between A and B, how far A has moved from the start, and the mean rewards of both runs.
"""

import json
import sqlite3
import sys
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM

from heteroes.es.update import apply_coefficients_
from heteroes.eval.candidate import model_weights_sha256
from heteroes.generation_record import GenerationRecord
from heteroes.model.schema import build_parameter_schema


def records(run):
    db = sqlite3.connect(f"file:{Path(run) / 'coordinator' / 'ledger.sqlite'}?mode=ro", uri=True)
    rows = db.execute("select generation, record_json, child_weights_sha256 from generation_update order by generation")
    return [(g, GenerationRecord.from_json(text), child) for g, text, child in rows]


def flat(model):
    return torch.cat([p.detach().reshape(-1) for p in model.parameters()])


def main():
    model_dir, run_a, run_b, out = sys.argv[1:5]
    noise = json.loads((Path(run_a) / "coordinator" / "recipe.json").read_text())["noise"]
    assert noise == json.loads((Path(run_b) / "coordinator" / "recipe.json").read_text())["noise"]
    models = [AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.float16).cuda().eval() for _ in range(2)]
    schema = build_parameter_schema(models[0])
    start = flat(models[0]).clone()
    rec = [records(run_a), records(run_b)]
    rows = []
    for (ga, ra, ca), (gb, rb, cb) in zip(*rec):
        assert ga == gb
        for model, record, child in ((models[0], ra, ca), (models[1], rb, cb)):
            seeds, coefficients = record.update_inputs()
            apply_coefficients_(model, schema, seeds, coefficients, record.alpha, noise["chunkElements"], engine=noise["engine"])
            sha = model_weights_sha256(model, schema)
            if sha != child:
                raise SystemExit(f"generation {ga}: replayed {sha[:12]}, the ledger says {child[:12]}")
        a, b = flat(models[0]), flat(models[1])
        diff = (a.float() - b.float())
        row = {
            "generation": ga,
            "shaA": ca, "shaB": cb,
            "l2AB": float(diff.norm()),
            "elementsDifferent": float((a != b).float().mean()),
            "l2AFromStart": float((a.float() - start.float()).norm()),
            "l2BFromStart": float((b.float() - start.float()).norm()),
            "meanRewardA": float(sum(ra.rewards) / len(ra.rewards)),
            "meanRewardB": float(sum(rb.rewards) / len(rb.rewards)),
        }
        row["l2ABOverMovement"] = row["l2AB"] / row["l2AFromStart"]
        rows.append(row)
        print(f"g{ga}: A {ca[:12]} B {cb[:12]}  |A-B| {row['l2AB']:.4f}  moved {row['l2AFromStart']:.4f}  "
              f"ratio {row['l2ABOverMovement']:.3f}  different {100 * row['elementsDifferent']:.1f}%  "
              f"reward {row['meanRewardA']:.4f}/{row['meanRewardB']:.4f}", flush=True)
    Path(out).write_text(json.dumps({"runA": run_a, "runB": run_b, "noise": noise, "generations": rows}, indent=1))


main()
