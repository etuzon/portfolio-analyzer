"""Post hoc QA challenge on matched observations without selecting a new model."""

from collections import defaultdict
from statistics import mean
from audit import rows


def compare(horizon, reverse):
    flip = {"up": "down", "flat": "flat", "down": "up"}
    years = defaultdict(list)
    issuers = defaultdict(list)
    for r in rows("history.csv"):
        if r["horizon"] != horizon or r["indicator"] != "operating":
            continue
        if not all(r[f] for f in ("call", "actual", "season")):
            continue
        reference = flip[r["season"]] if reverse else r["season"]
        d = int(r["call"] == r["actual"]) - int(reference == r["actual"])
        years[r["year"]].append(d)
        issuers[r["cik"]].append(d)
    wins = sum(sum(ds) > 0 for ds in issuers.values())
    losses = sum(sum(ds) < 0 for ds in issuers.values())
    yearly = [sum(ds) for _, ds in sorted(years.items())]
    print(
        "QA operating vs",
        "reversal" if reverse else "season",
        horizon,
        "annual net matches",
        yearly,
        "issuer wins, losses, ties",
        wins,
        losses,
        len(issuers) - wins - losses,
        "equal year average gain in pp",
        round(100 * mean(mean(ds) for ds in years.values()), 3),
    )
    if horizon == "q1" and reverse:
        assert (wins, losses) == (97, 96) and yearly == [-19, 1, -3, 7, 17, 2]
        assert sum(sum(ds) for key, ds in years.items() if key != "2024") == -12
    if horizon == "fy" and not reverse:
        assert max(yearly) == 0 and sum(yearly) == -20


if __name__ == "__main__":
    for h in ("q1", "fy"):
        for rev in (True, False):
            compare(h, rev)
