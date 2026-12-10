# HeteroES course reports, version 2 (2026-12-10)

Final IT-project course reports (TDTU), updated after the 2026-12-04 submission with the measurements of 2026-12-09/10.
The submitted 2026-12-04 versions are unchanged and are not in this folder.

| File | Language | Pages | SHA-256 |
| --- | --- | ---: | --- |
| [HeteroES-Bao-cao-cuoi-ki-v2-20261210.pdf](HeteroES-Bao-cao-cuoi-ki-v2-20261210.pdf) | Vietnamese | 70 | `e0a1df11…` |
| HeteroES-Bao-cao-cuoi-ki-v2-20261210.docx | Vietnamese | — | `2f0fa14c…` |
| [HeteroES-Final-Report-EN-v2-20261210.pdf](HeteroES-Final-Report-EN-v2-20261210.pdf) | English | 105 (main text 76) | `e43278b8…` |
| HeteroES-Final-Report-EN-v2-20261210.docx | English | — | `d8ebbc92…` |

What is new in v2:

- §2.4.2 rewritten for trusted machines: why the weight layer must be exact (GPU-specific noise in the original ES, BF16
  restore drift, two real bugs the hashes caught).
- Guarantee table with a vLLM column; two-layer diagram; vLLM decoder with its parameter-view/mirror diagram (§4.2).
- §5.2.7 the same candidates scored on three GPU generations; §5.2.8 real two-machine runs and where the time goes.
- §5.4 strict_generic on 9 Hugging Face models of 7 architectures; §5.7 distributed ES on Qwen3.5-4B, including a worker
  killed and restarted mid-generation.
- English only: detailed tables moved to Appendix E.

Evidence for every new number: [`../2026-12-10-mixed-gpu-qwen35-decoders/`](../2026-12-10-mixed-gpu-qwen35-decoders/README.md).
The report sources and figure scripts are kept outside the repository (`~/projects/bao-cao/heteroes-cuoi-ky-2026-12`).

## What this does NOT show

- The reports are a course document written for readers new to the topic; they are not a peer-reviewed paper.
- The new numbers come from short runs (at most 2 generations for Qwen3.5-4B); their limits are listed in the
  evidence folder.
- The DOCX files are exports of the same HTML sources; LibreOffice paginates them differently from the PDFs.
