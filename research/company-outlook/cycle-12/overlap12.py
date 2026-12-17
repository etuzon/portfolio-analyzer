"""Support and dependence by identity and common exposures. No predictive outcomes."""

import json
import math
import sys

from checkpoint12 import OLD, D, read, write
from coverage12 import DIM, keyed

sys.path.insert(0, str(OLD.parent))
from independence11 import bound
from scipy.sparse import csr_matrix


def members(r):
    return [r["cik"], *r["peers"].split(), *r.get("alternate", "").split()]


def horizon(r):
    if r.get("horizon"):
        return r["horizon"]
    panel = r["panel"].lower()
    return (
        "FY_2026"
        if panel.startswith("annual")
        else "guidance"
        if panel.startswith("guidance")
        else "Q2_2027"
        if panel.startswith("q2")
        else "Q1_2027"
    )


def entity(k):
    return "0001276187" if k == "0001522727" else k


def gram(rows):
    # Number sharing at least one feature and sum of off-diagonal correlations.
    ids = sorted(set().union(*rows))
    if not ids:
        return 0, 0.0
    ix = {k: i for i, k in enumerate(ids)}
    vec = [(j, ix[k], 1 / math.sqrt(len(r))) for j, r in enumerate(rows) for k in r]
    a, b, w = zip(*vec)
    mat = csr_matrix((w, (a, b)), shape=(len(rows), len(ids)))
    paired = mat @ mat.T
    paired.setdiag(0)
    paired.eliminate_zeros()
    return paired.nnz // 2, float(paired.sum())


def points(label, rows, exposures, sic):
    ids = [set(members(r)) for r in rows]
    n = len(rows)
    info = bound(label, ids)
    info.update(
        targets=len(set(r["cik"] for r in rows)),
        industries=len(set(sic[r["cik"]] for r in rows)),
        periods=len(set(horizon(r) for r in rows)),
        max_ownership=bound(label, [{entity(k) for k in v} for v in ids])[
            "max_without_company_reuse"
        ],
    )
    fields = dict(
        target=[{r["cik"]} for r in rows],
        peers=[v - {r["cik"]} for r, v in zip(rows, ids)],
        company=ids,
        owner=[{entity(k) for k in v} for v in ids],
        industry=[{sic[r["cik"]]} for r in rows],
        period=[{horizon(r)} if horizon(r) != "guidance" else {r["panel"]} for r in rows],
        year=[
            {horizon(r).split("_")[-1] if horizon(r) != "guidance" else r["panel"]} for r in rows
        ],
        origin=[{"december_2026"} for _ in rows],
    )
    for dim in ["customers", "geo"]:
        fields[dim] = [set(x for k in v for x in exposures[k][dim].split()) for v in ids]
    info.update(pairs=n * (n - 1) // 2)
    sig = {}
    for field, v in fields.items():
        info[field + "_pairs"], sig[field] = gram(v)
        info[field + "_unknown"] = sum(not r for r in v)
    # Random effect shares on latent unit-variance contrasts. Non-overlap is no proof of independence.
    shares = {
        "owner": 0.18,
        "industry": 0.04,
        "period": 0.03,
        "year": 0.015,
        "customers": 0.01,
        "geo": 0.005,
        "origin": 0.005,
    }
    for scenario, mult in [("low", 0.25), ("medium", 1), ("high", 2)]:
        info["ess_" + scenario] = n * n / (n + mult * sum(shares[f] * sig[f] for f in shares))
    info["ess_owner_only"] = n * n / (n + 0.18 * sig["owner"])
    return info


def main():
    old = read(D / "prior_calls.csv")
    new = read(D / "forward/forecasts.csv")
    total = old + new
    exp = keyed("exposures.csv")
    companies = keyed("coverage.csv")
    sics = {k: v["sic"] or k for k, v in companies.items()}
    for r in total:
        if r["sic"]:
            sics[r["cik"]] = r["sic"]
    assert len({(r["cik"], horizon(r)) for r in total}) == len(total)
    samples = dict(
        old=old,
        new=new,
        combined=total,
        first_time=[r for r in new if r["cohort"] in ["new", "foreign"]],
    )
    for h in sorted(set(horizon(r) for r in new)):
        samples["new_" + h] = [r for r in new if horizon(r) == h]
    rows = [points(lbl, q, exp, sics) for lbl, q in samples.items()]
    write(D / "overlap.csv", rows)
    for r in rows:
        print(
            r["sample"],
            r["rows"],
            r["companies"],
            r["max_without_company_reuse"],
            r["max_ownership"],
            round(r["ess_medium"], 1),
        )
    pairs = {
        (r["target"], r["candidate"]): r
        for r in json.loads((D / "peers/review.json").read_text())["pairs"]
    }
    second = {(r["target"], r["candidate"]): r for r in read(D / "finance/second.csv")}
    compare = []
    for k, r in second.items():
        g = pairs[k]["grade"]
        compare.append(
            dict(
                target=k[0],
                candidate=k[1],
                first=g,
                second=r["grade"],
                exact=int(g == r["grade"]),
                binary=int((g in ("A", "B")) == (r["grade"] in ("A", "B"))),
            )
        )
    write(D / "reviewers.csv", compare)
    print("agreement", sum(x["exact"] for x in compare), sum(x["binary"] for x in compare))
    alerts = []
    for r in total:
        ids = [r["cik"], *r["peers"].split()]
        group = [companies[k] for k in ids]
        risk = {
            m: max(
                (x[m] for x in group), key=["checked", "unavailable", "review", "exceptional"].index
            )
            for m in DIM
        }
        pair = [pairs.get((ids[0], v)) for v in ids[1:]]
        if pair and all(pair):
            risk["peers"] = "review" if any(x["grade"] in ("X", "U") for x in pair) else "checked"
        status = next(
            (
                s
                for s in ("exceptional", "accounting", "insufficient")
                if any(x["status"] == s for x in group)
            ),
            "peers" if risk["peers"] == "review" else "limited",
        )
        alerts.append(
            dict(
                panel=r["panel"],
                cik=ids[0],
                horizon=horizon(r),
                members=" ".join(ids),
                status=status,
                bases=" ".join(sorted({x["basis"] for x in group})),
                **risk,
            )
        )
    write(D / "group_screen.csv", alerts)


if __name__ == "__main__":
    main()
