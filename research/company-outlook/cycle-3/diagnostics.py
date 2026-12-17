"""Post-grade coverage, selection, missingness and sensitivity checks."""
from collections import Counter, defaultdict
import sys
from panel import HERE, PHASES, entries, verify, write
from sources import candidates, exclusions, members, YEARS
from metrics import paired


def roster_snapshot():
    rows = []
    omit = exclusions()
    for year in YEARS:
        prior = candidates(year, set())
        counts = Counter(r["sic"] for r in prior if r["cik"] not in omit)
        rows.append(dict(year=year, before_exclusions=len(prior), after_exclusions=sum(counts.values()),
                         in_groups_of_three=sum(n for n in counts.values() if n >= 3),
                         selected=sum(min(n, 40) for n in counts.values() if n >= 3)))
    write("sampling.csv", rows)
    write("membership-2026.csv", (dict(cik=r["cik"], sic=r["sic"]) for r in members((2026,))))


def evaluate():
    roster = {r["cik"] for r in entries("membership-2026.csv")}
    panels, coverage, attrition, missing, sensitivity = [], [], [], [], []
    for phase in PHASES:
        verify(f"{phase}-results.sha256")
        attempts = list(entries(f"{phase}-attempts.csv"))
        calls = list(entries(f"{phase}-predictions.csv"))
        grades = list(entries(f"{phase}-grades.csv"))
        rows = list(entries(f"{phase}-comparisons.csv"))
        panels.extend(rows)
        assert len(attempts) == sum(int(r["selected"]) for r in entries("sampling.csv")
                                    if (int(r["year"]) <= 2020) == (phase == "early"))
        assert len(calls) == len(grades) and len(rows) == sum(bool(g["actual"]) for g in grades)
        for (dim, records) in [("baseline", attempts), ("follow_up", grades)]:
            counts = Counter(r["reason" if dim == "baseline" else "status"] for r in records)
            missing.extend(dict(phase=phase, step=dim, field=k, n=n) for k,n in sorted(counts.items()))
        field_counts = Counter(k for r in attempts for k in r["gaps"].split())
        missing.extend(dict(phase=phase, step="target_gaps", field=k, n=n) for k,n in sorted(field_counts.items()))
        for dim, match in [("all", lambda c: True), ("present_2026", lambda c: c["cik"] in roster),
                           ("absent_2026", lambda c: c["cik"] not in roster)]:
            pool = [a for a in attempts if match(a)]
            sel = [(c,g) for c,g in zip(calls,grades,strict=True) if match(c)]
            assert all((c["year"],c["cik"]) == (g["year"],g["cik"]) for c,g in sel)
            known = [r for r in rows if match(r)]
            unknown = sum(c["v6"] != c["cash"] and not g["actual"] for c,g in sel)
            delta = sum(int(c["cash"] == c["actual"]) - int(c["v6"] == c["actual"]) for c in known)
            coverage.append(dict(phase=phase, group=dim, attempts=len(pool),
                                 unfiltered=sum(int(a["unfiltered_scored"]) for a in pool),
                                 calls=len(sel), graded=len(known), new_grades=sum(int(c["new_coverage"]) for c in known),
                                 issuers=len({c["cik"] for c in known}), sics=len({c["sic"] for c in known}),
                                 v6=sum(r["v6"] == r["actual"] for r in known),
                                 cash=sum(r["cash"] == r["actual"] for r in known),
                                 unresolved_disagreements=unknown, lower_gain=(delta-unknown)/len(sel),
                                 upper_gain=(delta+unknown)/len(sel)))
        for r in rows:
            r["same_peers"] = int(set(r["peers"].split()) == set(r["other_group"].split()))
        for change in (0,1):
            for field in ("new_coverage","recast","same_peers"):
                use = [r for r in rows if int(r[field]) == change]
                for k in ("cash", "v6", "closer_dates", "persistence", "neutral"):
                    if use:
                        sensitivity.append(dict(phase=phase, dimension=field, value=change, model=k, **paired(use,k)))
        for k in ("cash", "margin", "current_debt", "interest", "industry", "closer_dates"):
            for call in ("positive", "negative", "neutral"):
                selected = [r for r in rows if r["v6"] == call and r[k] and r[k] != call]
                attrition.append(dict(phase=phase, model=k, original=call, changed=len(selected),
                                      **{a: sum(r["actual"] == a for r in selected)
                                         for a in ("positive", "negative", "neutral")}))
    assert len({(r["cik"], r["outcome"]) for r in panels}) == len(panels)
    assert not exclusions().intersection(r["cik"] for r in panels)
    write("coverage.csv", coverage)
    write("missing.csv", missing)
    write("changes.csv", attrition)
    write("sensitivity.csv", sensitivity)
    print(len(panels), "new grades,", len({r["cik"] for r in panels}), "issuers,",
          len({r["sic"] for r in panels}), "SICs")


if __name__ == "__main__":
    verify("final-results.sha256")
    if "--source-check" in sys.argv:
        roster_snapshot()
    evaluate()
