"""Independent local checks of SEC selection, evidence extraction and snapshot recovery.

Run from the repository root using the project virtual environment and both public
SEC archives. No network, user data or stored application forecasts are required.
"""
import csv
import gzip
import io
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parents[2] / ".runtime"
ARCHIVE = RUNTIME / "f011-cycle2"
ORIGINAL = RUNTIME / "company-outlook-review-20261212"
ANCHORS = {
    "Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax",
    "GrossInvestmentIncomeOperating", "InvestmentIncomeNet", "NetIncomeLoss", "ProfitLoss",
    "NetIncomeLossAvailableToCommonStockholdersBasic",
}
TAGS = ANCHORS | {
    "AssetsCurrent", "LiabilitiesCurrent", "LongTermDebtCurrent", "LongTermDebtNoncurrent",
    "LongTermDebt", "OperatingIncomeLoss", "InterestExpenseDebt", "InterestExpenseNonoperating",
    "PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
    "NetCashProvidedByUsedInOperatingActivities", "NonoperatingIncomeExpense",
    "InterestIncomeExpenseNet", "NoninterestIncome",
}


def digest(data):
    return sha256(data).hexdigest()


def raw(key, checksum):
    payload = gzip.decompress((ARCHIVE / f"{key}.gz").read_bytes())
    assert digest(payload) == checksum, key
    return payload


def selected(checksums):
    """Rebuild 2012 industry eligibility first, without a current-listing restriction."""
    excluded = set()
    for path in ORIGINAL.glob("*.facts.gz"):
        with gzip.open(path) as f:
            excluded.add(str(json.load(f)["cik"]).zfill(10))
    assert len(excluded) == 132 and excluded == set((HERE / "excluded-ciks.txt").read_text().split())
    expected = defaultdict(dict)
    for year in range(2012, 2027):
        key = f"{year}q1"
        metadata = raw(key, checksums[key])
        if year == 2022:
            continue
        groups = defaultdict(dict)
        for r in csv.DictReader(io.StringIO(metadata.decode()), delimiter="\t", quoting=csv.QUOTE_NONE):
            sic, cik = r["sic"], r["cik"].zfill(10)
            if cik in excluded or len(sic) != 4 or not sic.isdigit() or sic[0] in "69":
                continue
            if (r["countryba"], r["form"], r["fp"], r["nciks"]) != ("US", "10-K", "FY", "1"):
                continue
            if r["afs"] not in ("1-LAF", "2-ACC") or r["period"] != f"{year - 1}1231":
                continue
            if not f"{year}0101" <= r["filed"] <= f"{year}0331":
                continue
            assert cik not in groups[sic]
            groups[sic][cik] = (sic, r["name"], r["adsh"], date.fromisoformat(r["filed"]).isoformat())
        if year == 2012:
            retained = sorted(groups, key=lambda s: (-len(groups[s]), s))[:50]
        for sic in retained:
            for cik in sorted(groups[sic], key=lambda k: digest(k.encode()))[:24]:
                assert year not in expected[cik]
                expected[cik][year] = groups[sic][cik]
    return expected


def audit_issuer(job):
    cik, checksum, roster, records = job
    issuer = json.loads(raw(cik, checksum))
    assert int(issuer["cik"]) == int(cik)
    facts = defaultdict(Counter)
    dates = defaultdict(set)
    gaap = issuer.get("facts", {}).get("us-gaap", {})
    for tag in TAGS:
        units = gaap.get(tag, {}).get("units", {})
        for item in units.get("USD", []) + units.get("usd", []):
            if (item.get("fp"), item.get("form")) != ("FY", "10-K"):
                continue
            filed, accn, end = item["filed"], item["accn"], item["end"]
            start = item.get("start")
            facts[filed, accn][tag, start, end, item["val"]] += 1
            if tag not in ANCHORS or not start or filed < end:
                continue
            finish = date.fromisoformat(end)
            if not 335 <= (finish - date.fromisoformat(start)).days + 1 <= 395:
                continue
            for y in (finish.year, finish.year - 1):
                deadline = date(y, 6, 30) + timedelta(days=450)
                if 335 <= (finish - date(y - 1, 12, 31)).days <= 395 and date.fromisoformat(filed) <= deadline:
                    dates[y].add((filed, end, accn))

    assert sorted(roster) == sorted(r["year"] for r in records if "sic" in r)
    for r in records:
        y = r["year"]
        if "sic" in r:
            assert roster[y] == (r["sic"], r["name"], r["accession"], r["filed"])
            assert r["end"] == f"{y - 1}-12-31"
        elif dates[y]:
            assert min(dates[y]) == (r["filed"], r["end"], r["accession"])
            assert r["filed"] > f"{y}-06-30"
        else:
            assert r.get("reason") == "no_next_annual_by_deadline" and not r.get("facts")
        if r.get("accession"):
            assert Counter(map(tuple, r["facts"])) == facts[r["filed"], r["accession"]], (y, cik)


def audit_panel():
    with (HERE / "sources.csv").open() as f:
        sources = list(csv.reader(f))[1:]
    with (ARCHIVE / "observations.csv").open() as f:
        assert sorted(sources) == sorted(csv.reader(f))
    checksums = {key: sha for key, _, _, sha in sources}
    roster = selected(checksums)
    records = defaultdict(list)
    for phase in ("early", "final", "forward"):
        with (HERE / f"{phase}-predictions.csv").open() as f:
            expected = {(int(r["year"]), c) for r in csv.DictReader(f) for c in [r["cik"], *r["peers"].split()]}
        for stage in (["baseline"] if phase == "forward" else ["baseline", "actual"]):
            with gzip.open(HERE / f"{phase}-{stage}.jsonl.gz") as f:
                for r in map(json.loads, f):
                    if stage == "actual":
                        expected.remove((r["year"], r["cik"]))
                    records[r["cik"]].append(r)
        assert not expected or phase == "forward"
    assert set(records) == set(roster) == {k for k in checksums if k.isdigit()}
    jobs = [(k, checksums[k], roster[k], records[k]) for k in roster]
    with ProcessPoolExecutor(4) as workers:
        list(workers.map(audit_issuer, jobs, chunksize=10))
    print(len(roster), "issuers,", sum(map(len, records.values())), "baseline and outcome records verified")


def fictitious(cik):
    original = dict(fp="FY", form="10-K", filed="2027-02-26", accn="qa-1")
    old = dict(original, start="2025-01-01", end="2025-12-31", val=1000)
    new = dict(original, start="2026-01-01", end="2026-12-31", val=1100)
    revision = dict(new, val=9999, filed="2027-02-27", form="10-K/A", accn="qa-2")
    tags = {"Revenues": {"units": {"USD": [old, new, revision]}},
            "NetIncomeLoss": {"units": {"USD": [dict(new, val=110)]}}}
    return json.dumps({"cik": int(cik), "facts": {"us-gaap": tags}}).encode()


def later_checks():
    """Inject synthetic responses at the download boundary. Only the temporary ledger is writable."""
    import followup
    from engine import main

    class Clock(datetime):
        day = 1

        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 3, cls.day, tzinfo=timezone.utc)

    def originals():
        return {p.name: digest(p.read_bytes()) for p in HERE.glob("forward*")}

    before = originals()
    calls = followup.frozen()
    missing = calls[0]["peers"].split()[0]
    ciks = {r["cik"] for r in calls}
    pending = {r["cik"] for r in calls if missing in [r["cik"], *r["peers"].split()]}

    def synthetic_fetch(keys, path):
        assert set(keys) == (ciks if Clock.day == 1 else {missing})
        observed = {}
        for cik in keys:
            data = fictitious(cik)
            if cik == missing and Clock.day == 1:
                data = json.dumps({"cik": int(cik), "facts": {}}).encode()
            (path / (cik + ".gz")).write_bytes(gzip.compress(data))
            observed[cik] = digest(data)
        return observed

    snapshots = {}
    with (TemporaryDirectory() as tmp, patch.object(followup, "HISTORY", Path(tmp)),
          patch.object(followup, "retrieve", synthetic_fetch), patch.object(main, "datetime", Clock),
          patch.object(followup, "datetime", Clock), redirect_stdout(io.StringIO())):
        for Clock.day in (1, 2, 3):
            followup.run(True)
            current, = set(Path(tmp).glob("*/grades.csv")) - snapshots.keys()
            snapshots[current] = current.read_bytes()
            with current.open() as f:
                grades = list(csv.DictReader(f))
            unresolved = pending if Clock.day == 1 else set()
            assert {r["cik"] for r in grades if r["status"].startswith("pending")} == unresolved
            assert all(r["actual"] == ("" if r["cik"] in unresolved else "neutral") for r in grades)
            recovered = followup.previously_observed()
            assert set(recovered) == (ciks - {missing} if Clock.day == 1 else ciks)
            assert all(r["accession"] == "qa-1" for r in recovered.values())
        try:
            followup.run(True)
        except FileExistsError:
            pass
        else:
            raise AssertionError("duplicate timestamp accepted")
        assert all(p.read_bytes() == content for p, content in snapshots.items())
    assert originals() == before
    print("Three synthetic refreshes preserved all prior files. Pending comparisons fell from", len(pending), "to zero.")


if __name__ == "__main__":
    audit_panel()
    later_checks()
