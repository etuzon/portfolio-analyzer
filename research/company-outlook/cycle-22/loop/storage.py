"""Small standalone SQLite journal. A cycle and its next prompt commit together."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
from zipfile import ZIP_DEFLATED, ZipFile

import backlog
from agents import MODELS, Problem, executable
from contracts import encoded

HOME = Path(__file__).resolve().parent
DEFAULT = HOME / ".work" / "state"
# Initial default prompt before the Director phase, stripped like saved prompts.
LEGACY_DEFAULT_SHA256 = "32bdadc0dae87cf5320d4c389289c71c9536877866357970f5e6eb05dc229d9d"
LIVE = {"starting", "running", "stopping"}
RESUMABLE = {"paused", "failed", "interrupted", "stopped"}
LIMITS = {"max_cycles": (1, 1000), "max_minutes": (0, 100800),
          "max_tokens": (0, 10**9), "stagnation_limit": (1, 100)}
SETTINGS = {"model": "gpt-6.3-astra", "effort": "max", "auto_continue": True,
            "max_cycles": 5, "max_minutes": 0, "max_tokens": 0, "stagnation_limit": 3}
BEST = {"A": "Cycle 21 Pressure Reminder on Cycle 19 Combined",
        "B": "Annual + nine-month operating sign",
        "C": "No change for earnings magnitude"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_prompt():
    return (HOME / "default-prompt.md").read_text(encoding="utf-8")


def fresh():
    return {
        "revision": 0, "settings": dict(SETTINGS), "status": "idle", "stage": "idle",
        "stop_requested": False, "reason": "", "cycle": 23, "active": None,
        "session": {"cycles": 0, "tokens": 0, "started_at": None},
        "next_prompt": default_prompt(),
        "steering": "", "stagnation": 0, "history": [], "best": dict(BEST),
        "charter": (HOME / "charter.md").read_text(encoding="utf-8"),
    }


def validate_settings(data):
    if (type(data) is not dict or data.keys() != SETTINGS.keys()
            or type(data["model"]) is not str or data["model"] not in MODELS
            or data["effort"] not in MODELS[data["model"]]
            or type(data["auto_continue"]) is not bool
            or any(type(data[k]) is not int or not lo <= data[k] <= hi
                   for k, (lo, hi) in LIMITS.items())):
        raise Problem("invalid_settings")


def document(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)


def charter_hash(s):
    return sha256(s["charter"].encode()).hexdigest()


def public(s):
    fields = ("cycle", "status", "summary", "recommendation", "progress", "finished_at",
              "tokens", "next_prompt", "archive_sha256", "reason", "models")
    result = {k: v for k, v in s.items() if k not in ("active", "charter", "history")}
    if s["status"] == "idle":
        # An unstarted journal may still contain the old Cycle 23 seed.
        result["next_prompt"] = default_prompt()
    result["history"] = [
        {k: item[k] for k in fields} | {k: item.get(k) for k in ("comparison", "director", "line_exhausted")}
        for item in s["history"]
    ]
    if s["active"] and s["active"]["context"].get("campaign"):
        result["campaign"] = "checkpoint"
    elif not s["active"] and s["history"] and s["history"][-1].get("campaign"):
        result["campaign"] = "archived"
    if s["active"] and "budget" in s["active"]["context"]:
        result["campaign_budget"] = s["active"]["context"]["budget"]
    elif not s["active"] and s["history"] and "budget" in s["history"][-1]:
        result["campaign_budget"] = s["history"][-1]["budget"]
    result.update(ready=bool(executable()), models=MODELS,
                  checkpoint=bool(s["active"]), charter_sha256=charter_hash(s))
    return result


def package(active, info):
    research = active["research"]
    files = {"charter.md": active["charter"], "prompt.md": active["prompt"],
             "steering.txt": active["steering"], "next-prompt.md": info["next_prompt"],
             "recommendation.md": info["recommendation"]}
    if info["status"] == "passed":
        files["recommendation.md"] += "\n\n" + research["rationale"]
    docs = {"cycle": info, "research": research, "qa": active["qa"],
            "run": {k: active[k] for k in ("cycle", "started_at", "calls", "context", "settings")},
            "models": research["models"], "evidence": research["evidence"],
            "comparisons": research["comparisons"],
            "lessons": {k: research[k] for k in ("failed_approaches", "lessons", "gaps")}}
    docs["run"]["failures"] = active.get("failures", [])
    if "director" in active:
        docs["director"] = active["director"]
    if "strategy" in active:
        docs["strategy"] = active["strategy"]
    for name, value in docs.items():
        files[name + ".json"] = document(value)
    files["manifest.sha256"] = "".join(
        f"{sha256(content.encode()).hexdigest()}  {name}\n" for name, content in files.items())
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return out.getvalue()


class Journal:
    def __init__(self, folder=DEFAULT):
        self.folder = Path(folder).resolve()
        self.backlog = HOME.parents[3] / "BACKLOG.md" if self.folder == DEFAULT else None
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = self.folder / "loop.sqlite3"
        with self.edit() as (_, db):
            db.execute("CREATE TABLE IF NOT EXISTS archives(cycle INTEGER PRIMARY KEY, data BLOB NOT NULL)")

    def lease(self):
        fd = os.open(self.folder / "worker.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            raise Problem("busy")
        return fd

    def recover(self, s):
        if s["status"] in LIVE:
            try:
                fd = self.lease()
            except Problem:
                return
            os.close(fd)
            s.update(status="interrupted", reason="interrupted")

    @contextmanager
    def edit(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY, body BLOB, checksum TEXT)")
            row = db.execute("SELECT body, checksum FROM control WHERE id=1").fetchone()
            if row:
                if sha256(row[0]).hexdigest() != row[1]:
                    raise Problem("integrity")
                state = json.loads(row[0])
                self.recover(state)
            else:
                state = fresh()
            yield state, db
            if not row or encoded(state) != row[0]:
                if row:
                    state["revision"] += 1
                body = encoded(state)
                db.execute("INSERT OR REPLACE INTO control VALUES(1,?,?)",
                           (body, sha256(body).hexdigest()))
            db.commit()
        except sqlite3.DatabaseError as exc:
            raise Problem("integrity") from exc
        finally:
            db.close()

    def snapshot(self, *, sync_backlog=False):
        with self.edit() as (state, _):
            # Serialize retries with cycle commits. A crash after replacement can
            # safely repeat publication because it uses the full saved history.
            if self.backlog and state["history"] and (sync_backlog or state.get("backlog_pending")):
                try:
                    backlog.publish(self.backlog, state["history"])
                except (OSError, ValueError, StopIteration):
                    state["backlog_pending"] = True
                else:
                    state.pop("backlog_pending", None)
            conflict = backlog.conflict(self.backlog, state["history"])
        return public(state) | {"backlog_conflict": conflict}

    def download(self, cycle):
        with self.edit() as (s, db):
            item = next((h for h in s["history"] if h["cycle"] == cycle), None)
            if not item:
                raise Problem("invalid_request")
            return archive_bytes(db, item)


def archive_bytes(db, item):
    row = db.execute("SELECT data FROM archives WHERE cycle=?", (item["cycle"],)).fetchone()
    if not row or sha256(row[0]).hexdigest() != item["archive_sha256"]:
        raise Problem("integrity")
    return row[0]


def archived_prompt(db, item):
    with ZipFile(BytesIO(archive_bytes(db, item))) as archive:
        return archive.read("prompt.md").decode("utf-8")


def comparison_history(s, *, compact=False):
    """Keep every cycle visible, including pre-controller studies and failed reviews."""
    def excerpt(value):
        return value if len(value) <= 350 else value[:350] + "… [excerpt only]"

    rows = []
    for index, item in enumerate(s["history"]):
        review = item.get("comparison")
        row = {"cycle": item["cycle"], "qa": item["status"], "research_progress": item["progress"],
               "pause_reason": item["reason"]}
        if item.get("director"):
            decision = item["director"]
            row["line_exhausted"] = item.get("line_exhausted")
            row["director"] = (dict(action=decision["action"], current_line=decision.get("current_line"),
                                    rationale=excerpt(decision["rationale"]),
                                    stop_when=excerpt(decision["stop_when"]))
                               if compact else decision)
        if review:
            if compact and index < len(s["history"]) - 1:
                row.update(change=excerpt(review["change"]), advice=review["advice"],
                           rationale=excerpt(review["rationale"]), stop_when=review["stop_when"])
                for key in "ABC":
                    effect = review[key]
                    row[key] = dict(effect, evidence=excerpt(effect["evidence"]))
            else:
                row.update(review)
        else:
            # Earlier archives lack paired assessments. Preserve objections, not draft claims.
            row.update(effects="not_comparable", review=excerpt(item["recommendation"]) if compact
                       and index < len(s["history"]) - 1
                       else item["recommendation"])
        rows.append(row)
    return {"cycles_1_to_22": (HOME / "comparison-history.md").read_text(encoding="utf-8"),
            "cycles_since_22": rows, "incumbents": s["best"], "prospective_credit": 0}


def memory(db, s):
    # Preserve the complete archive. Bound what is sent to a fresh model. Include
    # the latest reviewed version per objective even if recent attempts failed.
    past = s["history"]
    latest = {}
    for h in reversed(past):
        if h["status"] == "passed" and h["models"]:
            with ZipFile(BytesIO(archive_bytes(db, h))) as archive:
                for model in json.loads(archive.read("models.json")):
                    latest.setdefault(model["objective"], model)
            if len(latest) == 3:
                break
    context = {"incumbents": s["best"], "scope": "discovery only",
               "comparison_history": comparison_history(s, compact=True),
               "latest_reviewed_experiments": latest, "cycles_before_window": max(0, len(past)-20),
               "lessons": [h["memory"] for h in past[-20:]]}
    context["ranked_directions"] = True
    context["retired_lines"] = list(dict.fromkeys(
        h["director"]["current_line"] for h in past
        if h.get("director") and h["director"].get("current_line")
        and (h["director"]["action"] == "abandon" or h.get("line_exhausted"))))
    if past and past[-1].get("director"):
        context["previous_director"] = past[-1]["director"]
    if past and "use_default_prompt" not in s:
        # Identify the original choice once when resuming a pre-upgrade run.
        original = archived_prompt(db, past[0]).strip()
        s["use_default_prompt"] = original in (
            (HOME / "seed.md").read_text(encoding="utf-8").strip(), default_prompt().strip()
        ) or sha256(original.encode()).hexdigest() == LEGACY_DEFAULT_SHA256
    if past and s["use_default_prompt"]:
        # Keep the saved correction or follow-up as the specific task.
        context["default_prompt"] = default_prompt()
    return context
