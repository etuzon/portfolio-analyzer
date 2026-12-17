"""Read the first earnings statement for each quarter, preserving the final result for settlement."""
from datetime import datetime
from decimal import Decimal
import re

from sources import CACHE, CIKS, LAST, PRELIMINARY, ROOT, day, raw, read, save, words


def heading(symbol, text):
    """US dollars. The three guidance ranges are quoted in billions."""
    patterns = {
        "AMZN": r"(\w+) Quarter (\d{4}) Guidance • Net sales are expected to be between \$([\d.]+) billion and \$([\d.]+) billion",
        "EBAY": r"In billions.{1,100}?Q([1-4]) (\d{4}) Guidance.{0,40}?Revenue \$([\d.]+) - \$([\d.]+)",
        "META": r"We expect (\w+) quarter (\d{4}) total revenue to be in the range of \$([\d.]+)-([\d.]+) billion",
    }
    ((label, year, lower, upper),) = re.findall(patterns[symbol], text, re.I)
    quarter = int(label) if symbol == "EBAY" else ("first", "second", "third", "fourth").index(label.lower()) + 1
    lo, hi = (Decimal(value) * 10**9 for value in (lower, upper))
    assert 0 < lo <= hi and lo == int(lo) and hi == int(hi)
    return f"{year}Q{quarter}", int(lo), int(hi)


def sales(symbol, text):
    """The first two columns are in the opposite order in the Amazon releases."""
    fields = {"AMZN": "Total net sales", "EBAY": "Net revenues", "META": "Revenue"}
    pattern = (
        rf"Consolidated Statements? of (?:Income|Operations) (.{{1,330}}?) "
        rf"{fields[symbol]} (?:\$ )?([\d,]+) (?:\$ )?([\d,]+)"
    )
    ((header, first, second),) = re.findall(pattern, text, re.I)
    assert "in millions" in header.lower()
    (end,) = re.findall(r"Three Months Ended (\w+ \d+),", header, re.I)
    years = re.findall(r"\b20\d{2}\b", header)
    assert len(years) in (2, 4) and (len(years) == 2 or years[2:] == years[:2])
    def value(i, amount):
        stamp = datetime.strptime(f"{end}, {years[i]}", "%B %d, %Y").date()
        usd = int(amount.replace(",", "")) * 10**6
        assert usd > 0 and stamp.month in (3, 6, 9, 12)
        return stamp.isoformat(), usd
    pair = value(0, first), value(1, second)
    current, prior = pair[::-1] if symbol == "AMZN" else pair
    assert 350 <= (day(current[0]) - day(prior[0])).days <= 380
    return current, prior


def extract(folder, settlement=False):
    if settlement and not (ROOT / "predictions.sha256").is_file():
        raise ValueError("Seal the calls before extracting the last earnings statements.")
    records = {r["accession"]: r for r in read(folder / "filings.csv")}
    exhibits = read(folder / "exhibits.csv")
    assert len(exhibits) == len(records) == 52
    results = []
    for ex in exhibits:
        row = records[ex["accession"]]
        stamp, symbol = row["filed"], row["symbol"]
        if (stamp > LAST) != settlement:
            continue
        assert row["event"] <= stamp and row["cik"] == f"{CIKS[symbol]:010d}"
        assert row["form"] == "8-K" and ex["confirmed_item"] == "2.02"
        assert ex["filed"] == stamp and ex["symbol"] == symbol
        cover, receipt = raw(CACHE, symbol + stamp + ".8k", row["cover"])
        assert ex["cover_sha256"] == receipt["sha256"] and ex["url"].split("/")[-1] in cover.decode()
        exhibit, receipt = raw(CACHE, symbol + stamp + ".ex", ex["url"])
        assert ex["sha256"] == receipt["sha256"]
        if row["accession"] == PRELIMINARY:
            assert "higher end of the guidance" in words(cover)
            assert "workforce" in words(exhibit)
            continue
        text = words(exhibit)
        d = day(stamp)
        pattern = rf"(?:{d:%B}|{d:%b}\.?) 0?{d.day}, {d.year}"
        assert re.search(pattern, text[:2800], re.I), (stamp, symbol)
        try:
            target, lo, hi = heading(symbol, text) if not settlement else ("", "", "")
            (end, current), (prior_end, prior) = sales(symbol, text)
        except (ValueError, AssertionError) as exc:
            raise ValueError(f"Unverified statement {symbol} {stamp}") from exc
        results.append(dict(symbol=symbol, cik=row["cik"], released=stamp, accession=ex["accession"],
                            quarter_end=end, prior_end=prior_end, sales_usd=current, prior_usd=prior,
                            target=target, low_usd=lo, high_usd=hi))
    assert len(results) == (3 if settlement else 48)
    return results


if __name__ == "__main__":
    if (ROOT / "predictions.sha256").exists():
        raise SystemExit("Use study.py --sources to check sealed inputs.")
    save(ROOT / "inputs/releases.csv", extract(ROOT / "inputs"))
