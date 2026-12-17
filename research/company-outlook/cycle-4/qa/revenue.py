"""Verify sales origins for every graded reference issuer in cycles 2–4 and both frozen panels."""
from collections import Counter, defaultdict
from datetime import date

from spec import C2, C3, C4, PHASES, inputs, records
from annual import REVENUE, data


def review():
    summary = {(r["cycle"], r["stage"]): r for r in records(C4/"lineage.csv")}
    flags = {}
    fields = 0
    for root, extra in ((C2, ("forward",)), (C3, ("prospective",)), (C4, ())):
        cycle = root.name[-1]
        for stage in (*PHASES, *extra):
            calls = records(root/f"{stage}-predictions.csv")
            history = stage in PHASES
            if history:
                eligible = {(r["year"], r["cik"]) for r in records(root/f"{stage}-grades.csv") if r["actual"]}
                calls = [r for r in calls if (r["year"], r["cik"]) in eligible]
            groups = [{(int(c["year"]), k) for k in [c["cik"], *c["peers"].split()]} for c in calls]
            ids = set.union(*groups)
            overall = summary.pop((cycle, stage))
            assert int(overall["groups"]) == len(groups) and len(ids) == int(overall["member_years"])
            assert overall["status"] == ("graded" if history else "pending")
            by_case = defaultdict(set)
            selected = Counter()
            for side in (("baseline", "actual") if history else ("baseline",)):
                for r in inputs(root/f"{stage}-{side}.jsonl.gz"):
                    k = r["year"], r["cik"]
                    if k not in ids:
                        continue
                    m = data(dict(r, roster_end=r.get("roster_end", r["end"])))
                    for end, value, role in ((r["end"], m["rev"], "current"), (m["older"], m["prior"], "comparison")):
                        assert value > 0
                        facts = {}
                        for t, start, last, val in r["facts"]:
                            if (t in REVENUE and last == end and start and
                                    335 <= (date.fromisoformat(end)-date.fromisoformat(start)).days+1 <= 395):
                                facts.setdefault(t, (start, val))
                        tag = next((t for t in REVENUE if t in facts), None)
                        # Every graded or forward amount has explicit backing. A sum of
                        # financial-sector items alone cannot satisfy the following check.
                        assert tag and facts[tag][1] == value, (k, side, end)
                        kind = "sales" if tag in REVENUE[:3] else "investment"
                        selected[kind] += 1
                        by_case[k].add(kind)
                        a = facts[tag][0]
                        if len({v for t, (s, v) in facts.items() if t in REVENUE[:3] and s == a}) > 1:
                            by_case[k].add("different_sales")
                        if kind == "investment":
                            assert cycle == "3" and history
                            flags[cycle, stage, str(k[0]), side, r["accession"], k[1], role] = (tag, a, end, value)
            total = sum(selected.values())
            assert total == len(ids) * (4 if history else 2) == int(overall["checked_fields"])
            fields += total
            assert int(overall["financial_sum_fields"]) == int(overall["financial_sum_groups"]) == 0
            assert selected["investment"] == int(overall["investment_fields"])
            for check in ("investment", "different_sales"):
                count = sum(any(check in by_case[k] for k in g) for g in groups)
                assert count == int(overall[check+"_groups"])
    actual = {tuple(r[k] for k in ("cycle","stage","origin","filing","accession","cik","role")):
              (r["source"], r["start"], r["end"], float(r["selected_usd"])) for r in records(C4/"non-sales.csv")}
    assert not summary and flags == actual
    print(fields, "sales fields", len(flags), "investment values, all in cycle 3. No financial sums.")


if __name__ == "__main__":
    review()
