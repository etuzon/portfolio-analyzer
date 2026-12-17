"""Ancillary QA on post-grade measurements, the issuer's example and decision sensitivities."""

from collections import Counter
from fractions import Fraction as Q
from statistics import median
from decisions import linked, scope, verify, scores, intervals
from cases import MAIN, PHASES, OUTCOMES, ids, table, same, annuals, data, PANELS, inputs
from contracts import position, score


def changes(history):
    rows = table("components")
    counts = Counter()
    for r in rows:
        p, o, s, m = [r[k] for k in ("phase", "outcome", "scope", "method")]
        selection = scope(
            history[p], {"all": "all", "same_groups": "matched", "no_explicit": "clear"}[s]
        )
        items = []
        for case in selection:
            if not case[o]:
                continue
            g = "third" if m in ("third", "recent_growth") else "nine"
            a = "third" if m in ("third", "recent_margin") else "nine"
            test = position(Q(case[g + "_growth"]), Q(case[a + "_margin"]))
            items.append(dict(case, actual=case[o], v6=case["nine"], signal=test))
            if m == "nine":
                counts[p, o, s, case["nine"], case["third"], case[o]] += 1
        stats = scores(items, "signal") | intervals(items, "signal")
        verify(r, {k: v for k, v in stats.items() if k in r})
        if (p, o, s) == ("final", "next", "all"):
            print(m, stats["hits"], "of", len(items))
    observed = {
        tuple(row[k] for k in ("phase", "outcome", "scope", "nine", "third", "actual")): int(row["n"])
        for row in table("switches")
    }
    assert counts == observed and len(rows) == 56


def credit():
    reported = table("finance/debt")
    paired = table("finance/pair-score")
    assert len(reported) == len(paired) == 145
    for panel, (folder, name, _, n) in PANELS.items():
        original = {r["cik"]: r for r in inputs(folder / f"{name}-baseline.jsonl.gz")}
        members = {}
        conflicts = set()
        for row in reported:
            if row["panel"] != panel:
                continue
            k = row["cik"]
            r = original[k]
            v = data(dict(r, roster_end=r["end"]))
            assert row["accession"] == r["accession"] and row["filed"] == r["filed"]
            million = 1000000
            same(v["rev"] / million, row["sales"])
            same(v["fcf"] / million, row["fcf"])
            same(v["leverage"], 100 * float(row["baseline"]) / float(row["sales"]))
            amounts = {}
            for t, start, end, value in r["facts"]:
                if start is None and end == "2025-12-31":
                    amounts.setdefault(t, value / million)
            for col, suffix in (("current", "Current"), ("noncurrent", "Noncurrent"), ("direct", "")):
                raw = amounts.get("LongTermDebt" + suffix)
                assert (raw is None and not row[col]) or raw == float(row[col])
            if row["pair"]:
                pair = float(row["current"]) + float(row["noncurrent"])
                same(pair, row["pair"])
                v["leverage"] = 100 * pair / float(row["sales"])
            if row["pair"] and row["direct"]:
                gap = float(row["direct"]) - pair
                same(row["delta_points"], 100 * gap / float(row["sales"]))
                if abs(gap) > 1e-7:
                    conflicts.add(k)
            assert int(row["conflict"]) == (k in conflicts)
            members[k] = v
        assert len(members) == n
        for row in paired:
            if row["panel"] == panel:
                assert sorted(conflicts.intersection(ids(row))) == row["conflicts"].split()
                assert score([members[k] for k in ids(row)]) == (
                    float(row["pair_score"]),
                    row["pair_direction"],
                )
        print(panel, len(members), "debt checks", len(conflicts), "conflicts")


def diagnostics(history):
    rows = table("finance/grades")
    sales = {key: v["rev"] for key, r in annuals() if (v := data(r)).get("rev")}
    for r, c in zip(rows, [c for p in PHASES for c in history[p]], strict=True):
        assert all(
            c[k] == r[k] for k in c.keys() & r.keys() - {"other_score"}
        )  # capex sensitivity vs alternative peers
        x, *peers = [sales[int(r["year"]), k] for k in ids(r)]
        gap = max(max(y / x, x / y) for y in peers)
        same(r["max_multiple"], round(gap, 5))
        assert int(r["extreme"]) == (gap > 10)
    for r in table("finance/linked"):
        o, s = r["outcome"], r["scope"]
        sample = [dict(x, actual=x[o]) for x in rows if x["phase"] == r["phase"] and x[o]]
        if s.startswith("extreme"):
            selected = [x for x in sample if x["extreme"] == s[-1]]
        elif s == "no_overlap":
            selected = [x for x in sample if x[s] == "1"]
        else:
            selected = scope(sample, {"both": "no_direct_or_later", "no_assets": "excl_201"}.get(s, s))
        assert len(selected) == int(r["n"])
        for m in MAIN:
            hits = sum(x[m] == x["actual"] for x in selected)
            assert hits == int(r[m])
            if m != "nine":
                same(100 * (int(r["nine"]) - hits) / len(selected), r["delta_" + m])
                checks = linked([dict(x, v6=x[m]) for x in selected])
                assert (checks["linked"], checks["largest"]) == (int(r["components"]), int(r["largest"]))
                for k in ("low", "high"):
                    value = r[k + "_" + m]
                    if checks["linked"] > 1:
                        same(100 * checks["linked_" + k], value)
                    else:
                        assert not value
    print(len(rows), "groups and", len(table("finance/linked")), "finance contrasts verified")


def worked():
    sample = table("finance/example")
    for part in ("nine", "third", *OUTCOMES):
        group = [row for row in sample if row["period"] == part]
        assert len(group) == 4 and group[0]["cik"] == "0001438423"
        terms = []
        for row in group:
            s, p, n = [Q(row[j]) for j in ("sales", "prior_sales", "income")]
            rates = 100 * (s / p - 1), 100 * n / s
            terms.append(rates)
            for value, k in zip(rates, ("growth", "margin")):
                same(round(float(value), 6), row[k])
        gaps = [x[0] - median(x[1:]) for x in zip(*terms)]
        for value, k in zip(gaps, ("growth_gap", "margin_gap")):
            same(round(float(value), 6), group[0][k])
        assert position(*gaps) == group[0]["result"]


if __name__ == "__main__":
    history = {p: table(p + "-grades") for p in PHASES}
    changes(history)
    worked()
    credit()
    diagnostics(history)
