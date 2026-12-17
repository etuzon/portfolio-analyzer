"""Reconcile forward quarter extracts and expose parent versus group sensitivity."""

from statistics import median

from checks import HERE, STUDY, D, close, raw, records, save
from quarterly import CASH, DEALS, DISPOSAL, INTEREST, label
from statements import SALES, unique
from verify_calls import PANELS, members


def inventory():
    # Compare both ways, including conflicting supporting concepts and duplicates.
    target = {}
    for sample in PANELS:
        for row in raw(STUDY / (sample + "-inputs.jsonl.gz")):
            for tag, start, end, value in row["facts"]:
                key = row["accession"], start, end, tag
                assert key not in target
                target[key] = value
    ledger = {}
    for acc, start, end, tag, v in unique(records(HERE / "open-facts.csv")):
        if (
            tag in SALES
            or (
                start[:4] == "2026"
                and tag in ("NetIncomeLoss", "OperatingIncomeLoss", CASH, INTEREST, DISPOSAL, *DEALS)
            )
            or (not start and end == "2026-09-30")
        ):
            ledger[acc, start or None, end, tag] = v
    assert target == ledger
    print(len(target), "forecast facts reconciled with original 10-Qs")


def adjusted():
    # Stress reported ProfitLoss where present. Keep the signed margin if absent.
    # This is deliberately partial and does not certify an all-consolidated alternative.
    data = {(r["cik"], r["start"], r["end"]): r for r in records(HERE / "open-amounts.csv")}
    for cohort in PANELS:
        for r in records(STUDY / (cohort + ".csv")):
            for period, start, end in [
                ("2", "2026-04-01", "2026-06-30"),
                ("3", "2026-07-01", "2026-09-30"),
                ("n", "2026-01-01", "2026-09-30"),
            ]:
                rows = [data[k, start, end] for k in members(r)]
                missing = [a["cik"] for a in rows if not a["ProfitLoss"]]
                diff = [a["cik"] for a in rows if a["ProfitLoss"] and a["ProfitLoss"] != a["NetIncomeLoss"]]

                def margin(a, test=False):
                    return (
                        100
                        * D(a["ProfitLoss"] if test and a["ProfitLoss"] else a["NetIncomeLoss"])
                        / D(a["sales_usd"])
                    )

                def gap(test=False, rows=rows):
                    return margin(rows[0], test) - median(margin(a, test) for a in rows[1:])

                before, after = gap(), gap(True)
                close(r["input_m" + period], before)
                g = D(r["input_g" + period])
                signal = label(g, before)
                if period == "2":
                    change = g
                if period == "3":
                    primary = label((3 * g - change) / 2, after)
                    assert label((3 * g - change) / 2, before) == r["accel"] and signal == r["third"]
                if period == "n":
                    assert signal == r["nine"]
                yield {
                    "cohort": cohort,
                    "cik": r["cik"],
                    "name": r["name"],
                    "start": start,
                    "end": end,
                    "no_total": " ".join(missing),
                    "different": " ".join(diff),
                    "registered_gap": before,
                    "test_gap": after,
                    "registered_basis_direction": signal,
                    "test_direction": label(g, after),
                    "registered_accel": r["accel"] if period == "3" else "",
                    "test_accel": primary if period == "3" else "",
                }


if __name__ == "__main__":
    inventory()
    values = list(adjusted())
    save("basis.csv", values)
    for period in ("04", "07", "01"):
        sample = [r for r in values if r["start"][5:7] == period]
        print(
            period,
            len(sample),
            sum(not r["no_total"] for r in sample),
            "with all totals",
            sum(bool(r["different"]) for r in sample),
            "groups affected",
            sum(r["test_direction"] != r["registered_basis_direction"] for r in sample),
            "direction changes",
            sum(r["test_accel"] != r["registered_accel"] for r in sample),
            "acceleration changes",
        )
