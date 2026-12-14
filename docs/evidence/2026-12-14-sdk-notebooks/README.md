# Vietnamese SDK notebooks, lab downloads and setup walkthrough

14 December 2026. Release `53dcaa0ce4bb70bd5344f41ed4b7d751401a61a3`. The lab, web and SDK were updated
to `20261214-53dcaa0c`. The Linux worker and its runtime stayed at `20261214-ad5060f2`.

## Setup walkthrough

[Watch the Vietnamese walkthrough](https://raw.githubusercontent.com/Anakonkai01/hetero-es/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/heteroes-lab-coordinator-worker-vi.mp4)
or read the [captions](heteroes-lab-coordinator-worker-vi.srt). The MP4 has chapter markers, visible captions
and no audio. See [recording.json](recording.json) for the media checks and file digest.

The browser recording uses Chromium and an installed Lab Server running on loopback with disposable state.
The LAN addresses are examples. The terminal panels replay selected prompts from the setup routines with
hardware and service management simulated. Browser clipboard writes are intercepted and pairing codes are
masked. A fixture enrolls each synthetic device using a separate code from the UI and sends its heartbeats.
The operator approves both devices, opts in as owner, verifies the fleet and opens the test queue via the UI.
One test account plays both roles. No part of this enrollment targets the public service.

## Checks and receipts

- [Tests](tests.json) includes the CPU suites, Linux unpacked apps and browser matrix. The initial
  `scripts/check-all.sh` process received a termination signal during the worker build. The
  [first stages](first-stages.log) and [remaining stages](last-stages.log) cover all 24 steps.
  The second invocation ran the original script from the web build onward with a fresh temporary web
  directory. The ordered list of passing steps matched the script. [Development](development.json)
  preserves the failing tests and focused checks. [Mutations](mutants.json) and [outcomes](mutations.log)
  cover eight disposable changes, all detected.
- [Course](course.json) and [kernel runs](results.json) cover 130 code cells. Each notebook ran from the
  release web directory in a clean Jupyter kernel, with the shipped wheel extracted first on the import
  path, a separate working folder, offline Hub access and CUDA disabled. Lesson 16 used the project's
  CPU-capable numerical environment. The other kernels used a light client environment. The tiny local
  Qwen2 produced two generations, then one more from the exported weights. The assertion compared
  the first run's final weights hash with the parent hash recorded by the next run.
- [Kernel driver](kernels.py.txt) and [submission probe](test_submission.py.txt) are copies of local test
  drivers. The probe used the wheel, the in-process backend and the notebook cells through submission for
  01 and 12–15. It replaced login, Hub access and qualification with local fixtures. All five reached
  QUEUED, reused the same experiment ID on retry and reopened by ID.
- [Staged UI](staged-ui.json) and [public UI](public-ui.json) verify the five groups, language, 17 links,
  overflow and browser downloads at three widths. The [public HTTP checks](public-files.json) compare 24
  public files with local bytes. [Service check](public-health.json) is anonymous.
- [Lab bundle](lab-server.json), [staged installation](staged-loopback.json) and
  [installation from the public URL](installed.json) verify the CLI, files and disposable HTTP service.
  Both installs used temporary homes and skipped automatic user setup. The installed lab advertises the
  bundled worker's build in its manifest and the new lab build in the Lab Server bundle filename.
  The first probe expected the latter in both places. Checking the two independently matched the installer.
- [Release](release.log) records aggregate checks before, during and after the deployed lab controller's
  idle guard. No pending or executing jobs, qualifications or reservations were present. The previous
  web folder and download manifest were kept. Production backend code was unchanged. No restart was needed.

## What this does NOT show

No real worker was paired, updated or opted in. No live experiment, multi-GPU throughput run, real GPU
qualification, hardware compatibility result, Cloudflare setup, private weight transfer, Windows or WSL2
acceptance is claimed. The test uses small local examples. It does not establish learning quality or the
availability of every external model or dataset. Archived experiment notebooks remain unchanged.
