"""Assess additional post-result checks under the same observation masks."""

from collections import defaultdict
from statistics import mean
from support import *
from estimates import hist, check, matrix


def challenge():
    source = hist()
    matched = read("matched_calibration.csv")
    regimes = read("regime.csv")
    quarter = {(r["year"], r["cik"]): r for r in read("quarter_match.csv")}
    fields = read("field_accuracy.csv")
    for h, collection in source.items():
        old = [x for x in collection if x["year"] <= "2018" and x["actual"]]
        current = [x for x in collection if x["year"] >= "2020"]
        known = [x for x in current if x["actual"]]
        correct = lambda x: int(x["reference"] == x["actual"])
        overall = mean(map(correct, old))
        for r in [v for v in matched if v["horizon"] == h]:
            d, z = r["dimension"], r["group"]
            earlier = defaultdict(list)
            for x in old:
                earlier[x[d]].append(correct(x))
            rates = {name: mean(v) for name, v in earlier.items()}
            shared = [
                x
                for x in known
                if x[d] in rates and z in ("all", x["year"], x["reference"])
            ]
            errors = defaultdict(list)
            for x in shared:
                errors[x[d]].append(rates[x[d]] - correct(x))
            check(
                r,
                n=len(shared),
                correct=sum(map(correct, shared)),
                brier=mean(v * v for m in errors.values() for v in m),
                ece=sum(abs(sum(v)) for v in errors.values()) / len(shared),
                constant_gap=abs(overall - mean(map(correct, shared))),
                same_sample_constant=mean((overall - correct(x)) ** 2 for x in shared),
            )
        for r in [v for v in regimes if v["horizon"] == h]:
            method, d, z = r["method"], r["axis"], r["value"]
            groups = defaultdict(list)
            for x in known:
                if x[method]:
                    groups[x[d] == z].append(int(x[method] == x["actual"]) - correct(x))
            a, b = groups[True], groups[False]
            check(
                r,
                n=len(a),
                rest=len(b),
                enough=int(len(a) >= 30),
                gain=mean(a),
                without=mean(b) if b else None,
            )
        for r in [v for v in fields if v["horizon"] == h]:

            def allowed(x):
                if r["screen"] == "all_fields":
                    return bool(x["verified"])
                return all(
                    not set(quarter[x["year"], i]["issues"].split()) - {"debt_conflict"}
                    for i in [x["cik"], *x["peers"].split()]
                )

            sample = [x for x in current if allowed(x) == bool(int(r["pass_check"]))]
            check(r, attempted=len(sample))
            matrix(r, [x for x in sample if x["actual"]], "third")
    print(
        len(matched),
        "matched calibration rows,",
        len(regimes),
        "regime and removal comparisons and",
        len(fields),
        "field-quality contrasts.",
    )


if __name__ == "__main__":
    challenge()
