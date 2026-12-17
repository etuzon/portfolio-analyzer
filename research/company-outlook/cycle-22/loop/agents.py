"""One ephemeral, tool-limited Codex process per role. No agent output is executed."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

EFFORTS = ["low", "medium", "high", "xhigh", "max", "ultra"]
MODELS = {name: EFFORTS for name in (
    "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-astra"
)}
DIRECTOR = {"model": "gpt-6.3-astra", "effort": "high"}
MAX_OUTPUT = 500_000


class Problem(Exception):
    """Only fixed error codes may cross the CLI or HTTP boundary."""

    def __init__(self, code, detail=""):
        super().__init__(code)
        self.detail = detail


def executable():
    return shutil.which("codex")


def event_summary(stream):
    """Keep metering and tool counts only. A search event is not proof of a source."""
    total = None
    unknown, searches = False, 0
    for line in stream:
        try:
            event = json.loads(line)
        except (ValueError, UnicodeError):
            continue
        if not isinstance(event, dict):
            continue
        item = event.get("item")
        if event.get("type") == "item.completed" and isinstance(item, dict):
            if item.get("type") == "web_search":
                searches += 1
        if event.get("type") != "turn.completed":
            continue
        data = event.get("usage")
        if not isinstance(data, dict):
            unknown = True
            continue
        counts = [data.get(k) for k in ("input_tokens", "output_tokens")]
        if any(type(n) is not int or n < 0 for n in counts):
            unknown = True
            continue
        total = (total or 0) + sum(counts)
    return (None if unknown else total), searches


def invoke(role, instructions, payload, schema, settings, lock_fd=None):
    binary = executable()
    if not binary:
        raise Problem("unavailable")
    config = {
        "model_reasoning_effort": settings["effort"], "approval_policy": "never",
        "web_search": "disabled" if role == "director" else "live", "agents.enabled": False,
        "features.skip_host_skill_discovery": True, "include_apps_instructions": False,
        "include_environment_context": False, "project_doc_max_bytes": 0,
        "skills.include_instructions": False, "history.persistence": "none",
        "tools.update_plan.enabled": False, "notify": [], "mcp_servers": {},
    }
    for feature in ("shell_tool", "unified_exec", "view_image", "apps", "plugins",
                    "browser_use", "computer_use", "code_mode",
                    "image_generation", "skill_search", "sleep_tool", "goals", "multi_agent"):
        config["features." + feature] = False
    environment = {k: os.environ[k] for k in
                   ("PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR")
                   if k in os.environ}
    with tempfile.TemporaryDirectory(prefix="outlook-agent-", dir="/tmp") as tmp:
        root = Path(tmp)
        (root / "instructions.md").write_text(instructions, encoding="utf-8")
        (root / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
        config["model_instructions_file"] = str(root / "instructions.md")
        out = root / "answer.json"
        args = [binary, "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
                "--skip-git-repo-check", "-s", "read-only", "-C", tmp, "-m", settings["model"],
                "--output-schema", str(root / "schema.json"), "--json", "-o", str(out)]
        for key, value in config.items():
            if value == {}:
                args.extend(("-c", key + "={}"))
            else:
                args.extend(("-c", key + "=" + json.dumps(value)))
        # The process group is independent of the web server and terminal. A stop
        # never kills a role. A two-hour watchdog bounds an unresponsive agent.
        with tempfile.TemporaryFile(dir=tmp) as events:
            try:
                with subprocess.Popen(
                    args + ["-"], cwd=tmp, env=environment, stdin=subprocess.PIPE,
                    stdout=events, stderr=subprocess.DEVNULL, start_new_session=True,
                    pass_fds=() if lock_fd is None else (lock_fd,)
                ) as proc:
                    try:
                        proc.communicate(json.dumps(payload, ensure_ascii=False).encode(), timeout=7200)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
                        raise Problem(role + "_error")
            except OSError as exc:
                raise Problem(role + "_error") from exc
            if proc.returncode or not out.is_file():
                raise Problem(role + "_error")
            events.seek(0)
            tokens, searches = event_summary(events)
        try:
            if out.stat().st_size > MAX_OUTPUT:
                raise ValueError
            answer = json.loads(out.read_bytes())
        except (ValueError, OSError, RecursionError) as exc:
            raise Problem("invalid_output", "invalid_json") from exc
        return answer, tokens, searches
