#!/usr/bin/env python3
"""Deploy the renamed Compose service; retain a verified legacy rollback target."""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import signal
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

NAME = "accounts-manager"
LEGACY = "portfolio-analyzer"  # Only the migration's existing-container identity.
ROOT = Path(__file__).resolve().parents[1]
WIZARD_STATE = ROOT / ".runtime/linux-install"
IMPORT_SECRET = "/run/secrets/accounts_manager_import_password"
FORMAT = ('{"id":{{json .Id}},"running":{{json .State.Running}},'
          '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
          '"service":{{json (index .Config.Labels "com.docker.compose.service")}},'
          '"working_dir":{{json (index .Config.Labels "com.docker.compose.project.working_dir")}},'
          '"mounts":{{json .Mounts}},"env":{{json .Config.Env}},"ports":{{json .HostConfig.PortBindings}}}')


def inspect_container(name: str) -> dict | None:
    result = subprocess.run(["docker", "inspect", "--format", FORMAT, name], capture_output=True, text=True)
    if result.returncode:
        if "no such" in result.stderr.lower():
            return None
        raise RuntimeError("Could not inspect deployment metadata")
    value = json.loads(result.stdout)
    if not isinstance(value, dict):
        raise RuntimeError("Invalid deployment metadata")
    return value


def wizard_overlays() -> list[Path]:
    settings = WIZARD_STATE / "source.json"
    if not settings.is_file():
        return []
    mode = json.loads(settings.read_text()).get("mode")
    common = ROOT / "docker-compose.linux-install.yml"
    if mode == "bundled":
        return [common, ROOT / "docker-compose.linux-postgres.yml"]
    if mode == "existing":
        return [common, WIZARD_STATE / "existing-compose.json"]
    raise RuntimeError("Invalid Linux wizard deployment settings")


def outlook_overlay():
    """Explicit operator opt-in only. Do not infer approval from an existing container."""
    host = os.getenv("ACCOUNTS_OUTLOOK_HANDOFF")
    pin = os.getenv("ACCOUNTS_OUTLOOK_PIN")
    contact = os.getenv("ACCOUNTS_OUTLOOK_CONTACT")
    if all(v is None for v in (host, pin, contact)):
        return {}
    # Script entry point runs from scripts/, while the verifier uses the package.
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts import outlook_preflight as checks
    settings = {}
    result = {"environment": settings}
    if contact is not None:
        checks.public_contact(contact)
        settings["OUTLOOK_SEC_USER_AGENT"] = contact
    if host is not None or pin is not None:
        if not host or not pin:
            raise ValueError("Incomplete public delivery settings")
        root = Path(host)
        checks.handoff(root, pin)
        socket_dir = os.getenv("PORTFOLIO_CODEX_DIR")
        if socket_dir:
            checks.separate(root, ROOT / socket_dir)
        settings.update(OUTLOOK_RELEASE_DIR=checks.MOUNT, OUTLOOK_TRUST_SHA256=pin)
        result["volumes"] = [
            {"type": "bind", "source": str(root / name), "target": checks.MOUNT + "/" + name,
             "read_only": name != "archive", "bind": {"create_host_path": False}}
            for name in ("trust.json", "inbox", "archive")
        ]
    return result


def validate_container(info: dict, identity: str, overlay=None) -> None:
    if info.get("project") != identity or info.get("service") != identity:
        raise RuntimeError("Container name is owned by a different deployment")
    directory = info.get("working_dir")
    # A repo directory may have been renamed, but its data must identify this app.
    expected = {"/app/data", "/app/config.yaml", "/app/certs", "/run/portfolio-codex"}
    mounts = info.get("mounts") or []
    planned = overlay or {}
    existing = {k: v for row in info.get("env", []) for k, sep, v in [row.partition("=")]
                if sep and k in {"OUTLOOK_RELEASE_DIR", "OUTLOOK_TRUST_SHA256", "OUTLOOK_SEC_USER_AGENT"}}
    if any(planned.get("environment", {}).get(k) != v for k, v in existing.items()):
        raise RuntimeError("Outlook settings changed or omitted. Reconcile with oversight before handover.")
    targets = {v["target"]: v for v in planned.get("volumes", [])}
    present = [m for m in mounts if m.get("Destination") in targets]
    if targets:
        from scripts.outlook_preflight import separate
        delivery = Path(next(iter(targets.values()))["source"]).parent
        for mount in mounts:
            if mount.get("Destination") not in targets:
                separate(delivery, Path(mount.get("Source", "")))
    if present or {"OUTLOOK_RELEASE_DIR", "OUTLOOK_TRUST_SHA256"} & existing.keys():
        if (identity != NAME or len(present) != 3 or len(targets) != 3
                or not {"OUTLOOK_RELEASE_DIR", "OUTLOOK_TRUST_SHA256"} <= existing.keys()
                or any(m.get("Source") != targets[m["Destination"]]["source"]
                       or m.get("RW") is not (not targets[m["Destination"]]["read_only"]) for m in present)):
            raise RuntimeError("Outlook delivery mount mismatch")
        expected.update(targets)
    if identity == NAME and wizard_overlays():
        expected.add(IMPORT_SECRET)
        if not any(mount.get("Destination") == IMPORT_SECRET and not mount.get("RW", True)
                   and Path(mount.get("Source", "")).resolve() == WIZARD_STATE / "import-password"
                   for mount in mounts):
            raise RuntimeError("Unexpected Linux wizard secret mount")
    if {item.get("Destination") for item in mounts} != expected or any(item.get("Type") != "bind" for item in mounts):
        raise RuntimeError("Unexpected deployment mounts; refusing automatic migration")
    data = next(item for item in mounts if item["Destination"] == "/app/data")
    if not (directory and Path(directory).resolve() == ROOT) and Path(data["Source"]).resolve() != ROOT / "data":
        raise RuntimeError("Container belongs to another checkout")
    ports = info.get("ports") or {}
    if set(ports) != {"6443/tcp"} or not ports["6443/tcp"] or any(item.get("HostPort") != "6443" for item in ports["6443/tcp"]):
        raise RuntimeError("Unexpected deployment port; refusing automatic migration")


def expected_version() -> str:
    tree = ast.parse((ROOT / "app/__init__.py").read_text())
    return next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets))


def wait_for_health(version: str) -> dict:
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    for _ in range(30):
        try:
            with opener.open("https://localhost:6443/api/health", timeout=2) as response:
                health = json.load(response)
            if health.get("status") == "ok" and health.get("version") == version:
                return health
        except (OSError, ValueError, urllib.error.URLError):
            pass
        time.sleep(1)
    raise RuntimeError("Deployment health/version check failed")


def compose_literal(value: str) -> str:
    # Values read from Docker are literal, not Compose interpolation templates.
    return value.replace("$", "$$")


def deploy(paths: list[str]) -> dict:
    overlay = outlook_overlay()
    legacy, current = inspect_container(LEGACY), inspect_container(NAME)
    for info, identity in [(legacy, LEGACY), (current, NAME)]:
        if info:
            validate_container(info, identity, overlay)
    if legacy and current and legacy.get("running") and current.get("running"):
        raise RuntimeError("Both deployment names are running; refusing automatic migration")
    if legacy and current:
        mounts=lambda info:{row["Destination"]:(row["Source"],row.get("RW",True)) for row in info["mounts"]}
        if mounts(legacy)!=mounts(current):
            raise RuntimeError("Existing deployment names use different data; refusing automatic migration")
    migrating=bool(legacy and not (current and current.get("running")))
    source = legacy if migrating else current
    override = {"services": {NAME: {}}}
    if source:
        override["services"][NAME]["volumes"] = [
            {"type": "bind", "source": compose_literal(mount["Source"]), "target": mount["Destination"], "read_only": not mount.get("RW", True)}
            for mount in source["mounts"] if mount["Destination"] != IMPORT_SECRET
            and mount["Destination"] not in {v["target"] for v in overlay.get("volumes", [])}]
    if migrating:
        # One-time name migration preserves the old runtime settings. The file
        # stays private and is removed after deployment/rollback, never tracked.
        override["services"][NAME]["environment"] = {key: compose_literal(value) for entry in legacy.get("env", []) if "=" in entry for key,value in [entry.split("=",1)]}
    if overlay:
        service = override["services"][NAME]
        service.setdefault("environment", {}).update({k: compose_literal(v) for k, v in overlay["environment"].items()})
        for mount in overlay.get("volumes", []):
            service.setdefault("volumes", []).append({**mount, "source": compose_literal(mount["source"])})
    environment = {**os.environ, "COMPOSE_PROJECT_NAME": NAME}
    base = ROOT / "docker-compose.yml"
    files = [base, *wizard_overlays()]
    if len(files) > 1:
        environment["COMPOSE_FILE"] = os.pathsep.join(map(str, files))
    compose = ["docker", "compose", "--project-name", NAME]
    for file in files:
        compose.extend(["-f", str(file)])
    with tempfile.TemporaryDirectory(prefix="accounts-manager-deploy-") as private:
        override_path = Path(private) / "runtime.json"
        override_path.write_text(json.dumps(override));override_path.chmod(0o600)
        compose += ["-f", str(override_path)]
        def run(args):
            subprocess.run(args, check=True, cwd=ROOT, env=environment)
        # Build first, leaving the running application available until handover.
        run(compose + ["build", NAME])
        stopped = False
        try:
            if legacy and legacy.get("running"):
                run(["docker", "stop", legacy["id"]]);stopped = True
            run(compose + ["up", "--build", "-d", NAME])
            health = wait_for_health(expected_version())
            if paths:
                run([str(ROOT / ".venv/bin/python"), str(ROOT / "scripts/verify-deployment.py"), *paths])
            if legacy:
                # Never remove volumes: all app state remains in existing binds.
                run(["docker", "rm", legacy["id"]])
            return health
        except BaseException:
            if stopped:
                try:
                    subprocess.run(compose + ["stop", NAME], check=True, cwd=ROOT, env=environment)
                    run(["docker", "start", legacy["id"]])
                except (OSError, subprocess.CalledProcessError):
                    print("Automatic rollback failed; restart the retained legacy container.", file=sys.stderr)
            raise


def main() -> int:
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, interrupted)
    try:
        if sys.argv[1:] == ["--check"]:
            overlay = outlook_overlay()
            legacy,current=inspect_container(LEGACY),inspect_container(NAME)
            for info,identity in [(legacy,LEGACY),(current,NAME)]:
                if info:validate_container(info,identity,overlay)
            if legacy and current and legacy.get("running") and current.get("running"):
                raise RuntimeError("Both deployment names are running")
            print("Deployment metadata verified; target: accounts-manager; legacy handover: " + ("needed" if legacy else "not needed"))
            return 0
        health = deploy(sys.argv[1:])
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError, KeyboardInterrupt):
        print("Accounts Manager deployment failed; no application data was removed.", file=sys.stderr)
        return 1
    print("Health: " + json.dumps(health, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
