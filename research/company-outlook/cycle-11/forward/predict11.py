"""Only these original two peers define the eventual result. Other peers are inputs."""

from collections import Counter
from itertools import groupby
from statistics import median

from checkpoint11 import HERE, PRIOR, read, registry, save
from entries11 import direction, signal

METHODS = [
    "third",
    "nine",
    "persistence",
    "neutral",
    "accel",
    "normalized",
    "normalized_strict",
    "abstain",
    "peer_count",
    "capital",
    "combined",
]


# Targeted disclosures found after screening and before calculating calls.
# They do not affect predictions, inclusion or eligibility.
REVIEW = {
    "0000944809": "merger",  # Insmed / Sanofi
    "0001288469": "merger",  # Shoals / ARRAY
    "0000714256": "merger",  # Sanara / MiMedx
    "0001830043": "merger",  # Bumble / Ithaca
    "0001579091": "merger",  # Maplebear / DoorDash
    "0000946563": "alternate_scope",
    "0001046311": "reit",
    "0001447669": "revenue_basis",
}


def period(row, prefix=""):
    return {
        key: float(row[prefix + key]) if row[prefix + key] else None
        for key in ("sales", "prior_sales", "net_income", "profit_loss")
    }


def forecast(group):
    original = group[:3]
    key, low, high = original
    panel = key["panel"]
    quarter = panel[:2]
    assert quarter in {"Q1", "Q2"}
    assert all(m["panel"] == panel and m["sic"] == key["sic"] and m["gaps"] for m in group)
    assert [m["role"] for m in group] == ["target", "peer", "peer", "alternate"][: len(group)]
    base = [period(r) for r in original]
    third, g, m = signal(base)
    normalized, _, mc = signal(base, True)
    _, g2, _ = signal([period(r, "second_") for r in original])
    nine = signal([period(r, "nine_") for r in original])[0]
    persistent = signal([period(r, "fy_") for r in original])[0]
    missing = [r["cik"] for r in original if not r["profit_loss"]]
    all_peers = capital = combined = new_peers = None
    if len(group) == 4:
        all_peers = signal([period(r) for r in group])[0]
        if all(r["intensity"] for r in group):

            def distance(peer):
                return abs(float(peer["intensity"]) - float(key["intensity"])), peer["cik"]

            alternative = sorted(group[1:], key=distance)[:2]
            new_peers = " ".join(r["cik"] for r in alternative)
            changed = [period(r) for r in [key, *alternative]]
            capital = signal(changed)[0]
            combined = signal(changed, True)[0]
    return {
        "panel": panel,
        "cik": key["cik"],
        "name": key["name"],
        "peers": f"{low['cik']} {high['cik']}",
        "sic": key["sic"],
        "as_of": "13/12/2026",
        "deadline": "30/06/2027" if quarter == "Q1" else "30/09/2027",
        "status": "pending",
        "review": REVIEW.get(key["cik"], ""),
        "third": third,
        "nine": nine,
        "persistence": persistent,
        "neutral": "neutral",
        "accel": direction(g + 0.5 * (g - g2), m),
        "normalized": normalized,
        "normalized_strict": normalized if not missing else None,
        "abstain": third if third == nine else None,
        "size_ratio": float(high["fy_sales"]) / float(low["fy_sales"]),
        "historical_members": sum(bool(r["history"]) for r in original),
        "alternate": group[3]["cik"] if len(group) == 4 else None,
        "peer_count": all_peers,
        "capital_peers": new_peers,
        "capital": capital,
        "combined": combined,
        "missing_group_income": " ".join(missing),
        "growth_gap": g,
        "margin_gap": m,
        "adjusted_margin_gap": mc,
    }


def summarize(calls, members):
    prior_sic = {r["sic"] for n in ("original", "screened") for r in read(PRIOR / f"cycle-8/q1-{n}.csv")}
    prior_sic.update(
        r["sic"]
        for panel in ["forward", "forwardMix", "forwardExt"]
        for r in read(PRIOR / f"cycle-10/{panel}.csv")
    )
    earlier = {
        r["sic"]
        for path in ("cycle-2/forward-predictions.csv", "cycle-3/prospective-predictions.csv")
        for r in read(PRIOR / path)
    }
    print(
        "relative to old Q1 and annual",
        {r["sic"] for r in calls} - prior_sic,
        {r["sic"] for r in calls} - earlier,
    )
    for panel in sorted({r["panel"] for r in calls}):
        rows = [r for r in calls if r["panel"] == panel]
        ms = [r for r in members if r["panel"] == panel]
        sic = {r["sic"] for r in rows}
        changed = {s: sum(bool(r[s]) and r[s] != r["third"] for r in rows) for s in METHODS[1:]}
        available = {s: sum(bool(r[s]) for r in rows) for s in METHODS[1:]}
        ratios = [r["size_ratio"] for r in rows]
        yield dict(
            panel=panel,
            calls=len(rows),
            original_members=len(rows) * 3,
            alternate_members=len(ms) - len(rows) * 3,
            industries=len(sic),
            new_vs_prior_q1=" ".join(sorted(sic - prior_sic)),
            new_vs_annual=" ".join(sorted(sic - earlier)),
            median_ratio=median(ratios),
            maximum_ratio=max(ratios),
            previous_exposure=sum(r["historical_members"] for r in rows),
            targets_with_exposure=sum(bool(r["history"]) for r in ms if r["role"] == "target"),
            alternate_exposure=sum(bool(r["history"]) for r in ms if r["role"] == "alternate"),
            capital_changed_peers=sum(
                bool(r["capital_peers"]) and set(r["peers"].split()) != set(r["capital_peers"].split())
                for r in rows
            ),
            **{s + "_available": count for s, count in available.items()},
            **{s + "_changed": count for s, count in changed.items()},
        )


def issue():
    members = read(HERE / "members.csv")
    ids = {r["cik"] for r in members}
    assert ids.isdisjoint(registry()[1]) and len(ids) == len(members)
    calls = [forecast(list(group)) for _, group in groupby(members, key=lambda r: r["target"])]
    assert len(calls) == len({r["cik"] for r in calls})
    metrics = list(summarize(calls, members))
    print(Counter(r["panel"] for r in calls))
    print("disagreements", Counter(s for r in calls for s in METHODS if r[s] and r[s] != r["third"]))
    save(HERE / "forecasts.csv", calls)
    save(HERE / "overlap.csv", metrics)


if __name__ == "__main__":
    issue()
