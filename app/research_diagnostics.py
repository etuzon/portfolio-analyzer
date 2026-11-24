"""Bounded research receipts. Never copy prompts, source text or exception messages."""
from copy import deepcopy
from datetime import datetime, timezone
import re
import time

from .ai_failures import safe_reason

EVENT_LIMIT = 200
CHILD_LIMIT = 100
_LABEL = re.compile(r"^[A-Za-z0-9_.:/|^= +\-]{1,300}$")
_COUNTS = {"api_requests", "model_requests", "rest_requests", "web_requests", "max_model_requests",
           "max_rest_requests", "max_web_requests", "search_requests", "source_requests", "read_failures",
           "identity_rejections", "empty_pages", "selected", "completed", "total", "model", "rest", "web"}
_DATA_TYPES = {"prices", "profile", "company_ratings", "risk_inputs", "country_ratings"}
_FIELDS = {"price", "prices", "profile", "name", "sector", "industry", "country", "fx", "country_exposure",
           "issuer_identity", "issuer_id", "issuer_name", "country_code", "country_basis", "country_currency",
           "currency_exposures", "instrument_kind", "maturity_date", "plain_nominal_noncallable", "zero_coupon_confirmed",
           "sovereign_currency_basis", "pricing_model", "country_exposures", "continuous_yield", "current_spread_bps",
           "country_sensitivity", "cashflows", "fund_holdings", "fund_lookthrough", "industry_classification",
           "company_facts", "filing_sources", "country_rating", "credit_rating", "credit_ratings", "bond_kind",
           "bond_maturity", "bond_terms", "bond_cashflows", "current_spread", "bond_yield", "unsupported_bond",
           "issuer_domicile", "unsupported_instrument", "parameters_stale", "parameters_unverified",
           "parameters_unavailable", "asset_class"}
_AGENCIES = {"moodys", "sp", "fitch"}


def outcome_metadata(row):
    """Retain the decision, never financial values, source text or a proposal."""
    result = {key: row.get(key) for key in ("security_key", "symbol", "code")}
    result["outcome_status"] = row.get("status")
    result["attempted"] = row.get("attempted")
    for key in ("available_fields", "missing_fields", "field_states", "missing_agencies", "agency_statuses",
                "agency_research_statuses", "agency_reason_codes"):
        result[key] = row.get(key)
    result["available_fields_count"] = len(row.get("available_fields") or [])
    result["missing_fields_count"] = len(row.get("missing_fields") or [])
    result["source_count"] = len(row.get("sources") or [])
    result["failure"] = row.get("diagnostic")
    return result


def label(value, limit=300):
    return value[:limit] if isinstance(value, str) and _LABEL.fullmatch(value) else None


def counts(value):
    return {key: number for key, number in (value or {}).items()
            if key in _COUNTS and type(number) is int and number >= 0} if isinstance(value, dict) else {}


def failure(value):
    if not isinstance(value, dict):
        return None
    result = {key: clean for key in ("code", "stage", "branch", "error_type", "security_key", "symbol",
                                   "child_request_id", "child_status", "parent_request_id")
              if (clean := label(value.get(key))) is not None}
    if reason := safe_reason(value.get("reason_code")):
        result["reason_code"] = reason
    if type(value.get("http_status")) is int and 100 <= value["http_status"] <= 599:
        result["http_status"] = value["http_status"]
    result.update(counts(value))
    if isinstance(value.get("child_failure"), dict):
        nested = {key: clean for key in ("code", "stage", "error_type")
                  if (clean := label(value["child_failure"].get(key))) is not None}
        if reason := safe_reason(value["child_failure"].get("reason_code")):
            nested["reason_code"] = reason
        nested.update(counts(value["child_failure"]))
        status = value["child_failure"].get("http_status")
        if type(status) is int and 100 <= status <= 599:
            nested["http_status"] = status
        if nested:
            result["child_failure"] = nested
    return result or None


def snapshot(job, *, branch=None, parent_request_id=None):
    """Safe metadata only; a job's public outcomes may contain fetched evidence."""
    result = {key: label(job.get(key)) for key in ("request_id", "status", "code", "created_at", "finished_at")}
    result["counts"] = counts(job.get("counts"))
    result["failure"] = failure(job.get("failure"))
    progress = job.get("progress") or {}
    current = progress.get("current_security") or {}
    result["progress"] = {**counts(progress), "stage": label(progress.get("stage")),
                          "current_security": {key: clean for key in ("security_key", "symbol", "stock_market", "currency")
                                               if (clean := label(current.get(key))) is not None} or None}
    if branch:
        result["branch"] = branch
    if parent_request_id:
        result["parent_request_id"] = parent_request_id
    elif label(job.get("parent_request_id")):
        result["parent_request_id"] = job["parent_request_id"]
    limits = counts(job.get("per_request_limits") or job.get("per_batch_limits"))
    if limits:
        result["limits"] = limits
    return result


def event(job, writer, name, **fields):
    """Record before finalization, even when the worker cannot reach its save route."""
    started = job.setdefault("_diagnostic_started", time.monotonic())
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(), "step": name,
             "request_id": job["request_id"], "elapsed_ms": max(0, int((time.monotonic() - started) * 1000)),
             "status": label(job.get("status")), "stage": label((job.get("progress") or {}).get("stage")),
             "counts": counts(job.get("counts"))}
    limits = counts(job.get("per_request_limits") or job.get("per_batch_limits"))
    if limits:
        entry["limits"] = limits
    for key in ("parent_request_id", "child_request_id", "branch", "code", "security_key", "symbol", "action", "tool", "error_type", "reason_code"):
        clean = label(fields.get(key, job.get(key)))
        if clean is not None:
            entry[key] = clean
    if (safe_failure := failure(fields.get("failure"))) is not None:
        entry["failure"] = safe_failure
    for key in ("source_id", "document_id", "link_id", "operation_id"):
        value = fields.get(key)
        if isinstance(value, str) and re.fullmatch(r"(?:source|document|link|operation)-[0-9a-f]{32}", value):
            entry[key] = value
    for key, allowed in (("reader", {"auto", "jina", "direct", "compatible", "narrative", "official_reference"}),
                         ("reader_engine", {"direct", "rendered"}),
                         ("search_provider", {"yahoo", "duckduckgo", "brave", "ai"})):
        if isinstance(fields.get(key), str) and fields[key] in allowed:
            entry[key] = fields[key]
    if isinstance(fields.get("source_counts"), dict):
        entry["source_counts"] = counts(fields["source_counts"])
    for key in ("outcome_status", "branch_status", "refresh_policy", "risk_mode", "finalization_status"):
        if (clean := label(fields.get(key))) is not None:
            entry[key] = clean
    if type(fields.get("attempted")) is bool:
        entry["attempted"] = fields["attempted"]
    if type(fields.get("search_executed")) is bool:
        entry["search_executed"] = fields["search_executed"]
    if isinstance(fields.get("search_query_hash"),str) and re.fullmatch(r"[0-9a-f]{64}",fields["search_query_hash"]):
        entry["search_query_hash"] = fields["search_query_hash"]
    if (stamp := label(fields.get("searched_at"))) is not None:
        entry["searched_at"] = stamp
    for key, allowed in (("data_types", _DATA_TYPES), ("available_fields", _FIELDS),
                         ("missing_fields", _FIELDS), ("missing_agencies", _AGENCIES)):
        if isinstance(fields.get(key), list):
            entry[key] = sorted({v for v in fields[key] if isinstance(v, str) and v in allowed})
    if isinstance(fields.get("field_states"), dict):
        entry["field_states"] = {field: {key: clean for key in ("state", "reason_code")
            if (clean := label(state.get(key), 100)) is not None}
            for field, state in fields["field_states"].items() if field in _FIELDS and isinstance(state, dict)}
    for key in ("agency_statuses", "agency_research_statuses", "agency_reason_codes"):
        if isinstance(fields.get(key), dict):
            entry[key] = {agency: clean for agency, value in fields[key].items()
                          if agency in _AGENCIES and (clean := label(value, 100)) is not None}
    for key in ("selected", "available_fields_count", "missing_fields_count", "evidence_count", "source_count", "record_count",
                "context_record_count", "window_start", "window_end", "native_model_requests", "native_web_requests"):
        if type(fields.get(key)) is int and fields[key] >= 0:
            entry[key] = fields[key]
    entries = job.setdefault("_diagnostic_events", [])
    entries.append(entry)
    job["_diagnostic_events_total"] = job.get("_diagnostic_events_total", 0) + 1
    del entries[:-EVENT_LIMIT]
    if writer:
        try:
            writer("research_" + name, **deepcopy(entry))
        except Exception:
            pass  # A diagnostic sink cannot change research or authorized saves.


def receipt(job, children=()):
    result = snapshot(job)
    result.update(children=deepcopy(list(children)[-CHILD_LIMIT:]), child_limit=CHILD_LIMIT,
                  children_truncated=len(children) > CHILD_LIMIT,
                  events=deepcopy(job.get("_diagnostic_events", [])), event_limit=EVENT_LIMIT,
                  events_truncated=job.get("_diagnostic_events_total", 0) > EVENT_LIMIT)
    if isinstance(job.get("per_batch_limits"), dict):
        result["per_batch_limits"] = counts(job["per_batch_limits"])
    return result
