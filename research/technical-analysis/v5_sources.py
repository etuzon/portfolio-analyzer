"""Pinned public research snapshots. Download only via the explicit fetch command."""

import csv
import math
import sys
from bisect import bisect_left
from collections import defaultdict
from datetime import date, datetime
from hashlib import sha256
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from journal import DEFAULT, Problem, digest, write

LIBS = DEFAULT / "v5-libs"
if str(LIBS) not in sys.path:
    sys.path.append(str(LIBS))

VIX = "VIX_History.csv"
EARNINGS = "announcements.parquet"
URLS = {
    VIX: "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
    EARNINGS: "https://huggingface.co/datasets/ZipLime/earnings-calendar/resolve/"
    "dbd80c6b9cbb445d1c4ea2aec0524e412cfb727b/data/announcements/part-00000.parquet",
}
HASHES = {
    VIX: "22b5c71763c0b6041999d890933e04fa9b3765d39f158c2f6a7bcf3ade7d47ad",
    EARNINGS: "9701f7bf06ebbb5f49a45ef8da23d1f20f132b68804d7eab6aaa7252942bcf50",
}
# Multiple registrants in the source. Do not transfer predecessor or reused-symbol history.
ISSUERS = {
    "AXON": 1069183,
    "AVGO": 1730168,
    "MRVL": 1835632,
    "MRNA": 1682852,
    "GM": 1467858,
}
ET = ZoneInfo("America/New_York")
END = date(2026, 12, 18)
FIELDS = [
    "ticker",
    "ticker_confidence",
    "cik",
    "accession_number",
    "items",
    "form",
    "announced_at",
    "announced_date_et",
    "knowledge_date",
    "acceptance_source",
    "filed_date",
]


def verify(directory):
    for name, expected in HASHES.items():
        path = directory / name
        if directory.is_symlink() or path.is_symlink() or not path.is_file():
            raise Problem("missing_sources")
        if digest(path) != expected:
            raise Problem("input_changed")


def fetch(directory):
    """Recover just the two frozen public files. Never replace an existing snapshot."""
    if directory.is_symlink():
        raise Problem("integrity")
    directory.mkdir(mode=0o700, exist_ok=True)
    for name, url in URLS.items():
        path = directory / name
        if path.exists() or path.is_symlink():
            continue
        with urlopen(url, timeout=60) as response:
            data = response.read(24 * 1024 * 1024)
        if name == VIX:
            # Remove subsequently appended sessions. Reject any revision to the old history.
            end = data.index(b"\n", data.index(b"\n12/21/2026,") + 1)
            data = data[: end + 1]
        if sha256(data).hexdigest() != HASHES[name]:
            raise Problem("input_changed")
        write(path, data)
    verify(directory)


def accepted(row):
    symbol = row["ticker"]
    if (
        row["form"] != "8-K"
        or "2.02" not in (row["items"] or "").replace(" ", "").split(",")
        or row["ticker_confidence"] != "as_of"
        or row["acceptance_source"] != "filing_header"
        or (symbol in ISSUERS and int(row["cik"]) != ISSUERS[symbol])
    ):
        return None
    stamp, known = row["announced_at"], row["knowledge_date"]
    if (
        not stamp
        or not known
        or not stamp.tzinfo
        or not known.tzinfo
        or known < stamp
        or stamp.astimezone(ET).date() != row["announced_date_et"]
        or not row["filed_date"]
        or not row["accession_number"]
    ):
        raise Problem("integrity")
    return max(known.astimezone(ET).date(), row["filed_date"])


def releases(path, symbols):
    import pyarrow.parquet as pq

    rows = pq.read_table(
        path,
        columns=FIELDS,
        filters=[
            ("ticker", "in", sorted(symbols)),
            ("filed_date", ">=", date(2017, 1, 1)),
        ],
    )
    used, days, identifiers = {}, defaultdict(set), defaultdict(set)
    for row in rows.to_pylist():
        day = accepted(row)
        if not day:
            continue
        symbol = row["ticker"]
        key = row["cik"], row["accession_number"]
        if used.setdefault(key, (symbol, day)) != (symbol, day) or day > END:
            raise Problem("integrity")
        identifiers[symbol].add(row["cik"])
        if len(identifiers[symbol]) != 1:
            raise Problem("integrity")
        days[symbol].add(day)
    return {k: sorted(v) for k, v in days.items()}


def closes(path):
    result = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            day = datetime.strptime(row["DATE"], "%m/%d/%Y").date()
            close = float(row["CLOSE"])
            if day in result or not math.isfinite(close) or close <= 0:
                raise Problem("integrity")
            result[day] = close
    return result


def features(i, sessions, filings, prices):
    day = sessions[i]
    j = bisect_left(filings, day)
    age = (day - filings[j - 1]).days if j and day <= END else None
    last = prices.get(sessions[i - 1]) if i >= 1 else None
    earlier = prices.get(sessions[i - 6]) if i >= 6 else None
    return [
        age if age is not None and age <= 120 else None,
        last,
        last - earlier if last is not None and earlier is not None else None,
    ]


def augment(source, directory, samples):
    verify(directory)
    with source.open(encoding="utf-8-sig") as stream:
        sessions = sorted(
            {date.fromisoformat(row["Date"]) for row in csv.DictReader(stream)}
        )
    indices = {d.isoformat(): i for i, d in enumerate(sessions)}
    filings = releases(
        directory / EARNINGS, {r["ticker"] for rows in samples.values() for r in rows}
    )
    prices = closes(directory / VIX)
    for rows in samples.values():
        for row in rows:
            extra = features(
                indices[row["confirmation"]],
                sessions,
                filings.get(row["ticker"], []),
                prices,
            )
            row["x"] = row["x"][:4] + row["x"][13:15] + extra
