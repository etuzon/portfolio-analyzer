"""Exploratory only. The earlier 10-K results were already known. No new observations."""

from collections import Counter
from itertools import groupby
from statistics import median

from study import HERE, MODELS, SALES, SALES_TAGS, db, intervals, members, read, rows, summarize


def values(r, year, end):
    common = set(SALES)
    amounts = []
    for y in (year, year - 1):
        part = [(t, v) for t, s, e, v in r["facts"] if (s, e) == (f"{y}-01-01", f"{y}-{end}")]
        revenues = {v for t, v in part if t in SALES_TAGS}
        if len(revenues) != 1 or min(revenues) <= 0:
            return None
        common.intersection_update(t for t, v in part)
        amounts.append(revenues.pop())
        if year == y:
            profits = {v for t, v in part if t == "NetIncomeLoss"}
            if len(profits) != 1:
                return None
            profit = profits.pop()
    return common, (*amounts, profit)


def extract(y, fiscal, quarter, original):
    if fiscal.get("end") != f"{y}-12-31":
        return "period"
    fy, q1 = values(fiscal, y, "12-31"), values(quarter, y, "03-31")
    if not fy or not q1 or not fy[0].intersection(q1[0]):
        return "amounts_or_concepts"
    _, (now, prior, profit) = fy
    _, (sales, base, earned) = q1
    before = {
        v
        for t, s, e, v in original["facts"]
        if t in SALES_TAGS and s == f"{y - 1}-01-01" and e == f"{y - 1}-12-31"
    }
    if before != {prior}:
        return "baseline_or_recast"
    for t, s, e, v in fiscal["facts"]:
        if (s, e) == (f"{y}-01-01", f"{y}-03-31") and (
            (t in SALES_TAGS and v != sales) or (t == "NetIncomeLoss" and v != earned)
        ):
            return "q1_recast"
        if (s, e) == (f"{y - 1}-01-01", f"{y - 1}-03-31") and t in SALES_TAGS and v != base:
            return "q1_comparison_recast"
    if now <= sales or prior <= base:
        return "residual_denominator"
    return dict(
        cik=fiscal["cik"],
        annual=fiscal["accession"],
        quarter=quarter["accession"],
        concepts=" ".join(sorted(fy[0] & q1[0])),
        fy_sales=now,
        fy_prior=prior,
        fy_net=profit,
        q1_sales=sales,
        q1_prior=base,
        q1_net=earned,
        remainder_sales=now - sales,
        remainder_prior=prior - base,
        remainder_net=profit - earned,
    )


def direction(group, period):
    def pair(r):
        current, prior, income = (r[period + "_" + s] for s in ("sales", "prior", "net"))
        return (current - prior) * 100 / prior, income * 100 / current

    values = [pair(r) for r in group]
    g, m = [values[0][i] - median(v[i] for v in values[1:]) for i in (0, 1)]
    return (
        "positive"
        if g > 1 + 1e-10 and m > 0.5 + 1e-10
        else "negative"
        if g < -1 - 1e-10 and m < -0.5 - 1e-10
        else "neutral"
    )


def run():
    db.HERE = HERE
    db.recorded("final", "final-results.sha256")
    forecasts = list(db.entries("predictions.csv"))
    quarters = {(r["year"], r["cik"]): r for r in read(HERE / "inputs.jsonl.gz") if r["quarter"] == 1}
    details = []
    accepted = {}
    for (cycle, origin), items in groupby(forecasts, lambda r: (r["cycle"], r["origin"])):
        base = HERE.parents[1] / ("cycle-" + cycle)
        calls = list(items)
        required = {(int(r["year"]), k) for r in calls for k in members(r)}
        grades = {(int(r["year"]), r["cik"]): r for r in rows(base / f"{origin}-grades.csv")}
        records = {}
        for part in ("baseline", "actual"):
            records[part] = {
                (r["year"], r["cik"]): r
                for r in read(base / f"{origin}-{part}.jsonl.gz")
                if (r["year"], r["cik"]) in required
            }
        for c in calls:
            y = int(c["year"])
            prior = grades[y, c["cik"]]
            d = dict(
                phase=c["phase"],
                cycle=cycle,
                year=y,
                cik=c["cik"],
                sic=c["sic"],
                peers=c["peers"],
                **{m: c[m] for m in MODELS},
                known_annual=prior["actual"],
                remainder="",
                reason="",
            )
            details.append(d)
            if not prior["actual"]:
                d["reason"] = "no_annual_grade"
                continue
            group = []
            for k in members(c):
                item = extract(y, records["actual"][y, k], quarters[y, k], records["baseline"][y, k])
                if isinstance(item, str):
                    d.update(reason=item, unavailable=k)
                    break
                group.append(item)
            else:
                if direction(group, "fy") != d["known_annual"]:
                    d["reason"] = "different_annual_label"
                    continue
                assert direction(group, "q1") == c["first_quarter"]
                d["remainder"] = direction(group, "remainder")
                for item in group:
                    accepted[y, item["cik"]] = dict(year=y, **item)
    db.write("transfer.csv", details)
    db.write("transfer-inputs.csv", list(accepted.values()))
    stats = []
    for phase in ("early", "final"):
        panel = [r for r in details if r["phase"] == phase]
        print(phase, Counter(r["reason"] or "included" for r in panel))
        for field in ("known_annual", "remainder"):
            cohort = [dict(r, actual=r[field]) for r in panel if r["remainder"]]
            for model in MODELS:
                stat = summarize(cohort, model)
                stats.append(
                    dict(phase=phase, measure=field, model=model, **stat, **intervals(cohort, model))
                )
            print(field, len(cohort), [s["hits"] for s in stats[-len(MODELS) :]])
    db.write("transfer-summary.csv", stats)


if __name__ == "__main__":
    run()
