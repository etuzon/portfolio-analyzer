"""Sensitivity to input scope, class mix, coverage, repeated companies and market regimes."""

from collections import defaultdict
from statistics import mean

from checkpoint12 import D, read, write
from experiments12 import index
from overlap12 import bound
from stats12 import HORIZONS, conf, frac


def main():
    rows = read(D / "experiments.csv")
    q = index(D / "quarter_match.csv")
    outputs = []
    summ = []
    cal = []
    disjoint = []
    movement = []
    family = []
    for h in HORIZONS:
        earlier = [r for r in rows if r["horizon"] == h and r["year"] <= "2018" and r["actual"]]
        test = [r for r in rows if r["horizon"] == h and r["year"] >= "2020"]
        usable = [r for r in test if r["actual"]]
        for m in ["tier", "support", "evidence"]:

            def fit(value):
                v = [r["reference"] == r["actual"] for r in earlier if r[m] == value]
                return mean(v) if v else None

            rates = {v: fit(v) for v in {r[m] for r in usable}}
            constant = mean(r["reference"] == r["actual"] for r in earlier)
            shared = [r for r in usable if rates[r[m]] != None]
            for group in [
                "all",
                *sorted({r["year"] for r in shared}),
                *["positive", "negative", "neutral"],
            ]:
                data = [r for r in shared if group == "all" or group in (r["reference"], r["year"])]
                a = [int(r["reference"] == r["actual"]) for r in data]
                if not a:
                    continue
                levels = defaultdict(list)
                for r, x in zip(data, a):
                    levels[r[m]].append(x)
                cal.append(
                    dict(
                        horizon=h,
                        dimension=m,
                        group=group,
                        n=len(a),
                        correct=sum(a),
                        brier=mean((x - rates[r[m]]) ** 2 for r, x in zip(data, a)),
                        same_sample_constant=mean((x - constant) ** 2 for x in a),
                        ece=sum(len(xs) * abs(mean(xs) - rates[l]) for l, xs in levels.items())
                        / len(a),
                        constant_gap=abs(mean(a) - constant),
                    )
                )
        if h != "annual":
            for r in test:
                ids = [r["cik"], *r["peers"].split()]
                inside = [q[r["year"], i] for i in ids]
                approved = all(not (set(x["issues"].split()) - {"debt_conflict"}) for x in inside)
                outputs.append(
                    dict(
                        horizon=h,
                        year=r["year"],
                        cik=r["cik"],
                        actual=r["actual"],
                        call=r["third"],
                        all_fields=int(bool(r["verified"])),
                        amounts=int(approved),
                        issues=" ".join(sorted({e for x in inside for e in x["issues"].split()})),
                    )
                )
        for method in [
            "reference",
            "nine",
            "two_avg",
            "orders",
            "peer",
            "verified_group",
            "expert",
            "restricted",
        ]:
            pairs = [r for r in usable if r[method]]
            if not pairs:
                continue

            def all_ids(r):
                peers = (
                    r["text_peers"]
                    if method == "peer"
                    else r["proposed"]
                    if method == "expert"
                    else ""
                )
                return sorted(set([r["cik"], *r["peers"].split(), *peers.split()]))

            disjoint.append(bound(h + "_" + method, [all_ids(r) for r in pairs]))
            flips = []
            for r in pairs:
                old = next(
                    (
                        s
                        for s in pairs
                        if int(s["year"]) + 1 == int(r["year"]) and s["cik"] == r["cik"]
                    ),
                    None,
                )
                if not old:
                    continue

                def ids(x):
                    return set(
                        x[
                            "text_peers"
                            if method == "peer"
                            else "proposed"
                            if method == "expert"
                            else "peers"
                        ].split()
                    )

                a, b = ids(old), ids(r)
                flips.append((a != b, 1 - len(a & b) / len(a | b), old[method] != r[method]))
            movement.append(
                dict(
                    horizon=h,
                    method=method,
                    consecutive_graded=len(flips),
                    set_changes=sum(a for a, _, _ in flips),
                    mean_jaccard_distance=mean(x for _, x, _ in flips) if flips else None,
                    call_changes=sum(x for _, _, x in flips),
                )
            )
            # Omit entire SIC or calendar-origin blocks at a time. Include a minimum 30-pair reporting indicator.
            for split in ("year", "sic", "condition", "labor", "financing", "size"):
                for v in sorted({r[split] for r in pairs}):
                    this = [r for r in pairs if r[split] == v]
                    rest = [r for r in pairs if r[split] != v]

                    def gain(z):
                        return sum(
                            int(r[method] == r["actual"]) - int(r["reference"] == r["actual"])
                            for r in z
                        )

                    family.append(
                        dict(
                            horizon=h,
                            method=method,
                            axis=split,
                            value=v,
                            n=len(this),
                            enough=int(len(this) >= 30),
                            gain=gain(this) / len(this),
                            rest=len(rest),
                            without=frac(gain(rest), len(rest)),
                        )
                    )
    for h in ["fourth", "q1", "q2"]:
        base = [x for x in outputs if x["horizon"] == h]
        for dim in ["amounts", "all_fields"]:
            for val in [0, 1]:
                group = [r for r in base if r[dim] == val]
                summ.append(
                    dict(
                        horizon=h,
                        screen=dim,
                        pass_check=val,
                        attempted=len(group),
                        **conf((x["actual"], x["call"]) for x in group if x["actual"]),
                    )
                )
    for f, records in [
        ("field_coverage", outputs),
        ("field_accuracy", summ),
        ("matched_calibration", cal),
        ("no_reuse", disjoint),
        ("stability", movement),
        ("regime", family),
    ]:
        write(D / (f + ".csv"), records)
    print([(r["screen"], r["pass_check"], r["hits"], r["n"]) for r in summ if r["horizon"] == "q1"])


if __name__ == "__main__":
    main()
