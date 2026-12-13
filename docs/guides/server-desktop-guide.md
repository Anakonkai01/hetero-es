# Lab Server desktop app (Electron, development only)

**For a new lab use the headless installer instead:** `curl -fsSL https://lab.heteroes.site/downloads/install-lab.sh | bash`
on Linux or WSL2, then `heteroes-lab setup` ([guide, Vietnamese](lab-setup-vi.md)). The Windows Lab Server app was
removed from the lab's download page on 2026-12-13; this page documents the Electron app that the packaging checks
still build. Both use the same bootstrap, private configuration and pinned CPU packages.

The Lab Server owns accounts, workspaces, the queue, monitoring and verified
recovery storage. It runs on a CPU computer; GPU contributors use the Worker.

## Start a new lab

1. Build and open the app (see *Reproduce a reviewed build* below); the
   unpacked Linux build is what `scripts/check-linux-server.cjs` exercises.
2. Select **Install Server**. The app downloads hash-pinned standalone Python
   and CPU dependencies into its private directory. It does not modify system
   Python, a Conda environment or GPU drivers.
3. Select the LAN or Tailscale address belonging to this computer. Loopback
   (`127.0.0.1`) works only on this computer. Choose an unused port.
4. Choose a disk for checkpoints, and enter the administrator username and a
   password of at least 8 characters. The password is sent privately to the
   bootstrap process; only its Argon2 hash is saved in SQLite.
5. Select **Start Server**, then **Open lab**. Web and API share the shown
   address. Sign in, approve participants, pair and approve workers, then release
   the held queue in Operations when resources are ready.

Startup is manual by default. Closing the window keeps the server in the tray.
Quit stops the owned CPU server process. Workers keep local evidence during API
outages and replay it after reconnection. The optional login-start checkbox
starts this lab when the desktop app launches at login.

The selected Linux volume UUID is checked before storage access. Reconnect the
disk if it is missing; the app does not silently use the root filesystem instead.
Changing a network address or port requires stopping the server and editing its
private configuration; the headless `heteroes-lab config` changes the public
domain and coordinator without editing files.

## Data and diagnostics

The Electron user-data directory contains `lab/config.json`, the signing key,
`lab/state/product.sqlite`, isolated runtimes and `server.log`. Keep this directory
private and on a filesystem suitable for live SQLite and executable runtimes.
Large immutable objects live in the selected storage directory. The signing key
is never stored alongside public installer downloads.

The bootstrap does not overwrite an existing lab or import historical process
records. Use the existing backup/restore guide for migration into a fresh
deployment; hold its queue and review worker configuration before releasing it.

Linux packaging checks exercise the unpacked app under Xvfb. The B-021
matrix separately tested fresh private Python and six actual HTTP checks on
Linux and native Windows. See [acceptance status](../acceptance/README.md) for
source identities and scope. Worker downloads use their own package and checksum.

## Reproduce a reviewed build

Build the real web UI and the Server workspace. Download the exact CPU wheels
from `backend/requirements.lock.txt` for each target OS; Windows also requires
Colorama 0.4.6. Run `scripts/build-server-profile.py --wheelhouse <directory>`
with `linux/` and `windows/` wheel directories. The generator matches every wheel
to its versioned PyPI filename/hash and writes installer locks and the source/web
bundle, preserving the reviewed standalone Python pins from the Worker profile.

Package with Electron Builder using a fresh output directory. Never replace an
installer referenced by existing evidence. `scripts/check-linux-server.cjs`
requires an actual executable, evidence output and isolated XDG directories.
It verifies the fresh installation, CPU-only dependencies, bootstrap/login,
same-origin routes, held queue, tray behavior, stop and restart.

Current source/deployment status and verification limits: [HANDOFF.md](../HANDOFF.md).
