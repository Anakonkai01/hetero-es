"""heteroes-lab: the one-command Lab Server for Linux and WSL2 (install, setup, reconfiguration), with fakes for
cloudflared, pip and systemd; scripts/install-lab.sh runs for real against file:// downloads."""

import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from types import SimpleNamespace

import pytest

from backend import lab_server_cli as lab_cli
from backend.lab_server_cli import Lab, LabError

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_lab_server", ROOT / "scripts/build-lab-server.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def pinned(path, data):
    path.write_bytes(data)
    return {"name": path.name, "url": path.as_uri(), "sha256": hashlib.sha256(data).hexdigest(), "sizeBytes": len(data)}


def test_a_base_domain_gives_the_web_and_compute_hosts_and_bad_names_are_refused():
    assert lab_cli.domain_hosts("Example.com.") == ("lab.example.com", "compute.example.com")
    assert lab_cli.domain_hosts("lab.uni.edu.vn", "es", "es-compute") == (
        "es.lab.uni.edu.vn",
        "es-compute.lab.uni.edu.vn",
    )
    for domain, web, compute in [
        ("localhost", "lab", "compute"),
        ("exa mple.com", "lab", "compute"),
        ("example.com/x", "lab", "compute"),
        ("example.com", "lab", "lab"),
        ("example.com", "-lab", "compute"),
    ]:
        with pytest.raises(LabError):
            lab_cli.domain_hosts(domain, web, compute)


def test_the_coordinator_address_must_be_a_lan_or_tailscale_ipv4_with_the_default_port():
    assert lab_cli.private_compute_url("100.101.102.103") == "http://100.101.102.103:8765"
    assert lab_cli.private_compute_url("http://192.168.1.20:9000/") == "http://192.168.1.20:9000"
    for value in ("8.8.8.8", "gpu.example.com", "0.0.0.0", "100.101.102.103:80", "fd00::1"):
        with pytest.raises(LabError):
            lab_cli.private_compute_url(value)


def test_addresses_list_tailscale_first_then_lan_and_skip_loopback_public_link_local_and_container_bridges():
    shown = "\n".join(
        [
            "1: lo    inet 127.0.0.1/8 scope host lo",
            "2: enp3s0    inet 192.168.1.151/24 brd 192.168.1.255 scope global enp3s0",
            "3: tailscale0    inet 100.110.165.40/32 scope global tailscale0",
            "4: eth9    inet 8.8.4.4/24 scope global eth9",
            "5: eth8    inet 169.254.3.3/16 scope link eth8",
            "6: docker0    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0",
            "7: br-1a2b    inet 172.18.0.1/16 scope global br-1a2b",
        ]
    )
    found = lab_cli.addresses(lambda *a, **k: SimpleNamespace(stdout=shown, returncode=0))
    assert [row["address"] for row in found] == ["100.110.165.40", "192.168.1.151"]
    assert found[0]["tailscale"] and not found[1]["tailscale"]

    def no_iproute2(*args, **kwargs):
        raise FileNotFoundError("ip")

    assert lab_cli.addresses(no_iproute2) == []  # setup then asks for --address


def test_the_service_unit_runs_the_installed_local_lab_with_this_installations_paths(tmp_path):
    text = lab_cli.unit_text(
        tmp_path / "rt/python/bin/python3.12",
        tmp_path / "rt/scripts/local-lab.py",
        tmp_path / "private",
        tmp_path / "tools",
        tmp_path / "rt",
    )
    start = next(line for line in text.splitlines() if line.startswith("ExecStart="))
    assert " boot " in start and f'--private "{tmp_path / "private"}"' in start
    assert f'--caddy "{tmp_path / "tools/caddy"}"' in start and f'--downloads "{tmp_path / "downloads"}"' in start
    assert "ExecStop=-" in text and "Environment=CUDA_VISIBLE_DEVICES=" in text


def test_a_download_is_kept_only_with_its_pinned_size_and_sha256(tmp_path):
    good = pinned(tmp_path / "a.bin", b"abc")
    assert lab_cli.fetch(good, tmp_path / "out", say=lambda *_: None).read_bytes() == b"abc"
    with pytest.raises(LabError, match="CHECKSUM_MISMATCH"):
        lab_cli.fetch({**good, "name": "b.bin", "sha256": "0" * 64}, tmp_path / "out", say=lambda *_: None)
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["a.bin"]


class FakeCloudflared:
    """Records cloudflared calls; `create` writes a credentials file like the real one."""

    def __init__(self, existing=()):
        self.calls, self.existing = [], list(existing)

    def __call__(self, argv, **kwargs):
        if argv[:1] == ["systemctl"] or argv[:1] == ["loginctl"]:
            return SimpleNamespace(returncode=1, stdout="", stderr="")
        args = argv[argv.index("--origincert") + 2 :] if "--origincert" in argv else argv[1:]
        self.calls.append(args)
        if args[:1] == ["list"]:
            return SimpleNamespace(returncode=0, stdout=json.dumps(self.existing), stderr="")
        if args[:1] == ["create"]:
            credentials = Path(args[args.index("--credentials-file") + 1])
            credentials.write_text(json.dumps({"TunnelID": "11111111-2222-3333-4444-555555555555"}))
            return SimpleNamespace(returncode=0, stdout=json.dumps({"id": "11111111-2222-3333-4444-555555555555"}))
        return SimpleNamespace(returncode=0, stdout="", stderr="")


def configured_lab(tmp_path, run):
    lab = Lab(tmp_path / "home", say=lambda *_: None, run=run)
    lab.save_config(
        {
            "serverInstanceId": "abcdef0123456789",
            "apiUrl": "http://100.64.0.10:8002",
            "webEntryPort": 8090,
            "computeEntryPort": 8091,
            "publicAccess": "quick",
        }
    )
    (lab.private / "cloudflare").mkdir(parents=True)
    (lab.private / "cloudflare/cert.pem").write_text("zone certificate")
    return lab


def test_a_domain_creates_one_tunnel_routes_both_names_and_writes_the_named_configuration(tmp_path):
    fake = FakeCloudflared()
    lab = configured_lab(tmp_path, fake)
    config = lab.use_domain("example.com")
    assert [c[0] for c in fake.calls] == ["list", "create", "route", "route"]
    assert fake.calls[2][-1] == "lab.example.com" and fake.calls[3][-1] == "compute.example.com"
    named = Path(config["namedTunnelConfig"]).read_text()
    assert "hostname: lab.example.com\n    service: http://127.0.0.1:8090" in named
    assert "hostname: compute.example.com\n    service: http://127.0.0.1:8091" in named
    assert named.rstrip().endswith("service: http_status:404")
    assert config["publicWebUrl"] == "https://lab.example.com" and "publicAccess" not in config
    assert oct(Path(config["namedTunnelConfig"]).stat().st_mode & 0o777) == "0o600"
    fake.calls.clear()
    lab.save_config(config)
    lab.use_domain("example.org", overwrite=True)  # same tunnel, new names: nothing is created twice
    assert [c[0] for c in fake.calls] == ["route", "route"] and "--overwrite-dns" in fake.calls[0]


def test_a_tunnel_of_this_lab_whose_credentials_are_lost_is_reported_not_duplicated(tmp_path):
    fake = FakeCloudflared(existing=[{"id": "x", "name": "heteroes-lab-abcdef01"}])
    lab = configured_lab(tmp_path, fake)
    with pytest.raises(LabError, match="already exists"):
        lab.use_domain("example.com")
    assert [c[0] for c in fake.calls] == ["list"]


def test_a_reconfiguration_stops_and_starts_only_a_running_lab(tmp_path, monkeypatch):
    lab = configured_lab(tmp_path, FakeCloudflared())
    actions = []
    monkeypatch.setattr(lab, "local_lab", lambda action, check=True: actions.append(action))
    monkeypatch.setattr(lab, "start", lambda: actions.append("start"))
    monkeypatch.setattr(lab, "services_alive", lambda: False)
    lab.reconfigure(lambda c: {**c, "privateComputeUrl": "http://100.64.0.20:8765"})
    assert actions == [] and lab.config()["privateComputeUrl"] == "http://100.64.0.20:8765"
    monkeypatch.setattr(lab, "services_alive", lambda: True)
    lab.reconfigure(lambda c: {**c, "publicAccess": "none"})
    assert actions == ["stop", "start"] and lab.config()["publicAccess"] == "none"


def test_connect_prints_the_coordinator_command_with_the_labs_coordinator_address_then_the_worker_command():
    config = {
        "apiUrl": "http://172.17.0.2:8002",
        "serverHost": "172.17.0.2",
        "publicWebUrl": "https://quiet-river.trycloudflare.com",
        "privateComputeUrl": "http://172.17.0.2:8765",
    }
    text = lab_cli.connect_text(config)
    assert "one device" in text and "owner" in text and "GPU machines" in text
    downloads = "https://quiet-river.trycloudflare.com/downloads"
    coordinator = (
        f"curl -fsSL '{downloads}/install-worker.sh' | HETEROES_DOWNLOADS='{downloads}'"
        " HETEROES_COORDINATOR_HOST=172.17.0.2 bash"
    )
    worker = f"curl -fsSL '{downloads}/install-worker.sh' | HETEROES_DOWNLOADS='{downloads}' bash"
    assert coordinator in text and worker in text and text.index(coordinator) < text.index(worker)
    assert "this machine at 172.17.0.2" in text
    elsewhere = lab_cli.connect_text({**config, "publicWebUrl": None, "privateComputeUrl": "http://100.70.0.9:8765"})
    assert "HETEROES_COORDINATOR_HOST=100.70.0.9" in elsewhere and "the machine at 100.70.0.9" in elsewhere
    assert "http://172.17.0.2:8002/downloads/install-worker.sh" in elsewhere


def test_config_private_and_quick_drop_the_named_tunnel_settings(tmp_path, monkeypatch):
    lab = configured_lab(tmp_path, FakeCloudflared())
    lab.save_config(lab.use_domain("example.com"))
    monkeypatch.setattr(lab_cli, "Lab", lambda: lab)
    monkeypatch.setattr(lab, "services_alive", lambda: False)
    assert lab_cli.main(["config", "private"]) == 0
    config = lab.config()
    assert config["publicAccess"] == "none"
    assert not {"namedTunnelConfig", "publicWebUrl", "publicComputeUrl", "publicDomain"} & set(config)
    assert lab_cli.main(["config", "coordinator", "8.8.8.8"]) == 1  # refused, nothing changed
    assert "privateComputeUrl" not in lab.config()


# --- the one-line installer, run for real -----------------------------------------------------------------------


def tar_gz(path, members):
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as archive:
            for name, data, mode in members:
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(data), mode
                archive.addfile(info, io.BytesIO(data))


@pytest.fixture
def release(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    # a fake Python: pip is a no-op, everything else is this interpreter with the runtime on its path
    fake_python = f'#!/bin/sh\n[ "$1 $2" = "-m pip" ] && exit 0\nexec {sys.executable} "$@"\n'.encode()
    tar_gz(source / "python.tar.gz", [("python/bin/python3.12", fake_python, 0o755)])
    caddy = b"#!/bin/sh\necho caddy\n"
    tar_gz(source / "caddy.tar.gz", [("caddy", caddy, 0o755)])
    tools = tmp_path / "lab-tools.json"
    tools.write_text(
        json.dumps(
            {
                "caddy": {
                    **pinned(source / "caddy.tar.gz", (source / "caddy.tar.gz").read_bytes()),
                    "member": "caddy",
                    "binarySha256": hashlib.sha256(caddy).hexdigest(),
                },
                "cloudflared": pinned(source / "cloudflared", b"#!/bin/sh\necho cloudflared\n"),
            }
        )
    )
    resources = tmp_path / "server-resources"
    resources.mkdir()
    (resources / "requirements-linux.txt").write_text("fastapi==0 --hash=sha256:00\n")
    wheel = pinned(source / "x-1-py3-none-any.whl", b"wheel")
    profile = {
        "version": 1,
        "profile": "server-cpu-v1",
        "platforms": {
            "linux": {
                "python": pinned(source / "python.tar.gz", (source / "python.tar.gz").read_bytes()),
                "wheels": [wheel],
                "lockFile": "requirements-linux.txt",
            }
        },
        "runtimeSha256": "unused",
    }
    (resources / "profile.json").write_text(json.dumps(profile))
    worker = tmp_path / "worker-cli"
    worker.mkdir()
    (worker / "install-worker.sh").write_text("#!/bin/sh\n")
    (worker / "heteroes-worker-linux-w1.tar.gz").write_bytes(b"worker bundle")
    (worker / "linux-worker.json").write_text(
        json.dumps(
            {
                "build": "w1",
                "files": {
                    name: {"sha256": hashlib.sha256((worker / name).read_bytes()).hexdigest(), "sizeBytes": 1}
                    for name in ("install-worker.sh", "heteroes-worker-linux-w1.tar.gz")
                },
            }
        )
    )
    web = tmp_path / "web"
    (web / "assets").mkdir(parents=True)
    (web / "index.html").write_text("<title>HeteroES</title>")
    out = tmp_path / "out"
    builder.build(out, "t1", web, worker, "https://lab.invalid/downloads", resources=resources, tools=tools)
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path / "user"),
        "HETEROES_LAB_HOME": str(tmp_path / "user/lab"),
        "HETEROES_BIN_DIR": str(tmp_path / "user/bin"),
        "HETEROES_LAB_BUNDLE": str(out / "heteroes-lab-linux-t1.tar.gz"),
    }
    return out, env


def test_the_installer_puts_the_runtime_tools_command_and_the_labs_own_worker_installer_in_place(release):
    out, env = release
    installed = subprocess.run(["bash", out / "install-lab.sh"], env=env, capture_output=True, text=True)
    assert installed.returncode == 0, installed.stderr
    home = Path(env["HETEROES_LAB_HOME"])
    [runtime] = list((home / "runtimes").iterdir())
    assert (runtime / "backend/lab_server_cli.py").is_file() and (runtime / "scripts/local-lab.py").is_file()
    assert (runtime / "web/index.html").is_file()
    import zipfile

    notebooks = runtime / "web/notebooks"
    assert (notebooks / "researcher.ipynb").read_bytes() == (ROOT / "runtime/notebooks/researcher.ipynb").read_bytes()
    catalog = json.loads((notebooks / "catalog.json").read_text())
    assert len(catalog) == 17
    with zipfile.ZipFile(notebooks / "heteroes-notebooks.zip") as archive:
        assert set(archive.namelist()) == {entry["file"] for entry in catalog}
        for entry in catalog:
            name = entry["file"]
            assert (
                archive.read(name)
                == (notebooks / name).read_bytes()
                == (ROOT / "runtime/notebooks" / name).read_bytes()
            )
    with zipfile.ZipFile(notebooks / "heteroes-0.0.1-py3-none-any.whl") as wheel:
        assert wheel.read("heteroes/sdk_lab.py") == (ROOT / "runtime/src/heteroes/sdk_lab.py").read_bytes()
    assert "export PATH=" in installed.stdout and not (Path(env["HOME"]) / ".bashrc").exists()
    assert os.access(home / "tools/caddy", os.X_OK) and os.access(home / "tools/cloudflared", os.X_OK)
    manifest = json.loads((home / "downloads/manifest.json").read_text())
    assert manifest["linuxWorker"]["bundle"]["name"] == "heteroes-worker-linux-w1.tar.gz"
    # the Windows app is linked where it is published, with its pinned SHA-256; the page also offers this lab's installer
    pin = json.loads((ROOT / "deploy/windows-worker.json").read_text())
    assert manifest["installers"] == [pin] and pin["url"].startswith("https://github.com/")
    assert manifest["labServer"]["installer"]["url"] == "https://lab.invalid/downloads/install-lab.sh"
    assert (home / "downloads/heteroes-worker-linux-w1.tar.gz").read_bytes() == b"worker bundle"
    assert not (home / "downloads-cache/wheels").exists()  # wheel files are removed once installed
    doctor = subprocess.run(
        [Path(env["HETEROES_BIN_DIR"]) / "heteroes-lab", "doctor"], env=env, capture_output=True, text=True
    )
    assert "installed    yes" in doctor.stdout and "not set up" in doctor.stdout
    again = subprocess.run(["bash", out / "install-lab.sh"], env=env, capture_output=True, text=True)
    assert again.returncode == 0, again.stderr  # a second run changes nothing


def test_a_bundle_that_does_not_match_the_pinned_checksum_installs_nothing(release, tmp_path):
    out, env = release
    tampered = tmp_path / "tampered.tar.gz"
    tampered.write_bytes(Path(env["HETEROES_LAB_BUNDLE"]).read_bytes() + b"x")
    result = subprocess.run(
        ["bash", out / "install-lab.sh"],
        env={**env, "HETEROES_LAB_BUNDLE": str(tampered)},
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0 and "checksum mismatch" in result.stderr
    assert not (Path(env["HETEROES_LAB_HOME"]) / "bundle").exists()
    assert not (Path(env["HETEROES_BIN_DIR"]) / "heteroes-lab").exists()


def test_the_builder_refuses_a_worker_build_that_differs_from_its_receipt(release, tmp_path):
    (tmp_path / "worker-cli/install-worker.sh").write_text("#!/bin/sh\necho changed\n")
    with pytest.raises(RuntimeError, match="differs"):
        builder.build(
            tmp_path / "out2",
            "t2",
            tmp_path / "web",
            tmp_path / "worker-cli",
            "https://lab.invalid/downloads",
            resources=tmp_path / "server-resources",
            tools=tmp_path / "lab-tools.json",
        )
    assert not (tmp_path / "out2").exists()


def test_setup_can_use_two_custom_subdomains_without_a_second_config_command(monkeypatch):
    args = SimpleNamespace(domain="example.com", web_host="team", compute_host="gpu", yes=True)
    assert lab_cli.setup_domain(args) == ("example.com", "team", "gpu")
    args.web_host = args.compute_host = None
    assert lab_cli.setup_domain(args) == ("example.com", "lab", "compute")
    args.yes = False
    monkeypatch.setattr(lab_cli, "ask", lambda prompt, default: {"lab": "web", "compute": "pool"}[default])
    assert lab_cli.setup_domain(args) == ("example.com", "web", "pool")
