"""Chronological issuer-disjoint stress without selection on outcome availability."""

from stats import *
from io import StringIO


def run():
    verify(Q / "reuse.sha256")
    candidates = [
        dict(cik=r["cik"], peers=r["peers"], year=r["year"])
        for r in read("peer_calls.csv")
        if r["horizon"] == "future"
    ]
    eligible = []
    used = set()
    for group in sorted(candidates, key=key):
        members = {group["cik"], *group["peers"].split()}
        if used.isdisjoint(members):
            used.update(members)
            eligible.append(group)
    assert len(used) == sum(1 + len(z["peers"].split()) for z in eligible)
    obs = {key(r): r for r in read("peer.csv") if r["horizon"] == "future"}
    cohort = [obs[key(r)] for r in eligible]
    assert all(r["peers"] == g["peers"] for r, g in zip(cohort, eligible))
    print(
        "Chronological no-reuse",
        len(cohort),
        "groups across",
        len(used),
        "identifiers. No conditioning on availability.",
    )
    comparisons = []
    for sample in ["as_tagged", "corroborated"]:
        g = [
            r
            for r in cohort
            if r["actual"] and (sample == "as_tagged" or r["strict"] == "1")
        ]
        n = len(cohort)
        for method in ["third", "nine", "persistence", "v6", "neutral"]:
            p = score(g, method)
            wins = sum(r["third"] == r["actual"] != r[method] for r in g)
            losses = sum(r["third"] != r["actual"] == r[method] for r in g)
            misses = sum(r["third"] != r[method] for r in cohort if r not in g)
            row = dict(
                sample=sample,
                method=method,
                issued=n,
                graded=len(g),
                q3_wins=wins,
                q3_losses=losses,
                unknown_differences=misses,
                q3_lower=(wins - losses - misses) / n,
                q3_upper=(wins - losses + misses) / n,
                **p,
            )
            comparisons.append(row)
            print(
                sample,
                method,
                len(g),
                p["hits"],
                p["severe"],
                round(p["balanced"], 4),
                wins,
                losses,
                misses,
            )
    for filename, data in [("first.csv", eligible), ("first_metrics.csv", comparisons)]:
        path = Q / filename
        buf = StringIO()
        w = csv.DictWriter(buf, list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)
        text = buf.getvalue()
        if path.exists():
            assert path.read_text() == text
        else:
            with path.open("x") as f:
                f.write(text)


if __name__ == "__main__":
    run()
