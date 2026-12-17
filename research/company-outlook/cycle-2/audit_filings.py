"""Audit the first panel using archived SEC Company Facts and selected 10-K notes.

Run from repository root with ./.venv/bin/python research/company-outlook/cycle-2/audit_filings.py
No application imports, network calls, forecast scores or future labels used.
"""

import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

SOURCE = Path(".runtime/company-outlook-review-20261212")
HERE = Path(__file__).resolve().parent
DAY = date.fromisoformat
REVENUE = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "GrossInvestmentIncomeOperating",
    "InvestmentIncomeNet",
)
PROFIT = ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic")
OCF = "NetCashProvidedByUsedInOperatingActivities"
CAPEX = ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
DEBT = ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
DEBT_INCL_LEASES = "LongTermDebtAndCapitalLeaseObligations"
CONTINUING = OCF + "ContinuingOperations"
DISCONTINUED = "CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations"
OTHER_PP = "PaymentsToAcquireOtherPropertyPlantAndEquipment"
OTHER = (
    CONTINUING,
    DISCONTINUED,
    "PaymentsForCapitalImprovements",
    "PaymentsForFlightEquipment",
    "PaymentsToAcquireOtherProductiveAssets",
    OTHER_PP,
    "DebtLongtermAndShorttermCombinedAmount",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
)
INSTANT = {
    *DEBT,
    DEBT_INCL_LEASES,
    DEBT_INCL_LEASES + "Current",
    DEBT_INCL_LEASES + "IncludingCurrentMaturities",
    "DebtLongtermAndShorttermCombinedAmount",
}
FCF_RATIO = "free_cash_flow_margin_percent"
DEBT_RATIO = "debt_to_revenue_percent"

# Each handwritten expression is supported only for the specific accession
# linked in filing-audit.md. Values in USD millions. Do not infer any defaults.
CHECKS = {
    "0000002488-23-000047": ("debt", "0 + 2467", {DEBT[2]: 2467}),
    "0000002488-24-000012": ("debt", "751 + 1717", {DEBT[2]: 1717}),
    "0000935703-22-000020": ("debt", "3450 - 33", {DEBT[2]: 3417}),
    "0000935703-23-000016": ("debt", "3450 - 28.4", {DEBT[2]: 3421.6}),
    "0000059478-21-000083": ("capex", "6499.6 - 1387.9", {OCF: 6499.6, OTHER_PP: 1387.9}),
    "0000059478-23-000082": ("capex", "7084.4 - 1854.3", {OCF: 7084.4, OTHER_PP: 1854.3}),
    "0000059478-24-000065": ("capex", "4240.1 - 3447.6", {OCF: 4240.1, OTHER_PP: 3447.6}),
    "0000059478-25-000067": ("capex", "8817.9 - 5057.8", {OCF: 8817.9, OTHER_PP: 5057.8}),
    "0000766421-25-000009": (
        "capex",
        "1464 - 817 - 171 - 293",
        {
            OCF: 1464,
            "PaymentsForFlightEquipment": 817,
            "PaymentsToAcquireOtherProductiveAssets": 171,
            OTHER_PP: 293,
        },
    ),
    "0001628280-24-006850": ("ocf", "13006 + 0 - 3863", {CONTINUING: 13006, DISCONTINUED: 0, CAPEX[0]: 3863}),
    "0000100517-19-000009": ("ocf", "6181 - 4177", {CONTINUING: 6181, CAPEX[1]: 4177}),
}


def formatted(day):
    return DAY(day).strftime("%d/%m/%Y")


def table(name, rows):
    with (HERE / name).open("w", newline="") as output:
        writer = csv.DictWriter(output, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def collect(payload):
    """Annual, entity-level USD entries. Preserve accession, period and concept."""
    result = {}
    facts = payload["facts"]["us-gaap"]
    for tag in {*REVENUE, *PROFIT, OCF, *CAPEX, *INSTANT, *OTHER}:
        for r in facts.get(tag, {}).get("units", {}).get("USD", []):
            if r["fp"] != "FY" or r["form"] not in {"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"}:
                continue
            if r["filed"] < r["end"] or type(r["val"]) not in (int, float) or not math.isfinite(r["val"]):
                continue
            if tag in INSTANT:
                if r.get("start"):
                    continue
            elif not r.get("start") or not 335 <= (DAY(r["end"]) - DAY(r["start"])).days + 1 <= 395:
                continue
            result.setdefault(r["end"], {}).setdefault(tag, []).append(r)
    return result


def selected(data, tags, cutoff):
    choices = (
        (r["filed"], -priority, r["accn"], r)
        for priority, tag in enumerate(tags)
        for r in data.get(tag, ())
        if r["filed"] <= cutoff
    )
    result = max(choices, key=lambda x: x[:3], default=None)
    return result[-1] if result else None


def component_available(data, cutoff):
    def keys(tag):
        return {(r["filed"], r["accn"]) for r in data.get(tag, ()) if r["filed"] <= cutoff and r["val"] >= 0}

    return bool(keys(DEBT[0]) or keys(DEBT[1]) & keys(DEBT[2]))


def member(periods, end, cutoff):
    data = periods[end]
    revenue = selected(data, REVENUE, cutoff)
    income = selected(data, PROFIT, cutoff)
    anchor = revenue or income
    assert anchor is not None

    def flow(*tags):
        row = selected(data, tags, cutoff)
        return row["val"] if row and row["start"] == anchor["start"] else None

    previous = next(
        (
            p
            for p in sorted(periods, reverse=True)
            if p < end and selected(periods[p], REVENUE + PROFIT, cutoff)
        ),
        None,
    )
    comparable = False
    if previous and 335 <= (DAY(end) - DAY(previous)).days <= 395:
        prior = selected(periods[previous], REVENUE, cutoff)
        comparable = bool(
            prior and prior["val"] > 0 and flow(*PROFIT) is not None and revenue and revenue["val"] > 0
        )
    missing = set()
    if not revenue or revenue["val"] <= 0:
        missing.add("revenue")
    if not component_available(data, cutoff):
        missing.add("debt")
    if flow(OCF) is None:
        missing.add("ocf")
    if flow(*CAPEX) is None:
        missing.add("capex")
    alternatives = []
    for tag in sorted(INSTANT | set(OTHER)):
        if tag in DEBT:
            continue
        r = selected(data, (tag,), cutoff)
        if r and r.get("start") in (None, anchor["start"]):
            alternatives.append(tag)
    audit = None
    if anchor["accn"] in CHECKS:
        field, expression, tags = CHECKS[anchor["accn"]]
        assert missing == {field} and revenue["val"] > 0
        for tag, amount in tags.items():
            item = selected(data, (tag,), cutoff)
            assert item["accn"] == anchor["accn"] and item.get("start") in (None, anchor["start"])
            assert item["val"] == Decimal(str(amount)) * 1_000_000
        value = sum(Decimal(x) for x in expression.replace(" + ", " ").replace(" - ", " -").split())
        sales = Decimal(revenue["val"]) / 1_000_000
        audit = {
            "field": field,
            "result": "long term debt" if field == "debt" else "free cash flow",
            "arithmetic_usd_m": expression,
            "amount_usd_m": value,
            "revenue_usd_m": sales,
            "pct_revenue": round(100 * value / sales, 4),
        }
    return {
        "missing": missing,
        "available_for_peer": comparable,
        "accession": anchor["accn"],
        "filed": anchor["filed"],
        "alternatives": alternatives,
        "audit": audit,
    }


def main():
    assert hashlib.sha256((SOURCE / "primary/annual.csv").read_bytes()).hexdigest() == (
        "a7d01319334f2850d630515f8ee8cfcf3f701a4ddeaca77910b0da2b17642db9"
    )
    hashes = {
        s: digest
        for s, kind, url, stamp, digest in csv.reader(
            (SOURCE / "sources.tsv").read_text().splitlines(), delimiter="\t"
        )
        if kind == "facts"
    }
    all_rows = list(csv.DictReader((SOURCE / "primary/annual.csv").read_text().splitlines()))
    rows = [r for r in all_rows if r["status"] == "missing_metrics"]
    assert (len(all_rows), len(rows)) == (1320, 477)
    required = {(s, r["as_of"]) for r in rows for s in [r["symbol"], *r["candidates"].split()]}
    members = {}
    for symbol in sorted({s for s, _ in required}):
        payload = gzip.decompress((SOURCE / f"{symbol}.facts.gz").read_bytes())
        assert hashlib.sha256(payload).hexdigest() == hashes[symbol]
        obj = json.loads(payload)
        periods = collect(obj)
        for r in all_rows:
            cutoff = r["as_of"]
            if r["symbol"] == symbol and (symbol, cutoff) in required:
                end = r["fiscal"]
                members[symbol, cutoff] = dict(
                    cik=int(obj["cik"]), end=end, sic=r["sic"], **member(periods, end, cutoff)
                )

    attempts = []
    use_count = Counter()
    for r in rows:
        symbol, cutoff, end = r["symbol"], r["as_of"], r["fiscal"]
        cohort = [symbol]
        for s in r["candidates"].split():
            m = members[s, cutoff]
            if (
                m["available_for_peer"]
                and m["sic"] == r["sic"]
                and abs((DAY(m["end"]) - DAY(end)).days) <= 120
                and 0 <= (DAY(cutoff) - DAY(m["end"])).days <= 550
            ):
                cohort.append(s)
        assert len({members[s, cutoff]["cik"] for s in cohort}) == len(cohort) >= 3
        use_count.update((s, cutoff) for s in cohort)
        raw = {
            k: [s for s in cohort if k in members[s, cutoff]["missing"]]
            for k in ("revenue", "debt", "ocf", "capex")
        }
        metrics = set(r["missing"].split())
        assert bool(raw["revenue"] or raw["debt"]) == (DEBT_RATIO in metrics), (r, raw)
        assert bool(raw["revenue"] or raw["ocf"] or raw["capex"]) == (FCF_RATIO in metrics), (r, raw)
        attempts.append(
            dict(
                cutoff=formatted(cutoff),
                target=symbol,
                eligible_peers=" ".join(cohort[1:]),
                **{k: " ".join(v) for k, v in raw.items()},
                other_metrics=" ".join(sorted(metrics - {DEBT_RATIO, FCF_RATIO})),
            )
        )

    inputs = []
    reconciled = []
    for (symbol, cutoff), count in sorted(use_count.items()):
        m = members[symbol, cutoff]
        if m["missing"]:
            inputs.append(
                {
                    "cutoff": formatted(cutoff),
                    "issuer": symbol,
                    "cik": m["cik"],
                    "year_end": formatted(m["end"]),
                    "filed": formatted(m["filed"]),
                    "anchor_accession": m["accession"],
                    "cohorts": count,
                    "raw_gaps": " ".join(sorted(m["missing"])),
                    "other_tags": " ".join(m["alternatives"]),
                }
            )
        if m["audit"]:
            field = m["audit"]["field"]
            targets = [
                a["target"]
                for a in attempts
                if a["cutoff"] == formatted(cutoff)
                and a[field] == symbol
                and not a["other_metrics"]
                and not any(a[k] for k in {"debt", "ocf", "capex", "revenue"} - {field})
            ]
            reconciled.append(
                dict(
                    cutoff=formatted(cutoff),
                    issuer=symbol,
                    cik=m["cik"],
                    year_end=formatted(m["end"]),
                    filed=formatted(m["filed"]),
                    accession=m["accession"],
                    **m["audit"],
                    newly_complete_inputs=len(targets),
                    targets=" ".join(targets),
                )
            )
    assert {row["accession"] for row in reconciled} == CHECKS.keys()
    assert sum(row["newly_complete_inputs"] for row in reconciled) == 39
    table("missing-cohorts.csv", attempts)
    table("input-gaps.csv", inputs)
    table("reconciliations.csv", reconciled)
    print("Unique inputs in incomplete cohorts", len(use_count), "with raw gaps", len(inputs))
    for k in ("revenue", "debt", "ocf", "capex"):
        print(
            k,
            "raw gaps",
            sum(k in m["raw_gaps"].split() for m in inputs),
            "cohorts",
            sum(bool(a[k]) for a in attempts),
        )
    print(
        "Combinations",
        Counter(" ".join(k for k in ("revenue", "debt", "ocf", "capex") if a[k]) for a in attempts),
    )
    print(
        "Only ratios missing",
        Counter(r["missing"] for r in rows if set(r["missing"].split()) <= {DEBT_RATIO, FCF_RATIO}),
    )
    for ratio, keys in ((DEBT_RATIO, ("revenue", "debt")), (FCF_RATIO, ("revenue", "ocf", "capex"))):
        causes = [set(" ".join(a[k] for k in keys).split()) for a in attempts]
        print(
            ratio,
            "missing",
            sum(bool(c) for c in causes),
            "peers only",
            sum(bool(c) and a["target"] not in c for a, c in zip(attempts, causes)),
        )
    print("Missing both ratios", sum({DEBT_RATIO, FCF_RATIO} <= set(r["missing"].split()) for r in rows))
    print(
        "Sole raw gap",
        Counter(
            k
            for a in attempts
            if not a["other_metrics"]
            for k in ("debt", "ocf", "capex")
            if len(a[k].split()) == 1 and not any(a[j] for j in {"revenue", "debt", "ocf", "capex"} - {k})
        ),
    )
    print("Manually reconciled", sum(row["newly_complete_inputs"] for row in reconciled))


if __name__ == "__main__":
    main()
