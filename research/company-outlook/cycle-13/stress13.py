"""After reviewing history. No forecast or threshold optimized. Compare transparent error costs."""

from collections import Counter
from itertools import product

from change13 import INDICATORS
from files13 import read, save, verify
from grade13 import INVERSE
from register13 import HORIZONS, codes


def main():
    verify("known")
    rr = read("history.csv")
    selection = []
    penalties = []
    for h, k in product(HORIZONS, INDICATORS):
        q = [
            dict(r, reverse=INVERSE[r["season"]])
            for r in rr
            if r["horizon"] == h
            and r["indicator"] == k
            and r["call"]
            and r["season"]
            and r["actual"]
        ]
        if not q:
            continue
        for year in ["all", *sorted({s["year"] for s in q})]:
            sample = [r for r in q if year in ("all", r["year"])]
            head = dict(horizon=h, indicator=k, origin=year, n=len(sample))
            for cal in ("call", "season", "reverse", "mode", "combined", "flat"):
                if not all(r[cal] for r in sample):
                    continue
                tp = sum(r[cal] == r["actual"] for r in sample)
                severe = sum({r[cal], r["actual"]} == {"up", "down"} for r in sample)
                actual = Counter(r["actual"] for r in sample)
                proposed = Counter(r[cal] for r in sample)
                expected = sum(proposed[x] * actual[x] for x in codes(k)) / len(sample)
                err = len(sample) - tp
                penalties.append(
                    dict(
                        head,
                        method=cal,
                        hits=tp,
                        errors=err,
                        expected_shuffled_hits=expected,
                        opposite=severe if k != "deterioration" else "",
                        error_cost_2=err + severe if k != "deterioration" else "",
                        error_cost_3=err + 2 * severe if k != "deterioration" else "",
                    )
                )
            for method in ("season", "reverse", "combined"):
                kept = [r for r in sample if r["call"] == r[method]]
                withheld = [r for r in sample if r["call"] != r[method]]
                hits = sum(r["call"] == r["actual"] for r in kept)
                lost = Counter(r["call"] for r in withheld if r["call"] == r["actual"])
                avoided = len(withheld) - lost.total()
                severe = sum({r["call"], r["actual"]} == {"up", "down"} for r in withheld)
                selection.append(
                    dict(
                        head,
                        agree_with=method,
                        retained=len(kept),
                        hits=hits,
                        coverage_among_pairs=len(kept) / len(sample),
                        conditional_hit_rate=hits / len(kept) if kept else "",
                        correct_withheld=lost.total(),
                        errors_avoided=avoided,
                        opposites_avoided=severe if k != "deterioration" else "",
                        up_missed=lost["up"] if k != "deterioration" else "",
                        down_missed=lost["down"] if k != "deterioration" else "",
                        adverse_missed=lost["adverse"] if k == "deterioration" else "",
                        break_even=lost.total() / avoided if avoided else "",
                    )
                )
    save("abstentions.csv", selection)
    save("costs.csv", penalties)


if __name__ == "__main__":
    main()
