"""Score only previously exposed dates, after frozen input-only forecasts. No live readers."""

from collections import Counter

from files13 import lock, read, save, verify
from register13 import INDICATORS, amounts, attempts, build


def run():
    for lockfile in ("inputs", "protocol", "train", "forward", "hindcasts"):
        verify(lockfile)
    jobs = list(attempts("later"))
    book = amounts()
    known = build(book, jobs, "actual")
    predictions = {
        (r["year"], r["cik"], r["horizon"], r["indicator"]): r for r in read("hindcasts.csv")
    }
    out = []
    for (u, h), results in zip(jobs, known, strict=True):
        y = int(u["year"])
        c = u["cik"]
        assert y < 2026 and u["sample"] == "exposed" and (h == "q1" or y < 2025)
        src = book["exposed", c, "Q1" if h == "q1" else "FY", y + 1]
        for i in INDICATORS:
            pred = predictions.pop((str(y), c, h, i))
            a, change, reason, match = results[i]
            assert bool(a) != bool(reason)
            out.append(
                dict(
                    pred,
                    actual=a,
                    actual_change=change,
                    actual_reason=reason,
                    actual_source=src["url"],
                    actual_corroborated=match,
                )
            )
    assert not predictions
    save("history.csv", out)
    print("Frozen comparisons", len(out), Counter(r["actual"] or "absent" for r in out))
    lock("known", ["hindcasts.sha256", "forward.sha256", "score13.py", "history.csv"])


if __name__ == "__main__":
    run()
