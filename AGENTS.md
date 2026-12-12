# AGENTS.md — HeteroES

One repository: numerical runtime in `runtime/`; CPU product, web/apps and operations at the root. Both original histories
are kept in `main`'s history. Since 2026-12-12 GitHub has only two branches, `main` and `evidence-archive`; two
unmerged old branches are kept as `archive/*` tags. Read `docs/HANDOFF.md` first, then the relevant module
and `runtime/docs/numerical-contract.md` for numerical work. Evidence, raw runtime artifacts and historical agent/session
files live on the branch `evidence-archive` (index: `docs/EVIDENCE-INDEX.md`); this file contains the current common rules.

## Project claim (owner, 2026-10-20)

HeteroES contributes no new ES algorithm, and it does not set out to prove that ES learns; published papers already
show that. Its contribution is the system: ES post-training on heterogeneous consumer GPUs that is correct, reproducible
and measurable, offered to researchers as a lab they can sign up to and customize. Do not spend GPU-days on learning
runs to "show ES learns". A learning run is at most a later, cheap parity check against reference code, and only when
the owner asks. Prefer finishing the system (product, multi-machine, speed, researcher features) over writing reports.

## Working rules

- Talk to the owner in Vietnamese, simply and briefly. Code comments and general documentation are English; the approved
  Vietnamese quickstart/plan keep their language.
- Complete authorized work autonomously. Commit logical groups on a working branch. Push and merge are authorized by the owner (2026-10-20):
  `origin` is `git@github.com:Anakonkai01/hetero-es.git`; `git push origin --all` is allowed, merges into `main` are
  fast-forward only. Never force-push, never delete remote branches, never push tags; if a push is rejected, stop and
  ask. Never add `Co-Authored-By`, generated-by or session trailers.
- Write meaningful tests before new behavior/helpers; use `scripts/mutation-check.py` on scratch copies. A surviving
  mutant needs a test or a documented equivalence. Preserve intermediate receipts and state their limits.
- Never print or commit passwords, credentials, device/session tokens, signing keys or tunnel secrets.
- Evidence lives on the branch `evidence-archive` (moved off `main` byte-identically on 2026-10-28); its existing files are
  immutable. Add a fresh dated folder `docs/evidence/<date>-<name>/` there (a worktree of that branch), with a README
  containing **What this does NOT show**, then regenerate `docs/EVIDENCE-INDEX.md` on the working branch
  (`scripts/build-evidence-index.py`). Tests read only copies under `*/tests/fixtures/archive/<archived path>`
  (`scripts/check-archive-fixtures.py` proves they are identical). Do not format fixtures, resource profiles, generated
  files or archives.
- Device approval and contribution are live state. Verify them on the deployment before taking any authorized device action.

## Lab and hardware

The live/public lab is installed at `~/.local/share/heteroes-lab/app` at its deployed commit, with its own environment. The
working tree and local `main` can advance without deploying it. Change lab state only through `scripts/local-lab.py`.
Do not restart its unit directly, kill processes manually, use `pkill -f`, or start another controller against its database.
The last published installer line is r10. See `docs/HANDOFF.md` for deployment status. Keep the Conda `ai` environment unchanged.
SSH to another machine requires a specific owner request; historical SSH permission does not authorize new remote work.

GPU computation requires the owner's authorization, an explicit `--gpu` where supported and
`HETEROES_GPU_ACCEPTANCE=1`. CPU checks use `CUDA_VISIBLE_DEVICES=''`. Use `/mnt/sekai` only for the lab's recovery storage
(`HETEROES-LAB-KHONG-XOA/`, owner 2026-11-25); nothing else goes there. Verify the selected disk UUID before writing. Private state/runtimes stay on the system filesystem; packaging checks use `.scratch/`.

## Numerical contract

Recipe v1 behavior is frozen. `runtime/src/heteroes/{noise,es,ledger}/` and `generation_record.py` may only be formatted
with strict Python AST-equality proof unless the owner separately approves a behavior change. Follow the complete contract
and ADR-001/002, plus the decided items in ADR-004–007; do not reopen the cleanup decisions in the handoff.

Canonical CPU noise identity excludes worker/attempt/lease metadata. Perturbation uses separate FP32 multiply/add with
FP16 publication; update accumulation is FP32 in canonical candidate order. Restore is exact, a mismatch quarantines the
worker, and infrastructure failure is never coerced to reward zero. Retry/replay identity and numerical serialization
must remain unchanged. Experimental scripts and claims have their own recorded evidence; do not claim GPU/Windows or
learning acceptance from CPU or fixture checks.

## Verification

```bash
scripts/check-all.sh .scratch/checks-YYYY-MM-DD-name
CUDA_VISIBLE_DEVICES='' .venv-backend/bin/python -m pytest backend/tests -q
(cd runtime && CUDA_VISIBLE_DEVICES='' PYTHONPATH=src "$HOME/miniforge3/envs/heteroes-match/bin/python" -m pytest -q)
scripts/build-apps.sh --check .scratch/fresh-linux-check
python3 -I "$HOME/.local/share/heteroes-lab/app/scripts/local-lab.py" status
```

The full check includes lint/format, i18n, source-package imports, web/desktop units and fixture browser/Electron checks.
Ruff uses 120 columns; Prettier is pinned at the root. `scripts/check-python-ast.py --base <commit> --out <receipt.json>`
proves a format-only Python change; the formatting commit is in `.git-blame-ignore-revs`. Local formatter guards preserve
literal docstring whitespace. Clear `ELECTRON_RUN_AS_NODE` for ordinary Electron probes; the packaging checker sets it
only for deliberate Node-mode module import checks.
