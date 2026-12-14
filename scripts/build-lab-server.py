#!/usr/bin/env python3
"""Build the headless Lab Server for Linux and WSL2: a pinned bundle and the one-line installer that fetches it.

    scripts/build-lab-server.py --build 20261213-abcdef12 --web <built web UI> --worker-cli <build-linux-worker.py out> \\
        --out <fresh directory> [--downloads https://lab.heteroes.site/downloads]

The bundle holds the Lab Server's reviewed CPU pins (desktop/server/resources: Python, wheels), a runtime archive of
this source (backend, the shared runtime modules, the web UI and scripts/local-lab.py), the pinned Caddy and
cloudflared (deploy/lab-tools.json) and the Linux/WSL2 Worker installer the new lab serves to its own GPU machines;
the Windows Worker app is linked from GitHub Releases (deploy/windows-worker.json), not copied.
`install-lab.sh` carries the bundle's SHA-256 and the pinned Python's URL and SHA-256.
"""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import os
import shutil
import subprocess
import tempfile
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.core.runtime_sources import server_sources  # noqa: E402


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tar_gz(path, members):
    """Reproducible: fixed order, owner and times."""
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as archive:
            for name, data, mode in members:
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(data), mode
                archive.addfile(info, io.BytesIO(data))


def package_notebook(output):
    """Produce the wheel from clean sources, without updating the checkout's build or egg-info directories."""
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    python = os.getenv("RUNTIME_PYTHON") or Path.home() / "miniforge3/envs/heteroes-match/bin/python"
    with tempfile.TemporaryDirectory(prefix="heteroes-sdk-") as tmp:
        project = Path(tmp)
        shutil.copyfile(ROOT / "runtime/pyproject.toml", project / "pyproject.toml")
        shutil.copytree(
            ROOT / "runtime/src/heteroes", project / "src/heteroes", ignore=shutil.ignore_patterns("__pycache__")
        )
        subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "wheel",
                "--no-deps",
                "--no-build-isolation",
                "--no-index",
                "--no-cache-dir",
                "-q",
                "-w",
                str(output),
                str(project),
            ],
            check=True,
            env={**os.environ, "SOURCE_DATE_EPOCH": "315532800"},
        )
    subprocess.run([sys.executable, "-I", str(ROOT / "scripts/package-notebooks.py"), str(output)], check=True)


def runtime_members(web):
    package_notebook(web / "notebooks")
    files = [(file, name) for file, name in server_sources(ROOT)]
    files += [
        (file, "web/" + file.relative_to(web).as_posix())
        for file in sorted(web.rglob("*"))
        if file.is_file() and "downloads" not in file.relative_to(web).parts
    ]
    files.append((ROOT / "scripts/local-lab.py", "scripts/local-lab.py"))
    return [(name, file.read_bytes(), 0o644) for file, name in sorted(files, key=lambda pair: pair[1])]


def build(
    out,
    build_name,
    web,
    worker_cli,
    downloads,
    resources=ROOT / "desktop/server/resources",
    tools=ROOT / "deploy/lab-tools.json",
    windows_worker=ROOT / "deploy/windows-worker.json",
):
    out, web, worker_cli, resources = Path(out), Path(web), Path(worker_cli), Path(resources)
    if not (web / "index.html").is_file():
        raise RuntimeError("Build the web UI first (npm run build --workspace frontend -- --outDir <dir>)")
    receipt = json.loads((worker_cli / "linux-worker.json").read_text())
    worker_files = sorted(receipt["files"])
    for name in worker_files:
        if sha(worker_cli / name) != receipt["files"][name]["sha256"]:
            raise RuntimeError(f"{name} differs from its Worker build receipt")
    server = json.loads((resources / "profile.json").read_text())
    if server.get("profile") != "server-cpu-v1":
        raise RuntimeError("desktop/server/resources/profile.json is not the CPU Server profile")
    out.mkdir(parents=True, exist_ok=False)
    staging = out / ".runtime.tar.gz"
    tar_gz(staging, runtime_members(web))
    runtime = staging.read_bytes()
    staging.unlink()
    profile = {**server, "profile": "lab-cli-v1", "runtimeSha256": hashlib.sha256(runtime).hexdigest()}
    lock = server["platforms"]["linux"]["lockFile"]
    members = [
        ("bundle/profile.json", (json.dumps(profile, indent=2) + "\n").encode(), 0o644),
        ("bundle/" + lock, (resources / lock).read_bytes(), 0o644),
        ("bundle/runtime.tar.gz", runtime, 0o644),
        ("bundle/lab-tools.json", Path(tools).read_bytes(), 0o644),
    ]
    members += [("bundle/worker/" + name, (worker_cli / name).read_bytes(), 0o644) for name in worker_files]
    members.append(("bundle/worker/linux-worker.json", (worker_cli / "linux-worker.json").read_bytes(), 0o644))
    windows = json.loads(Path(windows_worker).read_text())
    if windows.get("platform") != "windows" or not str(windows.get("url", "")).startswith("https://"):
        raise RuntimeError("The Windows Worker pin needs platform windows and an https address")
    links = {
        "windowsWorker": windows,
        # where the lab's own page sends a group that wants its own lab: this release's installer
        "labServer": {
            "installer": {"name": "install-lab.sh", "url": downloads.rstrip("/") + "/install-lab.sh"},
            "bundle": {
                "name": f"heteroes-lab-linux-{build_name}.tar.gz",
                "url": downloads.rstrip("/") + f"/heteroes-lab-linux-{build_name}.tar.gz",
            },
        },
    }
    members.append(("bundle/downloads.json", (json.dumps(links, indent=2) + "\n").encode(), 0o644))
    bundle = out / f"heteroes-lab-linux-{build_name}.tar.gz"
    tar_gz(bundle, members)
    python = server["platforms"]["linux"]["python"]
    values = {
        "BUILD": build_name,
        "BUNDLE_NAME": bundle.name,
        "BUNDLE_SHA256": sha(bundle),
        "PYTHON_URL": python["url"],
        "PYTHON_SHA256": python["sha256"],
        "DOWNLOADS": downloads.rstrip("/"),
    }
    script = (
        (ROOT / "scripts/install-lab.sh.in")
        .read_text()
        .replace("@SETUP_PATH@", (ROOT / "scripts/setup-path.sh").read_text().rstrip())
    )
    for key, value in values.items():
        if not re.fullmatch(r"[A-Za-z0-9_.:/%+-]+", value):
            raise ValueError("Unsafe value for " + key)
        script = script.replace("@" + key + "@", value)
    if re.search(r"@[A-Z0-9_]+@", script):
        raise RuntimeError("Unfilled placeholder in install-lab.sh")
    installer = out / "install-lab.sh"
    installer.write_text(script)
    installer.chmod(0o755)
    result = {"build": build_name, "downloads": values["DOWNLOADS"], "worker": receipt["build"], "files": {}}
    for path in (bundle, installer):
        result["files"][path.name] = {"sha256": sha(path), "sizeBytes": path.stat().st_size}
    (out / "lab-server.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--build", required=True)
    parser.add_argument("--web", type=Path, required=True, help="a built web UI (index.html, assets/)")
    parser.add_argument("--worker-cli", type=Path, required=True, help="the output of build-linux-worker.py")
    parser.add_argument("--out", type=Path, required=True, help="a new directory")
    parser.add_argument("--downloads", default="https://lab.heteroes.site/downloads")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.build):
        parser.error("Build must contain only letters, numbers, underscores and hyphens")
    print(json.dumps(build(args.out, args.build, args.web, args.worker_cli, args.downloads), indent=2))


if __name__ == "__main__":
    main()
