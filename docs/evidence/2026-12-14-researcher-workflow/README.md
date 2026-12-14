# Notebook workflow, installers and lab web release

The deployment on 2026-12-14 uses source `ad5060f2b0cb5dafb7c3576f4d0e40ba87c4dc3d`.
The owner approved the scope in `docs/decisions-codex-2026-12-13.md` on the main branch.
The receipts below contain selected results and omit private configuration, logins and session data.

## Checks before publication

- `development.json` records failing checks during development and subsequent focused runs. The focused
  selections differ in size. The first SDK checks covered batching, split validation and continuing from a
  checkpoint. The last two failures covered notebook regeneration and partial GPU history.
- The three mutation receipts record controls and edits on disposable copies with `scripts/mutation-check.py`.
  Tests caught all six SDK mutations, three worker mutations and four web mutations. Worker and web mutations
  ran during development. The final SDK run includes the notebook and partial history checks.
- `check-all.txt` and `tests.json` record a full `scripts/check-all.sh` run with CUDA hidden and a separate
  `scripts/build-apps.sh --check` on Linux. The two backend warnings concern the Starlette test client and
  the intentionally weak test key in a rejection test. The backend suite used SQLite.
- The web receipts cover local Chromium fixtures, including joining a workspace after pairing, approval,
  owner opt-in, comparison, live display, replay, download links and model checks. `layouts.json` covers 24
  screens at five language, theme and width combinations. The extra three combinations ran on `5ed83114`.
  All built files under web/assets matched the release byte for byte.
- `quick-tunnel.json` records a real Quick Tunnel serving synthetic timeline snapshots. Chromium used the
  tunnel hostname. A Playwright route forwarded only the two timeline reads over HTTPS with curl and a
  resolved public address. Login, HTML and other requests stayed on a local fixture. The counter advanced
  without an event stream. The ordinary streaming and interruption tests use fixtures.
- `installed.json` covers the staged Lab Server bundle in a temporary home. A loopback instance used
  disposable state and an SDK extracted from its own download. It accepted login, left vLLM batching
  automatic and rejected a population of 257 before submission.

## Release and public checks

- `deployment.json` records the read-only guards before, during and after the swap. The storage UUID
  matched. There were no live experiments, queued runs, reservations or active qualification jobs.
  The deployed local-lab script held dispatch through its restart. The queue reopened afterwards.
  The previous web directory, manifest and bundles were retained.
- `public-lab.json` records `scripts/verify-public-lab.py --skip-downloads`. The separate `public-files.json`
  includes byte checks of both Linux installation scripts, both archives, the notebook, the SDK and the web
  entry script via the public hostname. A missing wheel returned HTTP 404.
- `live-browser.json` covers eight anonymous Chromium visits to the deployed lab. The home links,
  GPU login intent, notebook and lab downloads were checked in Vietnamese and English.
- `public-installed.json` repeats the loopback check from a fresh installation via the public Lab Server
  script. Both loopback tests used newly initialized temporary accounts and databases.
- `installers.json` and `worker-status.json` record the Linux checks from the public installation scripts.
  Both used isolated home directories and `HETEROES_SKIP_SETUP=1`. Both commands accepted `--help`.
  An earlier staging run stopped while downloading dependencies. The worker check then used the public script
  and archive, a fresh Python installation and a prefilled download cache. The 185 pinned wheels and seven
  model files matched their SHA-256 digests. The cache included parallel range downloads for PyTorch and Triton
  and copies of previously cached public model files. The installer also verified the hashes.
  The CLI reported an installed runtime and no paired device. No shell configuration was created.

## What this does NOT show

No GPU training, real machine pairing, change to contributor settings, Windows or WSL2 installation,
PostgreSQL acceptance, real identity provider round trip or cross-machine checkpoint export was performed.
The tunnel test does not establish the cause of the original blank view on vast.ai. The public browser
checks did not sign in. Loopback and fixture checks do not establish full three-machine acceptance.
Private weight transfer remains required.
