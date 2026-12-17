"""Check the explanatory accounting examples separately from the locked decision."""
from collections import Counter
from math import log
from statistics import median

from spec import C4, PHASES, evidence, records, same, table
from annual import data, score, spread
from financial import INCL
from outcomes import RELATED, key

FINANCE = C4 / "finance"


def omitted(rows):
    attempts = table("final", "attempts")
    eligible = {k for k, r in attempts.items() if r["sales_check"] == "unsupported_sales" and int(r["legacy_scored"])}
    examples = {key(r): r for r in records(FINANCE / "unsupported.csv")}
    assert eligible == examples.keys() and len(eligible) == 3
    for k, ex in examples.items():
        r = rows[k]
        original = data(r)
        tested = dict(r, facts=[["Revenues" if tag == INCL else tag, a, b, v] for tag, a, b, v in r["facts"]])
        alternate = data(tested)
        for row, col, prefix in ((original, "fallback", "fallback"), (alternate, "sales", "reported")):
            same(row["rev"]/1e6, ex[col])
            same(row["prior"]/1e6, ex["prior_"+col])
            same(row["sales"], ex[prefix+"_growth"], "0.0000051")
            same(row["margin"], ex[prefix+"_margin"], "0.0000051")
        pool = {p[1]: data(rows[p]) for p, t in attempts.items() if p[0] == k[0] and p != k and t["sic"] == r["sic"]
                and not t["gaps"] and abs((data(rows[p])["end"]-original["end"]).days) <= 120}
        chosen = sorted(pool, key=lambda j: (abs(log(pool[j]["rev"]/alternate["rev"])), j))[:3]
        assert ex["new_peers"].split() == chosen
        peers = attempts[k]["legacy_peers"].split()
        assert ex["peers"].split() == peers
        for base, ids, prefix in ((original, peers, "old"), (alternate, peers, "fixed"), (alternate, chosen, "new")):
            assert score([base, *(pool[i] for i in ids)]) == (float(ex[prefix+"_score"]), ex[prefix+"_direction"])
    print(len(eligible), "unsupported examples checked")


def related(rows):
    cases = table("final", "comparisons")
    for cik in RELATED:
        key = 2025, cik
        r = cases[key]
        assert r["v6"] == r["actual"] == "positive" and r["margin_peers"] == "negative"
        for entry in records(FINANCE/"restaurant-points.csv"):
            field = "peers" if entry["group"] == "size" else "other_group"
            m = entry["metric"]
            members = [data(rows[2025, c]) for c in [cik, *r[field].split()]]
            same(entry["target"], members[0][m], "0.00000051")
            same(entry["peer_median"], median(v[m] for v in members[1:]), "0.00000051")
            divisor = dict(sales=20, earnings=30, margin=20, cash=15, change=5, leverage=30, liquidity=.8)
            w = int(entry["max_points"])
            points = min(w, max(0, (1+spread(members, m)/divisor[m])*w/2))
            assert float(entry["points"]) == round(points, 1)
            assert score(members) == (float(entry["score"]), entry["direction"])


def debt(phase, inputs):
    calls = table(phase, "predictions")
    graded = table(phase, "grades")
    both, different, values = set(), set(), {}
    for k in {(y, c) for (y, issuer), r in calls.items() for c in [issuer, *r["pool"].split()]}:
        row = inputs[k]
        v = values[k] = data(row)
        instants = {t: amt for t, a, b, amt in row["facts"] if not a and b == row["end"]}
        if {"LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent"} <= instants.keys():
            if min(instants["LongTermDebtCurrent"], instants["LongTermDebtNoncurrent"]) < 0:
                continue
            both.add(k)
            parts = instants["LongTermDebtCurrent"] + instants["LongTermDebtNoncurrent"]
            if parts != instants["LongTermDebt"]:
                different.add(k)
                v["leverage"] = 100*parts/v["rev"]
    for s in records(FINANCE / "debt-sensitivity.csv"):
        if s["phase"] != phase:
            continue
        model = s["model"]
        peers, label = ("peers","score") if model == "v6" else ("other_group","other_score")
        counts = Counter(both_paths=len(calls.keys() & both), differ=len(calls.keys() & different), forecasts=len(calls))
        for k, c in calls.items():
            group = [k, *((k[0], j) for j in c[peers].split())]
            counts["affected_groups"] += not different.isdisjoint(group)
            points, direction = score([values[j] for j in group])
            counts["changed_score"] += points != float(c[label])
            counts["changed_call"] += direction != c[model]
            actual = graded[k]["actual"]
            if actual:
                counts["grades"] += 1
                counts["original_hits"] += c[model] == actual
                counts["alternative_hits"] += direction == actual
        assert all(int(s[col]) == n for col, n in counts.items()), (s,counts)
        print(phase, model, counts["changed_score"], "debt sensitivity scores changed", counts["changed_call"], "calls")


if __name__ == "__main__":
    for p in PHASES:
        base = evidence(p, "baseline")
        debt(p, base)
        if p == "final":
            omitted(base)
            related(base)
