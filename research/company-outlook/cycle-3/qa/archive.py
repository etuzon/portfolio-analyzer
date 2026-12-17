"""Optional source-level audit. Read only public SEC archives obtained for F-011."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from hashlib import sha256

from checks import (
    DAY,
    PRIOR,
    ROOT,
    TEMP,
    records,
)

CACHE = TEMP / "f011-cycle3"
PHASES = ("early", "final")
TAGS = set(
    """Revenues SalesRevenueNet RevenueFromContractWithCustomerExcludingAssessedTax
GrossInvestmentIncomeOperating InvestmentIncomeNet NetIncomeLoss ProfitLoss
NetIncomeLossAvailableToCommonStockholdersBasic AssetsCurrent LiabilitiesCurrent
LongTermDebtCurrent LongTermDebtNoncurrent LongTermDebt OperatingIncomeLoss
InterestExpenseDebt InterestExpenseNonoperating PaymentsToAcquirePropertyPlantAndEquipment
PaymentsToAcquireProductiveAssets NetCashProvidedByUsedInOperatingActivities
NonoperatingIncomeExpense InterestIncomeExpenseNet NoninterestIncome""".split()
)


def read_panel(phase, stage):
    with gzip.open(ROOT / f"{phase}-{stage}.jsonl.gz") as f:
        return {(r["year"], r["cik"]): r for r in map(json.loads, f)}


def issuer(job):
    cik, checksum, rows = job
    file = CACHE / (cik + ".gz")
    if not file.exists():
        file = CACHE / "prospective" / file.name
    raw = gzip.decompress(file.read_bytes())
    assert sha256(raw).hexdigest() == checksum
    source = json.loads(raw)
    assert str(source["cik"]).zfill(10) == cik
    found = defaultdict(Counter)
    for tag, item in source.get("facts", {}).get("us-gaap", {}).items():
        if tag not in TAGS:
            continue
        for unit, values in item["units"].items():
            if unit.upper() != "USD":
                continue
            for r in values:
                if r["form"] == "10-K" and r["fp"] == "FY":
                    found[r["accn"], r["filed"]][tag, r.get("start"), r["end"], r["val"]] += 1
    for row in rows:
        if "accession" in row:
            assert Counter(map(tuple, row["facts"])) == found[row["accession"], row["filed"]], (
                cik,
                row["year"],
            )
    if any(r.get("known_next_period") is not None for r in rows):
        assert not any(r.get("known_next_period") for r in rows)
        for (filed, _), items in found.items():
            for tag, start, end, _ in items:
                if (
                    tag
                    in {
                        "Revenues",
                        "RevenueFromContractWithCustomerExcludingAssessedTax",
                        "SalesRevenueNet",
                        "InvestmentIncomeNet",
                        "GrossInvestmentIncomeOperating",
                        "NetIncomeLoss",
                        "ProfitLoss",
                        "NetIncomeLossAvailableToCommonStockholdersBasic",
                    }
                    and start
                    and 335 <= (DAY(end) - DAY(start)).days + 1 <= 395
                ):
                    assert not (
                        335 <= (DAY(end) - date(2025, 12, 31)).days <= 395 and end <= filed <= "2026-12-12"
                    )
    return len(rows)


def audit():
    files = {r["cik_or_quarter"]: r["sha256_raw_json_or_sub_txt"] for r in records(ROOT / "sources.csv")}
    old = set((PRIOR / "excluded-ciks.txt").read_text().split())
    second = {r["cik"] for p in (*PHASES, "forward") for r in records(PRIOR / f"{p}-attempts.csv")}
    assert len(old) == 132 and len(second) == 1467
    omit = old | second | {"0001397187", "0001467373", "0000898293", "0001559720", "0001108524"}
    eligible = defaultdict(dict)
    filings = defaultdict(list)
    for k, checksum in sorted(files.items()):
        if "q" not in k:
            continue
        folder = TEMP / "f011-cycle2" if k.endswith("q1") else CACHE
        raw = gzip.decompress((folder / (k + ".gz")).read_bytes())
        assert sha256(raw).hexdigest() == checksum
        for r in csv.DictReader(raw.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["form"] != "10-K" or r["fp"] != "FY" or not r["period"]:
                continue
            published, period = DAY(r["filed"]), DAY(r["period"])
            cik, sic = r["cik"].zfill(10), r["sic"]
            ref = (published, r["adsh"], period)
            filings[cik].append(ref)
            y = published.year + (published.month > 6)
            if r["countryba"] != "US" or r["nciks"] != "1" or r["afs"] not in ("1-LAF", "2-ACC"):
                continue
            if len(sic) != 4 or not sic.isdigit() or sic[0] in "69":
                continue
            if date(y - 1, 9, 1) <= period <= date(y, 3, 31):
                item = (*ref, sic, r["name"])
                eligible[y][cik] = min(eligible[y].get(cik, item), item)
    sampling = {int(r["year"]): r for r in records(ROOT / "sampling.csv")}
    selected = {}
    for y in (*sampling, 2026):
        groups = defaultdict(list)
        for cik, record in eligible[y].items():
            if cik not in omit:
                groups[record[3]].append(cik)
        for ids in groups.values():
            if len(ids) >= 3:
                for c in sorted(ids, key=lambda c: sha256(c.encode()).digest())[:40]:
                    selected[y, c] = eligible[y][c]
        count = sum(year == y for year, _ in selected)
        if y == 2026:
            assert {r["cik"]: r["sic"] for r in records(ROOT / "membership-2026.csv")} == {
                c: r[3] for (year, c), r in selected.items() if year == y
            }
            continue
        row = sampling[y]
        assert list(map(int, list(row.values())[1:])) == [
            len(eligible[y]),
            sum(map(len, groups.values())),
            sum(len(v) for v in groups.values() if len(v) >= 3),
            count,
        ]
    grouped = defaultdict(list)
    for phase in PHASES:
        baseline = read_panel(phase, "baseline")
        assert set(baseline) == {
            (y, c) for y, c in selected if y != 2026 and (y < 2021) == (phase == "early")
        }
        for key, r in baseline.items():
            assert selected[key] == (
                DAY(r["filed"]),
                r["accession"],
                DAY(r["roster_end"]),
                r["sic"],
                r["name"],
            )
            grouped[key[1]].append(r)
        for (y, c), r in read_panel(phase, "actual").items():
            assert r["baseline_end"] == baseline[y, c]["end"]
            origin = date(y, 6, 30)
            options = [
                f
                for f in filings[c]
                if origin < f[0] <= origin + timedelta(days=450)
                and 319 <= (f[2] - DAY(r["baseline_end"])).days <= 411
            ]
            if options:
                assert min(options) == (DAY(r["filed"]), r["accession"], DAY(r["roster_end"]))
            else:
                assert r["reason"] == "no_next_annual_by_deadline"
            grouped[c].append(r)
    print("Sampling, original filing identities and deadlines verified", len(grouped), flush=True)
    assert set(grouped) == {x for x in files if x.isdigit()}
    prospective = read_panel("prospective", "baseline")
    assert set(prospective) == {k for k, r in selected.items() if k[0] == 2026 and r[2] == date(2025, 12, 31)}
    for key, r in prospective.items():
        assert selected[key] == (DAY(r["filed"]), r["accession"], DAY(r["roster_end"]), r["sic"], r["name"])
        grouped[key[1]].append(r)
    files.update({r["cik"]: r["sha256_raw_json"] for r in records(ROOT / "additional-sources.csv")})
    assert set(grouped) == {x for x in files if x.isdigit()}
    with ProcessPoolExecutor(4) as pool:
        counts = pool.map(issuer, ((c, files[c], rows) for c, rows in grouped.items()), chunksize=8)
        print(sum(counts), "original SEC samples verified")


if __name__ == "__main__":
    audit()
