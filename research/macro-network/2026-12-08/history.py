"""Run directly for frozen results, or pass the SF Fed workbook and FRED ZIP to re-extract."""
import calendar
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "meeting-inputs.jsonl"
USMPD = "https://www.frbsf.org/wp-content/uploads/USMPD.xlsx"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS2,DGS10,DFEDTARU&cosd=2008-12-01&coed=2025-12-31"
TENORS = ("DGS2", "DGS10")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def anniversary(day, months):
    offset = day.month - 1 + months
    year, month = day.year + offset // 12, offset % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def quote(series, day, direction, offsets):
    for offset in offsets:
        quote_day = day + timedelta(days=direction * offset)
        if quote_day in series:
            return [str(quote_day), series[quote_day]]
    return [None, None]


def extract(workbook, archive):
    import openpyxl

    # FRED places the daily Treasury series and seven-day target into separate CSVs.
    series = defaultdict(dict)
    contents = {}
    with zipfile.ZipFile(archive) as source:
        for name in sorted(n for n in source.namelist() if n.endswith(".csv")):
            raw = source.read(name)
            contents[name] = digest(raw)
            for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
                day = date.fromisoformat(row.pop("observation_date"))
                for key, value in row.items():
                    if value not in ("", "."):
                        series[key][day] = float(value)
    assert set(series) == {"DFEDTARU", *TENORS}
    book = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    sheet = iter(book["Statements"].values)
    header = next(sheet)
    observations = []
    for values in sheet:
        raw = dict(zip(header, values))
        day = raw["Date"].date()
        if not 2000 <= day.year <= 2025:
            continue
        row = {"date": str(day), "unscheduled": raw["Unscheduled"]}
        for key in ("MP1", "UST2Y", "UST10Y", "SP500"):
            value = raw[key]
            row[key] = None if value is None else float(value)
            assert row[key] is None or math.isfinite(row[key])
        if not row["unscheduled"] and 2009 <= day.year <= 2024:
            target = series["DFEDTARU"]
            row["targetBefore"] = target.get(day - timedelta(days=1))
            row["targetAfter"] = target.get(day + timedelta(days=1))
            for key in TENORS:
                row[key] = {"before": quote(series[key], day, -1, range(1, 8))}
                for months in (3, 12):
                    row[key][str(months)] = quote(series[key], anniversary(day, months), 1, range(8))
        observations.append(row)
    book.close()
    assert len({r["date"] for r in observations}) == len(observations)
    text = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in observations)
    if SNAPSHOT.exists():
        assert SNAPSHOT.read_bytes() == text.encode(), "The extracted observations differ from the frozen sample."
    SNAPSHOT.write_text(text)
    provenance = {
        "retrievedUTCDate": "2026-12-08", "workbookRelease": "2026-10-30",
        "workbookURL": USMPD, "workbookSHA256": digest(workbook.read_bytes()), "FREDURL": FRED,
        "FREDMemberSHA256": contents, "meetingInputSHA256": digest(SNAPSHOT.read_bytes()),
        "units": "MP1, UST2Y and UST10Y in percentage points. SP500 percentage return. FRED target and yields in percent per year.",
    }
    (HERE / "history-sources.json").write_text(json.dumps(provenance, indent=2) + "\n")


def classify(value):
    if value is None:
        return "missing"
    return "up" if value > 0 else "down" if value < 0 else "flat"


def intraday(rows):
    groups = defaultdict(lambda: defaultdict(Counter))
    membership = Counter()
    for r in rows:
        if r["unscheduled"]:
            membership["unscheduled"] += 1
            continue
        surprise = r["MP1"]
        if surprise is None:
            membership["missingMP1"] += 1
            continue
        # Source floats can encode exactly one basis point with a binary roundoff.
        surprise_bp = round(100 * surprise, 8)
        if abs(surprise_bp) < 1:
            membership["belowThreshold"] += 1
            continue
        side = "positive surprise" if surprise_bp > 0 else "negative surprise"
        membership[side] += 1
        period = "2000–2014" if r["date"][:4] < "2015" else "2015–2025"
        for key in ("UST2Y", "UST10Y", "SP500"):
            for span in (period, "2000–2025"):
                groups[span + " " + side][key][classify(r[key])] += 1
    assert sum(membership.values()) == len(rows)
    return {"inventory": membership, "outcomes": groups}


def horizons(rows):
    groups = defaultdict(lambda: defaultdict(Counter))
    decisions = Counter()
    for r in rows:
        if "targetBefore" not in r:
            continue
        if r["targetBefore"] is None or r["targetAfter"] is None:
            decisions["missing"] += 1
            continue
        change = r["targetAfter"] - r["targetBefore"]
        decision = "hike" if change > 0 else "cut" if change < 0 else "hold"
        decisions[decision] += 1
        for key in TENORS:
            before = r[key]["before"][1]
            for month in ("3", "12"):
                after = r[key][month][1]
                outcome = classify(None if before is None or after is None else after - before)
                groups[decision][key + " " + month + " months"][outcome] += 1
    return {"decisionCounts": decisions, "outcomes": groups}


if __name__ == "__main__":
    if len(sys.argv) == 3:
        extract(Path(sys.argv[1]), Path(sys.argv[2]))
    elif len(sys.argv) != 1:
        sys.exit("Pass both the USMPD workbook and FRED ZIP, or neither to use the frozen meeting inputs.")
    manifest = json.loads((HERE / "history-sources.json").read_text())
    assert digest(SNAPSHOT.read_bytes()) == manifest["meetingInputSHA256"]
    meetings = [json.loads(line) for line in SNAPSHOT.read_text().splitlines()]
    results = {"intraday": intraday(meetings), "mediumTerm": horizons(meetings)}
    serialized = json.dumps(results, indent=2) + "\n"
    (HERE / "history-summary.json").write_text(serialized)
    print(serialized)
