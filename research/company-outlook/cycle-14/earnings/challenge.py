"""After observing the main results. Try to explain or reverse the case findings."""

from datetime import date, datetime
from zoneinfo import ZoneInfo
import numpy as np
from study import save, index, issue, grade, METHODS


def verify_origins(years, families):
    # Removing every later vintage must leave the claims available as of each filing unchanged.
    calls = issue(years, families)
    cases = grade(years, calls)
    for row in calls:
        s, y = row["id"], row["origin"]
        keys = {k for k in years if k[0] == s and k[1] <= y}
        inputs = {
            k: {a: v for a, v in years[k].items() if not a.startswith("audit")}
            for k in keys
        }
        features = {k: families[k] for k in keys}
        assert issue(inputs, features)[-1] == row
    for k, r in years.items():
        if not r["filed"]:
            continue
        assert r["end"] == r["audit_end"] and r["end"] < r["filed"]
        assert r["filed"] >= r["accepted"][:10] > r["end"]
        local = datetime.fromisoformat(r["accepted"]).astimezone(
            ZoneInfo("America/New_York")
        )
        assert local.isoformat()[:19] <= r["filed"] + "T16:00:00"
        assert r["reported"] == r["audit_eps"]
        assert (
            date.fromisoformat(r["audit_end"]) - date.fromisoformat(r["audit_start"])
        ).days in (363, 364, 365, 370)
    pep = next(r for r in cases if (r["id"], r["origin"]) == ("PEP", 2022))
    assert [pep[k] for k in ("G", "A", "P", "R", "actual")] == [642, 679, 655, 838, 656]
    assert all(
        r["R"] == ""
        for r in cases
        if (r["id"] == "KO" and 2017 <= r["origin"] <= 2019)
        or (r["id"] == "KDP" and 2017 <= r["origin"] <= 2019)
    )
    assert not any(r["R"] != "" and r["R_gap"] for r in cases)
    print(
        "All 36 year-by-issuer calls unchanged after removing later vintages and all 10-K audit columns."
    )
    return cases


def analyze(cases, families):
    scale = []
    isolated = []
    for sample in ("main", "stress"):
        rows = [
            r
            for r in cases
            if r["sample"] == sample
            and r["actual"] != ""
            and all(r[k] != "" for k in METHODS)
        ]
        g = np.array([r["G"] for r in rows])
        assert np.all(g > 0)
        y = np.array([r["actual"] for r in rows])
        a = np.array([r["A"] for r in rows])
        for m in METHODS:
            error = abs(np.array([r[m] for r in rows]) - y)
            # Scale only by originally available GAAP EPS, never the realized EPS.
            scale.append(
                dict(
                    sample=sample,
                    method=m,
                    n=len(rows),
                    error_pct_of_baseline=round(100 * float(np.mean(error / g)), 4),
                )
            )
        # Every nonzero repeated family, in isolation, against issuer-adjusted carry.
        for key in sorted({k for group in families.values() for k in group}):
            offset = []
            for r in rows:
                s, o = r["id"], r["origin"]
                p = families[s, o - 1][key]
                c = families[s, o][key]
                offset.append(c if p * c > 0 else 0)
            if not any(offset):
                continue
            cand = a - np.array(offset)
            gain = abs(cand - y) - abs(a - y)
            isolated.append(
                dict(
                    sample=sample,
                    family=key,
                    n=len(rows),
                    changed=int(np.count_nonzero(offset)),
                    smaller=int(sum(gain < 0)),
                    larger=int(sum(gain > 0)),
                    same=int(sum(gain == 0)),
                    delta_mae=round(float(np.mean(gain)), 4),
                    largest_harm=max(gain),
                    largest_help=min(gain),
                )
            )
    save("isolated.csv", isolated)
    save("scaled.csv", scale)


if __name__ == "__main__":
    years, families = index()
    cases = verify_origins(years, families)
    analyze(cases, families)
