# HeteroES

An Evolution Strategies runtime for evaluating and post-training language models on heterogeneous consumer GPUs,
with a CPU Lab Server, web interface and Electron Worker/Server apps. The system evaluates and records candidates,
applies reproducible updates and supports replay across qualified devices. Both original Git histories are retained.

Recipe v3 defaults to **vLLM** on NVIDIA GPUs with Linux or WSL2. The command-line Worker for Linux and WSL2
installs vLLM 0.32.0 (it needs `gcc` for Triton); a lab coordinator installs it separately. Choose `strict_b22_v1` for cross-GPU-model audits or a Hugging Face
decoder for CPU runs. Native Windows workers can use strict or Hugging Face. See the
[decoder decision](runtime/docs/adr/ADR-015-vllm-default-decoder.md) and
[RTX 5070 Ti measurements](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-12-vllm-default/README.md).

## Try it in about 20 minutes

Train Qwen2.5-0.5B-Instruct with ES on your own NVIDIA GPU (Linux or WSL2, driver 580 or newer, about 25 GB free).
Test accuracy on a multiplication task rose from 31% to 53% after six generations (about two minutes) on an RTX 5070 Ti.
Step-by-step guide in Vietnamese, with the expected output of every step: [docs/guides/demo-vi.md](docs/guides/demo-vi.md).

```bash
git clone --depth 1 https://github.com/Anakonkai01/hetero-es.git && cd hetero-es
uv venv -p 3.12 .venv-demo && uv pip install -p .venv-demo -e "runtime[demo]"
.venv-demo/bin/jupyter lab runtime/notebooks/demo.ipynb   # Run -> Run All Cells, about 5 minutes
```

## Host your own lab

A lab is the web interface, accounts, queue and checkpoint storage; it needs no GPU. On Linux or WSL2 (x86_64):

```bash
curl -fsSL https://lab.heteroes.site/downloads/install-lab.sh | bash
```

`heteroes-lab setup` then asks for the LAN/Tailscale address, the administrator, the storage folder, the coordinator
GPU machine and public access: your own domain on Cloudflare (`lab.<domain>`), a temporary trycloudflare.com address,
or the private network only. GPU machines join from the new lab's home page. Step-by-step guide in Vietnamese:
[docs/guides/lab-setup-vi.md](docs/guides/lab-setup-vi.md).

## Start here

- Course reports, version 2 (2026-12-10): [Vietnamese PDF](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-10-final-report-v2/HeteroES-Bao-cao-cuoi-ki-v2-20261210.pdf),
  [English PDF](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-10-final-report-v2/HeteroES-Final-Report-EN-v2-20261210.pdf)
  and [their evidence](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-10-mixed-gpu-qwen35-decoders/README.md)
- [Documentation map](docs/README.md) (what to read, where)
- [Current state, decisions and handoff](docs/HANDOFF.md)
- [Contributor and agent rules](AGENTS.md)
- [Vietnamese quickstart for the published r10 installers](docs/guides/quickstart-vi.md)
- [Workstation lab operations](docs/guides/local-lab-operations.md)
- [Backend architecture and data ownership](docs/design/lab-server-architecture.md)
- [Numerical contract](runtime/docs/numerical-contract.md)
- [Evidence index](docs/EVIDENCE-INDEX.md) (evidence, raw artifacts and old session records live on the branch `evidence-archive`)
- [Recorded security/policy findings](docs/SECURITY-NOTES.md)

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
| branch `evidence-archive` | Dated evidence, raw runtime artifacts and superseded documentation ([index](docs/EVIDENCE-INDEX.md)) |

The combined `all` role supports the local SQLite and filesystem deployment. The split `api`, `devices`, `storage`
and `scheduler` roles share PostgreSQL. OIDC and S3/MinIO can be configured independently of numerical execution.
The Server package includes a CPU-only runtime subset. Existing `cloud_*` SQLite names and recovery wire fields
preserve compatibility with stored data and r10 devices.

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

## Live lab

The public lab is installed at `~/.local/share/heteroes-lab/app` at `29b5ae08`, with its own backend environment.
The last published installer line is r10. See the [current status](docs/HANDOFF.md#phiên-bản-và-trạng-thái) and
[workstation guide](docs/guides/local-lab-operations.md) before connecting or operating the service.
