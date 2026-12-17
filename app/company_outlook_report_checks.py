"""Run saved company outlook checks on demand or on a recurring schedule."""

from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from datetime import date, datetime, timezone
import logging
from threading import RLock, Thread
from uuid import uuid4
from zoneinfo import ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Request

from .scheduling import normalize_schedule, schedule_trigger


JOB_ID = "company-outlook-report-checks"
ENDPOINT = "/api/company-outlook/report-checks"
SCHEDULE_KEY = "company_outlook_report_check_schedule"
RUN_KEY = "company_outlook_report_check_last_run"
ALERTS_KEY = "company_outlook_report_alerts"
ALERT_FIELDS = ("id", "symbol", "fiscal_date", "filing_date", "detected_at")
SCHEDULE_FIELDS = {"enabled", "alerts_enabled", "schedule_config", "timezone"}
WRITER_ROLES = {"Admin", "Operator"}
logger = logging.getLogger(__name__)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _date(value):
    try:
        return date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def _can_check(item):
    return item.get("actual_direction") in {None, "", "pending"} or (
        item.get("actual_direction") == "inconclusive" and (item.get("actual") or {}).get("retryable") is True
    )


def _new_run(trigger):
    return {
        "id": uuid4().hex, "status": "running", "trigger": trigger, "started_at": _now(),
        "finished_at": None, "total": 0, "checked": 0, "evaluated": 0, "pending": 0,
        "inconclusive": 0, "failed": 0, "alerts": 0, "failed_symbols": [],
    }


def _writer(request: Request):
    actor = getattr(request.state, "auth_user", None)
    if not actor or actor.get("role") not in WRITER_ROLES:
        raise HTTPException(403, "read_only")
    return actor


class CompanyOutlookReportChecks:
    def __init__(self, store_getter, scheduler_getter, owner_authorized, evaluate, *, timezone_name="UTC"):
        self._store_getter = store_getter
        self._scheduler_getter = scheduler_getter
        self._owner_authorized = owner_authorized
        self._evaluate = evaluate
        self._timezone = timezone_name
        self._lock = RLock()
        self._run = None
        self._company_check = False

    def _settings(self):
        defaults = {
            "enabled": False,
            "alerts_enabled": True,
            "timezone": self._timezone,
            "schedule_config": {"frequency": "weekly", "weekdays": [0], "hour": 8, "minute": 0},
            "owner_id": "",
        }
        saved = self._store_getter().get_preference(SCHEDULE_KEY, {})
        if isinstance(saved, dict):
            defaults.update({key: saved[key] for key in defaults if key in saved})
        return defaults

    @staticmethod
    def _trigger(settings):
        if type(settings["enabled"]) is not bool or type(settings["alerts_enabled"]) is not bool:
            raise ValueError("Invalid schedule options")
        config = normalize_schedule(settings["schedule_config"])
        if config["frequency"] not in {"daily", "weekly", "monthly"}:
            raise ValueError("Unsupported schedule frequency")
        settings["schedule_config"] = config
        return schedule_trigger(config, settings["timezone"])

    def configure(self):
        with self._lock:
            scheduler = self._scheduler_getter()
            if scheduler is None:
                return
            settings = self._settings()
            if settings["enabled"] is not True:
                if scheduler.get_job(JOB_ID):
                    scheduler.remove_job(JOB_ID)
                return
            try:
                trigger = self._trigger(settings)
            except (ValueError, TypeError, KeyError, ZoneInfoNotFoundError):
                logger.warning("Company report check schedule has invalid saved settings")
                if scheduler.get_job(JOB_ID):
                    scheduler.remove_job(JOB_ID)
                return
            scheduler.add_job(self.run_scheduled, trigger, id=JOB_ID, replace_existing=True,
                              max_instances=1, coalesce=True, misfire_grace_time=60)

    def save_schedule(self, owner_id, payload):
        if set(payload) - SCHEDULE_FIELDS:
            raise HTTPException(400, "invalid_schedule")
        with self._lock:
            settings = {**self._settings(), **payload, "owner_id": owner_id}
            try:
                self._trigger(settings)
            except (ValueError, TypeError, KeyError, ZoneInfoNotFoundError) as exc:
                raise HTTPException(400, "invalid_schedule") from exc
            self._store_getter().set_preference(SCHEDULE_KEY, settings)
            self.configure()
            return self.status()

    def alerts(self):
        rows = self._store_getter().get_preference(ALERTS_KEY, {})
        if not isinstance(rows, dict):
            return []
        return sorted(
            ({field: row[field] for field in ALERT_FIELDS} for row in rows.values()
             if isinstance(row, dict) and not row.get("dismissed_at")
             and all(isinstance(row.get(field), str) for field in ALERT_FIELDS)),
            key=lambda row: (row["detected_at"], row["id"]), reverse=True,
        )

    def schedule_enabled(self):
        return self._settings()["enabled"] is True

    def dismiss(self, identifier):
        def update(previous):
            rows = previous if isinstance(previous, dict) else {}
            row = rows.get(identifier)
            if not isinstance(row, dict):
                raise HTTPException(404, "report_alert_not_found")
            row.setdefault("dismissed_at", _now())
            return rows

        self._store_getter().update_preference(ALERTS_KEY, update)
        return self.status()

    def status(self):
        with self._lock:
            schedule = self._settings()
            schedule.pop("owner_id", None)
            scheduler = self._scheduler_getter()
            job = scheduler.get_job(JOB_ID) if scheduler else None
            next_run = getattr(job, "next_run_time", None)
            schedule["next_run"] = next_run.isoformat() if next_run else None
            run = deepcopy(self._run) or self._store_getter().get_preference(RUN_KEY, None)
            if not isinstance(run, dict):
                run = None
            elif self._run is None and run.get("status") == "running":
                run = {**run, "status": "failed", "failure_reason": "interrupted"}
            if run:
                run.pop("owner_id", None)
            return {"schedule": schedule, "run": run, "company_report_alerts": self.alerts()}

    @contextmanager
    def company_check(self):
        with self._lock:
            if self._company_check or self._active():
                raise HTTPException(409, "report_check_busy")
            self._company_check = True
        try:
            yield
        finally:
            with self._lock:
                self._company_check = False

    def _active(self):
        return self._run is not None and self._run["status"] == "running"

    def _start(self, trigger, alert_owner="", *, owner=""):
        if self._company_check:
            raise HTTPException(409, "report_check_busy")
        if self._active():
            return
        run = _new_run(trigger)
        run["owner_id"] = owner
        self._store_getter().set_preference(RUN_KEY, deepcopy(run))
        self._run = run
        try:
            Thread(target=self._run_checks, args=(run, alert_owner),
                   name=JOB_ID, daemon=True).start()
        except Exception:
            self._finish(run, "failed", "worker_start_failed")
            raise

    def recover(self):
        """Replay only an interrupted scan with a still-authorized owner.

        Terminal evaluations commit atomically and are skipped by _can_check.
        A disabled or transferred schedule cannot resume another user's work.
        """
        with self._lock:
            previous = self._store_getter().get_preference(RUN_KEY, {})
            if not isinstance(previous, dict) or previous.get("status") != "running" or self._active():
                return
            owner = previous.get("owner_id")
            if not owner or not self._owner_authorized(owner):
                return
            if previous.get("trigger") == "scheduled":
                if self._settings().get("owner_id") == owner:
                    self.run_scheduled()
            elif previous.get("trigger") == "manual":
                self._start("manual", owner=owner)

    def start(self, owner=""):
        with self._lock:
            self._start("manual", owner=owner)
            return self.status()

    def run_scheduled(self):
        with self._lock:
            settings = self._settings()
            if settings["enabled"] is not True or self._active() or self._company_check:
                return
            owner = settings["owner_id"]
            if not owner or not self._owner_authorized(owner):
                logger.info("Company report check skipped because schedule owner cannot write")
                self._run = _new_run("scheduled")
                self._finish(self._run, "failed", "owner_not_authorized")
                return
            self._start("scheduled", owner if settings["alerts_enabled"] is True else "", owner=owner)

    def _notify(self, owner, prediction, report, known):
        fiscal = _date(report.get("fiscal_date"))
        filing = _date(report.get("filing_date"))
        recorded = _date(prediction.get("recorded_at") or prediction.get("created_at"))
        horizon = _date(prediction.get("horizon_date"))
        symbol = str(prediction.get("symbol") or "").strip().upper()
        if not (symbol and fiscal and filing and recorded and recorded < filing <= datetime.now(timezone.utc).date()
                and (not horizon or filing <= horizon)):
            return False
        key = (symbol, fiscal)
        if key in known:
            return False
        with self._lock:
            settings = self._settings()
            if settings["enabled"] is not True or settings["alerts_enabled"] is not True or settings["owner_id"] != owner:
                return False
            identifier = f"{symbol}:{fiscal.isoformat()}"
            record = {"id": identifier, "symbol": symbol, "fiscal_date": fiscal.isoformat(),
                      "filing_date": filing.isoformat(), "detected_at": _now()}
            created = False

            def update(previous):
                nonlocal created
                items = previous if isinstance(previous, dict) else {}
                if identifier not in items:
                    items[identifier] = record
                    created = True
                return items

            self._store_getter().update_preference(ALERTS_KEY, update)
            known.add(key)
            return created

    def _finish(self, run, status, reason=None):
        with self._lock:
            run.update(status=status, finished_at=_now())
            if reason:
                run["failure_reason"] = reason
            self._store_getter().set_preference(RUN_KEY, deepcopy(run))
            self._run = None

    def _run_checks(self, run, alert_owner):
        try:
            saved = self._store_getter().list_company_report_predictions()
            pending = [item for item in saved if _can_check(item)]
            known = {
                (str(item.get("symbol") or "").strip().upper(), _date(item["actual"].get("fiscal_date")))
                for item in saved if _date((item.get("actual") or {}).get("filing_date"))
            }
            with self._lock:
                run["total"] = len(pending)
            report_cache = {}

            def found_report(prediction, report):
                if alert_owner and self._notify(alert_owner, prediction, report, known):
                    with self._lock:
                        run["alerts"] += 1

            for item in pending:
                # A long scan or replay must not retain revoked authority.
                owner = run.get("owner_id")
                if owner and not self._owner_authorized(owner):
                    reason = "owner_not_authorized" if run["trigger"] == "scheduled" else "check_failed"
                    self._finish(run, "failed", reason)
                    return
                if run["trigger"] == "scheduled":
                    current = self._settings()
                    if current["enabled"] is not True or current["owner_id"] != owner:
                        self._finish(run, "skipped")
                        return
                try:
                    result = self._evaluate(item, report_cache, found_report=found_report if alert_owner else None)
                    outcome = ("evaluated" if result.get("accuracy_score") is not None else
                               "pending" if result.get("actual_direction") == "pending" else "inconclusive")
                except Exception as exc:
                    symbol = str(item.get("symbol") or "")
                    logger.warning("Company report check failed (%s)", type(exc).__name__)
                    outcome = "failed"
                with self._lock:
                    run["checked"] += 1
                    run[outcome] += 1
                    if outcome == "failed" and symbol not in run["failed_symbols"]:
                        run["failed_symbols"].append(symbol)
            status = "completed" if not run["failed"] else "failed" if run["failed"] == run["total"] else "partial"
        except Exception as exc:
            logger.warning("Company report checks stopped (%s)", type(exc).__name__)
            self._finish(run, "failed", "check_failed")
        else:
            self._finish(run, status)

    def router(self):
        router = APIRouter(tags=["company report checks"])

        @router.get(ENDPOINT)
        def get():
            return self.status()

        @router.post(ENDPOINT, status_code=202)
        def start(request: Request):
            return self.start(_writer(request)["id"])

        @router.put(f"{ENDPOINT}/schedule")
        def schedule(request: Request, payload: dict):
            return self.save_schedule(_writer(request)["id"], payload)

        @router.post(f"{ENDPOINT}/alerts/{{identifier}}/dismiss")
        def dismiss(identifier: str, request: Request):
            _writer(request)
            return self.dismiss(identifier)

        return router
