"""Bounded, ephemeral progress receipts, owned by the initiating user.

Receipts contain stages and attempt counts only, never prompts or tool data.
"""
from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock
import time


class AssistantProgress:
    def __init__(self, *, capacity=512, retention_seconds=600):
        self.capacity = capacity
        self.retention_seconds = retention_seconds
        self._lock = RLock()
        self._jobs = {}

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _prune(self):
        now = time.monotonic()
        for key, (stamp, job) in list(self._jobs.items()):
            ttl = self.retention_seconds if job["status"] in {"completed", "failed"} else 3600
            if now - stamp > ttl:
                del self._jobs[key]

    def start(self, user_id, request_id):
        with self._lock:
            self._prune()
            key = (user_id, request_id)
            if key in self._jobs:
                return False
            while len(self._jobs) >= self.capacity:
                del self._jobs[next(iter(self._jobs))]
            now = self._now()
            self._jobs[key] = (time.monotonic(), {
                "request_id": request_id, "status": "running", "stage": "preparing",
                "model_requests": 0, "rest_requests": 0,
                "started_at": now, "updated_at": now,
            })
            return True

    def event(self, user_id, request_id, event, **fields):
        with self._lock:
            entry = self._jobs.get((user_id, request_id))
            if not entry:
                return
            job = entry[1]
            if job["status"] in {"completed", "failed"}:
                return
            stage = None
            if event == "model_request":
                job["model_requests"] += 1
                stage = "writing" if fields.get("tools_enabled") is False else "model"
            elif event == "tool_request":
                stage = "reading"
            elif event == "rest_request":
                job["rest_requests"] += 1
                stage = "reading"
            elif event == "model_retry":
                stage = "retrying"
                retry = fields.get("retry")
                if type(retry) is int and 1 <= retry <= 3:
                    job["retry"] = retry
            elif event == "answer_saving":
                stage = "saving"
            elif event in {"request_completed", "request_failed"}:
                stage = "completed" if event == "request_completed" else "failed"
                job["status"] = stage
            if stage:
                job["stage"] = stage
                if stage != "retrying":
                    job.pop("retry", None)
                job["updated_at"] = self._now()
                self._jobs[(user_id, request_id)] = (time.monotonic(), job)

    def get(self, user_id, request_id):
        with self._lock:
            self._prune()
            entry = self._jobs.get((user_id, request_id))
            return deepcopy(entry[1]) if entry else None
