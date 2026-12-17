"""Audit five FY2025 filings against forward baselines without grading or updating them."""

import csv
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from runpy import run_path
from statistics import median


HERE = Path(__file__).resolve().parent
# Reuse only the previous independent financial review's Decimal arithmetic and readers.
audit = run_path(str(HERE.parents[1] / "cycle-2" / "finance_check.py"))


def ratio(a, b):
    return a / b if b is not None and b > 0 else None


def verify():
    audit["seal"]("forward.sha256")
    raw = audit["records"]("forward-baseline.jsonl.gz")
    pred = {r["cik"]: r for r in audit["load"]("forward-predictions.csv")}
    assert len(pred) == 95
    vectors = {}
    for cik, call in pred.items():
        row = raw[2026, cik]
        assert row["accession"] == call["accession"]
        assert date.fromisoformat(row["filed"]).strftime("%d/%m/%Y") == call["filed"]
        assert date.fromisoformat(row["end"]).strftime("%d/%m/%Y") == call["fiscal"]
        vectors[cik] = audit["metrics"](row)[0]
    inspected = list(csv.DictReader((HERE / "filings.csv").read_text().splitlines()))
    fields = {
        "cfo": "NetCashProvidedByUsedInOperatingActivities",
        "capex_outflow": "PaymentsToAcquirePropertyPlantAndEquipment",
        "op_income": "OperatingIncomeLoss",
        "interest_expense": "InterestExpenseNonoperating",
        "current_debt": "LongTermDebtCurrent",
        "noncurrent_debt": "LongTermDebtNoncurrent",
    }
    altered = dict(vectors)
    checks = {}
    for note in inspected:
        cik = note["cik"]
        call = pred[cik]
        assert (note["accession"], note["period_end"], note["filed"]) == (
            call["accession"], call["fiscal"], call["filed"]
        )
        assert f'/{int(cik)}/{call["accession"].replace("-", "")}/' in note["source"]
        get, rev, _ = audit["from_usd"](raw[2026, cik])
        sales = D(note["usd_millions_sales"])
        assert rev[-1] == sales * 1_000_000
        amounts = {}
        for field, tag in fields.items():
            val = D(note[field]) if note[field] else None
            fact = get(tag, instant=field.endswith("_debt"))[-1]
            assert fact == (val * 1_000_000 if val is not None else None)
            amounts[field] = val
        fcf = amounts["cfo"] - abs(amounts["capex_outflow"])
        margin = 100 * fcf / sales
        assert margin == vectors[cik]["cash"]
        cover = ratio(amounts["op_income"], amounts["interest_expense"])
        assert cover == vectors[cik]["service"]
        current = amounts["current_debt"]
        debt = get("LongTermDebt", instant=True)[-1] / 1_000_000
        broad = None
        if note["convertible_notes_separate"]:
            broad = current + amounts["noncurrent_debt"] + D(note["convertible_notes_separate"])
            altered[cik] = dict(vectors[cik], leverage=-100 * broad / sales)
        scheduled = D(note["scheduled_2026"]) if note["scheduled_2026"] else None
        if note["symbol"] == "CWEN":
            assert debt - 70 + 2 == current + amounts["noncurrent_debt"]
            assert scheduled - 431 == current
            assert get("ProfitLoss")[-1] / 1_000_000 - (-400) == get("NetIncomeLoss")[-1] / 1_000_000 == 169
        if note["symbol"] == "SMP":
            assert scheduled + 30 == current
        checks[cik] = dict(
            symbol=note["symbol"], fcf_usd_mn=fcf, fcf_margin_pct=margin, debt_tag_usd_mn=debt,
            debt_sales_pct=100 * debt / sales, sensitivity_debt_usd_mn=broad,
            sensitivity_debt_sales_pct=100 * broad / sales if broad else None,
            operating_interest_x=cover, fcf_current_debt_x=ratio(fcf, current),
            fcf_scheduled_principal_x=ratio(fcf, scheduled),
        )
    changed = 0
    for cik, call in pred.items():
        peers = call["peers"].split()
        group = [cik, *peers]
        spreads = audit["spreads"]([vectors[key] for key in group])
        base, direction = audit["score"](spreads)
        assert (base, direction) == (D(call["score"]), call["v6"])
        confirm = audit["sign"](spreads["cash"], D("0"))
        assert call["cash"] == (direction if direction == confirm else "neutral")
        changed += call["cash"] != direction
        if cik in checks:
            alt = audit["score"](audit["spreads"]([altered[key] for key in group]))
            checks[cik].update(
                peer_fcf_median_pct=median(vectors[p]["cash"] for p in peers),
                fcf_spread_pp=spreads["cash"], score=base, v6=direction, cash=call["cash"],
                sensitivity_score=alt[0], sensitivity_v6=alt[1],
            )
    print(f"{len(pred)} original v6 and cash calls checked. {changed} disagreements. No grades.")
    with (HERE / "reconciliation.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=next(iter(checks.values())), lineterminator="\n")
        w.writeheader()
        for row in checks.values():
            w.writerow({k: round(v, 6) if isinstance(v, D) else v for k, v in row.items()})


if __name__ == "__main__":
    verify()
