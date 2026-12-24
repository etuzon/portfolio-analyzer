#!/usr/bin/env python3
"""F-014 V5. Prior results filings and implied volatility, research only."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
import webbrowser
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory

import run
import v3
import v4
import v5_sources as sources
import workflow
from journal import (
    ACTIVE,
    DEFAULT,
    HOME,
    ROOT,
    SOURCE,
    Journal,
    Problem,
    digest,
    encoded,
    now,
    write,
)

FILES = ("v5.py", "v5_sources.py", "v5_ml.py", "v5_audit.py", "requirements-v5.txt")


def extend_identity(j, base):
    older = v4.extend_identity(j, base)
    folder = j.path / "v4"
    if folder.is_symlink() or not (folder / "f014-state.json").is_file():
        raise Problem("missing_history")
    with v4.Campaign(j).locked() as state:
        if state["state"] != "finished" or set(state["seals"]) != set(v3.PHASES):
            raise Problem("missing_history")
        if state["fingerprint"] != older:
            raise Problem("input_changed")
        v3.validate(folder, state["seals"])
        if workflow.load(folder / "qa", "checks.json")["status"] != "passed":
            raise Problem("integrity")
    sources.verify(j.path / "v5-sources")
    try:
        if version("pyarrow") != "27.0.0":
            raise Problem("missing_dependencies")
    except PackageNotFoundError:
        raise Problem("missing_dependencies") from None
    return dict(
        older,
        v4_seals=state["seals"],
        v5_sources=sources.HASHES,
        pyarrow=version("pyarrow"),
        v5={name: digest(HOME / name) for name in FILES},
    )


class Campaign(v3.Campaign):
    """Preserve the fingerprinted V3 controller and its checkpoint/lease contracts."""

    def __init__(self, legacy):
        self.legacy = legacy
        path = legacy.path / "v5"
        if path.is_symlink():
            raise Problem("integrity")
        Journal.__init__(self, path, legacy.source)

    def preflight(self, s):
        base = super().preflight(dict(s, fingerprint=None))
        identity = extend_identity(self.legacy, base)
        if s["fingerprint"] is not None and s["fingerprint"] != identity:
            raise Problem("input_changed")
        return identity

    def change(self, action, payload):
        if action == "stop":
            return super().change(action, payload)
        with self.locked() as s:
            if payload.get("revision", s["revision"]) != s["revision"]:
                raise Problem("stale")
            if s["state"] in ACTIVE:
                raise Problem("busy")
            if (action, s["state"]) not in {
                ("start", "idle"),
                ("resume", "paused"),
                ("resume", "failed"),
            }:
                raise Problem("invalid_state")
            identity = self.preflight(s)
            fd = self.acquire()
            # A pause is durable just before the previous writer closes its lease.
            # No state change is possible under this journal lock during handoff.
            if fd is None and s["state"] == "paused":
                for _ in range(20):
                    time.sleep(0.01)
                    fd = self.acquire()
                    if fd is not None:
                        break
            if fd is None:
                raise Problem("busy")
            try:
                s.update(
                    fingerprint=identity,
                    state="running",
                    stage="research",
                    reason=None,
                    mode=None,
                    year=None,
                )
                s.setdefault("seals", {})
                self.save(s)
                subprocess.Popen(
                    [
                        sys.executable,
                        str(HOME / "v5.py"),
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
                    pass_fds=(fd,),
                    start_new_session=True,
                )
            except OSError:
                s.update(state="failed", reason="internal")
                self.save(s)
                raise Problem("internal") from None
            finally:
                os.close(fd)

    def reproduce(self):
        if self.status()["state"] != "finished":
            raise Problem("invalid_state")
        with TemporaryDirectory() as tmp:
            self.execute(Path(tmp))
        return {"reproduced": True, "folds": len(v3.FOLDS), "audit": "passed"}

    def execute(self, replay=None):
        import v5_audit
        import v5_ml as ml

        base, history = v3.history_snapshot(self.legacy)
        identity = extend_identity(self.legacy, base)
        with self.locked() as s:
            if identity != s["fingerprint"]:
                raise Problem("input_changed")
            v3.validate(self.path, s["seals"])
        prior, directory = self.legacy.path / "v4", self.legacy.path / "v5-sources"
        plan = {"identity": identity, "protocol": ml.protocol()}
        if replay is None:
            frozen = self.store(
                "research", "proposal.json", lambda: dict(plan, frozen=now())
            )
        else:
            frozen = workflow.load(self.path / "research", "proposal.json")
        if any(frozen[k] != v for k, v in plan.items()):
            raise Problem("integrity")

        def stage(name, file, compute):
            if replay is None:
                return self.store(name, file, compute)
            target = replay / name
            target.mkdir()
            data = encoded(compute())
            if data != (self.path / name / file).read_bytes():
                raise Problem("integrity")
            write(target / file, data)
            return json.loads(data)

        samples = None
        folds = {m: [] for m in ml.previous.MODES}
        for i, (mode, year) in enumerate(v3.FOLDS):
            phase = f"{mode}-{year}"
            if replay is not None or not (self.path / phase).exists():
                if replay is None and not self.progress("model", i, mode, year):
                    return
                if samples is None:
                    samples = ml.prepare(self.source, history, prior, directory)
                    if replay is None and not self.progress("model", i, mode, year):
                        return
            fold = stage(
                phase,
                "fold.json",
                lambda mode=mode, year=year, samples=samples: ml.fold(
                    samples[mode], mode, year
                ),
            )
            folds[mode].append(fold)
        if replay is None and not self.progress("qa", len(v3.FOLDS)):
            return
        reports = {m: ml.report(group) for m, group in folds.items()}

        def audit():
            try:
                return v5_audit.verify(
                    self.source, replay or self.path, prior, directory, reports
                )
            except ValueError as exc:
                code = str(exc)
                return {
                    "status": "blocked",
                    "error": code
                    if code.startswith("audit_") and len(code) < 80
                    else "audit_error",
                }

        checks = stage("qa", "checks.json", audit)
        if checks["status"] != "passed":
            raise Problem("qa_blocked")
        if replay is None and not self.progress("director", len(v3.FOLDS)):
            return
        decision = ml.decide(reports)
        if stage("director", "decision.json", lambda: decision) != decision:
            raise Problem("integrity")
        with self.locked() as s:
            if self.preflight(s) != identity or set(s["seals"]) != set(v3.PHASES):
                raise Problem("integrity")
            if replay is not None:
                return
            if s["state"] == "stopping":
                s.update(state="paused", reason="user_stop")
            else:
                s.update(state="finished", reason=decision["reason"], completed=now())
            self.save(s)


class Handler(v3.Handler):
    def reply(self, status, data, mime="application/json", download=None):
        if self.path == "/" and status == 200:
            data = data.replace(b"<html ", b'<html data-version="5" ', 1)
        return super().reply(status, data, mime, download)

    def handle_action(self):
        if self.path.startswith("/api/v3/"):
            raise Problem("invalid_request")
        # Reuse the exact V3 host, origin, token, size and revision checks.
        if self.path.startswith("/api/v5/"):
            self.path = "/api/v3/" + self.path[len("/api/v5/") :]
        return super().handle_action()


def server(j, port):
    http = run.server(j, port)
    http.RequestHandlerClass = Handler
    http.campaign = Campaign(j)
    return http


def compare(s):
    print(
        f"V5 {s['state']} · {s['reason'] or s['stage'] or 'ready'} · {s['done']}/{s['total']} folds"
    )
    print("Development data only. Untouched Brier unavailable (target ≤0.15).")
    if not s["results"]:
        return
    for mode in ("standard", "guarded"):
        r = s["results"][mode]
        best = r["best_control"]
        print(
            f"{mode} · {r['matched']}/{r['eligible']} matches · {best} {r['controls'][best]:.6f}"
        )
        print(f"Eligible source coverage: {r['coverage']}")
        print(
            "Model             Matched       All   Gain vs V2   Gain vs best [95% paired interval]"
        )
        for m in r["rankings"]:
            print(
                f"{m['model']:16} {m['brier']:.6f}  {m['all_brier']:.6f}   "
                f"{m['comparisons']['cycle_3']['gain']:+.6f}      {m['gain']:+.6f} [{m['lo']:+.6f}, {m['hi']:+.6f}]"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--state-dir",
        type=Path,
        default=DEFAULT,
        help="Existing V2 through V4 campaign root",
    )
    parser.add_argument("--csv", type=Path, default=SOURCE)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("fetch", help="Download the two fixed public sources if missing")
    serve = sub.add_parser("serve")
    serve.add_argument("--port", type=int, default=8716)
    serve.add_argument("--open", action="store_true")
    for name in ("start", "stop", "resume"):
        sub.add_parser(name).add_argument("--wait", action="store_true")
    for name in ("compare", "status", "reproduce"):
        sub.add_parser(name)
    sub.add_parser("_worker").add_argument("fd", type=int)
    args = parser.parse_args()
    legacy = Journal(args.state_dir, args.csv)
    if args.action == "fetch":
        sources.fetch(legacy.path / "v5-sources")
        print("Verified SEC filing and VIX snapshots.")
        return 0
    campaign = Campaign(legacy)
    if args.action == "serve":
        with server(legacy, args.port) as http:
            url = f"http://127.0.0.1:{http.server_port}/"
            print(url, flush=True)
            if args.open:
                webbrowser.open(url)
            http.serve_forever()
    elif args.action == "_worker":
        if args.fd < 3 or not os.path.samestat(
            os.fstat(args.fd), (campaign.path / "worker.lock").stat()
        ):
            raise Problem("invalid_request")
        fcntl.flock(args.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            campaign.work()
        finally:
            os.close(args.fd)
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
        print(
            str(exc) if isinstance(exc, Problem) else type(exc).__name__,
            file=sys.stderr,
        )
        sys.exit(1)
