"""Build the example distributed with each lab. Run with Python 3.12, no notebook kernel required."""

import json
from pathlib import Path


def cell(kind, cell_id, text):
    """Keep cell IDs stable so rebuilding a notebook only changes edited cells."""
    data = {"cell_type": kind, "id": cell_id, "metadata": {}, "source": text.splitlines(keepends=True)}
    if kind == "code":
        data.update(execution_count=None, outputs=[])
    return data


cells = [
    cell(
        "markdown",
        "5124c47e",
        r"""# You are the researcher: an ES experiment on a shared GPU lab

This notebook is the way to create an experiment on a HeteroES lab. You bring the model, the rows, the reward and, if
you like, the order in which rows are seen; the lab brings the GPUs of its members, schedules the work, audits it and
keeps a ledger from which every update can be recomputed.

| Step | What you write | What the lab does with it |
|---|---|---|
| 1. Connect | your lab account | a session in memory (12 hours), nothing saved |
| 2. Data | any loader: the hub, files, a database | freezes the rows (content hash), uploads them |
| 3. Model | a hub id | pins the commit and every file's SHA-256; each GPU downloads and checks it |
| 4. Reward / sampler | Python functions in a cell | freezes their source (SHA-256); they run on the coordinator only |
| 5. Settings | `ESConfig` | a recipe whose hash names the experiment |
| 6. Submit, watch | `submit`, `watch` | qualifies the GPUs for the model, queues the run, streams its progress |

Use Python 3.12 and the SDK matching your lab. On a lab that serves the notebook and SDK together, download its SDK
wheel from the lab's Downloads page. For a lab built from this checkout, install from the repository root:

```
python -m pip install -e ./runtime huggingface_hub datasets matplotlib jupyterlab
```""",
    ),
    cell(
        "markdown",
        "c8132033",
        r"""## 1. Connect

Enter the URL of a reachable lab that uses local account authentication. Choose a workspace your account can access.
The password prompt is private. Device owners decide when their devices are ON.""",
    ),
    cell(
        "code",
        "c1c08a5b",
        r"""from heteroes.sdk import ESConfig, ESTrainer
from heteroes.sdk_lab import Dataset, Lab, Model

lab_url = input("Lab URL: ").strip()
workspace = input("Workspace name (Enter for your first workspace): ").strip() or None
lab = Lab.connect(lab_url, workspace=workspace)
for d in lab.devices():
    print(f"{d.name:16} {d.gpu:28} {d.vram_gb:5.1f} GB  online={d.online}  ON={d.on}  busy={d.busy}")""",
    ),
    cell(
        "markdown",
        "5f895911",
        r"""## 2. Data: your own loader

Anything that produces rows works. A row is a dict with a text `prompt`; every other column is passed to your reward as
it is. Here: GSM8K from the hub, the final number of the solution as `answer`, and the training rows **sorted by
length** so that a sampler can walk from short (easier) to long questions. The official test split stays the test split;
500 training rows are held out for validation.""",
    ),
    cell(
        "code",
        "d99acdf3",
        r"""from datasets import load_dataset

gsm8k = load_dataset("openai/gsm8k", "main", revision="740312add88f781978c0658806c59bc2815b9866")

def rows_of(split):
    out = []
    for item in split:
        out.append({
            "prompt": item["question"] + "\nGive the final answer as a number on the last line.",
            "answer": item["answer"].split("####")[-1].strip().replace(",", ""),
            "length": len(item["question"]),
        })
    return out

train = rows_of(gsm8k["train"])
validation, train = train[:500], sorted(train[500:], key=lambda r: r["length"])
test = rows_of(gsm8k["test"])
data = Dataset.from_rows(train=train, validation=validation, test=test)
data.counts""",
    ),
    cell(
        "markdown",
        "3a44b2ac",
        r"""## 3. Model

`Model.from_hf` downloads the safe files only (no code, no pickles) at one commit and pins each file's SHA-256. On the
lab it is a *reference*: every GPU downloads the same commit from the hub and checks every file, so no private network
is needed. (`Model.from_path(dir, id)` sends a model of your own instead; that needs the lab's private network.)""",
    ),
    cell(
        "code",
        "3eaa65ee",
        r"""model = Model.from_hf("Qwen/Qwen2.5-0.5B-Instruct", revision="7ae557604adf67be50417f59c2c2f167def9a775")
model""",
    ),
    cell(
        "markdown",
        "4a81a0f4",
        r"""## 4. Reward and sampler: Python functions

A reward scores one candidate's answers: one number per row, the candidate's reward is their mean. A sampler chooses the
row numbers of each generation; here a curriculum that walks the length-sorted rows from the start. Both are frozen from
their own source, so **write their imports inside them**: they run on the coordinator, not in this notebook (the SDK
says so if a function reads something from the notebook). A changed function is a different experiment.""",
    ),
    cell(
        "code",
        "17a77e2e",
        r'''def last_number(completions, rows):
    import re
    scores = []
    for text, row in zip(completions, rows):
        numbers = re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
        scores.append(float(bool(numbers) and float(numbers[-1]) == float(row["answer"])))
    return scores


def curriculum(generation, size, train_rows, seed):
    """The rows are sorted by question length: generation g reads the g-th window, wrapping around."""
    start = (generation * size) % train_rows
    return [(start + i) % train_rows for i in range(size)]


# try the reward on two made-up answers before sending it anywhere
last_number(["... so the answer is\n72", "I think 71"], [{"answer": "72"}, {"answer": "72"}])''',
    ),
    cell(
        "markdown",
        "a28de240",
        r"""## 5. Choose the GPUs and start small

Use names or IDs from step 1. The first run scores 8 candidates per generation for 3 generations.
Increase population (2–256) or generations (1–1000) after checking the workflow.
The batch controls questions per candidate. vLLM batches prompts automatically. For another decoder, change
`DECODER` here and run both settings cells again.

For a new run from a verified checkpoint, use `previous = lab.run("run-id")`, inspect `previous.checkpoints()`,
then replace `SOURCE = None` below with `SOURCE = previous.checkpoint("point-id")`. The lab loads the weights privately.
Keep the same base model and weight space. Leave SOURCE unset for a fresh start.""",
    ),
    cell(
        "code",
        "0949c494",
        r"""COORDINATOR = input("Coordinator name or ID: ").strip()
WORKERS = [name.strip() for name in input("Worker names or IDs (comma-separated): ").split(",") if name.strip()]
DECODER = "vllm_greedy_v1"
SOURCE = None
hint = lab.suggest(model, data, max_new_tokens=256, devices=WORKERS, decoder=DECODER)
print(hint)""",
    ),
    cell(
        "code",
        "4c881822",
        r"""args = ESConfig(
    model=model,
    decoder=DECODER,
    continue_from=SOURCE,
    dataset=data,
    population=8,               # candidates per generation
    generations=3,
    sigma=1e-3,                  # size of each candidate's noise
    alpha=5e-4,                  # step size of the update
    coefficient_rule="centered-rank@1",
    batch_size=hint.batch_size,
    eval_chunk=hint.eval_chunk,
    eval_chunks=hint.eval_chunks,
    max_new_tokens=256,
    validation_interval=3,       # score the validation rows every 3 generations
)
trainer = ESTrainer(args, reward_func=last_number, sampler_func=curriculum)""",
    ),
    cell(
        "markdown",
        "9aa4a581",
        r"""## 6. Submit and watch

`coordinator` is the GPU that keeps the ledger and runs your reward; `workers` evaluate candidates. A GPU not yet
qualified for this model is qualified first and must be ON. Run the submission cell when you have permission to use
the selected devices. `submit` returns once the experiment is queued. Interrupting `watch` stops the dashboard while
the run continues. For a long run, `partialTimeline` in `results()` signals that the complete history is in the
coordinator's ledger.

Use `lab.run("run-id")` to reopen the same run. Retrying a submission reuses its receipt.
For an independent repeat, pass a fresh directory, e.g. `directory="repeat-02"`, to `trainer.submit`.
To export the model, run `run.derive_model(model.path, "model-out")` on a machine with LAN/Tailscale access
to lab storage and copy the resulting directory back. The public tunnel does not serve weights.""",
    ),
    cell(
        "code",
        "cdf660fb",
        r"""run = trainer.submit(lab, coordinator=COORDINATOR, workers=WORKERS, name="GSM8K curriculum")
run.url""",
    ),
    cell("code", "3ec3de81", r"""run.watch()"""),
    cell("markdown", "d13a613b", r"""## 7. Results by GPU and generation"""),
    cell(
        "code",
        "b4ccf615",
        r"""from IPython.display import display
import matplotlib.pyplot as plt

summary = run.results()
print("Status:", summary["status"])
if summary["partialTimeline"]:
    print("Partial history. GPU counts include only recorded jobs. The chart uses all available generation summaries.")
names = {d.worker_id: d.name for d in lab.devices()}
print(f"{'GPU':32} Completed jobs")
for worker, count in sorted(summary["completedPerDevice"].items()):
    print(f"{names.get(worker, worker):32} {count:>14}")
history = summary["generations"]
if history:
    x = [g["generation"] + 1 for g in history]
    fig, ax = plt.subplots(figsize=(8, 3))
    for key, label in [("rewardMean", "Mean"), ("rewardBest", "Best")]:
        ax.plot(x, [g[key] for g in history], marker="o", label=label)
    ax.set(xlabel="Generation", ylabel="Reward")
    ax.legend()
    fig.tight_layout()
    display(fig)
    plt.close(fig)
else:
    print("No completed generations yet. Rerun this cell after the first one finishes.")""",
    ),
    cell(
        "markdown",
        "279fdeeb",
        r"""## Scope

This small run checks the workflow. Learning and cross-GPU reproducibility require separate measurements.""",
    ),
]
notebook = {
    "cells": cells,
    "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}},
    "nbformat": 4,
    "nbformat_minor": 5,
}

if __name__ == "__main__":
    Path(__file__).with_name("researcher.ipynb").write_text(
        json.dumps(notebook, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
