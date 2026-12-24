#!/usr/bin/env python3
"""Local V3 controller alongside the fingerprinted F-014 V2 runner."""

import argparse
import fcntl
import hmac
import io
import json
import os
import subprocess
import sys
import time
import webbrowser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import run
import workflow
from journal import (
    ACTIVE,
    DEFAULT,
    HOME,
    ROOT,
    SOURCE,
    Journal,
    Problem,
    checkpoint,
    digest,
    encoded,
    inventory,
    now,
    write,
)

FOLDS = [(mode, year) for mode in ("standard", "guarded") for year in range(2021, 2027)]
PHASES = ["research", *(f"{m}-{y}" for m, y in FOLDS), "qa", "director"]


def history_snapshot(legacy, *, load_predictions=True):
    """Read only complete, audited campaigns, including every earlier control."""
    identity = workflow.fingerprint(legacy.source)
    with legacy.locked() as old:
        records = old["cycles"]
        if old["state"] != "finished" or len(records) < 3 or any(r["audit"] != "passed" for r in records):
            raise Problem("missing_history")
        if old["fingerprint"] != identity:
            raise Problem("input_changed")
        history = {}
        for r in records:
            n = r["cycle"]
            data = legacy.archive(n, r)
            if load_predictions:
                with ZipFile(io.BytesIO(data)) as z:
                    history[n] = z.read("model/predictions.csv")
        identity["archives"] = [r["sha256"] for r in records]
    identity["v3"] = {name: digest(HOME / name) for name in ("v3.py", "v3_ml.py", "v3_audit.py")}
    return identity, history


def validate(path, seals):
    if (
        not isinstance(seals, dict)
        or set(seals) != set(PHASES[: len(seals)])
        or any(p.is_symlink() for p in path.rglob("*"))
        or any((path / p).exists() for p in PHASES[len(seals) + 1 :])
    ):
        raise Problem("integrity")
    for phase, sha in seals.items():
        folder = path / phase
        manifest = folder / "seal.json"
        if (
            not manifest.is_file()
            or digest(manifest) != sha
            or encoded(inventory(folder)) != manifest.read_bytes()
        ):
            raise Problem("integrity")


class Campaign(Journal):
    """Use V2's atomic writes, writer lease and crash detection in a separate namespace."""

    def __init__(self, legacy):
        self.legacy = legacy
        if (legacy.path / "v3").is_symlink():
            raise Problem("integrity")
        super().__init__(legacy.path / "v3", legacy.source)

    def preflight(self, s):
        """Refuse missing history before spawning. An intact restore re-enables the original action."""
        if not self.legacy.file.is_file():
            raise Problem("missing_history")
        identity, _ = history_snapshot(self.legacy, load_predictions=False)
        if s["fingerprint"] is not None and identity != s["fingerprint"]:
            raise Problem("input_changed")
        seals = s.get("seals", {})
        validate(self.path, seals)
        if len(seals) < len(PHASES):
            phase = PHASES[len(seals)]
            folder = self.path / phase
            if folder.exists():
                manifest = folder / "seal.json"
                if not manifest.is_file() or s.get("pending") != [phase, digest(manifest)]:
                    raise Problem("integrity")
                validate(self.path, {**seals, phase: digest(manifest)})
        return identity

    def status(self):
        with self.locked() as s:
            state = s["state"]
            info = {k: s.get(k) for k in ("revision", "state", "reason", "stage", "year", "mode")}
            decision = {}
            try:
                if state in ("idle", "failed", "paused"):
                    self.preflight(s)
                if state == "finished":
                    if set(s["seals"]) != set(PHASES):
                        raise Problem("integrity")
                    validate(self.path, s["seals"])
                    decision = workflow.load(self.path / "director", "decision.json")
            except (OSError, ValueError, KeyError, Problem) as exc:
                info.update(state="blocked", reason=str(exc) if isinstance(exc, Problem) else "integrity")
                state = "blocked"
            return dict(
                info,
                done=s.get("done", 0),
                total=len(FOLDS),
                results=decision.get("results"),
                acceptance=decision.get("acceptance"),
                historical_gates=decision.get("historical_gates"),
                can_start=state == "idle",
                can_stop=state == "running",
                can_resume=state in ("failed", "paused"),
            )

    def change(self, action, payload):
        with self.locked() as s:
            if payload.get("revision", s["revision"]) != s["revision"]:
                raise Problem("stale")
            if action == "stop" and s["state"] == "running":
                s["state"] = "stopping"
                self.save(s)
                return
            if s["state"] in ACTIVE:
                raise Problem("busy")
            if (action, s["state"]) not in {("start", "idle"), ("resume", "failed"), ("resume", "paused")}:
                raise Problem("invalid_state")
            s["fingerprint"] = self.preflight(s)
            fd = self.acquire()
            if fd is None:
                raise Problem("busy")
            try:
                s.update(state="running", stage="research", reason=None, mode=None, year=None)
                s.setdefault("seals", {})
                self.save(s)
                subprocess.Popen(
                    [
                        sys.executable,
                        str(HOME / "v3.py"),
                        "--state-dir",
                        str(self.legacy.path),
                        "--csv",
                        str(self.source),
                        "_worker",
                        str(fd),
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                    pass_fds=(fd,),
                )
            except OSError:
                s.update(state="failed", reason="internal")
                self.save(s)
                raise Problem("internal") from None
            finally:
                os.close(fd)

    def progress(self, stage, done, mode=None, year=None):
        with self.locked() as s:
            if s["state"] not in ACTIVE:
                raise Problem("invalid_state")
            s.update(stage=stage, done=done, mode=mode, year=year)
            if s["state"] == "stopping":
                s.update(state="paused", reason="user_stop")
                self.save(s)
                return False
            # The control revision changes on actions, not progress ticks.
            write(self.file, encoded(s))
            return True

    def store(self, phase, name, generate):
        def generate_stage(folder):
            data = encoded(generate())
            write(folder / name, data)
            # Pin the next manifest before atomic rename. If interrupted after rename,
            # resume accepts exactly this pending checkpoint, never an untracked folder.
            sha = sha256(encoded({name: sha256(data).hexdigest()})).hexdigest()
            with self.locked() as s:
                if phase in s["seals"] or phase != PHASES[len(s["seals"])]:
                    raise Problem("integrity")
                s["pending"] = [phase, sha]
                write(self.file, encoded(s))

        path = checkpoint(self.path, phase, generate_stage)
        sha = digest(path / "seal.json")
        with self.locked() as s:
            if phase not in s["seals"]:
                if s.get("pending") != [phase, sha]:
                    raise Problem("integrity")
                del s["pending"]
                s["seals"][phase] = sha
            if s["seals"][phase] != sha:
                raise Problem("integrity")
            write(self.file, encoded(s))
        return workflow.load(path, name)

    def execute(self):
        import v3_audit
        import v3_ml as ml

        identity, history = history_snapshot(self.legacy)
        with self.locked() as s:
            if s["fingerprint"] is not None and s["fingerprint"] != identity:
                raise Problem("input_changed")
            validate(self.path, s["seals"])
            s["fingerprint"] = identity
            write(self.file, encoded(s))
        plan = {"identity": identity, "protocol": ml.proposal()}
        frozen = self.store("research", "proposal.json", lambda: dict(plan, frozen=now()))
        if any(frozen[k] != v for k, v in plan.items()):
            raise Problem("integrity")
        folds = {m: [] for m in ml.MODES}
        samples = None
        for i, (mode, year) in enumerate(FOLDS):
            phase = f"{mode}-{year}"
            if not (self.path / phase).exists():
                if not self.progress("model", i, mode, year):
                    return
                if samples is None:
                    samples = ml.prepare(self.source, history)
                    if not self.progress("model", i, mode, year):
                        return
            result = self.store(
                phase,
                "fold.json",
                lambda mode=mode, year=year, samples=samples: ml.fold(samples[mode], mode, year),
            )
            folds[mode].append(result)
        if not self.progress("qa", len(FOLDS)):
            return
        reports = {m: ml.report(group) for m, group in folds.items()}

        def audit():
            try:
                return v3_audit.verify(self.source, self.path, history, reports)
            except ValueError as exc:
                code = str(exc)
                return {
                    "status": "blocked",
                    "error": code if code.startswith("audit_") and len(code) < 80 else "audit_error",
                }

        checks = self.store("qa", "checks.json", audit)
        if checks["status"] != "passed":
            raise Problem("qa_blocked")
        if not self.progress("director", len(FOLDS)):
            return
        decision = ml.decide(reports)
        if self.store("director", "decision.json", lambda: decision) != decision:
            raise Problem("integrity")
        if history_snapshot(self.legacy, load_predictions=False)[0] != identity:
            raise Problem("input_changed")
        with self.locked() as s:
            validate(self.path, s["seals"])
            if s["state"] == "stopping":
                s.update(state="paused", reason="user_stop")
            else:
                s.update(state="finished", reason=decision["reason"], completed=now())
            self.save(s)

    def work(self):
        try:
            self.execute()
        except Exception as exc:  # noqa: BLE001 - retain a resumable state without exposing paths.
            with self.locked() as s:
                reason = str(exc) if isinstance(exc, Problem) else "internal"
                blocked = reason in ("integrity", "qa_blocked")
                s.update(state="blocked" if blocked else "failed", reason=reason)
                self.save(s)

    def reproduce(self):
        import v3_audit
        import v3_ml as ml

        if self.status()["state"] != "finished":
            raise Problem("invalid_state")
        identity, history = history_snapshot(self.legacy)
        plan = workflow.load(self.path / "research", "proposal.json")
        if plan["identity"] != identity or plan["protocol"] != ml.proposal():
            raise Problem("input_changed")
        samples = ml.prepare(self.source, history)
        reports = {}
        with TemporaryDirectory() as tmp:
            for mode in ml.MODES:
                group = []
                for year in ml.engine.YEARS:
                    f = ml.fold(samples[mode], mode, year)
                    folder = f"{mode}-{year}"
                    p = Path(tmp) / folder
                    p.mkdir()
                    write(p / "fold.json", encoded(f))
                    if digest(p / "fold.json") != digest(self.path / folder / "fold.json"):
                        raise Problem("integrity")
                    group.append(f)
                reports[mode] = ml.report(group)
            checks = v3_audit.verify(self.source, Path(tmp), history, reports)
            if checks != workflow.load(self.path / "qa", "checks.json") or ml.decide(
                reports
            ) != workflow.load(self.path / "director", "decision.json"):
                raise Problem("integrity")
        return {"reproduced": True, "folds": len(FOLDS), "audit": checks["status"]}


class Handler(run.Handler):
    def reply(self, status, data, mime="application/json", download=None):
        if self.path == "/" and status == 200:
            data = data.replace(
                b"</head>",
                b'<link rel="stylesheet" href="/v3.css"><script defer src="/v3.js"></script></head>',
            )
        return super().reply(status, data, mime, download)

    def handle_action(self):
        assets = {"/v3.js": "text/javascript", "/v3.css": "text/css"}
        if self.path not in assets and not self.path.startswith("/api/v3/"):
            if self.command != "GET":
                raise Problem("invalid_request")
            return super().handle_action()
        host = self.headers.get("Host")
        if (
            host not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
            or self.headers.get("Origin", "http://" + host) != "http://" + host
            or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
        ):
            raise Problem("unauthorized")
        if self.command == "GET" and self.path in assets:
            return self.reply(
                200, (HOME / "ui" / self.path[1:]).read_bytes(), assets[self.path] + "; charset=utf-8"
            )
        if not hmac.compare_digest(
            self.server.token.encode(), self.headers.get("X-Research-Token", "").encode()
        ):
            raise Problem("unauthorized")
        job = self.server.campaign
        if self.command == "GET" and self.path == "/api/v3/status":
            return self.reply(200, job.status())
        if self.command == "POST" and self.path in ("/api/v3/start", "/api/v3/stop", "/api/v3/resume"):
            action = self.path.split("/")[-1]
            # V2's stop parser is the strict revision-only contract for all V3 commands.
            self.path = "/api/stop"
            job.change(action, self.request_data())
            return self.reply(200, job.status())
        raise Problem("invalid_request")


def server(j, port):
    http = run.server(j, port)
    http.RequestHandlerClass = Handler
    http.campaign = Campaign(j)
    return http


def compare(s):
    print(f"V3 {s['state']} · {s['reason'] or s['stage'] or 'ready'} · {s['done']}/{s['total']} folds")
    print("Previously examined data only. Untouched Brier unavailable (target ≤0.15).")
    for mode in ("standard", "guarded"):
        if not s["results"]:
            break
        r = s["results"][mode]
        best = r["best_control"]
        print(f"{mode} · {r['matched']}/{r['eligible']} matches · {best} {r['controls'][best]:.6f}")
        print("Model                 Matched       All     Gain vs best [95% paired interval]")
        for m in r["rankings"]:
            print(
                f"{m['model']:20} {m['brier']:.6f}  {m['all_brier']:.6f}  {m['gain']:+.6f} [{m['lo']:+.6f}, {m['hi']:+.6f}]"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT, help="Existing V2 campaign root")
    parser.add_argument("--csv", type=Path, default=SOURCE)
    sub = parser.add_subparsers(dest="action", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--port", type=int, default=8714)
    serve.add_argument("--open", action="store_true")
    for name in ("start", "stop", "resume"):
        sub.add_parser(name).add_argument("--wait", action="store_true")
    for name in ("compare", "status", "reproduce"):
        sub.add_parser(name)
    sub.add_parser("_worker").add_argument("fd", type=int)
    args = parser.parse_args()
    legacy = Journal(args.state_dir, args.csv)
    campaign = Campaign(legacy)
    if args.action == "serve":
        with server(legacy, args.port) as http:
            url = f"http://127.0.0.1:{http.server_port}/"
            print(url, flush=True)
            if args.open:
                webbrowser.open(url)
            http.serve_forever()
    elif args.action == "_worker":
        if args.fd < 3 or not os.path.samestat(os.fstat(args.fd), (campaign.path / "worker.lock").stat()):
            raise Problem("invalid_request")
        fcntl.flock(args.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        campaign.work()
    elif args.action == "reproduce":
        print(json.dumps(campaign.reproduce()))
    else:
        if args.action in ("start", "stop", "resume"):
            campaign.change(args.action, {})
            if args.wait:
                while campaign.status()["state"] in ACTIVE:
                    time.sleep(0.25)
        state = campaign.status()
        if args.action == "status":
            print(encoded(state).decode(), end="")
        else:
            compare(state)
        return int(state["state"] in ("failed", "blocked"))


if __name__ == "__main__":
    sys.path.insert(1, str(ROOT))
    os.environ.update(
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        CONFIG_PATH=str(ROOT / "config.example.yaml"),
    )
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (Problem, OSError, ValueError) as exc:
        print(str(exc) if isinstance(exc, Problem) else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
