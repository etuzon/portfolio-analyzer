"""Run the two holding outlook workflows manually or on separate schedules."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from functools import partial
import logging
from threading import Event, RLock, Thread
from typing import Literal
from uuid import uuid4
from zoneinfo import ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Request

from .scheduling import normalize_schedule, schedule_trigger


Mode = Literal["annual", "recent"]
MODES = ("annual", "recent")
ENDPOINT = "/api/company-outlook/holdings"
PREFIX = "holding_outlook"
WRITER_ROLES = {"Admin", "Operator"}
SCHEDULE_FIELDS = {"enabled", "timezone", "schedule_config"}
ITEM_STATUSES = {"scored", "reused", "unavailable", "failed"}
logger = logging.getLogger(__name__)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _job_id(mode):
    return f"holding-outlook-{mode}"


def _writer(request: Request):
    actor = getattr(request.state, "auth_user", None)
    if not actor or actor.get("role") not in WRITER_ROLES or actor.get("must_change_password"):
        raise HTTPException(403, "read_only")
    return actor


class HoldingsOutlookRuns:
    def __init__(self, store_getter, scheduler_getter, owner_authorized, candidates, annual, recent, *,
                 timezone_name="UTC"):
        self._store_getter = store_getter
        self._scheduler_getter = scheduler_getter
        self._owner_authorized = owner_authorized
        self._candidates = candidates
        self._checks = {"annual": annual, "recent": recent}
        self._timezone = timezone_name
        self._lock = RLock()
        self._active = {}
        self._finished = {}

    def _settings(self, mode):
        recurrence = {"frequency": "daily", "hour": 8, "minute": 0}
        if mode == "annual":
            recurrence.update(frequency="weekly", weekdays=[0])
        settings = {"enabled": False, "timezone": self._timezone, "schedule_config": recurrence, "owner_id": ""}
        saved = self._store_getter().get_preference(f"{PREFIX}_{mode}_schedule", {})
        if isinstance(saved, dict):
            settings.update({key: saved[key] for key in settings if key in saved})
        return settings

    @staticmethod
    def _trigger(mode, settings):
        if type(settings["enabled"]) is not bool or not isinstance(settings["timezone"], str):
            raise ValueError("Invalid schedule options")
        recurrence = normalize_schedule(settings["schedule_config"])
        allowed = {"daily", "weekly", "monthly"}
        if mode == "recent":
            allowed.add("hourly")
        if recurrence["frequency"] not in allowed:
            raise ValueError("Unsupported cadence")
        settings["schedule_config"] = recurrence
        return schedule_trigger(recurrence, settings["timezone"])

    def _configure_mode(self, mode):
        scheduler = self._scheduler_getter()
        if scheduler is None:
            return
        job_id = _job_id(mode)
        settings = self._settings(mode)
        if settings["enabled"] is True:
            try:
                trigger = self._trigger(mode, settings)
            except (ValueError, TypeError, KeyError, ZoneInfoNotFoundError):
                logger.warning("Invalid saved holding outlook schedule (%s)", mode)
            else:
                scheduler.add_job(partial(self.run_scheduled, mode), trigger, id=job_id,
                                  replace_existing=True, max_instances=1, coalesce=True,
                                  misfire_grace_time=60)
                return
        if scheduler.get_job(job_id):
            scheduler.remove_job(job_id)

    def configure(self):
        with self._lock:
            for mode in MODES:
                if mode not in self._active:
                    run = self._saved_run(mode)
                    if run and run.get("status") == "running":
                        run.update(status="interrupted", failure_reason="interrupted", finished_at=_now())
                        self._save_run(mode, run)
                self._configure_mode(mode)

    def save_schedule(self, mode, owner_id, payload):
        if set(payload) - SCHEDULE_FIELDS:
            raise HTTPException(400, "invalid_schedule")
        with self._lock:
            saved = self._settings(mode)
            settings = {**saved, **payload, "owner_id": owner_id}
            try:
                self._trigger(mode, settings)
            except (ValueError, TypeError, KeyError, ZoneInfoNotFoundError) as exc:
                if payload.get("enabled") is not False:
                    raise HTTPException(400, "invalid_schedule") from exc
                settings = {**saved, "enabled": False, "owner_id": owner_id}
            self._store_getter().set_preference(f"{PREFIX}_{mode}_schedule", settings)
            self._configure_mode(mode)
            return self.status()

    def _save_run(self, mode, run):
        self._store_getter().set_preference(f"{PREFIX}_{mode}_last_run", deepcopy(run))

    def _saved_run(self, mode):
        run = self._store_getter().get_preference(f"{PREFIX}_{mode}_last_run", None)
        return run if isinstance(run, dict) else None

    def status(self):
        with self._lock:
            result = {"schedules": {}, "runs": {}}
            scheduler = self._scheduler_getter()
            for mode in MODES:
                schedule = self._settings(mode)
                schedule.pop("owner_id")
                job = scheduler.get_job(_job_id(mode)) if scheduler else None
                next_run = getattr(job, "next_run_time", None)
                schedule["next_run"] = next_run.isoformat() if next_run else None
                result["schedules"][mode] = schedule
                run = deepcopy(self._active.get(mode))
                if run is None:
                    run = self._saved_run(mode)
                    if run and run.get("status") == "running":
                        run = {**run, "status": "interrupted", "failure_reason": "interrupted"}
                result["runs"][mode] = run
            return result

    @staticmethod
    def _new_run(trigger):
        return {"id": uuid4().hex, "status": "running", "trigger": trigger,
                "started_at": _now(), "finished_at": None, "total": 0, "checked": 0, "items": []}

    def _start(self, modes, trigger, owner, *, prerequisite=None):
        pending = []
        try:
            for mode in modes:
                if mode in self._active:
                    continue
                run = self._new_run(trigger)
                self._save_run(mode, run)
                self._active[mode] = run
                self._finished[mode] = Event()
                pending.append((mode, run))
            if pending:
                Thread(target=self._work_batch, args=(pending, owner, prerequisite),
                       name=_job_id(pending[0][0]), daemon=True).start()
        except Exception as exc:
            logger.warning("Could not start holding outlook worker (%s)", type(exc).__name__)
            for mode, run in pending:
                self._finish(mode, run, "failed", "worker_start_failed")
            if not pending:
                raise

    def start(self, mode=None):
        with self._lock:
            # A combined run captures holdings once and publishes reports before news.
            prerequisite = self._finished.get("annual") if mode is None else None
            self._start(MODES if mode is None else (mode,), "manual", None, prerequisite=prerequisite)
            return self.status()

    def run_scheduled(self, mode):
        with self._lock:
            if mode in self._active:
                return
            schedule = self._settings(mode)
            if schedule["enabled"] is not True:
                return
            owner = schedule["owner_id"]
            if not owner or not self._owner_authorized(owner):
                run = self._new_run("scheduled")
                self._finish(mode, run, "failed", "owner_not_authorized")
                return
            self._start((mode,), "scheduled", owner)

    def _finish(self, mode, run, status, reason=None):
        with self._lock:
            run.update(status=status, finished_at=_now())
            if reason:
                run["failure_reason"] = reason
            try:
                self._save_run(mode, run)
            finally:
                self._active.pop(mode, None)
                finished = self._finished.pop(mode, None)
                if finished:
                    finished.set()

    def _work_batch(self, pending, owner, prerequisite):
        if prerequisite is not None:
            prerequisite.wait()
        try:
            # Capture the held listings once for this run and preserve input order.
            by_listing = {}
            for candidate in self._candidates():
                symbol = str(candidate["symbol"]).strip().upper()
                market = str(candidate.get("market") or "").strip().upper()
                by_listing.setdefault((symbol, market), candidate)
        except Exception as exc:
            logger.warning("Could not read held companies for outlook checks (%s)", type(exc).__name__)
            for mode, run in pending:
                self._finish(mode, run, "failed", "check_failed")
            return
        for mode, run in pending:
            try:
                self._work(mode, run, owner, by_listing)
            except Exception as exc:
                logger.warning("Could not save holding outlook result (%s, %s)", mode, type(exc).__name__)

    def _work(self, mode, run, owner, by_listing):
        status, reason = "completed", None
        try:
            with self._lock:
                run["total"] = len(by_listing)
                self._save_run(mode, run)
            for (symbol, market), candidate in by_listing.items():
                if owner is not None and not self._owner_authorized(owner):
                    status, reason = "failed", "owner_not_authorized"
                    break
                try:
                    result = self._checks[mode](candidate)
                    if result.get("status") not in ITEM_STATUSES:
                        raise ValueError("Invalid outlook result")
                except Exception as exc:
                    logger.warning("Holding outlook check failed (%s, %s)", mode, type(exc).__name__)
                    result = {"status": "failed", "reason": "check_failed"}
                with self._lock:
                    fields = ("status", "reason", "score", "date", "annual_status", "quarter_status",
                              "annual_reason", "quarter_reason")
                    item = {key: result[key] for key in fields if key in result}
                    run["items"].append({"symbol": symbol, "market": market, **item})
                    run["checked"] += 1
                    self._save_run(mode, run)
            if reason is None:
                statuses = {item["status"] for item in run["items"]}
                reports_available = any(item.get(field) in {"scored", "reused"}
                                        for item in run["items"] for field in ("annual_status", "quarter_status"))
                if statuses == {"failed"} and not reports_available:
                    status = "failed"
                elif statuses & {"failed", "unavailable"}:
                    status = "partial"
        except Exception as exc:
            logger.warning("Holding outlook run interrupted (%s, %s)", mode, type(exc).__name__)
            status, reason = "failed", "check_failed"
        self._finish(mode, run, status, reason)

    def router(self):
        router = APIRouter(tags=["holding outlook runs"])

        @router.get(ENDPOINT)
        def get():
            return self.status()

        @router.post(f"{ENDPOINT}/run", status_code=202)
        def start(request: Request, payload: dict | None = None):
            _writer(request)
            payload = payload or {}
            mode = payload.get("mode")
            if set(payload) - {"mode"} or mode is not None and mode not in MODES:
                raise HTTPException(400, "invalid_run_mode")
            return self.start(mode)

        @router.put(f"{ENDPOINT}/schedules/{{mode}}")
        def schedule(mode: Mode, request: Request, payload: dict):
            return self.save_schedule(mode, _writer(request)["id"], payload)

        return router
