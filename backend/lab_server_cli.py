"""Headless Lab Server for Linux and WSL2: one command installs it, one command sets it up.

    curl -fsSL https://lab.heteroes.site/downloads/install-lab.sh | bash     # installs, then runs `setup`

    heteroes-lab setup                       address, administrator, storage, coordinator, public access, service, start
    heteroes-lab connect                     the commands for the coordinator and the workers
    heteroes-lab status | start | stop | restart | logs [-f] | doctor
    heteroes-lab config                      show the current settings
    heteroes-lab config domain example.com   lab.example.com + compute.example.com through your Cloudflare account
    heteroes-lab config quick | private      a random trycloudflare.com address, or the LAN/Tailscale address only
    heteroes-lab config coordinator 100.101.102.103[:8765]    the GPU machine the compute address forwards to
    heteroes-lab install                     the step install-lab.sh runs: pinned packages, Caddy and cloudflared

Everything lives in HETEROES_LAB_HOME (default ~/.local/share/heteroes-labserver); its `private/` folder holds the
configuration, database, signing key and Cloudflare credentials (0700). The administrator password goes to the
bootstrap on stdin and only its Argon2 hash is stored. Large transfers (whole weights, recovery points) keep using the
private LAN/Tailscale route, exactly as in the workstation lab: a public address carries the web, the API and the small
coordinator traffic only.

Only the standard library is imported at module level: `install` runs before the pinned packages are in place.
"""

import argparse
import getpass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
from types import SimpleNamespace
import urllib.error
import urllib.request

UNIT = "heteroes-labserver.service"
USER_AGENT = "heteroes-lab/1"  # Cloudflare refuses urllib's own signature on named hosts (error 1010)
DEFAULT_PORT = 8002
COORDINATOR_PORT = 8765
ENTRY_PORTS = (8080, 8081)
DOWNLOAD_ATTEMPTS = 5
RUNTIME = Path(__file__).resolve().parents[1]  # the extracted runtime: backend/, heteroes/, web/, scripts/, python/


class LabError(RuntimeError):
    """An error with a plain explanation for the operator (shown without a traceback)."""


def home():
    return Path(os.environ.get("HETEROES_LAB_HOME") or Path.home() / ".local/share/heteroes-labserver")


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text()) if path.is_file() else default


def write_private(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w") as stream:
        os.chmod(temporary, 0o600)
        stream.write(json.dumps(value, indent=2) + "\n")
    os.replace(temporary, path)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(item, directory, say=print, opener=urllib.request.urlopen):
    """Download a pinned file {name, url, sha256, sizeBytes} once; keep it only when its SHA-256 matches."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = directory / item["name"]
    if target.is_file() and target.stat().st_size == item["sizeBytes"] and sha256_file(target) == item["sha256"]:
        return target
    part = target.with_name(target.name + ".part")
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            request = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
            say(f"downloading {item['name']} ({item['sizeBytes'] / 1e6:.1f} MB)")
            with opener(request, timeout=60) as response, open(part, "wb") as out:
                shutil.copyfileobj(response, out, 1 << 20)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as error:
            if attempt == DOWNLOAD_ATTEMPTS:
                part.unlink(missing_ok=True)
                raise LabError(f"Could not download {item['name']} ({error}); check the network and run it again")
            time.sleep(2 * attempt)
    if part.stat().st_size != item["sizeBytes"] or sha256_file(part) != item["sha256"]:
        part.unlink()
        raise LabError(f"CHECKSUM_MISMATCH: {item['name']} is not the pinned file")
    os.replace(part, target)
    return target


def free_port(host, start, taken=()):
    for port in range(start, start + 200):
        if port in taken:
            continue
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
            except OSError:
                continue
        return port
    raise LabError(f"No free port near {start} on {host}")


def addresses(run=subprocess.run):
    """This machine's IPv4 addresses a LAN or Tailscale peer can reach: Tailscale (100.64.0.0/10) first, then LAN."""
    try:
        shown = run(["ip", "-4", "-o", "addr", "show"], capture_output=True, text=True)
    except FileNotFoundError:  # container images often lack iproute2: give the address with --address
        return []
    found = []
    for line in shown.stdout.splitlines():
        match = re.search(r"^\d+:\s+(\S+)\s+inet\s+([0-9.]+)/", line)
        if not match:
            continue
        name, value = match.groups()
        if name.startswith(VIRTUAL_INTERFACES):
            continue  # container and VM bridges: never reachable from another machine
        address = ipaddress.ip_address(value)
        if address.is_loopback or address.is_link_local or not address.is_private and address not in TAILNET:
            continue
        found.append({"address": value, "interface": name, "tailscale": address in TAILNET})
    return sorted(found, key=lambda row: (not row["tailscale"], row["address"]))


TAILNET = ipaddress.ip_network("100.64.0.0/10")
VIRTUAL_INTERFACES = ("docker", "br-", "veth", "virbr", "lxc", "lxd", "podman", "cni", "flannel")


def wsl_version(release=None, dxg=Path("/dev/dxg")):
    release = platform.release() if release is None else release
    if "microsoft" not in release.lower():
        return None
    return 2 if dxg.exists() or "wsl2" in release.lower() else 1


def domain_hosts(domain, web="lab", compute="compute"):
    """(web host, compute host) under a base domain the operator manages on Cloudflare."""
    domain = domain.strip().lower().rstrip(".")
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if not re.fullmatch(rf"(?:{label}\.)+[a-z]{{2,63}}", domain):
        raise LabError(f"{domain!r} is not a domain name such as example.com")
    for value in (web, compute):
        if not re.fullmatch(label, value):
            raise LabError(f"{value!r} is not a host label such as lab")
    if web == compute:
        raise LabError("The web and compute names must differ")
    return f"{web}.{domain}", f"{compute}.{domain}"


def private_compute_url(value):
    """http://<private IPv4>:<port> of the coordinator machine, from '100.1.2.3' or '100.1.2.3:8765'."""
    host, _, port = value.strip().removeprefix("http://").rstrip("/").partition(":")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        raise LabError(f"{value!r}: give the coordinator machine's LAN or Tailscale IPv4 address") from None
    if address.version != 4 or not (address.is_private or address in TAILNET) or address.is_unspecified:
        raise LabError(f"{value!r}: the coordinator address must be a LAN or Tailscale address")
    port = int(port) if port else COORDINATOR_PORT
    if not 1024 <= port <= 65535:
        raise LabError("The coordinator port must be between 1024 and 65535")
    return f"http://{address}:{port}"


def unit_text(python, script, private, tools, runtime):
    def quoted(value):
        return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'

    common = (
        f"{quoted(python)} -I {quoted(script)} %s --private {quoted(private)} --python {quoted(python)} "
        f"--caddy {quoted(tools / 'caddy')} --cloudflared {quoted(tools / 'cloudflared')} "
        f"--web {quoted(runtime / 'web')} --downloads {quoted(private.parent / 'downloads')}"
    )
    return f"""[Unit]
Description=HeteroES Lab Server (web, API, public entry and Cloudflare tunnel)
Wants=network-online.target
After=network-online.target
StartLimitIntervalSec=0

[Service]
Type=oneshot
RemainAfterExit=yes
Environment=CUDA_VISIBLE_DEVICES=
# `boot` starts what is not running and leaves the queue held when a run was live at shutdown
ExecStart={common % "boot"}
ExecStop=-{common % "stop"}
Restart=on-failure
RestartSec=30
TimeoutStartSec=180
TimeoutStopSec=120

[Install]
WantedBy=default.target
"""


class Lab:
    def __init__(self, root=None, say=print, run=subprocess.run):
        self.root = Path(root or home())
        self.say, self.run = say, run

    # --- layout ---------------------------------------------------------------------------------------------------
    @property
    def bundle(self):
        return self.root / "bundle"

    @property
    def private(self):
        return self.root / "private"

    @property
    def tools(self):
        return self.root / "tools"

    def profile(self):
        profile = read_json(self.bundle / "profile.json")
        if not profile:
            raise LabError("The lab bundle is missing: run install-lab.sh again")
        return profile

    def runtime(self):
        return self.root / "runtimes" / self.profile()["runtimeSha256"][:12]

    def python(self):
        return self.runtime() / "python/bin/python3.12"

    def config(self):
        return read_json(self.private / "config.json")

    def installed(self):
        ready = read_json(self.runtime() / "READY.json", {})
        lock = self.bundle / self.profile()["platforms"]["linux"]["lockFile"]
        return (
            ready.get("lockSha256") == sha256_file(lock)
            and (self.tools / "caddy").is_file()
            and (self.tools / "cloudflared").is_file()
        )

    # --- install ----------------------------------------------------------------------------------------------------
    def install(self):
        profile = self.profile()
        runtime = self.runtime()
        if sha256_file(self.bundle / "runtime.tar.gz") != profile["runtimeSha256"]:
            raise LabError("RUNTIME_CHECKSUM_MISMATCH: the bundle's runtime is not the pinned one")
        selected = profile["platforms"]["linux"]
        lock = self.bundle / selected["lockFile"]
        if read_json(runtime / "READY.json", {}).get("lockSha256") != sha256_file(lock):
            wheels = self.root / "downloads-cache/wheels"
            for wheel in selected["wheels"]:
                fetch(wheel, wheels, self.say)
            self.say("installing pinned packages")
            self.run(
                [
                    str(self.python()),
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    "--no-index",
                    "--no-deps",
                    "--find-links",
                    str(wheels),
                    "--require-hashes",
                    "-r",
                    str(lock),
                ],
                check=True,
                env={**os.environ, "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"},
            )
            write_private(runtime / "READY.json", {"lockSha256": sha256_file(lock), "profile": profile["profile"]})
            shutil.rmtree(wheels, ignore_errors=True)
        self.install_tools()
        self.publish_worker()
        self.say("installed")

    def install_tools(self):
        pins = read_json(self.bundle / "lab-tools.json")
        cache = self.root / "downloads-cache"
        self.tools.mkdir(parents=True, exist_ok=True, mode=0o700)
        caddy, cloudflared = pins["caddy"], pins["cloudflared"]
        target = self.tools / "caddy"
        if not target.is_file() or sha256_file(target) != caddy["binarySha256"]:
            archive = fetch(caddy, cache, self.say)
            with tarfile.open(archive) as bundle:
                member = bundle.getmember(caddy["member"])
                if not member.isfile():
                    raise LabError("The Caddy archive does not hold the pinned binary")
                data = bundle.extractfile(member).read()
            if hashlib.sha256(data).hexdigest() != caddy["binarySha256"]:
                raise LabError("CHECKSUM_MISMATCH: the Caddy binary is not the pinned one")
            self._executable(target, data)
        target = self.tools / "cloudflared"
        if not target.is_file() or sha256_file(target) != cloudflared["sha256"]:
            self._executable(target, fetch(cloudflared, cache, self.say).read_bytes())
        shutil.rmtree(cache, ignore_errors=True)

    @staticmethod
    def _executable(target, data):
        temporary = target.with_name(target.name + ".new")
        temporary.write_bytes(data)
        temporary.chmod(0o755)
        os.replace(temporary, target)

    def publish_worker(self):
        """Serve this bundle's Linux/WSL2 Worker installer from the lab's own /downloads (the web page adds
        HETEROES_DOWNLOADS=<this lab>, so workers fetch the bundle and pair with this lab)."""
        source = self.bundle / "worker"
        receipt = read_json(source / "linux-worker.json")
        downloads = self.root / "downloads"
        downloads.mkdir(parents=True, exist_ok=True, mode=0o755)
        names = {"installer": "install-worker.sh"}
        names["bundle"] = next(name for name in receipt["files"] if name.endswith(".tar.gz"))
        entries = {}
        for key, name in names.items():
            meta = receipt["files"][name]
            if sha256_file(source / name) != meta["sha256"]:
                raise LabError(f"CHECKSUM_MISMATCH: {name} in the lab bundle")
            shutil.copyfile(source / name, downloads / name)
            entries[key] = {"name": name, "url": "/downloads/" + name, **meta}
        links = read_json(self.bundle / "downloads.json", {})
        manifest = {
            "version": "0.1.0",
            "build": receipt["build"],
            # the Windows Worker app is published once, on GitHub Releases; this lab links to it (address and SHA-256)
            "installers": [links["windowsWorker"]] if links.get("windowsWorker") else [],
            "linuxWorker": entries,
        }
        if links.get("labServer"):
            manifest["labServer"] = links["labServer"]  # so another group can host its own lab from this page too
        (downloads / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # --- the deployed services --------------------------------------------------------------------------------------
    def local_lab(self, action, check=True):
        """scripts/local-lab.py, the same manager the workstation lab runs, with this installation's paths."""
        argv = [
            str(self.python()),
            "-I",
            str(self.runtime() / "scripts/local-lab.py"),
            action,
            "--private",
            str(self.private),
            "--python",
            str(self.python()),
            "--caddy",
            str(self.tools / "caddy"),
            "--cloudflared",
            str(self.tools / "cloudflared"),
            "--web",
            str(self.runtime() / "web"),
            "--downloads",
            str(self.root / "downloads"),
        ]
        done = self.run(argv, capture_output=True, text=True, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""})
        if check and done.returncode:
            raise LabError((done.stderr or done.stdout).strip() or f"local-lab {action} failed")
        return done

    def save_config(self, config):
        write_private(self.private / "config.json", config)

    def initialize(self, values):
        """The bootstrap of the packaged Lab Server: database, signing key and the first administrator."""
        done = self.run(
            [str(self.python()), "-s", "-m", "backend.server", "--initialize", "--private", str(self.private)],
            input=json.dumps(values),
            capture_output=True,
            text=True,
            cwd=self.runtime(),
            env={**os.environ, "CUDA_VISIBLE_DEVICES": "", "PYTHONPATH": str(self.runtime())},
        )
        if done.returncode:
            raise LabError("The lab could not be created: " + (done.stderr.strip().splitlines() or ["?"])[-1])

    # --- Cloudflare -------------------------------------------------------------------------------------------------
    def cloudflared(self, *args, check=True, interactive=False):
        cert = self.private / "cloudflare/cert.pem"
        argv = [str(self.tools / "cloudflared"), "--no-autoupdate", "tunnel", "--origincert", str(cert), *args]
        if interactive:
            return self.run(argv, check=check)
        done = self.run(argv, capture_output=True, text=True)
        if check and done.returncode:
            detail = (done.stderr or done.stdout).strip().splitlines()
            raise LabError("cloudflared: " + (detail[-1] if detail else "failed"))
        return done

    def cloudflare_login(self, ask):
        """A certificate for one Cloudflare zone, kept in private/cloudflare. `cloudflared tunnel login` prints a link
        to open in any browser; it writes ~/.cloudflared/cert.pem, so it runs with HOME pointing at a private folder."""
        cert = self.private / "cloudflare/cert.pem"
        if cert.is_file():
            return cert
        cert.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        existing = Path.home() / ".cloudflared/cert.pem"
        if existing.is_file() and ask(f"Use the Cloudflare login already in {existing}? [Y/n] ", "y").lower() != "n":
            shutil.copyfile(existing, cert)
            cert.chmod(0o600)
            return cert
        login_home = self.private / "cloudflare/login-home"
        login_home.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.say("Open the link cloudflared prints, sign in to Cloudflare and choose the domain for this lab.")
        self.run(
            [str(self.tools / "cloudflared"), "--no-autoupdate", "tunnel", "login"],
            env={**os.environ, "HOME": str(login_home)},
            check=False,
        )
        made = login_home / ".cloudflared/cert.pem"
        if not made.is_file():
            raise LabError("Cloudflare login did not finish; run `heteroes-lab config domain <domain>` again")
        os.replace(made, cert)
        cert.chmod(0o600)
        shutil.rmtree(login_home, ignore_errors=True)
        return cert

    def use_domain(self, domain, web="lab", compute="compute", overwrite=False, ask=None):
        """A named tunnel with lab.<domain> and compute.<domain>, created in the operator's Cloudflare account."""
        web_host, compute_host = domain_hosts(domain, web, compute)
        config = self.config()
        self.cloudflare_login(ask or (lambda prompt, default: default))
        credentials = self.private / "cloudflare/tunnel.json"
        tunnel = (read_json(credentials) or {}).get("TunnelID")
        if not tunnel:
            name = "heteroes-lab-" + config["serverInstanceId"][:8]
            listed = json.loads(self.cloudflared("list", "--output", "json", "--name", name).stdout or "[]")
            if listed:
                raise LabError(
                    f"A tunnel named {name} already exists in this Cloudflare account but its credentials are not "
                    f"here; delete it (cloudflared tunnel delete {name}) or restore {credentials}"
                )
            created = self.cloudflared("create", "--output", "json", "--credentials-file", str(credentials), name)
            tunnel = json.loads(created.stdout)["id"]
            credentials.chmod(0o600)
        for host in (web_host, compute_host):
            self.say(f"pointing {host} at this lab")
            self.cloudflared("route", "dns", *(["--overwrite-dns"] if overwrite else []), tunnel, host)
        named = self.private / "cloudflare/named-config.yml"
        named.write_text(
            f"tunnel: {tunnel}\ncredentials-file: {credentials}\ningress:\n"
            f"  - hostname: {web_host}\n    service: http://127.0.0.1:{config.get('webEntryPort', ENTRY_PORTS[0])}\n"
            f"  - hostname: {compute_host}\n    service: http://127.0.0.1:{config.get('computeEntryPort', ENTRY_PORTS[1])}\n"
            "  - service: http_status:404\n"
        )
        named.chmod(0o600)
        config.pop("publicAccess", None)
        config.update(
            namedTunnelConfig=str(named),
            publicWebUrl=f"https://{web_host}",
            publicComputeUrl=f"https://{compute_host}",
            publicDomain=domain,
        )
        return config

    # --- reconfiguration --------------------------------------------------------------------------------------------
    def reconfigure(self, change):
        """Stop, change the private configuration, start again: refused by local-lab while a run is executing."""
        running = self.services_alive()
        if running:
            self.local_lab("stop")
        config = change(self.config())
        self.save_config(config)
        if running:
            self.start()
        return config

    def services_alive(self):
        if not self.config():
            return False
        done = self.local_lab("status", check=False)
        try:
            return any(row["alive"] for row in json.loads(done.stdout)["services"].values())
        except (ValueError, KeyError):
            return False

    def start(self):
        done = self.local_lab("start")
        try:
            shown = json.loads(done.stdout)
        except ValueError:
            shown = {}
        url = shown.get("webUrl") or self.config().get("apiUrl")
        self.say(f"lab running at {url}")
        return shown

    def health(self, url, opener=urllib.request.urlopen):
        request = urllib.request.Request(url.rstrip("/") + "/api/v1/health", headers={"User-Agent": USER_AGENT})
        with opener(request, timeout=15) as response:
            return json.loads(response.read())

    def install_service(self):
        unit = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd/user" / UNIT
        try:
            available = self.run(["systemctl", "--user", "show-environment"], capture_output=True).returncode == 0
        except FileNotFoundError:
            available = False
        if not available:
            self.say("no systemd user session: after a reboot run `heteroes-lab start`")
            return False
        unit.parent.mkdir(parents=True, exist_ok=True)
        unit.write_text(
            unit_text(self.python(), self.runtime() / "scripts/local-lab.py", self.private, self.tools, self.runtime())
        )
        self.run(["systemctl", "--user", "daemon-reload"], check=True)
        self.run(["systemctl", "--user", "enable", UNIT], check=True, capture_output=True)
        linger = self.run(
            ["loginctl", "show-user", getpass.getuser(), "-p", "Linger", "--value"], capture_output=True, text=True
        )
        if linger.stdout.strip() != "yes":
            self.say(
                f"to start the lab at boot before anyone logs in, run once: sudo loginctl enable-linger {getpass.getuser()}"
            )
        return True

    # --- doctor -----------------------------------------------------------------------------------------------------
    def doctor(self, opener=urllib.request.urlopen):
        rows = []

        def row(level, check, detail, fix=""):
            rows.append({"level": level, "check": check, "detail": detail, "fix": fix})

        machine = f"{platform.system()} {platform.machine()}"
        row(
            "ok" if machine == "Linux x86_64" else "fail",
            "system",
            machine + (" (WSL2)" if wsl_version() == 2 else ""),
            "" if machine == "Linux x86_64" else "The Lab Server runs on Linux x86_64 or WSL2.",
        )
        try:
            installed = self.installed()
        except LabError:
            installed = False
        row("ok" if installed else "fail", "installed", "yes" if installed else "no", "Run install-lab.sh again.")
        config = self.config() if installed else None
        if not config:
            row("warn", "setup", "not set up", "Run `heteroes-lab setup`.")
            return rows
        own = {row["address"] for row in addresses(self.run)}
        host = config.get("serverHost")
        row(
            "ok" if host in own else "fail",
            "address",
            f"{config.get('apiUrl')} (LAN/Tailscale)",
            "" if host in own else f"{host} is no longer on this machine: reconnect Tailscale or the LAN.",
        )
        row("ok", "coordinator", config.get("privateComputeUrl", "not set"))
        public = config.get("publicWebUrl")
        mode = (
            "private only"
            if config.get("publicAccess") == "none"
            else f"domain {config.get('publicDomain')}"
            if config.get("namedTunnelConfig")
            else "Quick Tunnel"
        )
        row("ok", "access", mode)
        alive = self.services_alive()
        row("ok" if alive else "warn", "services", "running" if alive else "stopped", "Run `heteroes-lab start`.")
        if alive:
            for name, url in (("private web", config.get("apiUrl")), ("public web", public)):
                if not url:
                    continue
                try:
                    health = self.health(url, opener)
                    good = health.get("serverInstanceId") == config.get("serverInstanceId")
                    row("ok" if good else "fail", name, url, "" if good else "Another server answers this address.")
                except (OSError, ValueError) as error:
                    row("fail", name, f"{url}: {error}", "Check `heteroes-lab logs`.")
        return rows


# --- interactive setup ------------------------------------------------------------------------------------------------
def ask(prompt, default=""):
    shown = f"{prompt}" + (f" [{default}] " if default and not prompt.rstrip().endswith("]") else " ")
    answer = input(shown).strip()
    return answer or default


def choose(title, options, default=1):
    print(title)
    for number, (label, _) in enumerate(options, 1):
        print(f"  {number}. {label}")
    while True:
        answer = ask("Choose", str(default))
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1][1]
        print(f"  type a number from 1 to {len(options)}")


def read_password(stdin=False):
    if stdin:
        return sys.stdin.readline().rstrip("\n")
    while True:
        first = getpass.getpass("Administrator password (8 characters or more): ")
        if len(first) < 8:
            print("  too short")
            continue
        if getpass.getpass("Again: ") == first:
            return first
        print("  the two passwords differ")


def setup_domain(args):
    domain = args.domain or ask("Your domain on Cloudflare (for example example.com)")
    web = args.web_host or ("lab" if args.yes else ask(f"Web subdomain under {domain}", "lab"))
    compute = args.compute_host or ("compute" if args.yes else ask(f"Compute subdomain under {domain}", "compute"))
    domain_hosts(domain, web, compute)
    return domain, web, compute


def setup(lab, args):
    if not lab.installed():
        raise LabError("The lab is not installed: run install-lab.sh")
    if wsl_version() == 1:
        lab.say("note: WSL 1 works for a CPU lab, but WSL2 is recommended (systemd, and the same network as Windows)")
    config = lab.config()
    if not config:
        found = addresses(lab.run)
        if args.address:
            address = args.address
        elif not found:
            raise LabError(
                "No LAN or Tailscale address found on this machine: connect to the network or Tailscale first, "
                "or give it with `heteroes-lab setup --address <IPv4>`"
            )
        elif args.yes or len(found) == 1:
            address = found[0]["address"]
        else:
            address = choose(
                "Which address should workers and the coordinator use to reach this lab?",
                [
                    (
                        f"{row['address']} ({'Tailscale' if row['tailscale'] else 'LAN'}, {row['interface']})",
                        row["address"],
                    )
                    for row in found
                ],
            )
        port = args.port or free_port(address, DEFAULT_PORT)
        username = args.admin or ("admin" if args.yes else ask("Administrator username", "admin"))
        password = read_password(args.password_stdin)
        storage = Path(
            args.storage
            or (
                str(lab.root / "storage")
                if args.yes
                else ask("Folder for checkpoints and datasets", str(lab.root / "storage"))
            )
        ).expanduser()
        storage.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            uuid = lab.run(["findmnt", "-n", "-o", "UUID", "-T", str(storage)], capture_output=True, text=True)
        except FileNotFoundError:  # no util-linux: storage is not tied to a volume
            uuid = SimpleNamespace(returncode=1, stdout="")
        lab.say(f"creating the lab on {address}:{port}")
        lab.initialize(
            {
                "username": username,
                "password": password,
                "host": address,
                "port": port,
                "storageDirectory": str(storage.resolve()),
                **({"storageVolumeUUID": uuid.stdout.strip()} if uuid.returncode == 0 and uuid.stdout.strip() else {}),
            }
        )
        config = lab.config()
        web_port = free_port("127.0.0.1", ENTRY_PORTS[0])
        config.update(
            bulkApiUrl=config["apiUrl"],
            webEntryPort=web_port,
            computeEntryPort=free_port("127.0.0.1", ENTRY_PORTS[1], taken={web_port}),
            publicDownloads=True,  # the Worker installer and its small bundle; weights never go through /downloads
        )
        lab.save_config(config)
    if not config.get("privateComputeUrl"):
        default = f"{config['serverHost']}:{COORDINATOR_PORT}"
        value = args.coordinator or (
            default
            if args.yes
            else ask(
                "LAN/Tailscale address of the GPU machine that will coordinate runs (this machine if it has the GPU)",
                default,
            )
        )
        config["privateComputeUrl"] = private_compute_url(value)
        lab.save_config(config)
    if "namedTunnelConfig" not in config and "publicAccess" not in config and not config.get("publicDomain"):
        access = args.access or (
            "private"
            if args.yes
            else choose(
                "How should people outside your network reach the lab?",
                [
                    ("Through my own domain on Cloudflare (lab.<domain>, fixed address, recommended)", "domain"),
                    ("A temporary trycloudflare.com address (changes at every restart; for trying out)", "quick"),
                    ("Only on the LAN/Tailscale address", "private"),
                ],
            )
        )
        if access == "domain":
            config = lab.use_domain(*setup_domain(args), overwrite=args.overwrite_dns, ask=ask)
        elif access == "private":
            config["publicAccess"] = "none"
        else:
            config["publicAccess"] = "quick"
        lab.save_config(config)
    if not args.no_service:
        lab.install_service()
    shown = lab.start()
    url = shown.get("webUrl") or config["apiUrl"]
    lab.say(
        f"\nDone. Open {url} and sign in as the administrator. The queue starts held: release it in Administration → Operations\n"
        "once the GPU machines are approved.\n"
    )
    lab.say(connect_text(lab.config()))


def connect_text(config):
    """The commands that bring GPU machines into this lab: the coordinator first (its address is the one the lab
    forwards coordinator traffic to), then any number of workers. `heteroes-lab connect` prints the same."""
    web = (config.get("publicWebUrl") or config["apiUrl"]).rstrip("/")
    downloads = web + "/downloads"
    install = f"curl -fsSL '{downloads}/install-worker.sh' | HETEROES_DOWNLOADS='{downloads}'"
    host = config["privateComputeUrl"].removeprefix("http://").rsplit(":", 1)[0]
    here = host == config.get("serverHost")
    return (
        "Next, bring GPU machines in. Create a workspace or join one. Each device owner must belong to the target\n"
        "workspace before approval. During setup, open GPU machines → Add GPU to create a pairing code.\n"
        "One code pairs one device and expires after 10 minutes. A lab administrator approves it under GPU machines.\n"
        "The owner can then turn contribution ON.\n\n"
        f"1. The COORDINATOR (exactly one; {'this machine' if here else 'the machine'} at {host}, as set by\n"
        "   `heteroes-lab config coordinator`; Linux or WSL2, 11 GB of GPU memory or more). Run it there:\n\n"
        f"   {install} HETEROES_COORDINATOR_HOST={host} bash\n\n"
        "2. WORKERS (every other GPU machine, Linux or WSL2), or use the lab's Downloads page:\n\n"
        f"   {install} bash\n\n"
        f"   On Windows: the Worker app from {web}/install (strict and Hugging Face runs only), or WSL2 for vLLM.\n"
        "\nWithout systemd (containers), run `heteroes-worker run` inside tmux when setup says so."
    )


def show_doctor(rows):
    marks = {"ok": "ok  ", "warn": "warn", "fail": "FAIL"}
    for row in rows:
        print(f"  {marks[row['level']]}  {row['check']:<12} {row['detail']}")
        if row["fix"] and row["level"] != "ok":
            print(f"        -> {row['fix']}")
    return 1 if any(row["level"] == "fail" for row in rows) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="heteroes-lab", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("install")
    s = sub.add_parser("setup")
    s.add_argument("--address", help="the LAN/Tailscale IPv4 address the lab listens on")
    s.add_argument("--port", type=int)
    s.add_argument("--admin", help="administrator username")
    s.add_argument("--password-stdin", action="store_true", help="read the administrator password from stdin")
    s.add_argument("--storage", help="folder for checkpoints and datasets")
    s.add_argument("--coordinator", help="LAN/Tailscale address of the coordinator GPU machine")
    s.add_argument("--access", choices=["domain", "quick", "private"])
    s.add_argument("--domain")
    s.add_argument("--web-host", help="web subdomain label (default: lab)")
    s.add_argument("--compute-host", help="compute subdomain label (default: compute)")
    s.add_argument("--overwrite-dns", action="store_true", help="replace existing DNS records for lab./compute.")
    s.add_argument("--yes", action="store_true", help="take the defaults instead of asking")
    s.add_argument("--no-service", action="store_true", help="no systemd unit: start it yourself after a reboot")
    sub.add_parser("connect", help="print the commands that bring the coordinator and the workers in")
    for name in ("status", "start", "stop", "restart", "doctor"):
        sub.add_parser(name)
    logs = sub.add_parser("logs")
    logs.add_argument("-f", "--follow", action="store_true")
    c = sub.add_parser("config")
    c.add_argument("what", nargs="?", choices=["show", "domain", "quick", "private", "coordinator"], default="show")
    c.add_argument("value", nargs="?")
    c.add_argument("--web-host", default="lab")
    c.add_argument("--compute-host", default="compute")
    c.add_argument("--overwrite-dns", action="store_true")
    args = parser.parse_args(argv)
    lab = Lab()
    try:
        if args.command == "install":
            lab.install()
        elif args.command == "setup":
            setup(lab, args)
        elif args.command in ("start", "stop", "restart"):
            if not lab.config():
                raise LabError("The lab is not set up: run `heteroes-lab setup`")
            if args.command == "start":
                lab.start()
            else:
                print(lab.local_lab(args.command).stdout.strip())
        elif args.command == "status":
            if not lab.config():
                raise LabError("The lab is not set up: run `heteroes-lab setup`")
            print(lab.local_lab("status").stdout.strip())
        elif args.command == "doctor":
            return show_doctor(lab.doctor())
        elif args.command == "connect":
            if not lab.config() or not lab.config().get("privateComputeUrl"):
                raise LabError("The lab is not set up: run `heteroes-lab setup`")
            print(connect_text(lab.config()))
        elif args.command == "logs":
            log = lab.private / "local-deployment/cpu-server.log"
            command = ["tail", "-n", "200"] + (["-f"] if args.follow else []) + [str(log)]
            return subprocess.call(command)
        elif args.command == "config":
            return configure(lab, args)
    except LabError as error:
        print(f"heteroes-lab: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nstopped; run the same command again to continue", file=sys.stderr)
        return 130
    return 0


def configure(lab, args):
    config = lab.config()
    if not config:
        raise LabError("The lab is not set up: run `heteroes-lab setup`")
    if args.what == "show":
        shown = {
            key: config.get(key)
            for key in (
                "apiUrl",
                "publicWebUrl",
                "publicComputeUrl",
                "publicDomain",
                "publicAccess",
                "privateComputeUrl",
            )
        }
        shown["storageDirectory"] = config.get("storageDirectory")
        print(json.dumps({k: v for k, v in shown.items() if v is not None}, indent=2))
        return 0
    if args.what == "coordinator":
        if not args.value:
            raise LabError("Give the coordinator machine's LAN/Tailscale address, e.g. 100.101.102.103")
        url = private_compute_url(args.value)
        lab.reconfigure(lambda c: {**c, "privateComputeUrl": url})
    elif args.what == "domain":
        if not args.value:
            raise LabError("Give your domain on Cloudflare, e.g. example.com")
        lab.reconfigure(
            lambda c: lab.use_domain(args.value, args.web_host, args.compute_host, args.overwrite_dns, ask=ask)
        )
    else:

        def change(c):
            c = {
                k: v
                for k, v in c.items()
                if k not in ("namedTunnelConfig", "publicWebUrl", "publicComputeUrl", "publicDomain")
            }
            c["publicAccess"] = "none" if args.what == "private" else "quick"
            return c

        lab.reconfigure(change)
    print(json.dumps({k: lab.config().get(k) for k in ("publicWebUrl", "privateComputeUrl", "publicAccess")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
