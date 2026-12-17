"""Recheck gates, exposure bound and sample planning after the graded results were fixed."""

from collections import Counter
from math import ceil, sqrt
from statistics import NormalDist

from checks import STUDY, records
from metrics import links
from verify_calls import PANELS, members


def report():
    rows = [r for r in records(STUDY / "final-grades.csv") if r["sample"] == "final"]
    grades = [r for r in rows if r["actual"]]
    assert len(rows) == 1753 and len(grades) == 1293
    assert sum(bool(r["accel"]) for r in rows) == sum(bool(r["third"]) for r in rows) == len(rows)
    a, b = "accel", "third"

    def net(cases):
        return sum((r[a] == r["actual"]) - (r[b] == r["actual"]) for r in cases)

    for dim in ("year", "sic"):
        cells = {key: [r for r in grades if r[dim] == key] for key in {r[dim] for r in grades}}
        worse = [
            (k, len(c), net(c)) for k, c in sorted(cells.items()) if len(c) >= 30 and net(c) / len(c) < -0.05
        ]
        assert worse == ([("3674", 33, -2)] if dim == "sic" else [])
    assert len(set(links(grades))) == 120
    discordant = sum((r[a] == r["actual"]) != (r[b] == r["actual"]) for r in grades)
    assert discordant == 136 and net(grades) == -14
    p = discordant / len(grades)
    z = NormalDist().inv_cdf
    for d, n0 in ((0.03, 915), (0.05, 328)):
        n = ((z(0.975) * sqrt(p) + z(0.8) * sqrt(p - d * d)) / d) ** 2
        assert ceil(n) == n0
        print(d, n0, "independent pairs for planning at", p, "correctness discordance")
    missing = Counter(
        ("-" == r["outcome_accessions"].split()[0], "-" in r["outcome_accessions"].split()[1:])
        for r in rows
        if not r["actual"]
    )
    assert missing == {(True, True): 18, (True, False): 80, (False, True): 208, (False, False): 154}
    for sample in PANELS:
        panel = records(STUDY / (sample + ".csv"))
        m = sum(r[a] != r[b] for r in panel)
        print(sample, m, "decisions changed. Minimum exact two-sided p", min(1, 2 ** (1 - m)))
    reviewed = {r["cik"] for path in (STUDY / "recruit").rglob("submissions.csv") for r in records(path)}
    assert len(reviewed) == 1184
    clean = [r for r in rows if r["strict"] == "1" and set(members(r)).isdisjoint(reviewed)]
    assert {(r["year"], r["cik"]) for r in clean} == {
        (r["year"], r["cik"]) for r in records(STUDY / "recruitment-exposure.csv") if r["isolated"] == "1"
    }
    valid = [r for r in clean if r["actual"]]
    assert len(clean) == 12 and len(valid) == 7 and all(r[a] == r[b] for r in valid)
    assert sum(r["third"] == r["actual"] for r in valid) == 5
    print(len(clean), "no screening, graded", len(valid), "identical calls")


if __name__ == "__main__":
    report()
