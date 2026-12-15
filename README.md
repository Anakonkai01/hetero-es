# HeteroES

HeteroES post-trains and evaluates language models with **Evolution Strategies (ES)** on a pool of ordinary NVIDIA GPUs
of different models (RTX 3060, 5070 Ti, …) owned by different people. It is a **system** contribution, not a new ES
algorithm: a lab that researchers sign in to, GPU owners lend machines to, and that keeps every run correct,
reproducible and measurable when machines differ, join late, crash or leave.

## How it works

```text
             browser (researchers, admins)                 GPU owners' machines
                        │ https                                     │
                        ▼                                           ▼
   ┌────────────────────────────────────┐   small control   ┌──────────────────────────────┐
   │ Lab Server (CPU only)              │◄─────────────────►│ Worker (Linux / WSL2 / Win)  │
   │ web UI, accounts, queue, devices,  │                   │ evaluates ES candidates      │
   │ recovery storage                   │                   └──────────────┬───────────────┘
   └───────────────┬────────────────────┘                                  │ jobs, results, KB-sized updates
                   │ starts runs, stores recovery points                   ▼
                   ▼                                        ┌──────────────────────────────┐
   ┌────────────────────────────────────┐                   │ Coordinator (one GPU worker) │
   │ public address: Cloudflare tunnel  │                   │ runs one experiment: ledger, │
   │ lab.<domain> + compute.<domain>    │                   │ ES update, audits, weights   │
   └────────────────────────────────────┘                   └──────────────────────────────┘
```

- **Lab Server**: the web page, accounts, approval of GPU machines, the queue and storage of recovery points. It needs
  no GPU and can live on a small computer.
- **Coordinator**: a GPU machine that runs one experiment. It hands out *candidates* (seed + noise), collects scores,
  applies the ES update, audits results on a second machine and keeps the model weights.
- **Workers**: GPU machines that score candidates. An update is a few KB (seeds and coefficients), so a worker *replays*
  it onto its own copy of the model instead of downloading GBs. Full weights move only over the private LAN/Tailscale
  route; the public address carries the web page and this small control traffic.
- **Decoders**: `vllm_greedy_v1` (default, fastest, Linux/WSL2) or `strict_b22_v1`, which produces the *same tokens on
  every supported NVIDIA GPU* so any machine can check any other. Explained in Vietnamese:
  [how it works](docs/guides/how-it-works-vi.md).

## What do you want to do?

| Goal | Start here | Time |
| --- | --- | --- |
| Run ES on your own GPU, no lab | [Try it in about 20 minutes](#try-it-in-about-20-minutes) · [demo-vi.md](docs/guides/demo-vi.md) | 20 min |
| Lend a GPU to a lab | Open the lab's home page → *Contribute a GPU* · [quickstart-vi.md](docs/guides/quickstart-vi.md) | 15–30 min |
| Try the SDK offline or submit to a lab | [17 Vietnamese notebooks](docs/guides/notebook-vi.md) · [Download the set and SDK](https://lab.heteroes.site/install?section=notebook) | 15 min for lesson 01 |
| Host your own lab (your domain) | [Host your own lab](#host-your-own-lab) · [lab-setup-vi.md](docs/guides/lab-setup-vi.md) | 10 min |
| Understand the design | [how-it-works-vi.md](docs/guides/how-it-works-vi.md) → [numerical contract](runtime/docs/numerical-contract.md) → [ADRs](runtime/docs/adr) | 1 h |
| Review or change the code | [REVIEW-GUIDE.md](docs/REVIEW-GUIDE.md), [AGENTS.md](AGENTS.md), [current state](docs/HANDOFF.md) | |
| Read the final report, slides or demo | [Final deliverables](docs/final/README.md) (Vietnamese report, English slides, speaker script, demo clip) | |
| Watch how to use it | [16 Vietnamese videos](docs/final/videos/README.md) with narration and subtitles | 1–3 min each |
| See the evidence | [Evidence index](docs/EVIDENCE-INDEX.md), [sources of the report](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-final-report-sources/README.md), [earlier reports](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-earlier-deliverables/README.md) | |

All documents, by audience: [docs/README.md](docs/README.md).

## Try it in about 20 minutes

Train Qwen2.5-0.5B-Instruct with ES on your own NVIDIA GPU (Linux or WSL2, driver 580 or newer, about 25 GB free).
Test accuracy on a multiplication task rose from 31% to 53% after six generations (about two minutes) on an RTX 5070 Ti.
Step-by-step guide in Vietnamese, with the expected output of every step: [docs/guides/demo-vi.md](docs/guides/demo-vi.md).

```bash
git clone --depth 1 https://github.com/Anakonkai01/hetero-es.git && cd hetero-es
uv venv -p 3.12 .venv-demo && uv pip install -p .venv-demo -e "runtime[demo]"
.venv-demo/bin/jupyter lab runtime/notebooks/demo.ipynb   # Run -> Run All Cells, about 5 minutes
```

## Lend a GPU to a lab

Open the lab's *Downloads* page (for example <https://lab.heteroes.site/install>) and register:

- **Linux or WSL2** (recommended): one pasted command installs the Worker with vLLM 0.32.0 (needs `gcc`), tests the
  GPU, pairs the machine and runs it as a service. Then `heteroes-worker status | on | off | doctor`.
- **Windows** app ([GitHub Releases](https://github.com/Anakonkai01/hetero-es/releases)): strict and Hugging Face decoders
  only (no vLLM). For vLLM, use WSL2 with Ubuntu.
- The lab's **coordinator** (exactly one GPU machine, Linux or WSL2, 11 GB or more) uses its own command with
  `HETEROES_COORDINATOR_HOST=<its address>`: the lab's *Downloads* page (`<lab>/install`) or `heteroes-lab connect`
  shows it.

On *GPU machines*, the owner can pair before joining a workspace. Approval requires membership in the target workspace.
A lab administrator approves the GPU there and the owner turns on contribution.

To start a run, choose *Experiments → Run with notebook* and use the SDK and notebook from that lab.
The 8 × 3 example reports progress and scores. Use *Monitor*, *Results* and *Details* to review the run online.
Starting another run from a verified checkpoint works over the public connection. Downloading weights requires the private network.

## Host your own lab

A lab is the web interface, accounts, queue and checkpoint storage; it needs no GPU. On Linux or WSL2 (x86_64):

```bash
curl -fsSL https://lab.heteroes.site/downloads/install-lab.sh | bash
```

`heteroes-lab setup` then asks for the LAN/Tailscale address, the administrator, the storage folder, the coordinator
GPU machine and public access: your own domain on Cloudflare (`lab.<domain>`), a temporary trycloudflare.com address,
or the private network only. It ends by printing the coordinator and worker commands (`heteroes-lab connect`). Step-by-step guide in Vietnamese:
[docs/guides/lab-setup-vi.md](docs/guides/lab-setup-vi.md).

## What has been verified

- **Same tokens on different GPUs** with `strict_b22_v1`: RTX 3060 (SM86) and 5070 Ti (SM120), Linux, WSL2 and native
  Windows; the final acceptance tree passed [37/37 checks](docs/acceptance/STATUS-src-e1f1527a.md).
- **Fault tolerance on the public lab**: a worker killed, turned off and re-added mid-run; the run finished and every
  audit matched ([evidence](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-11-26-borrowed-machines-system/README.md)).
- **Learning through the lab**: Countdown with Qwen2.5-1.5B on 4 GPUs, test 4 → 31 of 250, 151/151 audits matched.
- **vLLM as default** ([ADR-015](runtime/docs/adr/ADR-015-vllm-default-decoder.md),
  [measurements](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-12-vllm-default/README.md)):
  faster, but scores can differ between GPU models, so cross-GPU audits need `strict_b22_v1`.

Limits: NVIDIA only, x86_64 only; the strict engine is slower than vLLM; the threat model is trusted machines
(reproducibility and fault detection, not defence against cheating). Open work: [HANDOFF.md](docs/HANDOFF.md).

## Repository layout

| Path | Responsibility |
| --- | --- |
| [`runtime/`](runtime/README.md) | Numerical core, strict engine (`heteroes/strict/`), ledger, coordinator, device agent, qualification |
| `backend/` | HTTP adapters, services, repositories, database transactions and object storage |
| [`frontend/`](frontend/README.md) | Web UI using the real API |
| `desktop/worker`, `desktop/server`, `desktop/shared` | Electron apps and shared download/process utilities |
| `packages/product-ui/` | Shared UI, themes and Vietnamese translations |
| `scripts/`, `deploy/` | Development checks, packaging and local lab operations |
| `acceptance/`, `docs/acceptance/` | `scripts/accept.py` checks, gates M0–M6 and their receipts |
| [`docs/final/`](docs/final/README.md) | Final report, slides, speaker script, demo clip, 16 guide videos, SDK and notebook downloads |
| branch `evidence-archive` | Dated evidence, raw runtime artifacts and superseded documentation ([index](docs/EVIDENCE-INDEX.md)) |

The combined `all` role supports the local SQLite and filesystem deployment. The split `api`, `devices`, `storage`
and `scheduler` roles share PostgreSQL. OIDC and S3/MinIO can be configured independently of numerical execution.
The Server package includes a CPU-only runtime subset. Existing `cloud_*` SQLite names and recovery wire fields
preserve compatibility with stored data and older devices.

## Development and checks

Use the Node version in [.nvmrc](.nvmrc), a Python 3.12 backend virtual environment, the qualified `heteroes-match` runtime environment, Playwright
Chromium and Xvfb. From the repository root:

```bash
python3 -m venv .venv-backend
.venv-backend/bin/python -m pip install -r backend/requirements-dev.txt
npm ci
scripts/check-all.sh .scratch/checks-YYYY-MM-DD
```

The output directory must be fresh. The command runs runtime/backend tests, Python lint/format, Prettier, source-package
imports, web/app unit tests, types, i18n, builds and fixture browser/Electron flows. It never starts a real GPU job.
Override `RUNTIME_PYTHON`, `PYTHON` or `RUFF` if the qualified environments are installed elsewhere.

```bash
npm run build:web
npm run build:worker
scripts/build-apps.sh --check .scratch/my-fresh-linux-check
```

See the [frontend README](frontend/README.md) for the Vite proxy and CPU fixture setup.

The packaging check builds both Linux apps unpacked in an isolated source copy and imports their shared modules from
ASAR. It does not publish installers or replace the source checkout's resource profiles. Formatting-only changes can be
hidden in blame with `git blame --ignore-revs-file .git-blame-ignore-revs <file>`.

## The public lab

<https://lab.heteroes.site> runs on the project workstation (operations:
[local-lab-operations.md](docs/guides/local-lab-operations.md)); its version and the published installers are listed in
[HANDOFF.md](docs/HANDOFF.md#phiên-bản-và-trạng-thái).
