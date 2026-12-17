"""Rebuild the overlap and attrition tables without opening any outcomes."""

from collections import Counter
from statistics import median

from recruit import HERE, OPEN, STUDY, amounts, read_index, rows, store


def verify():
    old_sics = {
        r["sic"]
        for n in ("cycle-2/forward-predictions.csv", "cycle-3/prospective-predictions.csv")
        for r in rows(STUDY / n)
    }
    old_q1 = {r["sic"] for n in ("original", "screened") for r in rows(STUDY / f"cycle-8/q1-{n}.csv")}
    seen, sics, metrics, reasons = set(), set(), [], []
    for panel in ("core", "international", "extension"):
        path = HERE if panel == "core" else HERE / panel
        filings = {r["cik"]: r for r in rows(path / "filings.csv")}
        members = set(filings)
        assert not members.intersection(OPEN | seen)
        groups = list(rows(path / "roster.csv"))
        assert len(groups) * 3 == len(members)
        industry = {r["sic"] for r in groups}
        if panel == "extension":
            assert len(groups) == len(industry)
        for r in groups:
            keys = [r["cik"], *r["peers"].split()]
            assert all(filings[m]["target"] == keys[0] for m in keys)
            assert all(filings[m]["sic"] == r["sic"] == filings[m]["current_sic"] for m in keys)
            assert all(not filings[m]["events"] for m in keys)
            assert all(bool(filings[m]["gaps"]) == (panel == "extension") for m in keys)
            for label, field in [
                ("annual", "annual_accessions"),
                ("q2", "second_accessions"),
                ("q3", "interim_accessions"),
            ]:
                assert r[field].split() == [filings[m][label] for m in keys]
            if panel == "international":
                foreign = [m for m in keys if filings[m]["country"] != "US"]
                assert foreign
                for m in foreign:
                    address = read_index(m)[1]["addresses"]["business"]
                    assert (
                        address["isForeignLocation"]
                        or address["stateOrCountryDescription"] == "Bahamas"
                    )
        for filename, periods in (("second", ["second"]), ("inputs", ["third", "nine"])):
            evidence = list(store.read(path / f"{filename}.jsonl.gz"))
            assert len(evidence) == len(members) and {r["cik"] for r in evidence} == members
            assert all(isinstance(amounts(r, p), dict) for r in evidence for p in periods)
        counts = Counter(r["reason"] for r in rows(path / "attempts.csv"))
        assert counts["target"] == len(groups) and counts["peer"] == len(groups) * 2
        reasons.extend(
            {"panel": panel, "reason": reason, "count": n} for reason, n in sorted(counts.items())
        )
        ratios = [float(r["size_ratio"]) for r in groups]
        metrics.append(
            {
                "panel": panel,
                "groups": len(groups),
                "members": len(members),
                "industry_count": len(industry),
                "old_issuer_overlap": len(members & OPEN),
                "other_new_issuer_overlap": len(members & seen),
                "sics_in_old_annual": " ".join(sorted(industry & old_sics)),
                "sics_in_old_q1": " ".join(sorted(industry & old_q1)),
                "sics_in_preceding_new": " ".join(sorted(industry & sics)),
                "previous_exposure": sum(bool(r["history"]) for r in filings.values()),
                "previous_target_exposure": sum(
                    bool(r["history"]) and r["role"] == "target" for r in filings.values()
                ),
                "median_size_ratio": median(ratios),
                "max_size_ratio": max(ratios),
            }
        )
        seen.update(members)
        sics.update(industry)
    store.write("overlap.csv", metrics)
    store.write("attrition.csv", reasons)
    print(
        len(seen),
        "members",
        len(sics),
        "SICs",
        len(sics - old_q1),
        "new vs prior Q1",
        len(sics - old_sics),
        "new vs prior annual",
    )


if __name__ == "__main__":
    verify()
