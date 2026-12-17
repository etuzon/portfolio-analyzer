"""Post hoc challenge of a three-year persistent advantage premise."""

from files14 import verify, save, read, PREV, lock
from factors import sign, amount, pos, level, Absent, require, median
from results import compare
from collections import Counter


def margins(a, b):
    level(a, b, "operating")
    return tuple(
        100 * amount(r, t + "operating") / pos(r, t + "sales")
        for r, t in ((a, ""), (b, ""), (b, "prev_"))
    )


def gap(x):
    return x[0] - median(x[1:])


def calculate():
    verify("qualityplan")
    data = {
        (int(r["year"]), r["cik"]): r for r in read("facts.csv") if r["period"] == "FY"
    }
    forecasts = []
    for r in read("peer_calls.csv"):
        if r["horizon"] != "future":
            continue
        y = int(r["year"])
        members = [r["cik"]] + r["peers"].split()
        try:
            triples = [margins(data[y - 1, c], data[y - 2, c]) for c in members]
            delta = [gap(t) for t in zip(*triples)]
            calls = [sign(t) for t in delta]
            recent = calls[0]
            signal = recent if len(set(calls)) == 1 else "flat"
            why = ""
        except Absent as exc:
            signal = recent = ""
            why = str(exc)
            delta = [""] * 3
        forecasts.append(
            dict(
                year=y,
                cik=r["cik"],
                sic=r["sic"],
                peers=r["peers"],
                signal=signal,
                latest=recent,
                flat="flat",
                gap1=delta[0],
                gap2=delta[1],
                gap3=delta[2],
                why=why,
            )
        )
    save("quality_calls.csv", forecasts)
    lock("qualitycalls", ["quality.py", "quality_calls.csv", "qualityplan.sha256"])


def test():
    verify("qualitycalls")
    allfy = {
        (int(r["year"]), r["cik"]): r
        for r in read(PREV / "amounts.csv")
        if r["period"] == "FY" and r["sample"] == "exposed"
    }
    labels = [
        {
            (r["year"], r["cik"]): r["actual"]
            for r in read(k + ".csv")
            if r["horizon"] == h
        }
        for k, h in [("own", "fy"), ("peer", "future")]
    ]
    cases = []
    for r in read("quality_calls.csv"):
        y, c = r["year"], r["cik"]
        try:
            vals = []
            for m in [c] + r["peers"].split():
                a = allfy[int(y) + 1, m]
                require(a["sales_tags"], "sales")
                vals.append(100 * amount(a, "operating") / pos(a, "sales"))
            d = gap(vals)
            out = sign(d)
            issue = ""
        except Absent as e:
            d = out = ""
            issue = str(e)
        cases.append(
            dict(
                r,
                actual_gap=d,
                relative=out,
                own=labels[0][y, c],
                joint=labels[1][y, c],
                issue=issue,
            )
        )
    save("quality.csv", cases)
    summary = []
    keys = ["relative", "own", "joint"]
    for k in keys:
        items = [dict(r, actual=r[k] if all(r[t] for t in keys) else "") for r in cases]
        for ref in ["latest", "flat"]:
            a, b = compare(items, "signal", ref, True)
            summary.append(dict(target=k, control=ref, **a))
            print(
                k,
                ref,
                len(b),
                a["hits"],
                a["base_hits"],
                a["balanced"],
                a["base_balanced"],
                a["severe"],
                a["base_severe"],
                a["cross_low"],
                a["cross_high"],
            )
    save("quality_stats.csv", summary)
    lock("quality", ["qualitycalls.sha256", "quality.csv", "quality_stats.csv"])


if __name__ == "__main__":
    calculate()
    test()
