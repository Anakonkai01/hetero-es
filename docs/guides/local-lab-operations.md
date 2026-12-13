# Workstation lab operations (lab.heteroes.site)

This is how the project's own public lab runs on the workstation. A new group hosting its own lab uses the headless
installer instead ([lab-setup-vi.md](lab-setup-vi.md)); both run the same `scripts/local-lab.py` underneath.

| What | Where |
| --- | --- |
| Deployed source (a clone of `main`) | `~/.local/share/heteroes-lab/app`; its commit is recorded in [HANDOFF](../HANDOFF.md#phiên-bản-và-trạng-thái) |
| Backend environment | `~/.local/share/heteroes-lab/venv-backend` |
| Private configuration, SQLite, signing key, tunnel credentials | `~/.config/heteroes-m2` (never print or commit) |
| Built web | `app/frontend/dist` (previous builds kept as `dist.bak-<date>`) |
| Published downloads | `app/frontend/public/downloads`: `manifest.json` plus symlinks into `~/.local/share/heteroes-lab/builds/<build>/` |
| Recovery storage | `/mnt/sekai/HETEROES-LAB-KHONG-XOA/lab-storage-20261125` (checked by volume UUID) |
| Service | systemd user unit `heteroes-lab.service` (`deploy/heteroes-lab.user.service`): `local-lab.py boot` / `stop` |

Caddy (ports 8080/8081) and a Cloudflare named tunnel expose `lab.heteroes.site` (web and API) and
`compute.heteroes.site` (coordinator control paths only). Workers reach the coordinator privately at
`http://100.110.165.40:8765` (Tailscale) for full weights and recovery uploads.

## Read-only checks

```bash
python3 -I "$HOME/.local/share/heteroes-lab/app/scripts/local-lab.py" status
systemctl --user show heteroes-lab.service -p ActiveState -p SubState -p Result
curl -fsS -A check/1 https://lab.heteroes.site/api/v1/health
```

## Operating the deployed clone

Change lab state only with the deployed copy's `local-lab.py` (`start`, `stop`, `restart`, `boot`), never by killing
processes or starting another server against its database. It holds admission during maintenance, refuses a restart
while work or GPU reservations are live, and leaves the queue held after an interrupted deployment so an administrator
reviews it before releasing. A queue hold does not stop reconciliation of already admitted work. Device contribution is
boot-scoped and starts OFF.

If the storage disk is missing, the unit retries every 30 seconds and the server refuses to start: reconnect the disk
with the recorded UUID rather than pointing the lab elsewhere.

## Releasing

All three keep the previous build and manifest next to the new one (`builds/<build>/manifest-before.json`).

1. **Web and backend.** `git -C ~/.local/share/heteroes-lab/app pull --ff-only origin main`; build the web from a
   checkout at the same commit (`npm run build --workspace frontend -- --outDir <temporary folder>`, the deployed clone
   has no `node_modules`), copy it beside `dist` and swap the folders. Restart with the deployed `local-lab.py restart`
   only when backend code changed and the lab is idle.
2. **Linux/WSL2 Worker.** In a worktree at the release commit: `scripts/refresh-worker-runtime.py --track-a runtime`,
   `scripts/build-linux-worker.py --build <date>-<commit> --out ~/.local/share/heteroes-lab/builds/<build>/cli`, then
   point `linuxWorker` in `manifest.json` and the `install-worker.sh` symlink at the new files.
3. **Lab Server installer.** `scripts/build-lab-server.py --build <date>-<commit> --web <built web> --worker-cli <worker
   build>/cli --out ~/.local/share/heteroes-lab/builds/<build>/lab`, link `install-lab.sh` and the bundle into the
   downloads folder and set `labServer` in `manifest.json` from `lab-server.json`.

4. **Windows Worker app.** Publish the `.exe` with its SHA-256 as a GitHub Release (tag `worker-windows-<build>`, owner
   approval: AGENTS.md forbids other tags), then update `deploy/windows-worker.json`; lab bundles built afterwards link it.

Check from outside after each release: the manifest, the installer's SHA-256, `HTTP 200` for the bundle, and a real
`curl … | bash` into a temporary `HETEROES_WORKER_HOME` / `HETEROES_LAB_HOME` with `HETEROES_SKIP_SETUP=1`.

## Isolated development lab

Point the server at a separately initialized private directory, database and ports.

```bash
CUDA_VISIBLE_DEVICES='' .venv-backend/bin/python -m backend.server \
  --private /path/to/private-lab --web /path/to/built-web --headless
```

The factory requires explicit configuration and agent mode. Local recovery points publish a final verified
manifest. Use `scripts/restore-metadata.py` for SQLite metadata and `scripts/recovery.py` for generation recovery import
or restore. Restore into a fresh held deployment, retain unknown reservations and follow the owner/epoch limits in
[ADR-007](../../runtime/docs/adr/ADR-007-identities-versions-and-recovery.md).
For the source tree's split deployment, see [PostgreSQL restore](../design/postgres-metadata-backup.md).
See [HANDOFF.md](../HANDOFF.md), [server-desktop-guide.md](server-desktop-guide.md) and [SECURITY-NOTES.md](../SECURITY-NOTES.md).
