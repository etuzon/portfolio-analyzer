"""Exploratory after the final lock. Which part of the direction test changed?"""

from collections import Counter
from population import PHASES, store, HERE
from app.outlook_scoring import exceeds_tolerance
from metrics import summarize, intervals

store.HERE = HERE


def rule(row, demand, earnings):
    growth, margin = float(row[demand + "_growth"]), float(row[earnings + "_margin"])
    for sign, label in ((1, "positive"), (-1, "negative")):
        if exceeds_tolerance(sign * growth, 1) and exceeds_tolerance(sign * margin, 0.5):
            return label
    return "neutral"


def main():
    store.recorded("final", "final-results.sha256")
    summary, changes = [], []
    for phase in PHASES:
        data = list(store.entries(phase + "-grades.csv"))
        for row in data:
            for method in ("nine", "third"):
                assert rule(row, method, method) == row[method]
            row["recent_growth"] = rule(row, "third", "nine")
            row["recent_margin"] = rule(row, "nine", "third")
        for outcome in ("next", "annual", "fourth"):
            for scope in ("all", "same_groups", "no_explicit"):
                if scope == "no_explicit" and outcome != "next":
                    continue
                valid = [
                    dict(r, actual=r[outcome], v6=r["nine"])
                    for r in data
                    if r[outcome]
                    and (scope != "same_groups" or (r["next"] and r["annual"] and r["fourth"]))
                    and (scope != "no_explicit" or r["clear"] == "1")
                ]
                for method in ("nine", "recent_growth", "recent_margin", "third"):
                    summary.append(
                        dict(
                            phase=phase,
                            outcome=outcome,
                            scope=scope,
                            method=method,
                            **summarize(valid, method),
                            **intervals(valid, method),
                        )
                    )
                counts = Counter((r["nine"], r["third"], r["actual"]) for r in valid)
                for (nine, third, actual), n in sorted(counts.items()):
                    changes.append(
                        dict(
                            phase=phase,
                            outcome=outcome,
                            scope=scope,
                            nine=nine,
                            third=third,
                            actual=actual,
                            n=n,
                        )
                    )
    store.write("components.csv", summary)
    store.write("switches.csv", changes)


if __name__ == "__main__":
    main()
