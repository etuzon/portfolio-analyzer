"""Check coverage, changes, prior exposures and the separate, already known horizons."""

from collections import Counter
from itertools import product

from oracle import ALL, SEVEN, records, rows, series
from results8 import PRIMARY, paired, scores, verify


def run(phase):
    def block(name):
        return [r for r in rows(name) if r["phase"] == phase]

    original = series(records(SEVEN / (phase + "-grades.csv")))
    current = series(rows(phase + "-grades"))
    assert current.keys() == original.keys()
    for k, r in current.items():
        prior = original[k]
        for field in ("year", "cik", "sic", "batch", "peers", "v6", "third", "nine", "persistence"):
            assert prior[field] == r[field]
        r.update(fy=prior["annual"], q2=prior["next"], q1=r["actual"])
    full = list(current.values())
    ALL_HORIZONS = ("fy", "q1", "q2")
    same_panel = [r for r in full if all(r[h] for h in ALL_HORIZONS)]
    sample = {"all": full, "matched": same_panel}
    print(phase, "with all three results", len(same_panel))
    changes = block("switches")
    counts = Counter(
        (m, r["v6"], r[m], r["q1"])
        for r in full
        if r["q1"]
        for m in ("growth", "margin", "both", "third")
    )
    assert len(changes) == len(counts)
    for r in changes:
        assert counts.pop((r["model"], r["v6"], r["new"], r["actual"])) == int(r["n"])
    tests = [
        r for r in records(SEVEN / "attempts.csv") if (int(r["year"]) < 2020) == (phase == "early")
    ]
    pooled = [r for r in tests if not r["annual_reason"]]
    passes = {r["model"] for r in block("coverage")}
    assert passes == set(PRIMARY) and len(passes) == len(block("coverage"))
    for item in block("coverage"):
        m = item["model"]
        verify(
            item,
            {
                "attempts": len(tests),
                "complete": len(pooled) + sum(r["annual_reason"] == "under_three" for r in tests),
                "annual_pool": len(pooled),
                "comparable": sum(not r["interim"] for r in pooled),
                "fixed_peers": sum(r["annual_peers"] == r["peers"] for r in original.values()),
                "calls": sum(bool(r[m]) for r in full),
                "grades": sum(bool(r[m] and r["q1"]) for r in full),
            },
        )
    cuts = {
        "all": full,
        "no_target": [r for r in full if not int(r["target_seen"])],
        "no_accession": [r for r in full if not int(r["member_accession_seen"])],
        "no_explicit": [r for r in full if int(r["clear"])],
        "no_aggregate": [r for r in full if int(r["outside_aggregates"])],
    }
    wanted = {(s, m) for s, group in cuts.items() if any(r["q1"] for r in group) for m in PRIMARY}
    for item in block("exposure"):
        s, m = item["sample"], item["model"]
        wanted.remove((s, m))
        group = cuts[s]
        observed = [r for r in group if r["q1"]]
        verify(item, dict(calls=len(group), **scores(observed, m)))
    assert not wanted
    wanted = set(product(sample, ALL_HORIZONS, ALL))
    for item in block("horizons"):
        s, h, m = item["sample"], item["horizon"], item["model"]
        wanted.remove((s, h, m))
        observed = [dict(r, actual=r[h]) for r in sample[s] if r[h]]
        verify(item, scores(observed, m))
    assert not wanted
    wanted = set(product(sample, ALL_HORIZONS, ("v6", "third", "nine")))
    for item in block("horizon-contrasts"):
        s, h, ref = item["sample"], item["horizon"], item["reference"]
        wanted.remove((s, h, ref))
        cases = [dict(r, actual=r[h]) for r in sample[s]]
        assert item["model"] == "both"
        verify(item, paired(cases, "both", ref))
    assert not wanted
    print(
        phase,
        len(changes),
        "switch combinations,",
        len(block("horizons")),
        "classifications,",
        len(block("horizon-contrasts")),
        "contrasts,",
        len(block("exposure")),
        "exposure checks",
    )


if __name__ == "__main__":
    for phase in ("early", "final"):
        run(phase)
