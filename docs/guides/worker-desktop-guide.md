# Worker desktop app (Windows)

The Windows Worker `20261127-472ef70f` is published on [GitHub Releases](https://github.com/Anakonkai01/hetero-es/releases/tag/worker-windows-20261127-472ef70f) and linked from every lab's *Downloads* page. It runs the strict and Hugging Face decoders;
it does not install vLLM, the default decoder of Recipe v3. On Windows, the command-line Worker inside WSL2 with Ubuntu
runs all decoders. The Vietnamese [quickstart](quickstart-vi.md) covers both.

Enter the lab address, sign in, install the pinned runtime, run the compatibility check, choose the device name and pair
it. A platform administrator approves the device into a workspace that its owner belongs to. Contribution starts OFF
after each boot and remains an explicit owner choice.

Use the station to enable or stop contribution, inspect resource observations and export diagnostics. Process ownership
must be confirmed stopped before changing role or endpoints or forgetting a pairing. "Forget this pairing" works offline
while OFF; it clears local pairing, while the old lab retains device history. Revoked devices require a new enrollment.

Private LAN or Tailscale routes support replay and full synchronization. A public route without private bulk access is
replay-only and stops when full weights are required. Coordinator mode needs Linux or WSL2 and at least 11000 MB of
VRAM, so the Windows app is a worker only. The data directory is `%APPDATA%\@heteroes\worker`; the app keeps 5 GiB free
on its drive. See [HANDOFF](../HANDOFF.md) for the published builds.
