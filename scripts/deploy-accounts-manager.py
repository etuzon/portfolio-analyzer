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


def validate_container(info: dict, identity: str) -> None:
    if info.get("project") != identity or info.get("service") != identity:
        raise RuntimeError("Container name is owned by a different deployment")
    directory = info.get("working_dir")
    # A repo directory may have been renamed, but its data must identify this app.
    expected = {"/app/data", "/app/config.yaml", "/app/certs", "/run/portfolio-codex"}
    mounts = info.get("mounts") or []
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
    legacy, current = inspect_container(LEGACY), inspect_container(NAME)
    for info, identity in [(legacy, LEGACY), (current, NAME)]:
        if info:
            validate_container(info, identity)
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
            for mount in source["mounts"] if mount["Destination"] != IMPORT_SECRET]
    if migrating:
        # One-time name migration preserves the old runtime settings. The file
        # stays private and is removed after deployment/rollback, never tracked.
        override["services"][NAME]["environment"] = {key: compose_literal(value) for entry in legacy.get("env", []) if "=" in entry for key,value in [entry.split("=",1)]}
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
            legacy,current=inspect_container(LEGACY),inspect_container(NAME)
            for info,identity in [(legacy,LEGACY),(current,NAME)]:
                if info:validate_container(info,identity)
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
