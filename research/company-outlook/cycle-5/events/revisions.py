"""Pair the separate review of interim updates with unchanged initial calls."""

from sources import ROOT, day, read


def updates(calls, cases):
    origin = {c["accession"]: c for c in calls}
    disclosures = {r["accession"]: r for r in read(ROOT / "inputs/updates.csv")}
    reviewed = read(ROOT / "inputs/review.csv")
    assert len(disclosures) == len(reviewed) == len({r["accession"] for r in reviewed})
    outputs = []
    for r in reviewed:
        d = disclosures[r["accession"]]
        assert "7.01" in d["items"].split(",")
        if r["classification"] == "other":
            continue
        (case,) = (
            c for c in cases if c["symbol"] == d["symbol"] and c["end"] == r["target_period_end"]
        )
        issued, result, updated = map(day, (case["issued"], case["announced"], d["filed"]))
        assert issued < updated < result
        raw = float(origin[case["accession"]]["raw_m"])
        obs = dict(
            symbol=d["symbol"], issued=issued, update=updated, end=case["end"], announced=result,
            days_to_end=(day(case["end"]) - updated).days, days_to_result=(result - updated).days,
            initial_m=raw, actual_m=case["actual_m"], accession=r["accession"],
            classification=r["classification"], revised_m="", change_pct="", material="",
            original_ape_pct=abs(case["raw_error_pct"]), revised_ape_pct="", gain_pp="",
        )
        if r["classification"] == "range":
            low, high = float(r["new_low_m"]), float(r["new_high_m"])
            assert 0 < low < high
            rev = (low + high) / 2
            change_pct = (rev - raw) * 100 / raw
            err = 100 * abs(rev - case["actual_m"]) / case["actual_m"]
            obs.update(revised_m=rev, change_pct=change_pct, material=abs(change_pct) > 1,
                       revised_ape_pct=err, gain_pp=obs["original_ape_pct"] - err)
        outputs.append(obs)
    assert len({(r["symbol"], r["end"]) for r in outputs}) == len(outputs)
    return outputs
