from __future__ import annotations

import json
import math
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Callable
from uuid import uuid4

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import data_dir
from .technical_patterns import RULES as TECHNICAL_RULES


ALERT_JOB_ID = "daily-alert-evaluation"
ALERT_SIGNALS = {
    "buy": "Buy signal",
    "sell": "Sell signal",
    "watch": "Watch signal",
}
ALERT_OPERATORS = {
    ">": "Greater than",
    ">=": "Greater than or equal",
    "<": "Less than",
    "<=": "Less than or equal",
    "=": "Equal to",
}
ALERT_METRICS = {
    "dividend_yield_percent": {"label": "Dividend yield", "unit": "%", "group": "Income", "digits": 2, "guidance": {"description": "Annual cash dividends per share divided by the current share price.", "example": "Dividend yield > 2.5%", "use": "Shows the current income rate; it does not prove the dividend is safe."}},
    "dividend_growth_percent": {"label": "Dividend growth", "unit": "%", "group": "Income", "digits": 1, "guidance": {"description": "Change in annual dividends compared with the prior year.", "example": "Dividend growth > 5%", "use": "Shows whether shareholder payouts are increasing or shrinking."}},
    "market_cap_millions": {"label": "Market cap", "unit": "M", "group": "Valuation", "digits": 0, "guidance": {"description": "Total market value of all company shares, in USD millions.", "example": "Market cap > $10,000M", "use": "Separates large established companies from smaller-company risk."}},
    "annual_net_income_millions": {"label": "Annual net profit", "unit": "M", "group": "Statements", "digits": 0, "guidance": {"description": "Profit after expenses and tax in the latest annual statement, in USD millions.", "example": "Annual net profit > $500M", "use": "Confirms that reported earnings are positive and material."}},
    "profit_market_cap_percent": {"label": "Profit / market cap", "unit": "%", "group": "Valuation", "digits": 2, "guidance": {"description": "Latest annual net profit divided by market capitalization; an earnings-yield-like measure.", "example": "Profit / market cap > 5%", "use": "Compares earnings to valuation, but is not a valuation recommendation."}},
    "price_earnings_ratio": {"label": "Price / earnings", "unit": "×", "group": "Valuation", "digits": 2, "guidance": {"description": "Market capitalization divided by latest annual net profit.", "example": "P/E < 20", "use": "Shows how much investors pay for each unit of current earnings."}},
    "revenue_growth_percent": {"label": "Revenue growth", "unit": "%", "group": "Statements", "digits": 1, "guidance": {"description": "Year-over-year change in sales from the latest annual statement.", "example": "Revenue growth > 10%", "use": "Shows whether customer demand and company scale are expanding."}},
    "net_income_growth_percent": {"label": "Profit growth", "unit": "%", "group": "Statements", "digits": 1, "guidance": {"description": "Year-over-year change in net profit from the latest annual statement.", "example": "Profit growth > 10%", "use": "Shows whether earnings are improving faster or slower than before."}},
    "net_margin_percent": {"label": "Net margin", "unit": "%", "group": "Statements", "digits": 1, "guidance": {"description": "Net profit as a percentage of revenue.", "example": "Net margin > 15%", "use": "Shows how much of each sales dollar remains after all expenses."}},
    "free_cash_flow_millions": {"label": "Free cash flow", "unit": "M", "group": "Cash flow", "digits": 0, "guidance": {"description": "Cash left after operating costs and capital spending, in USD millions.", "example": "Free cash flow > $250M", "use": "Shows cash available for debt reduction, dividends, buybacks, or reinvestment."}},
    "free_cash_flow_yield_percent": {"label": "Free-cash-flow yield", "unit": "%", "group": "Cash flow", "digits": 2, "guidance": {"description": "Free cash flow divided by market capitalization.", "example": "FCF yield > 4%", "use": "Compares cash generation with the price investors pay for the business."}},
    "debt_to_revenue_percent": {"label": "Debt / revenue", "unit": "%", "group": "Balance sheet", "digits": 1, "guidance": {"description": "Total debt as a percentage of annual revenue.", "example": "Debt / revenue < 100%", "use": "Flags leverage relative to the size of the business."}},
    "current_ratio": {"label": "Current ratio", "unit": "ratio", "group": "Balance sheet", "digits": 2, "guidance": {"description": "Current assets divided by current liabilities.", "example": "Current ratio > 1.5", "use": "Indicates short-term liquidity; it is not a complete solvency test."}},
    "unrealized_profit_percent": {"label": "Holding unrealized P/L", "unit": "%", "group": "Portfolio", "digits": 1, "guidance": {"description": "Current gain or loss on your holding relative to its cost basis.", "example": "Unrealized P/L < -15%", "use": "Highlights positions needing review; it is not a sell instruction."}},
    "holding_allocation_percent": {"label": "Portfolio allocation", "unit": "%", "group": "Portfolio", "digits": 1, "guidance": {"description": "This holding's percentage of total portfolio value.", "example": "Portfolio allocation > 10%", "use": "Identifies concentration and position-sizing risk."}},
    "price_vs_ma30_percent": {"label": "Price vs MA 30", "unit": "%", "group": "Market", "digits": 1, "guidance": {"description": "Current price relative to its 30-trading-day moving average.", "example": "Price vs MA 30 > 5%", "use": "Shows short-term price momentum relative to its recent trend."}},
    "ma30_slope_percent": {"label": "MA 30 slope", "unit": "%", "group": "Market", "digits": 2, "guidance": {"description": "Recent direction of the 30-trading-day moving average.", "example": "MA 30 slope > 0%", "use": "Shows whether the recent trend is rising or falling."}},
    "relative_volume_20d": {"label": "Relative volume vs 20D", "unit": "×", "group": "Market", "digits": 2, "guidance": {"description": "Today's volume divided by the average volume over 20 trading days.", "example": "Relative volume > 1.5×", "use": "Flags unusually active trading that can confirm or challenge a price move."}},
    "confirmed_breakout": {"label": "Confirmed resistance breakout", "unit": "1=yes", "group": "Market", "digits": 0, "guidance": {"description": "Whether price crossed a derived resistance level with confirmation.", "example": "Confirmed breakout = 1", "use": "Flags a technical event for research; resistance levels are estimates."}},
    "price_from_high_1y_percent": {"label": "Price from 1Y high", "unit": "%", "group": "Market", "digits": 1, "guidance": {"description": "Current price distance from the highest price in the last year.", "example": "Price from 1Y high < -20%", "use": "Shows drawdown from the annual peak, not whether a stock is cheap."}},
    "price_from_high_3y_percent": {"label": "Price from 3Y high", "unit": "%", "group": "Market", "digits": 1, "guidance": {"description": "Current price distance from the highest price in the last 3 years, as a percentage. Incomplete history is unavailable.", "example": "Price from 3Y high < -20%", "use": "Values below -20% are more than 20% below the 3-year high; values above -20% are closer to that high."}},
    "price_from_high_5y_percent": {"label": "Price from 5Y high", "unit": "%", "group": "Market", "digits": 1, "guidance": {"description": "Current price distance from the highest price in the last 5 years, as a percentage. Incomplete history is unavailable.", "example": "Price from 5Y high < -20%", "use": "Values below -20% are more than 20% below the 5-year high; values above -20% are closer to that high."}},
}


ALERT_METRICS.update({
    f"technical_{key}": {
        "label": label, "unit": "", "group": "Technical patterns", "digits": 0,
        "guidance": {
            "description": "A value of 1 means the chart rule confirmed on the latest completed US session.",
            "example": f"{label} = 1",
            "use": "Check the marker on the price chart. Missing or stale data cannot trigger this condition.",
        },
    }
    for key, label in TECHNICAL_RULES.items()
})


def alert_rule_options() -> dict[str, Any]:
    return {
        "metrics": [{"key": key, **value} for key, value in ALERT_METRICS.items()],
        "operators": [{"key": key, "label": label} for key, label in ALERT_OPERATORS.items()],
        "signals": [{"key": key, "label": label} for key, label in ALERT_SIGNALS.items()],
        "match_modes": [
            {"key": "all", "label": "Match all conditions"},
            {"key": "any", "label": "Match any condition"},
        ],
    }


class AlertStore:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "alerts.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()

    def list_rules(self) -> list[dict[str, Any]]:
        with self._lock:
            data = self._read()
            suppressed = self._suppressed_keys(data)
            rules = [self._normalize_stored_rule(rule) for rule in data.get("rules", [])]
            for rule in rules:
                previous = rule.get("last_matches") or []
                rule["last_matches"] = [match for match in previous if self._signal_key(match) not in suppressed]
                if len(previous) != len(rule["last_matches"]) and rule.get("last_status") != "Running":
                    count = len(rule["last_matches"])
                    rule["last_status"] = f"{count} match{'es' if count != 1 else ''}" if count else "No matches"
            return rules

    def settings(self) -> dict[str, int]:
        with self._lock:
            raw = self._read().get("settings", {}).get("dismissal_days", 60)
            days = raw if type(raw) is int and 1 <= raw <= 3650 else 60
            return {"dismissal_days": days}

    def save_settings(self, payload: dict[str, Any]) -> dict[str, int]:
        days = payload.get("dismissal_days")
        if type(days) is not int or not 1 <= days <= 3650:
            raise ValueError("Dismissal days must be a whole number from 1 to 3650")
        with self._lock:
            data = self._read()
            data.setdefault("settings", {})["dismissal_days"] = days
            self._write(data)
        return {"dismissal_days": days}

    @staticmethod
    def _signal_key(signal: dict[str, Any]) -> tuple[str, str]:
        if not isinstance(signal, dict):
            return "", ""
        return str(signal.get("symbol") or "").strip().upper(), str(signal.get("signal") or "watch").lower()

    @staticmethod
    def _active_dismissals(data: dict[str, Any]) -> list[dict[str, Any]]:
        now = datetime.fromisoformat(_now().replace("Z", "+00:00"))
        active = []
        for row in data.get("dismissals") or []:
            try:
                if datetime.fromisoformat(str(row["expires_at"]).replace("Z", "+00:00")) > now:
                    active.append(row)
            except (KeyError, ValueError, TypeError):
                continue
        return active

    def _suppressed_keys(self, data: dict[str, Any]) -> set[tuple[str, str]]:
        return {self._signal_key(row) for row in self._active_dismissals(data)}

    def list_dismissals(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._active_dismissals(self._read())

    def dismiss_signal(self, payload: dict[str, Any]) -> dict[str, Any]:
        symbol, signal = self._signal_key(payload)
        if not re.fullmatch(r"[A-Z0-9_^.=-]{1,80}", symbol) or payload.get("signal") not in ALERT_SIGNALS:
            raise ValueError("A valid stock symbol and signal type are required")
        with self._lock:
            data = self._read()
            active = self._active_dismissals(data)
            existing = next((row for row in active if self._signal_key(row) == (symbol, signal)), None)
            if existing:
                return existing  # Retried requests must not extend the expiry.
            now = datetime.fromisoformat(_now().replace("Z", "+00:00"))
            days = self.settings()["dismissal_days"]
            dismissed = {"symbol": symbol, "signal": signal, "days": days,
                         "dismissed_at": now.isoformat(), "expires_at": (now + timedelta(days=days)).isoformat()}
            data["dismissals"] = [*active, dismissed]
            self._write(data)
            return dismissed

    def list_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            runs = self._read().get("runs", [])
        return list(reversed(runs[-max(1, min(int(limit or 20), 100)) :]))

    def add_rule(self, payload: dict[str, Any]) -> dict[str, Any]:
        rule = self._validated_rule(payload, rule_id=str(uuid4()), created_at=_now())
        with self._lock:
            data = self._read()
            data.setdefault("rules", []).append(rule)
            self._write(data)
        return rule

    def update_rule(self, rule_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            data = self._read()
            rules = data.setdefault("rules", [])
            for index, stored in enumerate(rules):
                if stored.get("id") != rule_id:
                    continue
                merged = {**stored, **payload, "id": rule_id, "created_at": stored.get("created_at") or _now()}
                updated = self._validated_rule(merged, rule_id=rule_id, created_at=merged["created_at"])
                for key in ["last_run", "last_matches", "last_status", "last_missing_count"]:
                    if key in stored:
                        updated[key] = stored[key]
                rules[index] = updated
                self._write(data)
                return updated
        return None

    def delete_rule(self, rule_id: str) -> bool:
        with self._lock:
            data = self._read()
            before = len(data.setdefault("rules", []))
            data["rules"] = [rule for rule in data["rules"] if rule.get("id") != rule_id]
            changed = len(data["rules"]) != before
            if changed:
                self._write(data)
            return changed

    def evaluate(
        self,
        rows: list[dict[str, Any]],
        metadata: dict[str, Any] | None = None,
        rule_ids: set[str] | None = None,
        include_disabled: bool = False,
        run_id: str | None = None,
    ) -> list[dict[str, Any]]:
        run_at = _now()
        safe_rows = [row for row in rows if isinstance(row, dict) and str(row.get("symbol") or "").strip()]
        results: list[dict[str, Any]] = []
        with self._lock:
            data = self._read()
            suppressed = self._suppressed_keys(data)
            for stored_rule in data.setdefault("rules", []):
                rule = self._normalize_stored_rule(stored_rule)
                stored_rule.update(rule)
                if rule_ids is not None and rule.get("id") not in rule_ids:
                    continue
                if not include_disabled and not rule.get("enabled", True):
                    continue
                conditions = rule.get("conditions") or []
                if not conditions:
                    stored_rule["last_run"] = run_at
                    stored_rule["last_matches"] = []
                    stored_rule["last_status"] = "Needs at least one condition"
                    stored_rule["last_missing_count"] = 0
                    results.append({"rule": dict(stored_rule), "matches": []})
                    continue
                matches: list[dict[str, Any]] = []
                missing_count = 0
                for row in safe_rows:
                    if (str(row.get("symbol") or "").strip().upper(), str(rule.get("signal") or "watch")) in suppressed:
                        continue
                    match, reasons, missing_metrics = self._matches_rule(row, rule)
                    missing_count += int(bool(missing_metrics))
                    if match:
                        matches.append(self._match_out(row, rule, reasons, missing_metrics, run_at))
                stored_rule["last_run"] = run_at
                stored_rule["last_matches"] = matches
                stored_rule["last_status"] = f"{len(matches)} match{'es' if len(matches) != 1 else ''}" if matches else "No matches"
                stored_rule["last_missing_count"] = missing_count
                results.append({"rule": dict(stored_rule), "matches": matches})
            run = {
                "id": run_id or str(uuid4()),
                "run_at": run_at,
                "status": "completed",
                "evaluated_symbols": len(safe_rows),
                "matched_signals": sum(len(result["matches"]) for result in results),
                "rules_evaluated": len(results),
                "rule_results": [
                    {
                        "rule_id": result["rule"].get("id"),
                        "name": result["rule"].get("name"),
                        "signal": result["rule"].get("signal"),
                        "matches": [item.get("symbol") for item in result["matches"]],
                    }
                    for result in results
                ],
                "metadata": metadata or {},
            }
            runs = data.setdefault("runs", [])
            if run_id and any(existing.get("id") == run_id for existing in runs):
                runs = [run if existing.get("id") == run_id else existing for existing in runs]
            else:
                runs.append(run)
            data["runs"] = runs[-100:]
            self._write(data)
        return results

    def mark_running(
        self,
        rule_ids: set[str] | None = None,
        include_disabled: bool = False,
    ) -> str:
        """Persist a visible running state before an asynchronous evaluation starts."""
        run_at = _now()
        run_id = str(uuid4())
        with self._lock:
            data = self._read()
            selected = []
            for stored_rule in data.setdefault("rules", []):
                rule = self._normalize_stored_rule(stored_rule)
                stored_rule.update(rule)
                if rule_ids is not None and rule.get("id") not in rule_ids:
                    continue
                if not include_disabled and not rule.get("enabled", True):
                    continue
                stored_rule["last_run"] = run_at
                stored_rule["last_matches"] = []
                stored_rule["last_missing_count"] = 0
                stored_rule["last_status"] = "Running"
                stored_rule["last_run_id"] = run_id
                stored_rule["last_progress"] = {"phase": "starting", "completed": 0, "total": 0}
                selected.append({"rule_id": stored_rule.get("id"), "name": stored_rule.get("name")})
            runs = data.setdefault("runs", [])
            runs.append({
                "id": run_id,
                "run_at": run_at,
                "status": "running",
                "evaluated_symbols": 0,
                "matched_signals": 0,
                "rules_evaluated": len(selected),
                "rule_results": selected,
                "progress": {"phase": "starting", "completed": 0, "total": 0},
                "metadata": {},
            })
            data["runs"] = runs[-100:]
            self._write(data)
        return run_id

    def update_progress(self, run_id: str, rule_ids: set[str], phase: str, completed: int = 0, total: int = 0) -> None:
        """Make progress durable so reopening the panel shows the live job state."""
        progress = {"phase": str(phase), "completed": max(int(completed), 0), "total": max(int(total), 0)}
        with self._lock:
            data = self._read()
            changed = False
            for stored_rule in data.setdefault("rules", []):
                if stored_rule.get("id") in rule_ids and stored_rule.get("last_run_id") == run_id and stored_rule.get("last_status") == "Running":
                    stored_rule["last_progress"] = progress
                    changed = True
            for run in data.setdefault("runs", []):
                if run.get("id") == run_id and run.get("status") == "running":
                    run["progress"] = progress
                    run["evaluated_symbols"] = progress["completed"]
                    changed = True
            if changed:
                self._write(data)

    def record_failure(
        self,
        error: str,
        metadata: dict[str, Any] | None = None,
        rule_ids: set[str] | None = None,
        include_disabled: bool = False,
        run_id: str | None = None,
    ) -> dict[str, Any]:
        run_at = _now()
        message = str(error or "Rule check failed")[:200]
        with self._lock:
            data = self._read()
            enabled_rules = 0
            for stored_rule in data.setdefault("rules", []):
                rule = self._normalize_stored_rule(stored_rule)
                stored_rule.update(rule)
                if rule_ids is not None and rule.get("id") not in rule_ids:
                    continue
                if not include_disabled and not rule.get("enabled", True):
                    continue
                enabled_rules += 1
                stored_rule["last_run"] = run_at
                stored_rule["last_matches"] = []
                stored_rule["last_status"] = message
            run = {
                "id": run_id or str(uuid4()),
                "run_at": run_at,
                "status": "failed",
                "evaluated_symbols": 0,
                "matched_signals": 0,
                "rules_evaluated": enabled_rules,
                "rule_results": [],
                "error": message,
                "metadata": metadata or {},
            }
            runs = data.setdefault("runs", [])
            if run_id and any(existing.get("id") == run_id for existing in runs):
                runs = [run if existing.get("id") == run_id else existing for existing in runs]
            else:
                runs.append(run)
            data["runs"] = runs[-100:]
            self._write(data)
        return run

    def _matches_rule(self, row: dict[str, Any], rule: dict[str, Any]) -> tuple[bool, list[dict[str, Any]], list[str]]:
        checks: list[dict[str, Any]] = []
        missing_metrics: list[str] = []
        for condition in rule.get("conditions") or []:
            metric = condition["metric"]
            raw_value = row.get(metric)
            value = _number(raw_value)
            if value is None:
                missing_metrics.append(metric)
                checks.append({"metric": metric, "operator": condition["operator"], "threshold": condition["value"], "value": None, "matched": False})
                continue
            matched = _compare(value, condition["operator"], float(condition["value"]))
            checks.append({"metric": metric, "operator": condition["operator"], "threshold": condition["value"], "value": value, "matched": matched})
        matches = [check["matched"] for check in checks]
        passed = all(matches) if rule.get("match_mode") == "all" else any(matches)
        reasons = [check for check in checks if check["matched"]]
        return bool(checks and passed), reasons, missing_metrics

    def _match_out(
        self,
        row: dict[str, Any],
        rule: dict[str, Any],
        reasons: list[dict[str, Any]],
        missing_metrics: list[str],
        run_at: str,
    ) -> dict[str, Any]:
        return {
            "symbol": str(row.get("symbol") or "").upper(),
            "name": str(row.get("name") or row.get("symbol") or ""),
            "signal": rule.get("signal") or "watch",
            "rule_id": rule.get("id"),
            "rule_name": rule.get("name"),
            "matched_at": run_at,
            "accounts": row.get("accounts") or [],
            "market_value": _number(row.get("market_value")),
            "currency": str(row.get("currency") or ""),
            "reasons": reasons,
            "missing_metrics": missing_metrics,
            "missing": row.get("missing") or [],
        }

    def _validated_rule(self, payload: dict[str, Any], rule_id: str, created_at: str) -> dict[str, Any]:
        name = str(payload.get("name") or "Untitled signal rule").strip()[:120]
        signal = str(payload.get("signal") or "watch").lower()
        if signal not in ALERT_SIGNALS:
            raise ValueError("Signal must be buy, sell, or watch")
        match_mode = str(payload.get("match_mode") or "all").lower()
        if match_mode not in {"all", "any"}:
            raise ValueError("Match mode must be all or any")
        conditions = self._validated_conditions(payload.get("conditions"))
        if not conditions:
            raise ValueError("Add at least one financial condition")
        return {
            "id": rule_id,
            "name": name,
            "enabled": bool(payload.get("enabled", True)),
            "signal": signal,
            "scope": "portfolio",
            "match_mode": match_mode,
            "conditions": conditions,
            "notification": payload.get("notification") if isinstance(payload.get("notification"), dict) else {"channels": ["dashboard"]},
            "created_at": created_at,
            "last_run": payload.get("last_run"),
            "last_matches": payload.get("last_matches") if isinstance(payload.get("last_matches"), list) else [],
            "last_status": str(payload.get("last_status") or "Not run"),
            "last_missing_count": int(_number(payload.get("last_missing_count")) or 0),
        }

    def _validated_conditions(self, raw_conditions: Any) -> list[dict[str, Any]]:
        if not isinstance(raw_conditions, list):
            return []
        conditions: list[dict[str, Any]] = []
        for raw in raw_conditions[:12]:
            if not isinstance(raw, dict):
                continue
            metric = str(raw.get("metric") or "").strip()
            operator = str(raw.get("operator") or ">").strip()
            value = _number(raw.get("value"))
            if metric not in ALERT_METRICS:
                raise ValueError(f"Unsupported alert metric: {metric or 'blank'}")
            if operator not in ALERT_OPERATORS:
                raise ValueError(f"Unsupported alert operator: {operator}")
            if value is None:
                raise ValueError("Every alert condition needs a numeric value")
            if metric.startswith("technical_") and (operator != "=" or value != 1 or isinstance(raw["value"], bool)):
                raise ValueError("Technical patterns require a confirmed signal (= 1).")
            conditions.append({"metric": metric, "operator": operator, "value": value})
        return conditions

    def _normalize_stored_rule(self, stored: dict[str, Any]) -> dict[str, Any]:
        rule = dict(stored)
        rule.setdefault("signal", "watch")
        rule.setdefault("scope", "portfolio")
        rule.setdefault("match_mode", "all")
        if not isinstance(rule.get("conditions"), list):
            rule["conditions"] = _legacy_conditions(rule.get("criteria"))
        rule.setdefault("last_matches", [])
        rule.setdefault("last_status", "Not run")
        rule.setdefault("last_missing_count", 0)
        return rule

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"rules": [], "runs": []}
        try:
            value = json.loads(self.path.read_text())
            return value if isinstance(value, dict) else {"rules": [], "runs": []}
        except (json.JSONDecodeError, OSError):
            return {"rules": [], "runs": []}

    def _write(self, data: dict[str, Any]) -> None:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=self.path.parent, prefix=f".{self.path.name}.", delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(data, stream, indent=2, default=str)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


def start_scheduler(alert_store: AlertStore, evaluate_alerts: Callable[[], Any], alert_config: dict[str, Any], capture_history=None) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=alert_config.get("timezone") or "UTC")
    expression = alert_config.get("schedule") or "0 7 * * *"
    trigger = CronTrigger.from_crontab(expression, timezone=alert_config.get("timezone") or "UTC")
    scheduler.add_job(evaluate_alerts, trigger, id=ALERT_JOB_ID, replace_existing=True, max_instances=1, coalesce=True)
    if capture_history:
        scheduler.add_job(
            capture_history,
            CronTrigger(minute=55, hour=23),
            id="daily-history-snapshot",
            replace_existing=True,
        )
    scheduler.start()
    return scheduler


def _legacy_conditions(criteria: Any) -> list[dict[str, Any]]:
    if not isinstance(criteria, dict):
        return []
    conditions: list[dict[str, Any]] = []
    profit_market_cap = _number(criteria.get("minProfitMarketCap"))
    if profit_market_cap is not None:
        conditions.append({"metric": "profit_market_cap_percent", "operator": ">=", "value": profit_market_cap * 100})
    dividend_growth = _number(criteria.get("minDividendGrowth"))
    if dividend_growth is not None:
        conditions.append({"metric": "dividend_growth_percent", "operator": ">=", "value": dividend_growth})
    return conditions


def _compare(value: float, operator: str, threshold: float) -> bool:
    if operator == ">":
        return value > threshold
    if operator == ">=":
        return value >= threshold
    if operator == "<":
        return value < threshold
    if operator == "<=":
        return value <= threshold
    return math.isclose(value, threshold, rel_tol=1e-9, abs_tol=1e-9)


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
