"""Post-result falsification. No predictor, rule or historical grade changes."""

from files14 import read, save, verify, lock, PREV
from results import compare, groups, intervals, tabulate
from factors import D, sign
from statistics import mean
from scipy.optimize import milp, LinearConstraint
import numpy as np


def disjoint(rows):
    unique = sorted(set(tuple(sorted([r["cik"]] + r["peers"].split())) for r in rows))
    a = np.array([[int(c in g) for g in unique] for c in sorted(set().union(*unique))])
    result = milp(
        -np.ones(len(unique)),
        integrality=np.ones(len(unique)),
        constraints=LinearConstraint(a, 0, 1),
        options={"mip_rel_gap": 0},
    )
    assert result.success and result.mip_gap == 0 and max(a @ np.rint(result.x)) == 1
    return int(-round(result.fun))


def full():
    out = []
    sub = []
    data = read("peer.csv")
    for h in ["future", "q1", "year"]:
        rows = [r for r in data if r["horizon"] == h]
        samples = {"all": rows}
        if h == "future":
            samples.update(
                strict=[
                    dict(r, actual=r["actual"] if r["strict"] == "1" else "")
                    for r in rows
                ],
                old=[r for r in rows if r["previous_sample"] == "1"],
                extended=[r for r in rows if r["previous_sample"] == "0"],
            )
        for sample, rr in samples.items():
            n = disjoint([r for r in rr if r["actual"]])
            for k in ["persistence", "nine", "v6", "neutral"]:
                a = dict(horizon=h, sample=sample, control=k, disjoint=n)
                stats, known = compare(rr, "third", k, True)
                out.append(a | stats)
                sub.extend(a | g for g in groups(known, "third", k))
    save("q3.csv", out)
    save("q3_groups.csv", sub)


def losses():
    rows = read("own.csv")
    states = {
        (r["year"], r["cik"], r["horizon"]): r
        for r in read(PREV / "hindcasts.csv")
        if r["indicator"] == "operating"
    }
    fits = {(m["horizon"], m["method"]): m for m in read("models.csv")}
    results = []
    omit = []
    for k in ["finished", "wip", "raw", "inventory", "finished_net"]:
        for h in ["q1", "fy"]:
            eligible = [
                r for r in rows if r["horizon"] == h and r["est_" + k] and r["change"]
            ]
            for r in eligible:
                u = states[r["year"], r["cik"], h]
                r.update(
                    fit=r["est_" + k],
                    prior=u["season_change"],
                    quarter=u["change"],
                    nothing="0",
                    constant=fits[h, k]["constant"],
                )
            for ctrl in ["nothing", "constant", "quarter", "prior"]:
                pairs = [r for r in eligible if r[ctrl]]

                def errors(data, key):
                    return [float(abs(D(r[key]) - D(r["change"]))) for r in data]

                z = errors(pairs, "fit")
                b = errors(pairs, ctrl)
                diff = [y - x for x, y in zip(z, b)]
                grades = [
                    dict(r, fitclass=sign(D(r["fit"])), baseclass=sign(D(r[ctrl])))
                    for r in pairs
                ]
                a = tabulate(grades, "fitclass")
                ref = tabulate(grades, "baseclass")
                results.append(
                    dict(
                        horizon=h,
                        method=k,
                        control=ctrl,
                        n=len(pairs),
                        mae=mean(z),
                        base_mae=mean(b),
                        gain=mean(diff),
                        median=np.median(z),
                        base_median=np.median(b),
                        hits=a["hits"],
                        base_hits=ref["hits"],
                        opposite=a["severe"],
                        base_opposite=ref["severe"],
                        **intervals(pairs, False, diff),
                    )
                )
                for field in ["sic", "year", "cik"]:
                    for val in sorted(set(r[field] for r in pairs)):
                        vals = [d for d, r in zip(diff, pairs) if r[field] != val]
                        omit.append(
                            dict(
                                horizon=h,
                                method=k,
                                control=ctrl,
                                field=field,
                                omitted=val,
                                n=len(vals),
                                gain=mean(vals),
                            )
                        )
    save("loss.csv", results)
    save("omissions.csv", omit)


if __name__ == "__main__":
    verify("analysis")
    full()
    losses()
    lock(
        "checks",
        [
            "analysis.sha256",
            "checks.py",
            "q3.csv",
            "q3_groups.csv",
            "loss.csv",
            "omissions.csv",
        ],
    )
