#!/usr/bin/env python3
"""Install a fresh Accounts Manager desktop or headless setup on Linux."""
from __future__ import annotations

import argparse
import fcntl
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
NAME = "accounts-manager"
PORT = 6443
URL = f"https://localhost:{PORT}"
STATE = ROOT / ".runtime/linux-install"
TRAY = ROOT / "desktop-tray"
CERTS = ROOT / "certs"
CONFIG = ROOT / "config.yaml"
DATA = ROOT / "data"
COMPOSE = [
    "docker", "compose", "--project-name", NAME,
    "-f", "docker-compose.yml", "-f", "docker-compose.linux-install.yml",
]


class InstallError(Exception):
    pass


def capture(*command: str) -> str:
    return subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL).strip()


def preflight(tray: bool) -> None:
    if sys.platform != "linux" or os.geteuid() == 0:
        raise InstallError("Run this wizard on Linux as your regular user, without sudo.")
    for command in ("docker", "openssl", *(("node", "npm") if tray else ())):
        if not shutil.which(command):
            raise InstallError(f"Install {command} and rerun this wizard.")
    try:
        docker_host = (os.environ.get("DOCKER_HOST") if not os.environ.get("DOCKER_CONTEXT") else None) or capture(
            "docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"
        )
        if not docker_host.startswith("unix://"):
            raise InstallError("Select a local Docker context and rerun the wizard.")
        engine = capture("docker", "info", "--format", "{{.ServerVersion}}")
        major = re.match(r"^(\d+)\.", engine)
        if major is None or int(major[1]) < 28:
            raise InstallError("Install Docker Engine 28 or later for localhost-only dashboard access.")
    except subprocess.CalledProcessError as exc:
        raise InstallError("Start Docker Engine and make sure your user can run docker info.") from exc
    try:
        capture(*COMPOSE, "config", "--quiet")
    except subprocess.CalledProcessError as exc:
        raise InstallError("Install Docker Compose 2.24.4 or later and check the Compose configuration.") from exc
    if tray:
        version = capture("node", "-p", "process.versions.node")
        if tuple(map(int, version.split("."))) < (22, 12):
            raise InstallError("Install Node.js 22.12 or later for the tray, or use --no-tray.")


def check_install_target() -> None:
    container_names = set(capture("docker", "container", "ls", "-a", "--format", "{{.Names}}").splitlines())
    other_install = (NAME, f"{NAME}-portfolio-source-db-1", "portfolio-analyzer")
    for name in container_names.intersection(other_install):
        owner = capture("docker", "container", "inspect", "--format",
                        '{{index .Config.Labels "com.docker.compose.project.working_dir"}}', name)
        if name == "portfolio-analyzer" or not STATE.is_dir() or not owner or Path(owner).resolve() != ROOT:
            raise InstallError("An existing deployment was found. Use the repository deployment workflow to update it.")
    if STATE.exists() and (STATE.is_symlink() or not STATE.is_dir() or
                           STATE.stat().st_uid != os.geteuid() or STATE.stat().st_mode & 0o077):
        raise InstallError("The installer state directory must be private and owned by your user.")
    if not STATE.is_dir():
        volumes = capture("docker", "volume", "ls", "--format", "{{.Name}}").splitlines()
        if f"{NAME}_portfolio-source-data" in volumes:
            raise InstallError("A PostgreSQL volume already exists. Find its original checkout before retrying.")
        if CONFIG.exists() or any(path.is_dir() and any(path.iterdir()) for path in (DATA, CERTS)):
            raise InstallError("This checkout contains configuration or data. Use a fresh checkout for the wizard.")
    app_running = NAME in container_names and capture(
        "docker", "container", "inspect", "--format", "{{.State.Running}}", NAME
    ) == "true"
    if not app_running:
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", PORT))
            except OSError as exc:
                raise InstallError(f"Local port {PORT} is in use. Free it before retrying.") from exc


def create_file(path: Path, content: str, mode: int, *, replace: bool = False) -> None:
    if path.exists() and not replace:
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
        try:
            temporary.write(content)
            temporary.close()
            temporary_path.chmod(mode)
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)


def source_settings(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise InstallError("postgres must be a YAML mapping.")
    mode = raw.get("mode")
    if mode == "bundled" and set(raw) == {"mode"}:
        return {"mode": "bundled"}
    if mode != "existing":
        raise InstallError("Set postgres.mode to bundled or existing.")
    if set(raw) - {"mode", "host", "port", "database", "username", "ssl", "network", "password_file"}:
        raise InstallError("The PostgreSQL configuration contains an unknown parameter.")
    source = {"mode": mode, "port": raw.get("port", 5432), "ssl": raw.get("ssl", True)}
    for key in ("host", "database", "username", "network"):
        value = raw.get(key, "")
        if not isinstance(value, str) or (key != "network" and not value.strip()) or any(
            ord(char) < 32 for char in value
        ) or "${" in value:
            raise InstallError(f"Set a valid postgres.{key}.")
        source[key] = value
    if not re.fullmatch(r"[a-zA-Z0-9_.:-]+", source["host"]):
        raise InstallError("Enter a PostgreSQL hostname or IP address.")
    if source["network"] and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", source["network"]):
        raise InstallError("Enter the name of an existing Docker network.")
    if type(source["port"]) is not int or not 1 <= source["port"] <= 65535:
        raise InstallError("Set postgres.port to a number between 1 and 65535.")
    if type(source["ssl"]) is not bool:
        raise InstallError("Set postgres.ssl to true or false.")
    return source


def ask_source() -> dict:
    answer = input("PostgreSQL import source [1] Install new [2] Connect existing (1): ").strip()
    if answer in {"", "1"}:
        return {"mode": "bundled"}
    if answer != "2":
        raise InstallError("Choose 1 or 2 and rerun setup.")
    network = input("Docker network name, if PostgreSQL is on one [none]: ").strip()
    port = input("PostgreSQL port [5432]: ").strip() or "5432"
    if not port.isascii() or not port.isdecimal():
        raise InstallError("Enter a numeric PostgreSQL port.")
    ssl_default = "n" if network else "y"
    tls = input(f"Require PostgreSQL TLS? [y/n, default {ssl_default}]: ").strip().lower() or ssl_default
    if tls not in {"y", "n"}:
        raise InstallError("Enter y or n for PostgreSQL TLS.")
    return source_settings({
        "mode": "existing", "network": network, "port": int(port), "ssl": tls == "y",
        "host": input("PostgreSQL hostname or IP address: ").strip(),
        "database": input("Database name: ").strip(),
        "username": input("Read-only PostgreSQL username: ").strip(),
    })


def read_options(path: Path | None) -> dict:
    if path is None:
        return {}
    try:
        import yaml
    except ImportError as exc:
        raise InstallError("Install PyYAML for python3 to read the silent setup file.") from exc
    try:
        options = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise InstallError("The silent setup file contains invalid YAML.") from exc
    if not isinstance(options, dict) or set(options) - {"postgres", "tray"} or "postgres" not in options:
        raise InstallError("The silent setup file must contain postgres and may contain tray.")
    tray = options.get("tray", {})
    if not isinstance(tray, dict) or set(tray) - {"enabled", "sandbox_helper", "install_sandbox_helper"}:
        raise InstallError("The silent setup file has invalid tray options.")
    for field in ("enabled", "install_sandbox_helper"):
        if field in tray and type(tray[field]) is not bool:
            raise InstallError(f"Set tray.{field} to true or false.")
    if "sandbox_helper" in tray and (
        not isinstance(tray["sandbox_helper"], str) or not Path(tray["sandbox_helper"]).is_absolute()
    ):
        raise InstallError("Set tray.sandbox_helper to an absolute path.")
    if tray.get("sandbox_helper") and tray.get("install_sandbox_helper"):
        raise InstallError("Choose one tray sandbox helper option.")
    return options


def read_password(options: dict, path: Path | None) -> str:
    if path is None:
        password = getpass.getpass("PostgreSQL password: ")
    else:
        filename = options.get("password_file")
        if not isinstance(filename, str) or not filename:
            raise InstallError("Set postgres.password_file for a silent existing-source installation.")
        password_path = path.parent / filename
        if not password_path.is_file() or password_path.stat().st_mode & 0o077:
            raise InstallError("Use a private PostgreSQL password file with permissions 0600 or 0400.")
        password = password_path.read_text().rstrip("\n")
    if not password or "\n" in password or "\r" in password or "\0" in password:
        raise InstallError("Provide a single-line PostgreSQL password.")
    return password


def prepare_files(source: dict, password: str | None) -> list[str]:
    DATA.mkdir(mode=0o700, exist_ok=True)
    compose = list(COMPOSE)
    if source["mode"] == "bundled":
        import_settings = {
            "host": "portfolio-source-db", "port": 5432, "database": "portfolio_source",
            "username": "portfolio_reader", "ssl": False,
        }
        compose += ["-f", "docker-compose.linux-postgres.yml"]
        create_file(STATE / "postgres-admin-password", secrets.token_hex(32) + "\n", 0o644)
    else:
        import_settings = {key: source[key] for key in ("host", "port", "database", "username", "ssl")}
        service = {"extra_hosts": ["host.docker.internal:host-gateway"]}
        override = {"services": {"accounts-manager": service}}
        if source["network"]:
            service["networks"] = ["external_import"]
            override["networks"] = {"external_import": {"name": source["network"], "external": True}}
        create_file(STATE / "existing-compose.json", json.dumps(override), 0o600, replace=True)
        compose += ["-f", str(STATE / "existing-compose.json")]
    # The containing directory is private. Compose bind-mounts the file mode
    # unchanged for the postgres image's unprivileged entrypoint.
    if password is not None:
        create_file(STATE / "import-password", password + "\n", 0o644, replace=True)
    elif source["mode"] == "bundled":
        create_file(STATE / "import-password", secrets.token_hex(32) + "\n", 0o644)
    if not (STATE / "import-password").is_file():
        raise InstallError("The PostgreSQL password file is missing. Rerun with the source settings.")
    if not CONFIG.exists() or password is not None:
        path = CONFIG if CONFIG.exists() else ROOT / "config.example.yaml"
        template = re.sub(r"(?m)^external_import:\n(?:[ \t].*\n|\n)*", "", path.read_text(), count=1)
        import_settings["password_file"] = "/run/secrets/accounts_manager_import_password"
        fields = "".join(f"    {key}: {json.dumps(value, ensure_ascii=False)}\n"
                         for key, value in import_settings.items())
        create_file(CONFIG, "external_import:\n  db:\n" + fields + "\n" + template, 0o600, replace=True)
    create_file(STATE / "source.json", json.dumps(source), 0o600, replace=True)
    if not CERTS.exists() or not any(CERTS.iterdir()):
        with tempfile.TemporaryDirectory(prefix="tls-", dir=STATE) as temp:
            pair = Path(temp) / "certs"
            pair.mkdir()
            subprocess.run([
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", str(pair / "server.key"), "-out", str(pair / "server.crt"),
                "-days", "365", "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1",
            ], check=True, stderr=subprocess.DEVNULL)
            pair.rename(CERTS)
    if not all((CERTS / filename).is_file() for filename in ("server.crt", "server.key")):
        raise InstallError("The TLS certificate pair is incomplete. Restore both files before retrying.")
    (ROOT / ".runtime/portfolio-codex").mkdir(exist_ok=True)
    return compose


def verify_dashboard() -> None:
    context = ssl.create_default_context(cafile=str(CERTS / "server.crt"))
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context)
    )
    with opener.open(URL + "/api/health", timeout=10) as response:
        if json.load(response).get("status") != "ok":
            raise InstallError("The dashboard health check failed.")


def valid_sandbox(path: Path) -> bool:
    if not path.is_file():
        return False
    info = path.stat()
    return info.st_uid == 0 and bool(info.st_mode & stat.S_ISUID) and not info.st_mode & 0o022


def restricted_namespaces() -> bool:
    for path, blocked in (
        ("/proc/sys/kernel/apparmor_restrict_unprivileged_userns", "1"),
        ("/proc/sys/kernel/unprivileged_userns_clone", "0"),
        ("/proc/sys/user/max_user_namespaces", "0"),
    ):
        setting = Path(path)
        if setting.is_file() and setting.read_text().strip() == blocked:
            return True
    return False


def setup_sandbox(electron: Path, version: str, options: dict, silent: bool) -> None:
    bundled = electron.parent / "chrome-sandbox"
    system = Path(f"/usr/local/lib/accounts-manager-tray/{version}/chrome-sandbox")
    explicit = options.get("sandbox_helper")
    if explicit:
        helper = Path(explicit).resolve()
        if not valid_sandbox(helper):
            raise InstallError("The configured tray sandbox helper must be root-owned, setuid and protected from writes.")
    elif valid_sandbox(bundled):
        return
    elif valid_sandbox(system):
        helper = system
    elif not restricted_namespaces() and not options.get("install_sandbox_helper"):
        return
    else:
        install_helper = options.get("install_sandbox_helper", False)
        if not silent and not install_helper:
            install_helper = input(
                "Linux restricts user namespaces. Install Electron's sandbox helper with sudo? [y/N] "
            ).strip().lower() in {"y", "yes"}
        if not install_helper or not shutil.which("sudo"):
            raise InstallError("The tray needs a sandbox helper. See the Linux installation section in README.md.")
        try:
            subprocess.run([
                "sudo", *(["-n"] if silent else []), "install", "-D", "-o", "root", "-g", "root",
                "-m", "4755", "--", str(bundled), str(system),
            ], check=True)
        except subprocess.CalledProcessError as exc:
            raise InstallError("Sandbox helper setup requires administrator access. See README.md.") from exc
        helper = system
    if bundled.resolve() != helper:
        temporary = bundled.with_name("chrome-sandbox.install")
        temporary.unlink(missing_ok=True)
        temporary.symlink_to(helper)
        temporary.replace(bundled)


def setup_tray(options: dict, silent: bool) -> None:
    print("Installing the desktop tray and registering it for login.", flush=True)
    electron = TRAY / "node_modules/electron/dist/electron"
    version = json.loads((TRAY / "package.json").read_text())["devDependencies"]["electron"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise InstallError("The tray needs a pinned Electron version.")
    installed = electron.parents[1] / "package.json"
    if not installed.is_file() or json.loads(installed.read_text()).get("version") != version:
        subprocess.run(["npm", "--prefix", str(TRAY), "ci", "--no-audit", "--no-fund"], check=True)
    if not os.access(electron, os.X_OK):
        subprocess.run(["node", "-e", "require(process.argv[1])", str(installed.parent)], check=True)
    if not os.access(electron, os.X_OK):
        raise InstallError("Electron did not install its Linux executable.")
    setup_sandbox(electron, version, options, silent)
    subprocess.run([
        "node", str(TRAY / "setup.cjs"), "--url", URL,
        "--certificate", str(CERTS / "server.crt"), "--no-launch",
    ], check=True)
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        print("Tray login startup is registered. Sign in to your desktop to launch it.")
        return
    log = STATE / "tray-launch.log"
    with log.open("a") as output:
        launch = subprocess.Popen(
            [str(electron), str(TRAY), "--show"], start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=output, stderr=output,
        )
    try:
        status = launch.wait(timeout=3)
    except subprocess.TimeoutExpired:
        status = None
    if status not in (None, 0):
        raise InstallError(f"The app and database are running. The tray failed to start. See {log}.")
    if "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
        print("If GNOME hides tray icons, enable its AppIndicator extension. On Ubuntu, double-click the briefcase.")


def verify_existing_source(compose: list[str]) -> None:
    program = """
from app.config import load_config
from app.postgres import connect_postgres

with connect_postgres(load_config().db):
    pass
"""
    result = subprocess.run(
        [*compose, "exec", "-T", "accounts-manager", "python", "-c", program],
        capture_output=True, timeout=20,
    )
    if result.returncode:
        raise InstallError(
            "Dashboard is running, but PostgreSQL rejected the connection or could not be reached. "
            "Check the host, network, credentials and TLS, then rerun with --reconfigure-source."
        )


def install(args: argparse.Namespace) -> None:
    options = read_options(args.config)
    tray = options.get("tray", {})
    use_tray = tray.get("enabled", not args.no_tray)
    silent = args.yes or args.config is not None
    preflight(use_tray)
    check_install_target()
    print("Accounts Manager Linux setup")
    saved_path = STATE / "source.json"
    saved = json.loads(saved_path.read_text()) if saved_path.is_file() else None
    if args.reconfigure_source and (not saved or saved["mode"] != "existing"):
        raise InstallError("--reconfigure-source is for an existing-source setup.")
    if args.config:
        source = source_settings(options["postgres"])
    elif saved and not args.reconfigure_source:
        source = saved
    elif args.yes:
        if args.reconfigure_source:
            raise InstallError("Use the interactive wizard or supply a YAML setup file.")
        source = {"mode": "bundled"}
    else:
        source = ask_source()
    if saved and saved["mode"] != source["mode"]:
        raise InstallError("This checkout already uses a different PostgreSQL installation mode.")
    if saved and source != saved and not args.reconfigure_source:
        raise InstallError("Use --reconfigure-source to change the saved PostgreSQL settings.")
    if source.get("network"):
        try:
            capture("docker", "network", "inspect", "--format", "{{.Name}}", source["network"])
        except subprocess.CalledProcessError as exc:
            raise InstallError("The specified Docker network does not exist.") from exc

    print(f"Dashboard  {URL}")
    if source["mode"] == "bundled":
        print("PostgreSQL  Install a private, empty import source with persistent storage")
    else:
        print(f"PostgreSQL  Connect to {source['host']}:{source['port']} / {source['database']}")
    print("App data   SQLite in the checkout's data/ directory")
    print("Desktop    " + ("Install the tray and start it at desktop login" if use_tray else "Skip tray setup"))
    if not silent and input("Install or resume this setup? [y/N] ").strip().lower() not in {"y", "yes"}:
        print("Setup canceled.")
        return
    update_source = source["mode"] == "existing" and (not saved or args.reconfigure_source)
    password = read_password(options.get("postgres", {}), args.config) if update_source else None

    STATE.parent.mkdir(exist_ok=True)
    with (STATE.parent / "linux-install.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise InstallError("Another wizard is working in this checkout.") from exc
        check_install_target()
        current = json.loads(saved_path.read_text()) if saved_path.is_file() else None
        if current != saved:
            raise InstallError("The saved source changed while setup was open. Rerun setup.")
        STATE.mkdir(mode=0o700, exist_ok=True)
        compose = prepare_files(source, password)
        print("Building and starting the dashboard. This may take a few minutes.", flush=True)
        up = [*compose, "up", "--build", "--wait", "--wait-timeout", "150"]
        if update_source:
            up += ["--force-recreate", "accounts-manager"]
        subprocess.run(up, check=True, stdin=subprocess.DEVNULL)
        for attempt in range(30):
            try:
                verify_dashboard()
                break
            except (OSError, ValueError, InstallError) as exc:
                if attempt == 29:
                    raise InstallError("The containers started, but dashboard HTTPS did not become healthy.") from exc
                time.sleep(1)
        if source["mode"] == "existing":
            verify_existing_source(compose)
            print("PostgreSQL connection verified.")
        else:
            print("PostgreSQL is ready. It starts empty and needs a compatible source database for import.")
        print(f"Dashboard is ready at {URL}", flush=True)
        print("On a fresh install, sign in as admin with password admin, then choose a new password.")
        print("The browser may ask you to trust the local certificate. The tray uses its pinned copy.")
        if use_tray:
            setup_tray(tray, silent)
        print("Setup complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yes", action="store_true", help="Install without asking for confirmation.")
    parser.add_argument("--no-tray", action="store_true", help="Install only the dashboard and PostgreSQL.")
    parser.add_argument("--config", type=Path, help="Run silently using a YAML settings file.")
    parser.add_argument("--reconfigure-source", action="store_true", help="Update an existing PostgreSQL connection.")
    args = parser.parse_args()
    if args.config:
        args.config = args.config.resolve()
    os.chdir(ROOT)
    os.umask(0o077)
    try:
        install(args)
    except (InstallError, EOFError, OSError, subprocess.SubprocessError, ValueError, KeyboardInterrupt) as exc:
        print(f"Setup stopped. {exc or 'Rerun the same command to resume.'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
