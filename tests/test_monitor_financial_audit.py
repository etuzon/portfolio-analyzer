"""Independent arithmetic checks. Only exposed history and invented in-memory records.

Never discover research files by walking directories. These five historical CSVs
are the inputs explicitly allowlisted by scripts/build-outlook-history.py.
There is no live store, registration, controller or network in this audit.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from fractions import Fraction
import gzip
import json
from math import fsum
from pathlib import Path
from statistics import mean, median, quantiles

import numpy as np
import pytest

from app import outlook_monitor, outlook_statistics
from app.local_portfolio import _outlook_validation_gate, _outlook_validation_metrics
from app.outlook_scoring import observed_direction


ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
EXPOSED = {
    "before": "cycle-16/inputs.csv", "after": "cycle-16/later.csv",
    "peer": "cycle-16/ledger.csv", "business": "cycle-22/ledger.csv",
    "notes": "cycle-22/investigations.csv",
}
# Same peer test as the frozen decision. Keep the oracle independent of app constants.
CONTRACT = {
    "version": "peer-revenue-margin-v1", "target": "peer_relative_revenue_growth_and_net_margin",
    "minimum_peers": 2, "require_full_cohort": True, "revenue_tolerance_pp": 1.0,
    "margin_tolerance_pp": 0.5, "report_selection": "next_annual",
    "fiscal_alignment_days": 120, "baseline_comparable": True,
}


@pytest.fixture(scope="module")
def panels():
    with gzip.open(ROOT / "reference-data/outlook-history.json.gz") as stream:
        studies = json.load(stream)
    assert len(studies) == 9 and sum(len(s["comparisons"]) for s in studies) == 36
    assert all(s["kind"] == "historical" for s in studies)
    return {s["key"]: s for s in studies}


@pytest.fixture(scope="module")
def inputs():
    data = {}
    for key, name in EXPOSED.items():
        path = ROOT / "research/company-outlook" / name
        with path.open(encoding="utf-8", newline="") as stream:
            data[key] = [r for r in csv.DictReader(stream) if r.get("sample", "US") == "US"]
    return data


def _wilson(k, n):
    # Invert (k - n*x)^2 = z^2*n*x*(1-x) with decimal, count-based arithmetic.
    if n == 0:
        return None, None
    z = Decimal("1.959963984540054")
    a, b, c = n * (n + z*z), -n * (2*k + z*z), k*k
    offset = (b*b - 4*a*c).sqrt()
    return tuple(float(50 * (-b + sign*offset) / a) for sign in (-1, 1))


@pytest.mark.parametrize("hits,n,passes", [
    (0, 0, False), (0, 30, False), (29, 29, False), (27, 30, False),
    (28, 30, True), (37, 42, False), (38, 42, True), (30, 30, True),
])
def test_unrounded_gate(hits, n, passes):
    lower, upper = _wilson(hits, n)
    assert outlook_statistics.wilson(hits, n) == pytest.approx((lower, upper), abs=1e-11)
    result = _outlook_validation_metrics(n, hits, 0)
    assert result["passed"] is passes
    assert result["matched_count"] == hits and result["eligible_count"] == n
    assert result["accuracy_lower_bound_percent"] == (round(lower, 2) if n else None)
    if (hits, n) == (37, 42):
        assert lower == pytest.approx(74.99960973799031)
        assert result["failed_reasons"] == ["confidence_bound_below_target"]


def _forecast():
    # A $10 margin on $100 sales is 10%. The result has +2 pp growth and
    # +1 pp net margin versus the peers, hence the positive call is correct.
    base = dict(symbol="ACME", cik="1", fiscal_date="2024-12-31", filing_date="2025-02-01",
                revenue_growth_percent=12, net_margin_percent=11, currency="USD", sector="Tech")
    peers = [dict(base, symbol=f"P{i}", cik=str(i), revenue_growth_percent=10,
                  net_margin_percent=10) for i in (2, 3)]

    def observed(b):
        return dict(b, fiscal_date="2025-12-31", comparison_fiscal_date=b["fiscal_date"],
                    first_filing_date="2026-02-01", filing_date="2026-02-01")

    return dict(id="first", symbol="ACME", recorded_at="2025-04-10T09:00:00Z",
                created_at="2025-04-10", horizon_date="2026-04-10", horizon_months=12,
                industry="Software", model_version="report-outlook-v6", score=72, direction="positive",
                baseline=dict(target=base, peers=peers, score_status="scored",
                              evaluation_contract=deepcopy(CONTRACT),
                              validation_evidence=dict(mode="prospective", as_of_date="2025-04-10")),
                actual=dict(observed(base), peers=list(map(observed, peers)),
                            evaluation_contract_version=CONTRACT["version"]),
                actual_direction="positive", accuracy_score=100, evaluated_at="2026-03-01T12:00:00Z")


@pytest.mark.parametrize("pending", [False, True])
def test_same_company_cik_arriving_on_retry_is_one_decision(pending):
    original = _forecast()
    retry = dict(deepcopy(original), id="second", recorded_at="2025-04-10T10:00:00Z")
    original["baseline"]["target"].pop("cik")
    original["actual"].pop("cik")
    if pending:
        original.update(actual={}, actual_direction="pending", accuracy_score=None, evaluated_at=None)
    else:
        original.update(score=28, direction="negative", accuracy_score=0)
    gate, (live, _) = outlook_monitor.live_studies([retry, original], NOW)
    assert (gate["eligible_count"], gate["matched_count"]) == (int(not pending), 0)
    assert live["rows"][0]["reason"] == "duplicate_economic_outcome"
    assert _outlook_validation_gate([original, retry], {"second"}, now=NOW)["eligible_count"] == 0


@pytest.mark.parametrize("defect", [
    "changed_target", "peer_is_target", "misaligned_baseline", "bad_date", "late_peer",
    "known_peer", "revised_outcome", "wrong_currency", "future_evaluation", "missing_peer",
    "bad_grade", "wrong_contract", "import_only",
])
def test_uncertain_evidence_cannot_contribute_a_hit(defect):
    record = _forecast()
    base, actual = record["baseline"], record["actual"]
    peer = actual["peers"][0]
    assert _outlook_validation_gate([record], None, now=NOW)["eligible_count"] == 1
    if defect == "changed_target":
        base["target"].pop("cik")
        actual.pop("cik")
        actual.update(symbol="OTHER")
    elif defect == "peer_is_target":
        peer.update(symbol="ACME", cik="")
        base["peers"][0].update(symbol="ACME", cik="")
    elif defect == "misaligned_baseline":
        base["peers"][0].update(fiscal_date="2024-08-31")
        peer.update(comparison_fiscal_date="2024-08-31", fiscal_date="2025-09-25")
    elif defect == "bad_date":
        actual.update(filing_date="2026-02-01 junk", first_filing_date="2026-02-01 junk")
    elif defect == "late_peer":
        peer.update(filing_date="2026-04-11", first_filing_date="2026-04-11")
        record.update(evaluated_at="2026-04-12T00:00:00Z")
    elif defect == "known_peer":
        peer.update(first_filing_date="2025-04-10")
    elif defect == "revised_outcome":
        actual.update(filing_date="2026-02-02")
    elif defect == "wrong_currency":
        actual.update(currency="EUR")
    elif defect == "future_evaluation":
        record.update(evaluated_at="2026-12-17T00:00:01Z")
    elif defect == "missing_peer":
        actual["peers"].pop()
    elif defect == "bad_grade":
        record.update(accuracy_score=0)
    elif defect == "wrong_contract":
        base["evaluation_contract"].update(margin_tolerance_pp=0.1)
    elif defect == "import_only":
        record.update(audit_origin="import")
    gate, (live, _) = outlook_monitor.live_studies([record], NOW)
    assert gate["eligible_count"] == gate["matched_count"] == live["stats"]["v6"]["n"] == 0
    assert live["rows"][0]["reason"]
    assert live["stats"]["v6"]["accuracy"] is None


@pytest.mark.parametrize("g,m,actual", [
    (1, 1, "neutral"), (2, 0.5, "neutral"), (1 + 5e-11, 1, "neutral"),
    (1 + 2e-10, .5 + 2e-10, "positive"), (-1 - 2e-10, -.5 - 2e-10, "negative"),
    (-2, 2, "neutral"), (-1, -1, "neutral"), (-4, -.5, "neutral"), (True, 1, None),
])
def test_frozen_joint_direction(g, m, actual):
    peers = [dict(revenue_growth_percent=i, net_margin_percent=-i) for i in (-2, 2)]
    target = dict(revenue_growth_percent=g, net_margin_percent=m)
    assert observed_direction(target, peers, CONTRACT) == actual


def _key(row):
    return row["issuer"], row["year"]


def _dated(rows):
    return {(r["cik"], r["period"], int(r["year"])): r for r in rows}


def _outcomes(panel):
    return [r for r in panel["rows"] if not r["reason"]]


def _days(r, field):
    return (date.fromisoformat(r[field]) - date.fromisoformat(r["decision"])).days


def test_warning_and_quality_from_signed_operating_amounts(panels, inputs):
    source = {(x["id"], int(x["year"])): x for x in inputs["business"]}
    notes = {(x["id"], int(x["year"])): x for x in inputs["notes"]
             if x["en"] and x["he"] and x["source_note"] == x["q3_file"]}
    warning, quality = panels["warning"], panels["quality"]
    assert len(source) == len(warning["rows"]) == 781 and len(quality["rows"]) == 619
    assert len(notes) == sum(bool(r.get("filing_note")) for r in warning["rows"]) == 466
    interim_grid = Counter()
    for r in warning["rows"]:
        x = source[_key(r)]
        assert r["date"] == x["decision"]
        if _key(r) in notes:
            note = notes[_key(r)]
            assert r["filing_note"]["date"] == x["q3_date"] == note["decision_evidence"] < r["date"]
            assert x["q3_url"] == note["q3_file"]
        if not (x["v6"] and x["q3_pp"]):
            assert r["reason"] == "missing_input"
            continue
        base = (x["v6"] == "1" or Decimal(x["q3_pp"]) < Decimal("-.5")
                or (x["peer_pp"] and Decimal(x["peer_pp"]) < Decimal("-.5")))
        earlier = any(x[k] and Decimal(x[k]) < Decimal("-.5") for k in ("q1_pp", "q2_pp"))
        pressure = earlier and any(x[k] and Decimal(x[k]) < 0 for k in ("q3_sales", "gross_pp"))
        assert r["models"] == {"combined": bool(base), "pressure": bool(base or pressure)}
        if r["reason"]:
            assert r["reason"] == "missing_outcome" and r["actual"] is None
            continue
        sales, previous, profit, prior = (int(x[k]) for k in ("sales", "prev_sales", "op", "prev_op"))
        assert min(sales, previous) > 0
        # Integer cross products preserve the strict half-point boundary.
        event = 200 * (profit*previous - prior*sales) < -sales*previous
        assert r["actual"] == event and r["serious"] == (event and prior > 0 > profit)
        assert r["warning_period"] == pytest.approx({
            "prior": 100*prior/previous, "current": 100*profit/sales,
            "delta": 100*(profit*previous-prior*sales)/(sales*previous),
        })
        assert r["lead_days"] == _days(x, "published")
        dates = [x[f"next{i}_date"] for i in (1, 2, 3) if x[f"next{i}_event"] == "1"]
        first = min(dates) if dates else None
        assert r["interim_days"] == (_days(dict(x, first=first), "first") if first else None)
        if event and r["models"]["pressure"]:
            full = all(x[f"next{i}_event"] for i in (1, 2, 3))
            interim_grid[full, bool(first)] += 1
    assert interim_grid == {(True, True): 122, (False, True): 82, (True, False): 3, (False, False): 8}
    final = _dated(inputs["after"])
    for r in _outcomes(quality):
        x = source[_key(r)]
        annual, nine = int(x["fy_op"]), int(x["m9_op"])
        assert r["models"] == {"annual": annual <= 0, "both": min(annual, nine) <= 0}
        amounts = [int(final[r["issuer"], "FY", r["year"]+i]["op"]) for i in (1, 2)]
        assert r["operating"] == amounts and r["actual"] == (min(amounts) <= 0)
    assert (len(_outcomes(warning)), len(_outcomes(quality))) == (665, 506)


def _change(f, key, prefix=""):
    previous = int(f["prev_"+prefix+"sales"])
    assert previous > 0
    return 100 * (int(f[prefix+key]) - int(f["prev_"+prefix+key])) / previous


@pytest.mark.parametrize("key,amount,n", [("sales", "sales", 682), ("net", "net", 663), ("profit", "op", 332)])
def test_magnitude_common_support(panels, inputs, key, amount, n):
    source = {(x["id"], int(x["year"])): x for x in inputs["business"]}
    start = _dated(inputs["before"])
    panel = panels[key]
    assert len(_outcomes(panel)) == n
    for r in panel["rows"]:
        x = source[_key(r)]
        if r["reason"]:
            assert r["reason"] in {"missing_control", "missing_input", "missing_outcome"}
            continue
        assert r["actual"] == pytest.approx(_change(x, amount), abs=1e-10)
        q3 = start[r["issuer"], "Q3", r["year"]]
        prior = start[r["issuer"], "FY", r["year"]-1]
        a, q = _change(prior, amount), _change(q3, amount)
        # The exposed Q3 table has cumulative sales and net income only.
        nine = float(x["c_profit_nine"]) if amount == "op" else _change(q3, amount, "ytd_")
        forecast = dict(flat=0, q3=q, prior=a, nine=nine,
                        shared=min((q, a), key=abs) if a*q > 0 else 0)
        if amount == "op":
            forecast.update(gross=_change(q3, "sales", "ytd_") * int(q3["prev_gross"])/int(q3["prev_sales"]),
                            overhead=_change(q3, "sales") * int(q3["gross"])/int(q3["sales"]))
        assert r["models"] == pytest.approx(forecast, abs=1e-9)
    if amount == "op":
        assert Counter(r["reason"] for r in panel["rows"]) == {
            None: 332, "missing_input": 396, "missing_control": 19, "missing_outcome": 34,
        }
        # Reverse triangle inequality bounds the gain when only y is missing.
        unknown = [r for r in panel["rows"] if r["reason"] == "missing_outcome"]
        excess = fsum(abs(r["models"]["gross"]-r["actual"])-abs(r["actual"]) for r in _outcomes(panel))
        floor = (excess - fsum(abs(r["models"]["gross"]) for r in unknown)) / (n + len(unknown))
        assert floor == pytest.approx(2.679127788357113)


def _peer_gaps(members, prefix=""):
    def deviations(values):
        return values[0] - median(values[1:])

    sales = [int(x[prefix+"sales"]) for x in members]
    old = [int(x["prev_"+prefix+"sales"]) for x in members]
    net = [int(x[prefix+"net"]) for x in members]
    assert min(*sales, *old) > 0
    growth = deviations([Fraction(100*(s-p), p) for s, p in zip(sales, old)])
    margin = deviations([Fraction(100*e, s) for e, s in zip(net, sales)])
    tol = Fraction(1, 10**10)
    sign = int(growth > 1+tol and margin > Fraction(1, 2)+tol)
    sign -= int(growth < -1-tol and margin < Fraction(-1, 2)-tol)
    return dict(growth=float(growth), margin=float(margin)), sign


@pytest.mark.parametrize("key,period,lag,n", [
    ("q1", "Q1", 1, 744), ("annual", "FY", 1, 500),
    ("underway", "FY", 0, 723), ("long", "FY", 2, 296),
])
def test_peer_decisions_and_grades_from_original_members(panels, inputs, key, period, lag, n):
    panel = panels[key]
    initial, final = _dated(inputs["before"]), _dated(inputs["after"])
    code = {"q1": "q1", "annual": "future", "underway": "current", "long": "long"}[key]
    locked = {(x["cik"], int(x["year"])): x for x in inputs["peer"] if x["h"] == code}
    assert len(locked) == len(panel["rows"]) and len(_outcomes(panel)) == n
    labels = {"up": 1, "flat": 0, "down": -1}
    for r in panel["rows"]:
        x = locked[_key(r)]
        assert r["peers"] == x["peers"].split()
        members = [r["issuer"], *r["peers"]]
        assert len(set(members)) == len(members) >= 3
        reports = [initial[i, "Q3", r["year"]] for i in members]
        assert all(f["filed"] <= r["date"] for f in reports)
        assert r["models"]["q3"] == _peer_gaps(reports)[1]
        assert r["models"]["nine"] == _peer_gaps(reports, "ytd_")[1]
        assert r["models"]["neutral"] == 0
        for model, field in (("v6", "v6"), ("v7", "v7"), ("prior", "persistence")):
            assert r["models"][model] == labels[x[field]]
        if r["fallback"]:
            assert r["models"]["v7"] == r["models"][r["fallback"]]
        if r["reason"]:
            assert r["reason"] == "missing_" + x["reason"] and r["actual"] is None
            continue
        statements = [final[i, period, r["year"]+lag] for i in members]
        assert all(f["filed"] > r["date"] for f in statements)
        gaps, direction = _peer_gaps(statements)
        assert r["actual"] == direction
        assert r["gaps"] == pytest.approx(gaps, abs=1e-9)


def _percent(k, n):
    return k * 100 / n if n else None


def _sign(value):
    return 1 if value > 0 else -1 if value < 0 else 0


def _class_metrics(predicted, true, label):
    # Set intersections give an independent one-vs-rest confusion table.
    actual = {i for i, v in enumerate(true) if v == label}
    called = {i for i, v in enumerate(predicted) if v == label}
    tp, fn, fp = len(actual & called), len(actual - called), len(called - actual)
    tn = len(true) - len(actual | called)
    return dict(tp=tp, tn=tn, fn=fn, fp=fp, recall=_percent(tp, len(actual)),
                precision=_percent(tp, len(called)), specificity=_percent(tn, len(true)-len(actual)),
                f1=_percent(2*tp, len(called)+len(actual)))


def _summary(s, model):
    graded = _outcomes(s)
    n = len(graded)
    rows = s["rows"]
    size, warning = s["objective"] == "C", s["objective"] == "A"
    labels = (0, 1) if s["objective"] in ("A", "B") else (-1, 0, 1)
    actual = [_sign(r["actual"]) for r in graded]
    predictions = [_sign(r["models"][model]) for r in graded]
    hits = [p == a for p, a in zip(predictions, actual)]
    lower, upper = _wilson(sum(hits), n)
    classes = {str(k): _class_metrics(predictions, actual, k) for k in labels}

    def average(metric):
        values = [item[metric] for item in classes.values()]
        return mean(values) if all(v is not None for v in values) else None

    errors = [r["models"][model] - r["actual"] for r in graded]
    years = sorted({r["year"] for r in graded})
    annual = []
    for year in years:
        indices = [i for i, r in enumerate(graded) if r["year"] == year]
        annual.append(dict(year=year, n=len(indices),
                           accuracy=_percent(sum(hits[i] for i in indices), len(indices)),
                           mae=mean(abs(errors[i]) for i in indices) if size else None))
    adverse = [r for r in graded if r.get("serious")]
    caught = sum(r["models"][model] == 1 for r in adverse)
    detected = [r for r in graded if warning and r["actual"] and r["models"][model]]
    interims = [r["interim_days"] for r in detected if r.get("interim_days") is not None]
    fields = dict(n=n, correct=sum(hits), incorrect=hits.count(False), attempts=len(rows),
                  issued=sum(r["models"].get(model) is not None for r in rows),
                  opposite=sum(p*a < 0 for p, a in zip(predictions, actual)) if len(labels) == 3 else None,
                  accuracy=_percent(sum(hits), n), lower=lower, upper=upper,
                  exclusion_rate=_percent(len(rows)-n, len(rows)), coverage=_percent(n, len(rows)),
                  balanced=average("recall"), macro_f1=average("f1"),
                  serious=len(adverse) if warning else None, serious_hits=caught if warning else None,
                  serious_rate=_percent(caught, len(adverse)),
                  lead_days=median(r["lead_days"] for r in detected) if detected else None,
                  interim_days=median(interims) if interims else None, interim_n=len(interims),
                  mae=mean(map(abs, errors)) if size else None,
                  median_ae=median(map(abs, errors)) if size else None,
                  bias=mean(errors) if size else None, issuers=len({r["issuer"] for r in graded}),
                  sectors=len({r["sector"] for r in graded}), groups=len({r["group"] for r in graded}),
                  origins=len(years))
    fields["decline"] = (annual[-1]["mae"] > annual[-2]["mae"] if size
                         else annual[-1]["accuracy"] < annual[-2]["accuracy"])
    if warning:
        fields["reviews"] = sum(r["models"][model] == 1 for r in rows)
    if len(labels) == 2:
        fields.update(classes["1"])
    return fields, classes, annual


def test_all_dashboard_statistics_and_dependence(panels):
    count = 0
    for s in panels.values():
        linked = defaultdict(set)
        for r in s["rows"]:
            for entity in [r["issuer"], *r["peers"]]:
                linked[entity].add(r["group"])
        # Includes ungraded rows which can provide a connecting peer.
        assert all(len(groups) == 1 for groups in linked.values())
        assert len({_key(r) for r in s["rows"]}) == len(s["rows"])
        for model, measured in s["stats"].items():
            fields, classes, annual = _summary(s, model)
            assert {k: measured[k] for k in fields} == pytest.approx(fields, abs=1e-10)
            for label, cells in classes.items():
                assert measured["classes"][label] == pytest.approx(cells, abs=1e-10)
            assert len(measured["trend"]) == len(annual)
            for actual, expected in zip(measured["trend"], annual):
                assert actual == pytest.approx(expected, abs=1e-10)
            count += 1
    assert count == 45


def _differences(panel):
    # Positive = higher accuracy in pp. Positive = larger absolute error for size.
    models = list(panel["comparisons"])
    values = []
    for r in _outcomes(panel):
        if panel["objective"] == "C":
            scores = {k: abs(pred-r["actual"]) for k, pred in r["models"].items()}
        else:
            scores = {k: 100*(pred == r["actual"]) for k, pred in r["models"].items()}
        values.append([scores[k] - scores[panel["reference"]] for k in models])
    return np.asarray(values, dtype=float)


def _check_contrasts(panel, diffs):
    size = panel["objective"] == "C"
    ref = panel["reference"]
    graded = _outcomes(panel)
    for (m, p), column in zip(panel["comparisons"].items(), diffs.T):
        assert p["n"] == len(graded)
        assert p["delta"] == pytest.approx(fsum(column)/len(graded), abs=1e-10)
        wins = int(np.count_nonzero(column < 0 if size else column > 0))
        losses = int(np.count_nonzero(column > 0 if size else column < 0))
        assert (p["wins"], p["losses"]) == (wins, losses)
        if size:
            continue
        # Both calls are known. A common prediction always cancels.
        unknown = [r for r in panel["rows"] if r["actual"] is None
                   and r["reason"] in {"missing_peer", "missing_target", "missing_both", "missing_outcome"}
                   and None not in (r["models"][m], r["models"][ref])]
        switches = sum(r["models"][m] != r["models"][ref] for r in unknown)
        extremes = [_percent(wins-losses+i, len(graded)+len(unknown)) for i in (-switches, switches)]
        assert (p["missing"], p["unknown_switches"]) == (len(unknown), switches)
        assert p["bounds"] == pytest.approx(extremes, abs=1e-10)
        if panel["objective"] == "A":
            def caught(model):
                return {_key(r) for r in graded if r["serious"] and r["models"][model]}
            assert p["serious_gained"] == len(caught(m)-caught(ref)) == 3
            assert p["serious_lost"] == len(caught(ref)-caught(m)) == 0


def _resample(panel, diffs):
    """Aggregate each original cluster before sampling, using no app helper.

    Reproduce the archive's randomized experiment including sorted labels,
    stream order and alternating groups/years in blocks of 100. Preserve
    unequal case counts, including in the joint group-by-origin table.
    """
    rng = np.random.Generator(np.random.PCG64(1102))
    rows = _outcomes(panel)
    estimates = np.array([fsum(d)/len(rows) for d in diffs.T])
    pairs = list(panel["comparisons"].values())
    tails = []
    for axis in ("issuer", "sector", "industry", "year", "group", "cross"):
        name = "group" if axis == "cross" else axis
        groups = {k: j for j, k in enumerate(sorted({r[name] for r in rows}))}
        years = sorted({r["year"] for r in rows}) if axis == "cross" else [None]
        g, y = len(groups), len(years)
        sums = np.zeros((g, y, len(pairs)+1))
        for r, values in zip(rows, diffs):
            j = years.index(r["year"]) if axis == "cross" else 0
            sums[groups[r[name]], j] += [1, *values]
        if axis != "cross":
            omitted = sums.sum(axis=0) - sums[:, 0]
            assert min(omitted[:, 0]) > 0
            for p, values in zip(pairs, (omitted[:, 1:] / omitted[:, :1]).T):
                assert p["omissions"][axis] == pytest.approx([min(values), max(values)], abs=1e-9)
        samples = []
        if axis == "cross":
            for _ in range(50):
                groups_drawn = rng.multinomial(g, [1/g]*g, size=100)
                years_drawn = rng.multinomial(y, [1/y]*y, size=100)
                samples.append(np.einsum("dg,gyk,dy->dk", groups_drawn, sums, years_drawn))
        else:
            weights = rng.multinomial(g, [1/g]*g, size=5000)
            samples.append(np.einsum("dg,gk->dk", weights, sums[:, 0]))
        draws = np.vstack(samples)
        assert len(draws) == 5000
        nonempty = draws[draws[:, 0] > 0]
        effects = nonempty[:, 1:] / nonempty[:, :1]
        for p, column in zip(pairs, effects.T):
            cutpoints = quantiles(column.tolist(), n=40, method="inclusive")
            interval = [cutpoints[0], cutpoints[-1]]
            assert p["intervals"][axis] == pytest.approx(interval, abs=1e-9)
            if axis == "cross":
                assert [p["low"], p["high"]] == pytest.approx(interval, abs=1e-9)
        extremes = np.count_nonzero(np.abs(effects-estimates) >= np.abs(estimates), axis=0)
        tails.append((extremes+1)/(len(nonempty)+1))
    return np.max(tails, axis=0)


def test_all_36_contrasts_every_cluster_interval_and_holm(panels):
    raw, reported = [], []
    for panel in panels.values():
        diffs = _differences(panel)
        _check_contrasts(panel, diffs)
        raw.extend(_resample(panel, diffs))
        reported.extend(p["adjusted_p"] for p in panel["comparisons"].values())
    # Equivalent step-down calculation directly by thresholds, including ties.
    expected = [min(1, max(t*sum(v >= t for v in raw) for t in raw if t <= p)) for p in raw]
    assert reported == pytest.approx(expected, abs=1e-12)
    assert sum(p < .05 for p in expected) == 8


def test_missing_hypotheses_ties_and_step_down_monotonicity():
    pairs = [{"raw_p": x} for x in [.01, .01, .011, .2]] + [{"adjusted_p": None}]
    studies = [dict(comparisons=dict(enumerate(pairs[:3]))),
               dict(comparisons=dict(enumerate(pairs[3:])))]
    outlook_statistics.adjust_family(studies)
    assert [p["adjusted_p"] for p in pairs] == pytest.approx([.05, .05, .05, .4, None])
    outlook_statistics.adjust_family(studies)
    assert [p["adjusted_p"] for p in pairs] == pytest.approx([.05, .05, .05, .4, None])


def test_incomplete_axis_or_constant_deltas_give_no_significance(panels):
    for missing in ("industry", "group", "year", None):
        rows = deepcopy(_outcomes(panels["q1"])[:12])
        for i, r in enumerate(rows):
            r.update(issuer=f"T{i}", year=2020+i%2, group=str(i//3), industry=str(i%3), sector=str(i%2))
            r.update(actual=1, models={"a": 0 if (missing and not i) else 1, "b": 0})
        if missing == "industry":
            rows[-1][missing] = None
        elif missing:
            for r in rows:
                r[missing] = rows[0][missing]
        s = outlook_statistics.study("synthetic", "E", "direction", ["a", "b"], "b", rows)
        pair = outlook_statistics.adjust_family([s])[0]["comparisons"]["a"]
        assert pair["adjusted_p"] is None
        if missing:
            assert missing not in pair["intervals"]
        if missing in ("group", "year"):
            assert pair["low"] is pair["high"] is None


def test_pooled_cluster_sampling_preserves_crossed_draws():
    # A and B carry identical complete profiles. C has their total and count
    # but swaps the origin at which the gain occurred. D has a sparse grid.
    ids, years, observations = [], [], []
    raw = [[(0, 100), (1, -100)], [(0, 100), (1, -100)],
           [(0, -100), (1, 100)], [(0, 100), (0, 100)]]
    for group, records in enumerate(raw):
        for y, gain in records:
            ids.append(group)
            years.append(y)
            observations.append([gain, 100 if y else 0])

    class PlannedDraws:
        def __init__(self):
            self.batch = 0

        def multinomial(self, n, probabilities, size):
            assert size == 100
            self.batch += 1
            if self.batch % 2:
                assert n == 4 and sorted(probabilities) == [.25, .25, .50]
                # Order by complete origin profile (counts, deltas per model).
                return np.tile([[4, 0, 0], [0, 4, 0], [0, 0, 4], [1, 2, 1]], (25, 1))
            assert n == 2 and list(probabilities) == [.5, .5]
            return np.tile([[2, 0], [0, 2], [0, 2], [1, 1]], (25, 1))

    plan = PlannedDraws()
    effects = outlook_statistics._cluster_draws((np.array(ids), np.array(years)), np.array(observations), plan)
    # C in the first origin, A+B in the second, D in the second (empty),
    # then all four in both origins. The empty draw is omitted.
    assert plan.batch == 100
    assert np.allclose(effects, np.tile([[-100, 0], [-100, 100], [25, 37.5]], (1250, 1)))


@pytest.mark.parametrize("member", ["target", "peer"])
@pytest.mark.parametrize("condition,eligible", [
    ("separate_originals", True), ("comparative_in_outcome", True),
    ("comparison_after_original", False), ("different_accession", False),
    ("amendment", False), ("ambiguous", False), ("ambiguous_prior", False), ("basis_change", False),
    ("basis_unavailable", False), ("unverified_comparative", False),
])
def test_accounting_and_publication_safeguards(member, condition, eligible):
    row = _forecast()
    current = row["actual"] if member == "target" else row["actual"]["peers"][1]
    frozen = row["baseline"]["target"] if member == "target" else row["baseline"]["peers"][1]
    frozen["accounting_standard"] = "US GAAP"
    current["accounting_standard"] = "US GAAP"
    current.update(filing_identity=dict(accession="new", form="10-K", original=True),
                   comparison_filing_date="2025-02-01",
                   comparison_identity=dict(accession="old", form="10-K", original=True))
    if condition in ("comparative_in_outcome", "different_accession", "unverified_comparative"):
        current["comparison_filing_date"] = current["filing_date"]
        current["comparison_identity"].update(
            accession="other" if condition == "different_accession" else "new",
            revenue_verified=condition != "unverified_comparative", original=False,
        )
    if condition == "comparison_after_original":
        current.update(comparison_filing_date="2026-02-02")
    if condition == "amendment":
        current["filing_identity"]["form"] = "10-K/A"
    if condition == "ambiguous":
        current["original_conflict"] = True
    if condition == "ambiguous_prior":
        current["comparison_conflict"] = True
    if condition == "basis_change":
        current["accounting_standard"] = "IFRS"
    if condition == "basis_unavailable":
        current.pop("accounting_standard")
    gate, (study, _) = outlook_monitor.live_studies([row], NOW)
    assert gate["eligible_count"] == study["stats"]["v6"]["correct"] == int(eligible)


@pytest.mark.parametrize("duplicate", ["amend", "conflicting_income", "different_accession", "identical"])
def test_original_sec_concept_identity(duplicate):
    from app.providers import SecCompanyFactsProvider

    def fact(value):
        return dict(fp="FY", form="10-K", start="2025-01-01", end="2025-12-31",
                    filed="2026-02-01", accn="original", val=value)

    extra = fact(10)
    if duplicate == "amend":
        extra.update(form="10-K/A")
    elif duplicate == "conflicting_income":
        extra.update(val=-10)
    elif duplicate == "different_accession":
        extra.update(accn="other")
    parser = object.__new__(SecCompanyFactsProvider)
    for income in ([fact(10), extra], [extra, fact(10)]):
        # Exercise only the pure parser. No provider initialization or retrieval.
        data = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [fact(100)]}},
                                     "NetIncomeLoss": {"units": {"USD": income}}}}}
        result = parser._fundamentals_from_facts(data, {}, date(2026, 3, 1))
        current, = result["income_statement"]["annualReports"]
        assert current["accountingStandard"] == "US-GAAP"
        assert current["filingIdentity"]["original"] is (duplicate == "identical")


@pytest.mark.parametrize("field", ["filed", "start", "end"])
def test_sec_dates_reject_unverified_suffixes(field):
    from app.providers import SecCompanyFactsProvider

    bad = dict(fp="FY", form="10-K", start="2025-01-01", end="2025-12-31",
               filed="2026-02-01", accn="original", val=100)
    bad[field] += " junk"
    data = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [bad]}}}}}
    parser = object.__new__(SecCompanyFactsProvider)
    result = parser._fundamentals_from_facts(data, {}, date(2026, 3, 1))
    assert result["income_statement"]["annualReports"] == []


def test_monitor_counts_one_frozen_case_even_with_a_shadow_and_multiple_references():
    rows = []
    for i in range(30):
        r = _forecast()
        symbol, cik = f"F{i}", str(100+i)
        r.update(symbol=symbol, id=f"trial{i}")
        r["baseline"]["target"].update(symbol=symbol, cik=cik)
        r["actual"].update(symbol=symbol, cik=cik)
        if i >= 28:
            r.update(score=28, direction="negative", accuracy_score=0)
        r["shadow"] = dict(prior="positive", version="prior-v1", recorded_at=r["recorded_at"])
        rows.append(r)
    gate, (live, shadow) = outlook_monitor.live_studies(rows, NOW)
    assert gate["passed"] and gate["eligible_count"] == gate["by_horizon"]["12"]["eligible_count"] == 30
    assert gate["always_neutral_matches"] == 0
    assert live["stats"]["v6"]["correct"] == 28
    assert shadow["stats"]["prior"]["correct"] == 30
    assert shadow["comparisons"]["prior"]["delta"] == pytest.approx(100*2/30)
    # Every target shares the two peers and origin. Arithmetic success cannot
    # supply independent review, a multi-origin interval or a promotion.
    for panel in (live, shadow):
        assert panel["stats"]["v6"]["groups"] == panel["stats"]["v6"]["origins"] == 1
        for p in panel["comparisons"].values():
            assert p["low"] is p["high"] is p["adjusted_p"] is None
    result = outlook_monitor.assess(gate, live, shadow, [{"graded": 10000}])
    assert result["n"] == 30 and result["status"] == "review_evidence"
    assert not result["promotion"] and not result["independently_replicated"]
    assert result["campaign"] == "review_stop"


@pytest.mark.parametrize("n,delta,decline,release,status", [
    (29, 20, False, False, "await"), (100, 2.999, False, False, "await"),
    (100, 3, False, False, "review_evidence"), (0, None, False, True, "review_evidence"),
    (100, 4, True, True, "review_decline"),
])
def test_director_thresholds_trigger_review_only(n, delta, decline, release, status):
    gate, (live, shadow) = outlook_monitor.live_studies([], NOW)
    shadow["comparisons"]["prior"].update(n=n, delta=delta)
    live["stats"]["v6"]["decline"] = decline
    result = outlook_monitor.assess(gate, live, shadow, [{}] if release else [])
    assert result["status"] == status and result["n"] == 0
    assert not result["promotion"] and not result["independently_replicated"]


def test_disjoint_questions_and_ungraded_disagreement_bounds(panels, inputs):
    for key, expected in {
        "q1": (49, 23, 419, 435), "underway": (288, 238, 363, 362),
        "annual": (300, 157, 98, 118), "long": (95, 49, 78, 88),
    }.items():
        s = panels[key]
        fallback = [r for r in _outcomes(s) if r["fallback"]]
        own = [r for r in _outcomes(s) if not r["fallback"]]
        assert (len(fallback), sum(r["models"]["v7"] == r["actual"] for r in fallback),
                sum(r["models"]["v7"] == r["actual"] for r in own),
                sum(r["models"][s["reference"]] == r["actual"] for r in own)) == expected
    cash = [r for r in inputs["business"] if int(r["year"]) <= 2023 and
            all(r[k] for k in ("fcf_last", "fcf_check", "fcf_failure"))]
    assert len(cash) == 435
    assert [sum(r[k] == r["fcf_failure"] for r in cash) for k in ("fcf_last", "fcf_check")] == [327, 319]
    assert [sum(r[k] == r["fcf_failure"] == "1" for r in cash) for k in ("fcf_last", "fcf_check")] == [48, 70]
    gross = _outcomes(panels["profit"])
    assert sum(r["actual"] > 0 for r in gross) == 204
    assert sum(r["models"]["gross"]*r["actual"] > 0 and
               abs(r["models"]["gross"]-r["actual"]) > abs(r["actual"]) for r in gross) == 56
    assert all(min(values) > 0 for values in panels["profit"]["comparisons"]["gross"]["omissions"].values())
    assert panels["quality"]["comparisons"]["both"]["bounds"] == pytest.approx([-700/589, 1700/589])
    assert panels["warning"]["comparisons"]["pressure"]["bounds"] == pytest.approx([-1200/749, -600/749])
