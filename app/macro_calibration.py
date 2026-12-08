"""Prospective, per-user evaluation of binary macro transmission forecasts."""
from collections import defaultdict
from datetime import date, datetime, time, timezone
from functools import lru_cache
import json
from pathlib import Path
from statistics import fmean
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo


LOCAL_ZONE = ZoneInfo("Asia/Jerusalem")
BINARY = {"occurred": 1, "did_not_occur": 0}
OUTCOMES = {*BINARY, "conditioning_absent", "inconclusive"}


class CalibrationError(ValueError):
    def __init__(self, code, status=422):
        super().__init__(code)
        self.status = status


@lru_cache(maxsize=1)
def model_catalog():
    # Both the browser and scheduled alerts evaluate this same public definition.
    # Only versioned identities and labels are needed for immutable forecast receipts.
    script = """
        const m = require('./web/scenario-model.js');
        console.log(JSON.stringify({version:m.MODEL_VERSION,workflows:Object.fromEntries(m.WORKFLOWS.map(w => [
          w.id, {trigger:w.triggerLabel, nodes:Object.fromEntries(w.nodes.map(n => [n.id,{
            parent:n.parent,label:n.label,probability:n.probability,source:n.source,asOf:n.asOf
          }]))}
        ]))}));
    """
    run = subprocess.run(["node", "-e", script], cwd=Path(__file__).resolve().parents[1],
                         check=True, capture_output=True, text=True, timeout=5)
    return json.loads(run.stdout)


def initialize_schema(conn):
    # Private forecast history participates in full SQLite backups. The shared
    # portfolio export, import and valuation-change token only use portfolio tables.
    conn.execute("""create table if not exists macro_forecast_receipts (
        id text primary key, owner text not null, workflow text not null,
        frozen text not null, resolution text
    )""")
    conn.execute("""create index if not exists macro_forecasts_by_owner
                 on macro_forecast_receipts(owner, workflow)""")


def _receipt(row):
    record = json.loads(row["frozen"])
    record["resolution"] = json.loads(row["resolution"]) if row["resolution"] else None
    return record


def _records(conn, owner, workflow):
    return [_receipt(row) for row in conn.execute(
        "select frozen, resolution from macro_forecast_receipts where owner = ? and workflow = ? order by rowid",
        (owner, workflow),
    )]


def _text(value, limit):
    if not isinstance(value, str):
        raise CalibrationError("invalid_forecast")
    value = " ".join(value.split())
    if not value or len(value) > limit:
        raise CalibrationError("invalid_forecast")
    return value


def _basis(record):
    return (record["model_version"], record["workflow"], record["node"], record["criterion"].casefold(), record["lead_days"])


def _observation(record, payload):
    """Date-only evidence is sufficient strictly after the local freeze day."""
    raw_day = payload.get("observed_on")
    raw_time = payload.get("observed_time")
    try:
        day = date.fromisoformat(raw_day)
        at = None if raw_time in (None, "") else time.fromisoformat(raw_time)
        if day.isoformat() != raw_day or (at and at.isoformat(timespec="minutes") != raw_time):
            raise ValueError
    except (TypeError, ValueError):
        raise CalibrationError("invalid_observation_date") from None
    start = datetime.fromisoformat(record["observation_start"]).astimezone(LOCAL_ZONE)
    if not start.date() <= day <= date.fromisoformat(record["horizon"]):
        raise CalibrationError("observation_outside_window")
    if at:
        moment = datetime.combine(day, at, LOCAL_ZONE)
        instant = moment.astimezone(timezone.utc)
        if instant.astimezone(LOCAL_ZONE).time() != at or instant <= start.astimezone(timezone.utc):
            raise CalibrationError("observation_outside_window")
    elif day == start.date():
        raise CalibrationError("same_day_needs_time")
    if payload["outcome"] == "did_not_occur" and (raw_day != record["horizon"] or at):
        raise CalibrationError("incomplete_observation_window")
    return {"observed_on": raw_day, "observed_time": raw_time or None}


def _eligible_outcome(record):
    resolution = record["resolution"]
    if not record.get("observation_start") or not resolution or not resolution.get("observed_on"):
        return None
    return BINARY.get(resolution["outcome"])


def _historical_baseline(prior, new):
    """Freeze only rates for comparable, earlier, fully resolved event groups."""
    cycles = defaultdict(list)
    for record in prior:
        if _basis(record) == _basis(new) and record["cycle"].casefold() != new["cycle"].casefold():
            cycles[record["cycle"].casefold()].append(record)
    rates = []
    count = 0
    for members in cycles.values():
        if any(r["resolution"] is None or r["resolution"]["recorded_at"] >= new["frozen_at"] for r in members):
            continue
        outcomes = [y for r in members if (y := _eligible_outcome(r)) is not None]
        if outcomes:
            count += len(outcomes)
            rates.append(fmean(outcomes))
    return {"probability": fmean(rates) if rates else None, "cycles": len(rates), "observations": count}


def freeze(store, owner, payload, now=None):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(LOCAL_ZONE).date()
    catalog = model_catalog()
    workflow, node = payload.get("workflow"), payload.get("node")
    if not isinstance(workflow, str) or not isinstance(node, str):
        raise CalibrationError("invalid_forecast")
    definition = catalog["workflows"].get(workflow, {})
    if payload.get("model_version") != catalog["version"] or node not in definition.get("nodes", {}):
        raise CalibrationError("unknown_model_edge")
    chance = payload.get("probability")
    if type(chance) not in (float, int) or not 0 <= chance <= 1:
        raise CalibrationError("missing_probability")
    try:
        horizon = date.fromisoformat(payload["horizon"])
    except (KeyError, TypeError, ValueError):
        raise CalibrationError("invalid_horizon") from None
    if horizon.isoformat() != payload["horizon"] or horizon <= today:
        raise CalibrationError("invalid_horizon")
    criterion, cycle = _text(payload.get("criterion"), 500), _text(payload.get("cycle"), 100)
    entry = definition["nodes"][node]
    parent, label = entry["parent"], entry["label"]
    supplied_default = (payload.get("probability_source") == entry["source"] and entry["source"] in {"assumption", "provided"}
                        and chance == entry["probability"])
    conditions = []
    while parent:
        preceding = definition["nodes"][parent]
        parent = preceding["parent"]
        conditions.append(preceding["label"])
    record = {"id": uuid4().hex, "workflow": workflow, "node": node, "model_version": catalog["version"],
              "label": label, "conditions": [definition["trigger"], *reversed(conditions)],
              "probability": chance, "criterion": criterion, "cycle": cycle, "horizon": horizon.isoformat(),
              "probability_source": entry["source"] if supplied_default else "manual",
              "assumption_date": entry.get("asOf") if supplied_default else None,
              "lead_days": (horizon - today).days, "frozen_at": now.isoformat(),
              "observation_start": now.isoformat(), "resolution": None}
    with store._connect() as conn:
        conn.execute("begin immediate")
        rows = _records(conn, owner, workflow)
        identity = (node, cycle.casefold(), horizon.isoformat(), criterion.casefold(), catalog["version"])
        for row in rows:
            if (row["node"], row["cycle"].casefold(), row["horizon"],
                    row["criterion"].casefold(), row["model_version"]) == identity:
                if row["probability"] != chance:
                    raise CalibrationError("already_frozen", 409)
                return response(rows, workflow)
        record["baseline"] = _historical_baseline(rows, record)
        conn.execute("insert into macro_forecast_receipts (id, owner, workflow, frozen) values (?, ?, ?, ?)",
                     (record["id"], owner, workflow, json.dumps(record)))
    return response([*rows, record], workflow)


def resolve(store, owner, record_id, payload, now=None):
    now = now or datetime.now(timezone.utc)
    outcome = payload.get("outcome")
    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise CalibrationError("invalid_outcome")
    source = _text(payload.get("source_url"), 1500)
    try:
        url = urlsplit(source)
        valid = url.scheme in {"http", "https"} and url.hostname and not url.username and not url.password
    except ValueError:
        valid = False
    if not valid:
        raise CalibrationError("invalid_source")
    with store._connect() as conn:
        conn.execute("begin immediate")
        row = conn.execute("select frozen, resolution from macro_forecast_receipts where owner = ? and id = ?",
                           (owner, record_id)).fetchone()
        if row is None:
            raise CalibrationError("forecast_not_found", 404)
        record = _receipt(row)
        if not record.get("observation_start"):
            raise CalibrationError("unverified_window", 409)
        if now.astimezone(LOCAL_ZONE).date().isoformat() <= record["horizon"]:
            raise CalibrationError("window_open", 409)
        observation = _observation(record, payload)
        if record["resolution"] is not None:
            if (record["resolution"]["outcome"] != outcome or record["resolution"]["source_url"] != source
                    or any(record["resolution"].get(k) != v for k, v in observation.items())):
                raise CalibrationError("already_resolved", 409)
        else:
            resolution = {"outcome": outcome, "source_url": source, "recorded_at": now.isoformat(), **observation}
            conn.execute("update macro_forecast_receipts set resolution = ? where owner = ? and id = ?",
                         (json.dumps(resolution), owner, record_id))
        rows = _records(conn, owner, record["workflow"])
    return response(rows, record["workflow"])


def _cycle_mean(pairs):
    groups = defaultdict(list)
    for cycle, value in pairs:
        groups[cycle.casefold()].append(value)
    return fmean(fmean(values) for values in groups.values()) if groups else None


def response(records, workflow):
    rows = [r for r in records if r["workflow"] == workflow]
    version = model_catalog()["version"]
    current = [row for row in rows if row["model_version"] == version]
    samples, paired, bands = [], [], defaultdict(list)
    for r in current:
        y = _eligible_outcome(r)
        if y is None:
            continue
        p, cycle = r["probability"], r["cycle"]
        loss = (p - y) ** 2
        samples.append((cycle, loss))
        bands[min(4, int(p * 5))].append((cycle, p, y))
        base = r["baseline"]["probability"]
        if base is not None:
            paired.append((cycle, loss, (base - y) ** 2))
    return {"records": list(reversed(rows)), "summary": {
        "model_version": version,
        "graded": len(samples), "cycles": len({c.casefold() for c, _ in samples}),
        "pending": sum(r["resolution"] is None for r in current),
        "ungraded": sum(r["resolution"] is not None for r in current) - len(samples),
        "brier": _cycle_mean(samples), "paired": len(paired),
        "paired_brier": _cycle_mean((c, model) for c, model, _ in paired),
        "baseline_brier": _cycle_mean((c, base) for c, _, base in paired),
        "bands": [{"lower": i / 5, "upper": (i + 1) / 5, "count": len(points),
                   "forecast": _cycle_mean((c, p) for c, p, _ in points),
                   "observed": _cycle_mean((c, y) for c, _, y in points)}
                  for i, points in sorted(bands.items())],
    }}


def read(store, owner, workflow):
    with store._connect() as conn:
        return response(_records(conn, owner, workflow), workflow)
