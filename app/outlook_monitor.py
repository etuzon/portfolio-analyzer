"""Read-only monitor. Live first records, shadow controls and exposed history stay separate."""
from __future__ import annotations

from datetime import datetime, timezone
from functools import cache
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import median

from . import outlook_custody
from .local_portfolio import _outlook_validation_gate, _outlook_recorded_time
from .outlook_journal import prospective
from .outlook_research_history import HISTORY, ASSESSMENTS
from .outlook_scoring import issuer_key, issuer_cik
from .outlook_statistics import adjust_family, study


@cache
def history_bytes():
    blob = (Path(__file__).resolve().parents[1]/"reference-data/outlook-history.json.gz").read_bytes()
    if hashlib.sha256(blob).hexdigest() != "4118a8a1b3486a449c7f4ceeabb2562d7c2fcb5922d1586b6f57c6eb4c5a05f4":
        raise ValueError("Historical evidence integrity check failed")
    return gzip.decompress(blob)


def _value(raw):
    return raw if type(raw) in (float, int) and math.isfinite(raw) else None


def _factor_values(report):
    sales = _value(report.get("revenue"))
    def ratio(key):
        x = _value(report.get(key))
        return _value(abs(x)/sales*100) if x is not None and sales and sales > 0 else None
    ar = _value(report.get("receivables_to_revenue_percent"))
    return dict(revenue=_value(report.get("revenue_growth_percent")),
                gross_margin=_value(report.get("gross_margin_percent")),
                operating_margin=_value(report.get("operating_margin_percent")),
                net_margin=_value(report.get("net_margin_percent")),
                debt=_value(report.get("debt_to_revenue_percent")), capex=ratio("capital_expenditures"),
                receivables=ar if ar is not None else ratio("accounts_receivable"))


def _source(kind, member, symbol):
    return dict(type=kind, date=member.get("filing_date"), symbol=member.get("symbol") or symbol,
                growth=_value(member.get("revenue_growth_percent")), margin=_value(member.get("net_margin_percent")),
                fiscal_date=member.get("fiscal_date"), first=member.get("first_filing_date"))


def _peers(report):
    members = report.get("peers")
    return [p for p in members if isinstance(p,dict)] if isinstance(members, list) else []


def _live_row(p, reason):
    baseline, actual = p["baseline"], p["actual"]
    target = baseline.get("target")
    target = target if isinstance(target, dict) else {}
    peers = _peers(baseline)
    actual = actual if isinstance(actual, dict) else {}
    sources = [_source("annual", x, p["symbol"]) for x in [target, *peers]]
    for entry in p.get("observations", []):
        if entry.get("type") in ("revision", "outcome", "peer"):
            sources.append(entry)
    for member in [actual, *_peers(actual)]:
        if isinstance(member, dict) and member.get("filing_date"):
            source = _source("outcome" if member is actual else "peer", member, p["symbol"])
            if not any(all(item.get(k) == v for k, v in source.items()) for item in sources):
                sources.append(source)
    before, after = map(_factor_values, (target, actual))
    factors = [dict(code=k, before=x, after=after[k]) for k, x in before.items()
               if x is not None or after[k] is not None]
    values = {"positive": 1, "negative": -1, "neutral": 0}
    recorded = _outlook_recorded_time(p.get("recorded_at"))
    if reason == "not_evaluated":
        reason = "pending" if p["actual_direction"] == "pending" else "withheld"
        if p.get("removed"):
            reason = "deleted"
        elif p.get("observations") and p["observations"][-1].get("type") == "provider_error":
            reason = "provider_error"
    gaps = {}
    if not reason:
        for label, key in (("growth", "revenue_growth_percent"), ("margin", "net_margin_percent")):
            gaps[label] = actual[key] - median(x[key] for x in actual["peers"])
    return dict(gaps=gaps, score=_value(p.get("score")),
                thesis=p.get("thesis") if p.get("audit_origin") == "register" else None,
                company=p["symbol"], issuer=issuer_key(actual if not reason and issuer_cik(actual) else target, p["symbol"]), date=p["recorded_at"],
                year=recorded.year if recorded else None, horizon=p["horizon_date"],
                group=None, sector=target.get("sector") or "", industry=p.get("industry") or "",
                models=dict(v6=values.get(p["direction"]), neutral=0), version=p["model_version"],
                published=actual.get("filing_date"), actual=values.get(p["actual_direction"]),
                sources=sources, factors=factors, serious=None, lead_days=None, reason=reason,
                peers=[peer.get("symbol") for peer in peers], removed=bool(p.get("removed")),
                evaluated_at=p.get("evaluated_at"), horizon_months=p.get("horizon_months"))


def _link(rows, saved):
    """Transitive links across target and peer roles. A ticker is only a proxy for ownership."""
    parent = {}
    def root(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for p, row in zip(saved, rows):
        if p.get("audit_origin") == "import" or row["reason"] == "unverified":
            continue
        parent[root(issuer_key({}, p["symbol"]))] = root(row["issuer"])
        members = _peers(p["baseline"])
        if not row["reason"]:
            members += _peers(p["actual"])
        for peer in members:
            if isinstance(peer, dict) and peer.get("symbol"):
                parent[root(issuer_key(peer))] = root(row["issuer"])
                parent[root(issuer_key({}, peer["symbol"]))] = root(row["issuer"])
    for row in rows:
        row["group"] = root(row["issuer"])


def live_studies(records, now, *, compact=False):
    saved = [p for p in records if prospective(p)]
    reasons = {}
    gate = _outlook_validation_gate(saved, None, reasons=reasons, now=now)
    rows = [_live_row(p, reasons[p["id"]]) for p in saved]
    _link(rows, saved)
    shadows = []
    links = []
    for index, (p, row) in enumerate(zip(saved, rows)):
        shadow = p.get("shadow")
        if shadow and shadow["recorded_at"] == p["recorded_at"]:
            prior = {"positive": 1, "negative": -1, "neutral": 0}[shadow["prior"]]
            if compact:
                links.append((index, prior))
            shadows.append({**row, "models": {**row["models"], "prior": prior}, "version": shadow["version"]})
    studies = adjust_family([
        study("live", "D", "direction", ["v6", "neutral"], "neutral", rows, "live"),
        study("shadow", "D", "direction", ["v6", "prior", "neutral"], "v6", shadows, "shadow"),
    ])
    if compact and len(links) > 500:
        # The two arms share all evidence. Transmit only the shadow differences.
        del studies[1]["rows"]
        studies[1]["links"] = links
    return gate, studies


def assess(gate, live, shadow, releases):
    stats = live["stats"]["v6"]
    pair = live["comparisons"]["v6"]
    candidate = shadow["comparisons"]["prior"]
    # No rolling test can certify replication or independent custody. Trigger
    # human review rather than optional stopping or automatic selection.
    decline = stats["decline"]
    status = ("review_decline" if decline else "review_evidence"
              if gate["passed"] or releases or (candidate["n"] >= 30 and candidate["delta"] >= 3)
              else "await")
    return dict(status=status, n=stats["n"], accuracy=stats["accuracy"], lower=stats["lower"],
                upper=stats["upper"], decline=decline, delta=pair["delta"], adjusted_p=pair["adjusted_p"],
                trend=stats["trend"], shadow_pairs=candidate["n"], shadow_delta=candidate["delta"],
                releases=len(releases), independently_replicated=False, campaign="review_stop",
                stagnation=8, promotion=False)


def _packed_studies(store, now):
    """One immutable live payload per installation. Never cache a custody decision."""
    with store.outlook_snapshot_lock:
        revision, reviews = store.outlook_snapshot_state()
        cached = store.outlook_snapshot_cache
        if cached and cached[0] == revision and cached[1] <= now < cached[2]:
            return (*cached[3:], reviews)
        store.outlook_snapshot_cache = None
        records, reviews = store.outlook_audit()
        gate, studies = live_studies(records, now, compact=True)
        # A future timestamp can mature without a write. Clock rollback also
        # invalidates a cached grade. Never let a future result enter early.
        expires = min((stamp for row in records for key in ("recorded_at", "evaluated_at")
                       if (stamp := _outlook_recorded_time(row.get(key))) and stamp > now),
                      default=datetime.max.replace(tzinfo=timezone.utc))
        del records
        packed = json.dumps(studies, allow_nan=False, separators=(",", ":")).encode()
        summaries = [dict(stats=s["stats"], comparisons=s["comparisons"]) for s in studies]
        if store.outlook_snapshot_state()[0] == revision:
            store.outlook_snapshot_cache = revision, now, expires, gate, summaries, packed
        return gate, summaries, packed, reviews[-90:]


def periodic(store, now=None):
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    outcome = outlook_custody.ingest(now)
    _, releases = outlook_custody.calendar_today(now)
    gate, studies, _, _ = _packed_studies(store, now)
    store.record_outlook_review(dict(day=now.date().isoformat(), handoff=outcome,
                                     director=assess(gate, *studies, releases)))


def snapshot(store, now=None):
    now = now or datetime.now(timezone.utc)
    records, reviews = store.outlook_audit()
    gate, studies = live_studies(records, now)
    windows, releases = outlook_custody.calendar_today(now)
    return dict(as_of=now.date().isoformat(), gate=gate, studies=studies, windows=windows, releases=releases,
                history=HISTORY, assessments=ASSESSMENTS, last_review=reviews[-1]["at"] if reviews else None,
                reviews=reviews[-90:], director=assess(gate, *studies, releases))


def response_body(store):
    # Pack immutable history once. No filesystem access to any study at runtime.
    now = datetime.now(timezone.utc)
    gate, studies, live, reviews = _packed_studies(store, now)
    windows, releases = outlook_custody.calendar_today(now)
    data = dict(as_of=now.date().isoformat(), gate=gate, windows=windows, releases=releases,
                history=HISTORY, assessments=ASSESSMENTS, last_review=reviews[-1]["at"] if reviews else None,
                reviews=reviews, director=assess(gate, *studies, releases))
    head = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
    return b"".join((head[:-1], b',"studies":', memoryview(live)[:-1], b',', memoryview(history_bytes())[1:], b'}'))


def report_evidence(kind, symbol, row, payload):
    """Allowlist evidence. Provider diagnostics and credentials never enter the journal."""
    provider = next((k for k, v in (payload.get("provider_status") or {}).items()
                     if v == "ok" and k in {"sec", "sec_companyfacts", "sec_company_facts", "alpha_vantage", "financial_modeling_prep"}), None)
    return {**_source(kind, row, symbol), "provider": provider, "currency": row.get("currency"),
            "accession": (row.get("filing_identity") or {}).get("accession"),
            "form": (row.get("filing_identity") or {}).get("form"),
            "comparison_filing_date": row.get("comparison_filing_date"),
            "accounting_standard": row.get("accounting_standard"),
            "comparison_accession": (row.get("comparison_identity") or {}).get("accession"),
            "cik": issuer_key(payload.get("profile") or {}, symbol),
            "revenue": _value(row.get("revenue")), "income": _value(row.get("net_income"))}
