"""Validate the two disjoint research ledgers and the fixed-group accounting sensitivities."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from math import log

from annual import DIMS, REVENUE, data, label, score, spread
from archive import CACHE, read_panel
from checks import DAY, PRIOR, ROOT, hash_file, records, same, verify
from statistics_check import compare, intervals, scores


def sales_guard(r, details):
    for end, value in [(r["end"], details["rev"]), (details["older"], details["prior"])]:
        if not end:
            return "missing_comparison"
        choices = defaultdict(list)
        for tag, start, stop, v in r["facts"]:
            if (
                tag in REVENUE[:3]
                and start
                and stop == end
                and 335 <= (DAY(end) - DAY(start)).days + 1 <= 395
            ):
                choices[start].append(v)
        values = set(v for group in choices.values() for v in group)
        if len(values) > 1:
            return "conflicting_sales"
        if not value or value <= 0 or values != {value}:
            return "unsupported_sales"
    return ""


def recompute(r, measures):
    group = [measures[k] for k in [r["cik"], *r["peers"].split()]]
    value, mode = score(group)
    assert float(r["score"]) == value and r["v6"] == mode
    assert label(group) == r["persistence"] and r["neutral"] == "neutral"
    for name, limit in [("cash", 0), ("margin", 0.5), ("operating", 0)]:
        if name not in r:
            continue
        d = spread(group, name)
        if d is None:
            assert not r[name]
            continue
        same(r[name + "_spread"], d)
        sign = (mode == "positive") - (mode == "negative")
        assert r[name] == (mode if d * sign > limit + 1e-10 else "neutral")


def check_forward():
    prior = {r["cik"]: r for r in records(PRIOR / "forward-predictions.csv")}
    with gzip.open(PRIOR / "forward-baseline.jsonl.gz") as f:
        raw = {r["cik"]: dict(r, roster_end=r["end"]) for r in map(json.loads, f) if r["cik"] in prior}
    measures = {k: data(r) for k, r in raw.items()}
    assert len(measures) == len(prior) == 95
    for k, r in prior.items():
        recompute(r, measures)
        assert sales_guard(raw[k], measures[k]) in ("", "conflicting_sales")
    conflicts = {k for k in raw if sales_guard(raw[k], measures[k]) == "conflicting_sales"}
    for r in records(ROOT / "prior-ledger-sales.csv"):
        members = [r["cik"], *r["peers"].split()]
        assert not r["actual"] and not r["unsupported_sales"]
        assert r["conflicting_sales"].split() == [f"{c}/baseline" for c in members if c in conflicts]
    print(
        "Prior scope differences",
        len(conflicts),
        "affected original calls",
        sum(bool(conflicts & {k, *r["peers"].split()}) for k, r in prior.items()),
    )
    print("Prior ledger", len(prior), "cash disagreements", sum(r["cash"] != r["v6"] for r in prior.values()))
    verify(ROOT / "prospective-method.sha256")
    verify(ROOT / "prospective.sha256")
    receipt = json.loads((ROOT / "prospective-record.json").read_text())
    assert receipt["seal"] == hash_file(ROOT / "prospective.sha256") and receipt["validation_credit"] == 0
    assert receipt["recorded_utc"].startswith("2026-12-12") and receipt["primary"] == "cash"
    assert (
        receipt["contract"]["version"] == "peer-revenue-margin-v1" and receipt["model"] == "report-outlook-v6"
    )
    inputs = {k: r for (_, k), r in read_panel("prospective", "baseline").items()}
    values = {k: data(r) for k, r in inputs.items()}
    attempts = {r["cik"]: r for r in records(ROOT / "prospective-attempts.csv")}
    calls = {r["cik"]: r for r in records(ROOT / "prospective-predictions.csv")}
    initial = records(ROOT / "prospective-initial.csv")
    assert len(calls) == len(initial) == receipt["pending"]
    assert {r["cik"] for r in initial if r["status"] == "pending" and not r["actual"]} == set(calls)
    assert not set(inputs).intersection(prior)
    assert set(inputs) == set(attempts)
    potential = defaultdict(list)
    for k, r in inputs.items():
        assert r["filed"] <= "2026-12-12" and r["roster_end"] == "2025-12-31"
        details = values[k]
        if r.get("reason"):
            status = r["reason"]
        elif r["end"] != "2025-12-31":
            status = "different_fiscal_end"
        elif r["known_next_period"]:
            status = "outcome_already_known"
        else:
            status = sales_guard(r, details)
            if not status and any(details[name] is None for name in DIMS):
                status = "missing_metrics"
        if status:
            assert attempts[k]["reason"] == status, (k, status, attempts[k])
        else:
            potential[r["sic"]].append(k)
    for group in potential.values():
        for k in group:
            if len(group) < 3:
                assert attempts[k]["reason"] == "too_few_complete"
                continue
            r = calls[k]
            assert r["accession"] == inputs[k]["accession"]
            assert (
                r["fiscal"] == "31/12/2025" and r["as_of"] == "12/12/2026" and r["deadline"] == "06/03/2028"
            )
            pool = sorted(
                [j for j in group if j != k], key=lambda j: (abs(log(values[j]["rev"] / values[k]["rev"])), j)
            )
            assert r["peers"].split() == pool[:3]
            recompute(r, values)
    assert set(calls) == {k for g in potential.values() if len(g) > 2 for k in g}
    print(
        "Separate ledger",
        len(attempts),
        "attempts",
        len(calls),
        "pending",
        len({c["sic"] for c in calls.values()}),
        "SICs",
        sum(c["cash"] != c["v6"] for c in calls.values()),
        "cash disagreements",
    )
    print(Counter(a["reason"] for a in attempts.values()))
    verify(ROOT / "finance/filings.sha256")
    cases = {r["symbol"]: r for r in records(ROOT / "finance/reconciliation.csv")}
    for r in records(ROOT / "finance/filings.csv"):
        k, s = r["cik"], r["symbol"]
        row = cases[s]
        fcf = float(r["cfo"]) - float(r["capex_outflow"])
        same(fcf, row["fcf_usd_mn"], "1e-6")
        same(100 * fcf / float(r["usd_millions_sales"]), row["fcf_margin_pct"], "1e-6")
        if r["scheduled_2026"]:
            same(fcf / float(r["scheduled_2026"]), row["fcf_scheduled_principal_x"], "1e-6")
        if r["convertible_notes_separate"]:
            debt = sum(
                float(r[item]) for item in ("convertible_notes_separate", "current_debt", "noncurrent_debt")
            )
            same(debt, row["sensitivity_debt_usd_mn"], "1e-6")
            measures[k]["leverage"] = 100 * debt / float(r["usd_millions_sales"])
    for r in records(ROOT / "finance/filings.csv"):
        k, s = r["cik"], r["symbol"]
        expected = cases[s]
        v, mode = score([measures[i] for i in [k, *prior[k]["peers"].split()]])
        assert v == float(expected["sensitivity_score"]) and mode == expected["sensitivity_v6"]


def revenue_sensitivity(phase):
    def fmt(s):
        return datetime.strptime(s, "%d/%m/%Y").date().isoformat()

    reports = {part: read_panel(phase, part) for part in ["baseline", "actual"]}
    supplied = records(ROOT / "finance/revenue-facts.csv")
    selected = {(r["accession"], fmt(r["start"]), fmt(r["end"])): r for r in supplied}
    if "--archives" in sys.argv:
        for cik in {r["cik"] for r in supplied}:
            with gzip.open(CACHE / f"{cik}.gz") as f:
                records_for_cik = json.load(f)["facts"]["us-gaap"]
            for r in supplied:
                if r["cik"] != cik:
                    continue
                matching = {
                    v["val"]
                    for v in records_for_cik[r["alternative"]]["units"]["USD"]
                    if v["accn"] == r["accession"]
                    and v["form"] == "10-K"
                    and v["fp"] == "FY"
                    and v.get("start") == fmt(r["start"])
                    and v["end"] == fmt(r["end"])
                    and v["filed"] == fmt(r["filed"])
                }
                assert matching == {int(r["alternative_usd"])}
    strict = []
    alternative = []
    direct = []
    cells = set()
    flags = {
        (r["year"], r["cik"]): r for r in records(ROOT / "finance/revenue-groups.csv") if r["phase"] == phase
    }
    for r in records(ROOT / f"{phase}-predictions.csv"):
        if (r["year"], r["cik"]) in flags:
            cells.add((r["year"], r["sic"]))
    pairs = records(ROOT / f"{phase}-comparisons.csv")
    shown = {(r["year"], r["cik"]): r for r in records(ROOT / "annual-review.csv") if r["phase"] == phase}
    assert len(shown) == len(pairs)
    for r in pairs:
        members = [(int(r["year"]), c) for c in [r["cik"], *r["peers"].split()]]
        issues = defaultdict(list)
        for m in members:
            for part, rows in reports.items():
                problem = sales_guard(rows[m], data(rows[m]))
                if problem:
                    issues[problem].append(f"{m[1]}/{part}")
        display = shown[r["year"], r["cik"]]
        for k, v in display.items():
            if k in ("unsupported_sales", "conflicting_sales"):
                assert v.split() == issues.get(k, [])
            elif k != "phase":
                assert v == r[k]
        if not issues:
            strict.append(r)
        key = r["year"], r["cik"]
        if key not in flags:
            direct.append(r)
            alternative.append(r)
            continue
        groups = {}
        for part, raw in reports.items():
            group = []
            for k in [r["cik"], *r["peers"].split()]:
                source = raw[int(r["year"]), k]
                facts = []
                for tag, start, end, amount in source["facts"]:
                    replace = selected.get((source["accession"], start, end))
                    if tag == "InvestmentIncomeNet" and replace:
                        assert amount == int(replace["selected_usd"])
                        tag, amount = "Revenues", int(replace["alternative_usd"])
                    facts.append((tag, start, end, amount))
                group.append(data(dict(source, facts=facts)))
            groups[part] = group
        base = groups["baseline"]
        v, mode = score(base)
        d = spread(base, "cash")
        cash = mode if ((mode == "positive") - (mode == "negative")) * d > 1e-10 else "neutral"
        observed = label(groups["actual"])
        row = flags[key]
        assert (float(row["score_alt"]), row["v6_alt"], row["cash_alt"], row["observed_alt"]) == (
            v,
            mode,
            cash,
            observed,
        )
        alternative.append(dict(r, v6=mode, cash=cash, actual=observed, persistence=label(base)))
    groups = dict(
        as_frozen=pairs,
        also_omit_conflicting_sales=strict,
        omit_affected_groups=direct,
        same_groups_alternate_sales=alternative,
        omit_affected_year_sic=[r for r in pairs if (r["year"], r["sic"]) not in cells],
    )
    for stat in records(ROOT / "review-metrics.csv"):
        if stat["phase"] == phase:
            sample = groups[stat["sample"]]
            model = stat["model"]
            compare(stat, scores(sample, model) | intervals(sample, model))
    for result in records(ROOT / "finance/revenue-alternatives.csv"):
        if result["phase"] != phase:
            continue
        rule = result["rule"]
        sample = [row for row in direct if row[rule]]
        assert int(result["n"]) == len(sample)
        assert int(result["hits"]) == scores(sample, rule)["hits"]
        for model in ("v6", "persistence", "neutral"):
            assert int(result[model]) == scores(sample, model)["hits"]
    for result in records(ROOT / "finance/revenue-sensitivity.csv"):
        if result["phase"] != phase:
            continue
        sample = groups[result["sample"]]
        assert int(result["n"]) == len(sample)
        for name in ("v6", "cash", "neutral", "persistence"):
            assert int(result[name]) == scores(sample, name)["hits"]
        ci = intervals(sample, "cash")
        for side in ("low", "high"):
            same(ci["cik_gain_" + side] * 100, result["issuer_" + side[:2] + "_pp"], "0.00000051")
    print(
        phase,
        "sales sensitivities verified. Requiring unambiguous sales retrospectively leaves",
        len(strict),
        {m: scores(strict, m)["hits"] for m in ("v6", "cash", "neutral", "persistence")},
        "cash gain interval (pp)",
        [round(float(intervals(strict, "cash")["cik_gain_" + side]) * 100, 3) for side in ("low", "high")],
    )


if __name__ == "__main__":
    check_forward()
    for phase in ("early", "final"):
        revenue_sensitivity(phase)
