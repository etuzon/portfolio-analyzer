"""Scheduled macro monitoring: public research, then deterministic portfolio evaluation."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
from threading import Lock, RLock, Thread
from uuid import uuid4

from .macro_probability_research import EVENTS
from .portfolio_refresh import valuation_quote


PREFERENCE = "macro_monitor"
JOB_ID = "macro-monitor"
FED_WORKFLOWS = {"increase", "decrease", "unchanged", "quiet_hold"}
MODEL_VERSION = "macro-network-2"
SCOPES = {"all", *FED_WORKFLOWS, *(EVENTS.keys() - {"fed", "local"})}
VALUATION_MAX_AGE = timedelta(days=7)


def validate_rule(payload, owner):
    scope = payload.get("scope")
    threshold = payload.get("threshold")
    sides = payload.get("sides")
    if (not isinstance(scope, str) or scope not in SCOPES
        or type(threshold) not in (float, int) or not .01 <= threshold <= 100
        or not isinstance(sides, list) or not sides or len(sides) > 2
        or any(side not in ("upside", "downside") for side in sides)
        or type(payload.get("enabled")) is not bool):
        raise ValueError("invalid_rule")
    assumptions = {}
    source = payload.get("assumptions")
    if isinstance(source, dict) and source.get("modelVersion") == MODEL_VERSION:
        assumptions["modelVersion"] = MODEL_VERSION
    for key in ("overrides", "impactOverrides"):
        values = source.get(key) if isinstance(source, dict) else None
        if isinstance(values, dict):
            assumptions[key] = {name: value for name, value in values.items()
                                if value is None or (type(value) in (int, float) and 0 <= value <= 1)}
    income = source.get("incomeAssumptions") if isinstance(source, dict) else None
    if isinstance(income, dict):
        saved_income = {}
        for name, fields in income.items():
            if not isinstance(fields, dict):
                continue
            rate, months = fields.get("annualYieldChange"), fields.get("months")
            valid = {}
            if type(rate) in (int, float) and -1 <= rate <= 1:
                valid["annualYieldChange"] = rate
            if type(months) is int and 0 < months <= 2**53 - 1:
                valid["months"] = months
            if valid:
                saved_income[name] = valid
        assumptions["incomeAssumptions"] = saved_income
    return {"scope": scope, "threshold": threshold, "sides": list(dict.fromkeys(sides)),
            "enabled": payload["enabled"], "assumptions": assumptions, "owner": owner, "revision": uuid4().hex}


def research_scopes(scope):
    if scope == "all":
        return list(EVENTS)
    if scope in {"unchanged", "quiet_hold"}:
        return ["fed", "local"]
    return ["fed" if scope in FED_WORKFLOWS else scope]


def _estimate_id(estimate):
    # A browser returns JSON 0.0 as 0. Hash the same numeric representation
    # on issuance and approval, including every source, explanation and date.
    fields = {key: value for key, value in estimate.items() if key not in {"approval_id", "selected_case"}}
    numbers_normalized = json.loads(json.dumps(fields, allow_nan=False), parse_int=float)
    canonical = json.dumps(numbers_normalized, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode()).hexdigest()


def current_fx_rates(quotes, currency, today):
    rates = {currency: 1}
    for entry in quotes:
        pair = str(entry.get("pair") or "").upper().split("/")
        quote = entry.get("quote") or {}
        rate = quote.get("rate")
        if len(pair) != 2 or pair[0] == pair[1] or type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0:
            continue
        try:
            observed = date.fromisoformat(str(quote.get("time") or "")[:10])
        except ValueError:
            continue
        if not today - VALUATION_MAX_AGE <= observed <= today:
            continue
        source, target = pair
        if target == currency:
            rates[source] = rate
        elif source == currency:
            rates.setdefault(target, 1 / rate)

    return rates


def _position_evidence(item):
    """Pass the browser classifier's inputs to the local Node evaluator."""
    def fields(record, names):
        return {name: record[name] for name in names.split() if name in record}

    holding = item.get("holding") or {}
    result = {**fields(item, "sector industry"),
              "holding": fields(holding, "symbol secondary_symbol name company_name sector industry country currency "
                                         "asset_class asset_sub_class instrument_type")}
    profile = item.get("exposure_profile") or {}
    if profile:
        result["exposure_profile"] = fields(profile, "asset_focus geography sector_exposure leverage_type")
    risk = item.get("stress_risk") or {}
    if risk:
        parameters = ("instrument_kind country_code country_basis plain_nominal_noncallable sovereign_currency_basis "
                      "pricing_model maturity_date zero_coupon_confirmed continuous_yield cashflows as_of")
        rating = "eligible verified stale conflicting status scope scale term bucket currency_basis"
        result["stress_risk"] = {
            **fields(risk, "parameters_verification issuer_name issuer_identity_verified requires_recovery_model unsupported_bond"),
            **{key: fields(risk[key], parameters) for key in ("parameters", "researched_parameters") if risk.get(key)},
            **{key: fields(risk[key], rating) for key in ("credit_rating", "sovereign_rating") if risk.get(key)},
            "source_evidence": [fields(row, "field basis verification_status value") for row in risk.get("source_evidence") or []
                                if row.get("field") == "currency_exposures" and row.get("basis") == "contractual_cashflow_currency"],
        }
    reference = item.get("market_data") or {}
    if reference.get("provider") == "treasury_direct":
        result["market_data"] = {
            **fields(reference, "provider status retrieved_at source_url"),
            "request": fields(reference.get("request") or {}, "kind identifier"),
            "security": fields(reference.get("security") or {}, "issuer currency cusip identifier kind"),
            "details": fields(reference.get("details") or {}, "security_type floating_rate inflation_protected callable "
                                                             "noncallable plain_nominal_noncallable maturity_date coupon_rate_pct"),
        }
    return result


def positions_for_monitor(items, quotes, currency, today):
    """Reject partial denominators and limit linear impact to ordinary securities."""
    rates = current_fx_rates(quotes, currency, today)
    positions = []
    for item in items:
        holding = item.get("holding") or {}
        asset = str(holding.get("asset_class") or "").upper()
        if str(holding.get("account_type") or "").upper() == "ESOP" or asset in {
            "RSU", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION",
        }:
            continue
        if holding.get("quantity") == 0 or asset == "CASH":
            continue
        if asset not in {"EQUITY", "STOCK", "ETF", "ETN", "BOND", "FUND", "MUTUALFUND", "MUTUAL_FUND", "GOVERNMENT_BOND",
                         "SOVEREIGN_BOND", "CORPORATE_BOND", "INDEX_FUND", "CLOSED_END_FUND", "EQUITY_FUND", "BOND_FUND",
                         "MONEY_MARKET_FUND", "COMMODITY"}:
            return None
        quote = valuation_quote(item.get("price_ranges"))
        rate = rates.get(str(holding.get("currency") or "").upper())
        value = holding.get("market_value")
        if (rate is None or not quote or not today - VALUATION_MAX_AGE <= quote[0] <= today
            or type(value) not in (int, float) or not math.isfinite(value)):
            return None
        converted = value * rate
        if not math.isfinite(converted):
            return None
        positions.append({"item": _position_evidence(item), "value": converted})
    return positions if any(position["value"] for position in positions) else None


def evaluate(rule, estimates, positions, currency):
    worker = Path(__file__).with_name("macro-monitor.cjs")
    result = subprocess.run(
        ["node", str(worker)], input=json.dumps({"rules": rule, "estimates": estimates,
                                                "positions": positions, "currency": currency}, allow_nan=False),
        capture_output=True, text=True, timeout=15, check=True, env={"PATH": os.defpath},
    )
    return json.loads(result.stdout)


class MacroMonitor:
    def __init__(self, store, authorized, portfolio, research, today):
        self.store = store
        self.authorized = authorized
        self.portfolio = portfolio
        self.research = research
        self.today = today
        self.lock = RLock()
        self.running = Lock()

    def state(self):
        return self.store.get_preference(PREFERENCE, {})

    def remember_estimate(self, estimate, owner):
        estimate_id = _estimate_id(estimate)
        key = f"macro_ai_estimates:{owner}"
        with self.lock:
            today = self.today().isoformat()
            issued = {token: end for token, end in self.store.get_preference(key, {}).items() if end > today}
            issued[estimate_id] = estimate["horizon"]
            self.store.set_preference(key, issued)
        return {**estimate, "approval_id": estimate_id}

    def public_state(self):
        with self.lock:
            saved = self.state()
            rule = saved.get("rule")
            alarms = []
            if rule and rule["enabled"] and self.authorized(rule["owner"]):
                now = datetime.now(timezone.utc)
                alarms = [item for item in saved.get("alarms", []) if item["visible"] and item.get("model_version") == MODEL_VERSION
                          and item["horizon"] > self.today().isoformat()
                          and datetime.fromisoformat(item["checked_at"]) >= now - timedelta(days=2)]
            return {"rule": {key: value for key, value in rule.items() if key not in {"owner", "revision"}} if rule else None,
                    "alarms": alarms, "runs": saved.get("runs", []), "running": self.running.locked()}

    def save(self, payload, owner):
        rule = validate_rule(payload, owner)
        with self.lock:
            saved = self.state()
            approvals = payload.get("approved_ai_estimates", {})
            if not isinstance(approvals, dict) or approvals.keys() - set(research_scopes(rule["scope"])):
                raise ValueError("invalid_approval")
            if approvals:
                issued = self.store.get_preference(f"macro_ai_estimates:{owner}", {})
                previous = (saved.get("rule") or {}).get("approved_ai_estimates", {})
                today = self.today().isoformat()
                for scope, estimate in approvals.items():
                    if (not isinstance(estimate, dict) or estimate.get("scope") != scope
                        or estimate.get("method") != "ai_assumption" or estimate.get("status") != "estimated"
                        or estimate.get("selected_case", "central") not in ("low", "central", "high")
                        or not isinstance(estimate.get("horizon"), str) or estimate["horizon"] <= today):
                        raise ValueError("invalid_approval")
                    token = _estimate_id(estimate)
                    # Other operators can retain an already approved shared rule
                    # unchanged. Choosing another case requires an issued copy.
                    shared = previous.get(scope, {})
                    retain = (shared.get("approval_id") == token
                              and shared.get("selected_case", "central") == estimate.get("selected_case", "central"))
                    if (estimate.get("approval_id") != token
                        or (issued.get(token) != estimate["horizon"] and not retain)):
                        raise ValueError("invalid_approval")
            rule["approved_ai_estimates"] = approvals
            saved.update(rule=rule, alarms=[])
            self.store.set_preference(PREFERENCE, saved)

    def start(self):
        with self.lock:
            rule = self.state().get("rule")
            if not rule or not rule["enabled"] or not self.authorized(rule["owner"]):
                return False
            if not self.running.acquire(blocking=False):
                return False
            try:
                Thread(target=self._run_locked, name="macro-monitor", daemon=True).start()
            except RuntimeError:
                self.running.release()
                raise
            return True

    def run(self):
        if self.running.acquire(blocking=False):
            self._run_locked()

    def _run_locked(self):
        try:
            self._run()
        finally:
            self.running.release()

    def _run(self):
        with self.lock:
            rule = self.state().get("rule")
        if not rule or not rule["enabled"] or not self.authorized(rule["owner"]):
            return
        estimates = {}
        results = []
        status = "failed"
        try:
            for scope in research_scopes(rule["scope"]):
                with self.lock:
                    if (self.state().get("rule") or {}).get("revision") != rule["revision"]:
                        return
                if not self.authorized(rule["owner"]):
                    return
                estimate = self.research(scope)
                if (estimate.get("status") == "estimated" and estimate.get("scope") == scope
                    and estimate.get("method") != "ai_assumption"):
                    estimates[scope] = estimate
                else:
                    approved = rule.get("approved_ai_estimates", {}).get(scope)
                    if approved and approved["horizon"] > self.today().isoformat():
                        estimates[scope] = approved
            positions, currency = self.portfolio()
            if positions is None:
                status = "valuation_unavailable"
            else:
                results = evaluate(rule, estimates, positions, currency)
                status = "complete" if results and all(row["status"] == "checked" for row in results) else "partial"
        except Exception:
            # No credentials, provider output or portfolio inputs in status.
            status = "failed"
        checked_at = datetime.now(timezone.utc).isoformat()
        with self.lock:
            saved = self.state()
            if (saved.get("rule") or {}).get("revision") != rule["revision"] or not self.authorized(rule["owner"]):
                return
            previous = {item["key"]: item for item in saved.get("alarms", [])}
            updated = {key: {**item, "visible": False} for key, item in previous.items()}
            for row in results:
                if row["status"] not in {"checked", "partial"}:
                    continue
                if row["status"] == "checked":
                    updated = {key: item for key, item in updated.items() if item["scenario"] != row["id"]}
                for item in row["matches"]:
                    prior = previous.get(item["key"])
                    episode = (prior["episode"] if prior and prior.get("model_version") == MODEL_VERSION
                               and prior["horizon"] == item["horizon"] else uuid4().hex)
                    updated[item["key"]] = {**item, "episode": episode, "visible": True, "checked_at": checked_at}
            match_count = sum(item["visible"] for item in updated.values())
            saved["alarms"] = list(updated.values())
            saved["runs"] = [{"run_at": checked_at, "model_version": MODEL_VERSION, "status": status, "matches": match_count,
                              "checked": sum(row["status"] == "checked" for row in results),
                              "total": len(results)}, *saved.get("runs", [])][:20]
            self.store.set_preference(PREFERENCE, saved)
