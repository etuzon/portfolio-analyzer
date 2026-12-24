"""Local filesystem journal. One writer per campaign, atomic phase checkpoints."""

import fcntl
import io
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

import director

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
SOURCE = Path("/etuzon/data/finance/accounts-manager/training-datasets/NASDAQ100_Historical_Data.csv")
DEFAULT = HOME / ".work"
EXPECTED = "ebf76e8ab46236f615cd71ab0b28c4ebf113c29c870f35a309018edfa54f208e"
ACTIVE = {"running", "stopping"}


class Problem(Exception):
    pass


def encoded(obj):
    return (json.dumps(obj, allow_nan=False, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


PHASES = {"research", "model", "audit", "qa", "decision"}


def inventory(folder):
    return {
        str(p.relative_to(folder)): digest(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p != folder / "seal.json"
    }


def checkpoint(home, name, generate):
    target = home / name
    if not target.exists():
        with TemporaryDirectory(dir=home, prefix=".stage-") as d:
            temp = Path(d)
            generate(temp)
            write(temp / "seal.json", encoded(inventory(temp)))
            temp.rename(target)
    if not (target / "seal.json").is_file() or (target / "seal.json").read_bytes() != encoded(
        inventory(target)
    ):
        raise Problem("integrity")
    return target


def sealed_files(home):
    if {p.name for p in home.iterdir() if not p.name.startswith(".stage-")} != PHASES:
        raise Problem("integrity")
    for name in PHASES:
        folder = home / name
        if not (folder / "seal.json").is_file() or (folder / "seal.json").read_bytes() != encoded(
            inventory(folder)
        ):
            raise Problem("integrity")
    return {name: value for name, value in inventory(home).items() if name.split("/")[0] in PHASES}


def seal_archive(home, record):
    payload = {name: (home / name).read_bytes() for name in sealed_files(home)}
    payload["result.json"] = encoded(record)
    payload["manifest.sha256"] = "".join(
        f"{sha256(b).hexdigest()}  {name}\n" for name, b in payload.items()
    ).encode()
    out = io.BytesIO()
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
        for name, b in payload.items():
            z.writestr(name, b)
    return out.getvalue()


def initial():
    return {
        "state": "idle",
        "reason": None,
        "revision": 0,
        "stage": None,
        "active_cycle": None,
        "auto": True,
        "codex": False,
        "cycles": [],
        "stagnation": 0,
        "fingerprint": None,
    }


class Journal:
    def __init__(self, path=DEFAULT, source=SOURCE):
        self.path = Path(path).resolve()
        self.source = Path(source).resolve()
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.file = self.path / "f014-state.json"

    def save(self, s):
        s["revision"] += 1
        write(self.file, encoded(s))

    def acquire(self):
        fd = os.open(self.path / "worker.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            return None
        return fd

    @contextmanager
    def locked(self):
        with (self.path / "state.lock").open("a") as guard:
            fcntl.flock(guard, fcntl.LOCK_EX)
            if not self.file.exists():
                if any(self.path.glob("cycle-*")):
                    raise Problem("integrity")
                s = initial()
            else:
                try:
                    s = json.loads(self.file.read_bytes())
                    if s["state"] in ACTIVE:
                        fd = self.acquire()
                        if fd is not None:
                            os.close(fd)
                            s.update(state="failed", reason="interrupted")
                            self.save(s)
                    if (
                        s["state"] not in ACTIVE | {"idle", "paused", "blocked", "finished", "failed"}
                        or len(s["cycles"]) > 5
                        or any(r["cycle"] != i for i, r in enumerate(s["cycles"], 1))
                        or (s["cycles"] and s["stagnation"] != s["cycles"][-1]["stagnation"])
                    ):
                        raise Problem("integrity")
                except (ValueError, KeyError, TypeError):
                    raise Problem("integrity") from None
            yield s

    def status(self):
        import engine

        with self.locked() as s:
            state = s["state"]
            try:
                for record in s["cycles"]:
                    self.archive(record["cycle"], record)
            except Problem:
                state = "blocked"
                s.update(state=state, reason="integrity", cycles=[])
            present = self.source.is_file()
            return dict(
                s,
                dataset={"name": self.source.name, "available": present},
                plans=[
                    {"cycle": i, "model": p["model"], "hypothesis": p["hypothesis"]}
                    for i in range(1, 6)
                    for p in [engine.protocol(i)]
                ],
                codex_available=bool(director.transport.executable()),
                can_start=present and state == "idle",
                can_stop=state == "running",
                can_resume=present and state in ("paused", "failed"),
            )

    def change(self, action, payload):
        with self.locked() as s:
            if payload.get("revision", s["revision"]) != s["revision"]:
                raise Problem("stale")
            if action == "stop":
                if s["state"] not in ACTIVE:
                    raise Problem("invalid_state")
                s.update(state="stopping", stop_requested=True)
                self.save(s)
                return
            if s["state"] in ACTIVE:
                raise Problem("busy")
            if (action, s["state"]) not in (("start", "idle"), ("resume", "paused"), ("resume", "failed")):
                raise Problem("invalid_state")
            auto = payload.get("auto", s["auto"])
            codex = payload.get("codex", s["codex"])
            if (
                type(auto) is not bool
                or type(codex) is not bool
                or action == "resume"
                and codex != s["codex"]
            ):
                raise Problem("invalid_request")
            if not self.source.is_file():
                raise Problem("missing_data")
            if codex and not director.transport.executable():
                raise Problem("codex_error")
            for record in s["cycles"]:
                self.archive(record["cycle"], record)
            fd = self.acquire()
            if fd is None:
                raise Problem("busy")
            try:
                stopping = s["state"] == "failed" and s.get("stop_requested", False)
                s.update(
                    state="stopping" if stopping else "running",
                    stage="prepare",
                    reason=None,
                    stop_requested=stopping,
                    active_cycle=len(s["cycles"]) + 1,
                    auto=auto,
                    codex=codex,
                )
                self.save(s)
                try:
                    subprocess.Popen(
                        [
                            sys.executable,
                            str(HOME / "run.py"),
                            "--state-dir",
                            str(self.path),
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

    def archive(self, number, record=None):
        if record is None:
            with self.locked() as s:
                if not 1 <= number <= len(s["cycles"]):
                    raise Problem("invalid_request")
                record = s["cycles"][number - 1]
        path = self.path / f"cycle-{number}.zip"
        data = path.read_bytes() if path.is_file() else b""
        if not data or sha256(data).hexdigest() != record["sha256"]:
            raise Problem("integrity")
        try:
            with ZipFile(io.BytesIO(data)) as z:
                if z.read("result.json") != encoded({k: v for k, v in record.items() if k != "sha256"}):
                    raise Problem("integrity")
        except (BadZipFile, KeyError):
            raise Problem("integrity") from None
        return data

    def publish(self, s, folder, summary):
        number = s["active_cycle"]
        path = self.path / f"cycle-{number}.zip"
        # Interrupted just after rename: only accept the exact pending result.
        if path.exists():
            with ZipFile(path) as z:
                if z.read("result.json") != encoded(summary):
                    raise Problem("integrity")
                for name, hash_ in sealed_files(folder).items():
                    if sha256(z.read(name)).hexdigest() != hash_:
                        raise Problem("integrity")
        else:
            write(path, seal_archive(folder, summary))
        s["cycles"].append(dict(summary, sha256=digest(path)))
        s.update(stagnation=summary["stagnation"], stage=None, active_cycle=None)
        if summary["audit"] == "blocked":
            s.update(state="blocked", reason="qa_blocked")
        elif summary["action"] == "stop":
            s.update(state="finished", reason=summary["reason"])
        elif s["stop_requested"] or not s["auto"]:
            s.update(state="paused", reason="user_stop" if s["stop_requested"] else "single_cycle")
        else:
            s.update(stage="prepare", active_cycle=number + 1)
        self.save(s)
