# Sources and data of the approved report and slides (2026-12-15)

The approved Vietnamese course report and the defense slides are on `main`, in
[`docs/final/`](https://github.com/Anakonkai01/hetero-es/tree/main/docs/final). This folder keeps what they were built from.

| Path | Content |
| --- | --- |
| `report/src/` | Report text (`noidung-1.txt` … `noidung-4.txt`, `phu.txt`) and the Python scripts for the document, figures and diagrams |
| `report/data/`, `report/img/` | Small measurements drawn in the report and all rendered figures |
| `slides/src/`, `slides/img/` | `deck.js` (slides), `notes.js` (Vietnamese speaker notes), `hinh.py` (hill figures), `demo.cjs` + `scenes.json` (demo clip) |
| `data/countdown-report.json` | Countdown with Qwen2.5-0.5B (report §5.8): segments, workers, audits, validation and test results |
| `data/countdown-first-run-summaries.json` | Summaries of the first Countdown run |
| `data/arith.json`, `data/arith/` | Multiplication task (report §5.8): rewards, lineage, test answers and paired comparisons |
| `data/lab-v2.json`, `data/speed-backup10.json` | Lab runs and speed runs used by the earlier reports |

## Where each number of the report comes from

| Report | Data |
| --- | --- |
| Two machines over Wi-Fi; hashes on three GPU models (§3.3, §5.1–5.4) | [`../2026-12-10-mixed-gpu-qwen35-decoders/`](../2026-12-10-mixed-gpu-qwen35-decoders/README.md) |
| Adding an RTX 3060; lost connection; answers when the GPU changes (§5.4, §5.6, §5.7) | [`../2026-12-12-vllm-mixed-3060/`](../2026-12-12-vllm-mixed-3060/README.md) |
| One to four GPUs; changing the GPU count; BF16 error; GRPO (§1.1, §2.2, §5.4–5.6) | [`../2026-12-03-original-es-comparison/`](../2026-12-03-original-es-comparison/README.md) |
| 600-generation run and injected faults (§5.7) | [`../2026-10-23-overnight/`](../2026-10-23-overnight/README.md) |
| Countdown with Qwen2.5-1.5B (§5.8) | `main`: `runtime/notebooks/experiments/results/e4-countdown-qwen15.json` |
| Countdown with Qwen2.5-0.5B; multiplication (§5.8) | `data/` in this folder |
| GSM8K; multiplication with SmolLM2 (§5.8) | `main`: `runtime/notebooks/experiments/v1/results/` |

## What this does NOT show

- The scripts are a record, not a one-command build. `build.py` needs the faculty Word template `mau-khoa-cntt.docx`,
  which belongs to the university and is not published here. Some scripts also use paths of the author's machine.
- No new measurement was made for the report or the slides; they reuse the evidence listed above.
- HeteroES with vLLM was not measured on four identical GPUs, so there is no such comparison with ES at Scale.
