"""POST HOC benchmark challenge. Never a change to a registered control."""

from itertools import product

from files13 import read, save, verify
from stats13 import HORIZONS, INDICATORS, compare, intervals


def main():
    verify("known")
    history = read("history.csv")
    directions = {
        "up": "down",
        "down": "up",
        "flat": "flat",
        "adverse": "other",
        "other": "adverse",
        "": "",
    }
    out = []
    for h, i in product(HORIZONS, INDICATORS):
        rows = [
            dict(r, reverse=directions[r["season"]])
            for r in history
            if r["horizon"] == h and r["indicator"] == i
        ]
        entry, _, rr, diff = compare(h, i, "reverse", rows)
        out.append(dict(entry, **intervals(rr, "reverse", diff)))
    save("reversal.csv", out)

    # All prior Q1 panels, including the three called forward.
    original = read("../cycle-12/prior_calls.csv")
    groups = {
        r["cik"]: r["panel"] for r in original if r["panel"].startswith(("Q1", "q1", "forward"))
    }
    assert len(groups) == 169
    for r in read("../cycle-12/forward/forecasts.csv"):
        if r["horizon"] == "Q1_2027":
            assert r["cik"] not in groups
            groups[r["cik"]] = r["panel"]
    years = {
        r["cik"]: r["panel"]
        for r in read("../cycle-12/forward/forecasts.csv")
        if r["horizon"] == "FY_2027"
    }
    observed = read("forward.csv")
    rows = []
    for r in observed:
        if r["horizon"] == "q1" and r["indicator"] == "operating":
            c = r["cik"]
            rows.append(
                dict(
                    cik=c,
                    cohort=r["cohort"],
                    sic=r["sic"],
                    q1=groups[c],
                    fy=years[c],
                    peers=r["peers"],
                    independent_increment=0,
                )
            )
    assert len(set(r["cik"] for r in rows)) == len(rows) == 181
    save("overlap.csv", rows)


if __name__ == "__main__":
    main()
