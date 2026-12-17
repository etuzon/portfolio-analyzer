"""Additional input facts, only first filings already selected by Cycle 13."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as Q
from datetime import datetime, UTC

from files14 import save, verify
from screen import facts, jobs

STAGES = dict(
    raw="InventoryRawMaterials",
    wip="InventoryWorkInProcess",
    finished="InventoryFinishedGoods",
)
INSTANT = {
    **STAGES,
    **{k + "_net": v + "NetOfReserves" for k, v in STAGES.items()},
    "inventory": "InventoryNet",
    "gross_stock": "InventoryGross",
    "total": "Assets",
    "ppe": "PropertyPlantAndEquipmentNet",
    "money": "CashAndCashEquivalentsAtCarryingValue",
    "customer": "ContractWithCustomerLiabilityCurrent",
    "ar": "AccountsReceivableNetCurrent",
    "ap": "AccountsPayableCurrent",
}
FLOW = dict(
    gross="GrossProfit",
    overhead="SellingGeneralAndAdministrativeExpense",
    compensation="ShareBasedCompensation",
    restructuring="RestructuringCharges",
    purchases="PaymentsToAcquirePropertyPlantAndEquipment",
)


def collect(job):
    src, ledger = job
    tags = facts(src)
    index = defaultdict(set)
    for k, t in (INSTANT | FLOW).items():
        for p in tags.get(t, {}).get("units", {}).get("USD", []):
            n = p.get("val")
            if type(n) not in (int, Q) or not Q(n).is_finite():
                n = None
            index[
                k,
                p["accn"],
                p["form"],
                p["filed"],
                p.get("fp"),
                p.get("start", ""),
                p["end"],
            ].add(n)
    for a in ledger:
        if not a["problem"]:
            assert a["end"] < a["filed"] <= a["cut"]
            assert (
                a["end"]
                < datetime.fromisoformat(a["accepted"])
                .astimezone(UTC)
                .date()
                .isoformat()
                <= a["cut"]
            )
        for k in INSTANT | FLOW:
            start = (
                ""
                if k in INSTANT
                else a["year"]
                + (
                    "-07-01"
                    if a["period"] == "Q3" and k != "compensation"
                    else "-01-01"
                )
            )
            vs = (
                index[k, a["acc"], a["form"], a["filed"], a["period"], start, a["end"]]
                if not a["problem"]
                else set()
            )
            a[k] = (
                str(next(iter(vs)))
                if len(vs) == 1 and None not in vs
                else ("conflict" if vs else "")
            )
    return ledger


if __name__ == "__main__":
    verify("protocol")
    with ProcessPoolExecutor(4) as pool:
        data = [r for block in pool.map(collect, jobs(), chunksize=5) for r in block]
    save("facts.csv", data)
    print("First filing slots", len(data), sum(not r["problem"] for r in data))
