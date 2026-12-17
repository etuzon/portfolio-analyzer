"""Post-lock attribution and reused horizons. No part of the primary decision."""

from collections import Counter

from model8 import SEVEN, METHODS, CHECKS, store, rows
from measure8 import contrast
from metrics import paired


def run():
    store.recorded("final", "final-results.sha256")
    summary, changes, cross, limits, coverage = [], [], [], [], []
    for phase in ("early", "final"):
        cases = list(store.entries(phase + "-grades.csv"))
        known = {(r["year"], r["cik"]): r for r in rows(SEVEN / (phase + "-grades.csv"))}
        for r in cases:
            old = known[r["year"], r["cik"]]
            assert all(
                r[k] == old[k]
                for k in ("peers", "v6", "third", "nine", "persistence", "asset_event")
            )
            r.update(q1=r["actual"], q2=old["next"], fy=old["annual"])
        info = next(r for r in rows(SEVEN / "coverage.csv") if r["phase"] == phase)
        assert int(info["predicted"]) == len(cases)
        for m in METHODS:
            coverage.append(
                dict(
                    phase=phase,
                    model=m,
                    attempts=info["attempts"],
                    complete=info["complete_calendar"],
                    annual_pool=info["annual_pool"],
                    comparable=info["valid_interim"],
                    fixed_peers=info["annual_peers_first"],
                    calls=sum(bool(r[m]) for r in cases),
                    grades=sum(bool(r[m] and r["q1"]) for r in cases),
                )
            )
        for sample in ("all", "matched"):
            for horizon in ("q1", "q2", "fy"):
                group = [
                    dict(r, actual=r[horizon])
                    for r in cases
                    if sample == "all" or all(r[h] for h in ("q1", "q2", "fy"))
                ]
                valid = [r for r in group if r["actual"]]
                for m in METHODS + CHECKS:
                    summary.append(
                        dict(
                            phase=phase, sample=sample, horizon=horizon, model=m, **paired(valid, m)
                        )
                    )
                for ref in ("v6", "third", "nine"):
                    limits.append(
                        dict(
                            phase=phase,
                            sample=sample,
                            horizon=horizon,
                            **contrast(group, "both", ref),
                        )
                    )
        for m in ("growth", "margin", "both", "third"):
            valid = [r for r in cases if r["actual"]]
            c = Counter((r["v6"], r[m], r["actual"]) for r in valid)
            for (old, new, actual), n in sorted(c.items()):
                changes.append(dict(phase=phase, model=m, v6=old, new=new, actual=actual, n=n))
        for sample in ("all", "no_target", "no_accession", "no_explicit", "no_aggregate"):
            subset = [
                r
                for r in cases
                if (
                    sample == "all"
                    or r[
                        {
                            "no_target": "target_seen",
                            "no_accession": "member_accession_seen",
                            "no_explicit": "clear",
                            "no_aggregate": "outside_aggregates",
                        }[sample]
                    ]
                    == ("0" if sample in ("no_target", "no_accession") else "1")
                )
            ]
            valid = [r for r in subset if r["actual"]]
            if valid:
                for m in METHODS:
                    cross.append(
                        dict(
                            phase=phase,
                            sample=sample,
                            model=m,
                            calls=len(subset),
                            **paired(valid, m),
                        )
                    )
    for name, table in [
        ("horizons", summary),
        ("horizon-contrasts", limits),
        ("switches", changes),
        ("exposure", cross),
        ("coverage", coverage),
    ]:
        store.write(name + ".csv", table)


if __name__ == "__main__":
    run()
