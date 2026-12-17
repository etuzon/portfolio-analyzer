"""Recalculate the diagnostic gaps using exact decimal arithmetic and check the source links."""
from collections import Counter
from decimal import Decimal
from statistics import median
import json
import sys

from source import HERE, original, roster, visible
from reproduce import table, bilingual, dump


def check(records):
    rows = {r["code"]: r for r in records["issuers"]}
    group = {r["code"]: r for r in records["cases"]}
    by_pair = {(r["target_code"], r["candidate_code"]): r for r in records["pairs"]}
    for name, entry in group.items():
        assert not any(entry["ties"].values())
        pool = {b for a, b in by_pair if a == name}
        assert pool == {c for c in rows if rows[c]["sic"] == rows[name]["sic"] and c != name}
    for i in rows.values():
        assert i["filed"] <= records["cutoff"] and i["annual_filed"] <= records["cutoff"]
    for r in records["calls"]:
        assert r["outcome_peers"] == group[r["target_code"]]["original_peers"]
        assert len(r["outcome_peers"]) == 2 and r["status"] == "pending"
        if r["abstention"]:
            assert r["capacity"] < r["k"] and not r["peers"] and r["call"] is None
            continue
        assert len(set(r["peer_codes"])) == r["k"]
        assert r["target_code"] not in r["peer_codes"]
        if r["method"] in ("expert", "hybrid", "strict"):
            assert all(grade in ("A" if r["method"] == "strict" else "AB") for grade in r["grades"])
        indices = [r["target_code"], *r["peer_codes"]]
        growth, profit = [], []
        for c in indices:
            f = rows[c]
            s, p, n = [Decimal(str(f[k])) for k in ("sales", "prior_sales", "net_income")]
            growth.append(100 * (s - p) / p)
            profit.append(100 * n / s)
        g, m = growth[0] - median(growth[1:]), profit[0] - median(profit[1:])
        assert max(abs(float(g) - r["growth_gap"]), abs(float(m) - r["margin_gap"])) < 1e-9
        sign = "neutral"
        for d, label in [(1, "positive"), (-1, "negative")]:
            if d * g > Decimal("1.0000000001") and d * m > Decimal("0.5000000001"):
                sign = label
        assert sign == r["call"]

    linked = []
    for r in table("links.psv"):
        c, other = r["issuer"], r["counterparty"]
        if "--originals" in sys.argv:
            assert r["term"].casefold() in visible(original(dict(roster())[c])[0]).casefold()
        linked.append(dict(issuer=rows[c]["cik"], counterparty=rows[other]["cik"] if other else None,
                           type=r["type"], term=r["term"], url=rows[c]["url"], filed=rows[c]["filed"],
                           reason=bilingual(r["en"], r["he"])))
    paired = []
    for method in ("original", "sales", "automated", "complete", "expert", "strict", "hybrid"):
        candidates = [r for r in records["calls"] if r["method"] == method and r["k"] == 2 and r["call"]]
        orig, proposed = Counter(), Counter()
        for r in candidates:
            c = r["target_code"]
            orig.update(by_pair[c, x]["grade"] for x in r["outcome_codes"])
            proposed.update(r["grades"])
        paired.append(dict(method=method, targets=len(candidates), slots=2 * len(candidates),
                           before=orig["A"] + orig["B"], after=proposed["A"] + proposed["B"],
                           primary_before=orig["A"], primary_after=proposed["A"]))
    return dict(links=linked, common=paired, pairs=dict(Counter(p["grade"] for p in by_pair.values())),
                mix=sum(r["mix_percent"] is not None for r in rows.values()),
                ppe=sum(r["ppe"] is not None for r in rows.values()),
                liabilities=sum(r["liabilities"] is not None for r in rows.values()))


if __name__ == "__main__":
    verified = check(json.loads((HERE / "review.json").read_text()))
    (HERE / "checks.json").write_text(dump(verified))
    print({k: v for k, v in verified.items() if k != "links"})
