"""Reconcile all two-value sales flags on the first forward panel, without changing any call."""

import csv
from datetime import date
from decimal import Decimal as D
from io import StringIO
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "cycle-2"
prior = run_path(str(OLD / "finance_check.py"))    # Decimal calculations, no service imports
MILLION = D(1_000_000)
GENERIC = "Revenues"
CONTRACT = "RevenueFromContractWithCustomerExcludingAssessedTax"
SALES = (GENERIC, CONTRACT, "SalesRevenueNet")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def output(name, rows):
    stream = StringIO()
    file = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    file.writeheader()
    file.writerows(rows)
    data = stream.getvalue().encode()
    path = HERE / name
    if path.exists():
        assert data == path.read_bytes(), f"Review changed {name}"
    else:
        path.write_bytes(data)


def compare(keys, vectors):
    d = prior["spreads"]([vectors[c] for c in keys])
    score, v6 = prior["score"](d)
    cash = v6 if prior["sign"](d["cash"], 0) == v6 else "neutral"
    return dict(score=score, v6=v6, cash=cash, persistence=prior["joint_direction"](d))


def main():
    prior["seal"]("forward.sha256")
    raw = prior["records"]("forward-baseline.jsonl.gz")
    calls = {r["cik"]: r for r in prior["load"]("forward-predictions.csv")}
    filings = {r["cik"]: r for r in read(HERE / "filings.csv")}
    flags = read(OLD.parent / "cycle-3" / "prior-ledger-sales.csv")
    conflicts = {x.split("/")[0] for r in flags for x in r["conflicting_sales"].split()}
    assert conflicts == filings.keys() and len(flags) == len(calls) == 95
    assert sum(bool(r["conflicting_sales"]) for r in flags) == 30
    assert D("3.856") + D("9.560") == D(filings["0001704715"]["statement_debt"])
    assert D("963.566") + D("79.951") == D("1047") - D("3.483") == D(filings["0001466593"]["statement_debt"])
    assert D("274.798") + D("0.127") == D(filings["0001012019"]["statement_debt"])
    assert D("3532") + D("54.7") == D(filings["0001309108"]["statement_debt"])
    assert D("3620.7") - D("33.9") - D(filings["0001309108"]["statement_debt"]) == D("0.1")
    assert D("454.3") - D("257.3") + D("62.2") + D("983.8") - D("464.4") - D("140.6") == D(638)
    variants = {mode: {} for mode in ("original", "total", "swap", "debt", "fuel")}
    notes = []
    for cik, call in calls.items():
        r = raw[2026, cik]
        assert r["end"] == "2025-12-31" and r["accession"] == call["accession"]
        m, sales, _ = prior["metrics"](r)
        for variant in variants.values():
            variant[cik] = m
        if cik not in filings:
            continue
        f = filings[cik]
        assert r["accession"].replace("-", "") in f["url"]
        assert date.fromisoformat(r["filed"]).strftime("%d/%m/%Y") == f["filed"]
        assert str(int(cik)) in f["url"]
        selected_scope = set()
        for year in ["2024", "2025"]:
            values = {tag: D(v) / MILLION for tag, a, b, v in r["facts"] if tag in SALES and
                      (a, b) == (year + "-01-01", year + "-12-31")}
            assert set(values) == {GENERIC, CONTRACT}
            assert set(values.values()) == {D(f["total_" + year]), D(f["other_scope_" + year])}
            selected_scope.add("total" if values[GENERIC] == D(f["total_" + year]) else "other_scope")
        scope, = selected_scope
        assert sales / MILLION == D(f[scope + "_2025"])
        get, rev, _ = prior["from_usd"](r)
        cfo = get("NetCashProvidedByUsedInOperatingActivities")
        capex = get("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
        assert rev[:2] == cfo[:2] == capex[:2]
        assert cfo[-1] / MILLION == D(f["operating_cash"]) and abs(capex[-1]) / MILLION == D(f["capex"])
        assert -m["leverage"] == 100 * (D(f["tag_debt"]) * MILLION) / sales
        # Discard only the selected concept in this copy to force the other amount in both years.
        swapped = dict(r, facts=[q for q in r["facts"] if q[0] != GENERIC])
        alt, new_sales, _ = prior["metrics"](swapped)
        assert new_sales != sales
        variants["swap"][cik] = alt
        if scope != "total":
            variants["total"][cik] = alt
        variants["debt"][cik] = dict(m, leverage=-100 * D(f["statement_debt"]) * MILLION / sales)
        if cik == "0001622536":
            fuel = D(108) * MILLION
            variants["fuel"][cik] = dict(m, cash=100 * (cfo[-1] - abs(capex[-1]) - fuel) / sales)
        notes.append(dict(cik=cik, name=f["name"], accession=r["accession"], v6_scope=scope,
                          v6_sales=sales / MILLION, alternative_sales=new_sales / MILLION,
                          v6_growth_pct=round(m["sales"], 5), alternative_growth_pct=round(alt["sales"], 5),
                          fcf=(cfo[-1] - abs(capex[-1])) / MILLION,
                          fcf_margin_pct=round(m["cash"], 5), fcf_including_nuclear_fuel_pct=(
                              round(variants["fuel"][cik]["cash"], 5) if cik == "0001622536" else ""),
                          debt_ratio_pct=round(-m["leverage"], 5),
                          other_debt_ratio_pct=round(-variants["debt"][cik]["leverage"], 5)))
    outputs = []
    for cik, call in calls.items():
        keys = [cik, *call["peers"].split()]
        original = compare(keys, variants["original"])
        assert all(str(v) == call[k] for k, v in original.items())
        if not conflicts.intersection(keys):
            continue
        row = dict(cik=cik, name=call["name"], peers=call["peers"], **original)
        for mode, vectors in variants.items():
            if mode == "original":
                continue
            result = compare(keys, vectors)
            row.update({mode + "_" + k: v for k, v in result.items()})
            if result["v6"] != original["v6"] or result["cash"] != original["cash"]:
                print(mode, call["name"], original, result)
        outputs.append(row)
    assert len(outputs) == 30
    for mode in ("total", "swap", "debt", "fuel"):
        print(mode, {k: sum(r[k] != r[mode + "_" + k] for r in outputs) for k in original})
    output("amounts.csv", notes)
    output("groups.csv", outputs)


if __name__ == "__main__":
    main()
