"""Extract next-quarter guidance and statement comparatives from dated 8-K exhibits."""

from datetime import datetime, timedelta
from decimal import Decimal
import re

from sources import CACHE, CIKS, LAST, ROOT, day, raw, read, save, words

PERIODS = ("first", "second", "third", "fourth")
PRELIMINARY = {"0000827054-24-000010", "0000827054-26-000002"}


def period(symbol, end):
    d = day(end)
    if symbol == "MCHP":
        return f"FY{d.year + (d.month > 3)}Q{(d.month // 3 - 2) % 4 + 1}"
    # onsemi's first three quarter ends can be a few days after a calendar quarter.
    nearest = d - timedelta(days=12)
    return f"{nearest.year}Q{nearest.month // 3}"


def usd(text, unit="million"):
    value = Decimal(text.replace(",", "")) * {"million": 10**6, "billion": 10**9}[unit.lower()]
    assert value > 0 and value == int(value)
    return int(value)


def guidance(symbol, text, stamp):
    if symbol == "MCHP":
        ((q, year, lower, unit, upper),) = re.findall(
            r"(\w+) Quarter Fiscal Year (\d{4}) Outlook: .{1,220}?Microchip Consolidated Guidance "
            r"Net Sales \$([\d.]+)( million)? to \$([\d.]+) billion", text, re.I,
        )
        lower, upper = usd(lower, unit.strip() or "billion"), usd(upper, "billion")
        year = "FY" + year
    elif symbol == "ON":
        ((q, year, lower, upper),) = re.findall(
            r"(\w+) QUARTER (\d{4}) OUTLOOK The following table.{1,160}?Total onsemi GAAP Special "
            r"Items.{1,50}? Revenue \$([\d,]+) to \$([\d,]+) million", text, re.I,
        )
        lower, upper = usd(lower), usd(upper)
    else:
        assert symbol == "TXN"
        ((q, lower, upper),) = re.findall(
            r"(\w+) quarter outlook is for revenue in the range of \$([\d.]+) billion to \$([\d.]+) billion",
            text, re.I,
        )
        year = stamp[:4]
        lower, upper = usd(lower, "billion"), usd(upper, "billion")
    assert 0 < lower < upper
    return f"{year}Q{PERIODS.index(q.lower()) + 1}", lower, upper


def statement(symbol, text):
    ((heading, amounts),) = re.findall(
        r"Consolidated Statements of (?:Income|Operations) (.{1,330}?) (?:Net sales|Revenue) "
        r"((?:\$ [\d,.]+ )+)", text, re.I,
    )
    assert "in millions" in heading.lower()
    values = [usd(n) for n in re.findall(r"\$ ([\d,.]+)", amounts)]
    if symbol == "ON":
        assert "quarter" in heading.lower()
        stamps = re.findall(r"\w+ \d+, \d{4}", heading)
        prior = 2  # Current, immediately preceding, year-ago quarter.
    else:
        (md,) = re.findall(r"Three Months Ended (\w+ \d+),", heading, re.I)
        stamps = [md + ", " + y for y in re.findall(r"\b20\d{2}\b", heading)]
        prior = 1
    assert len(stamps) == len(values)
    current, old = [(datetime.strptime(stamps[i], "%B %d, %Y").date().isoformat(), values[i])
                    for i in (0, prior)]
    assert 350 <= (day(current[0]) - day(old[0])).days <= 380
    return current, old


def extract(folder, settlement=False):
    if settlement and not (ROOT / "predictions.sha256").is_file():
        raise ValueError("Seal calls before extracting the last releases.")
    records = {r["accession"]: r for r in read(folder / "filings.csv")}
    exhibits = read(folder / "exhibits.csv")
    assert len(exhibits) == len(records) == 53
    results = []
    for ex in exhibits:
        row = records[ex["accession"]]
        stamp, symbol = row["filed"], row["symbol"]
        if (stamp > LAST) != settlement or row["accession"] in PRELIMINARY:
            continue
        assert row["event"] <= stamp and row["cik"] == f"{CIKS[symbol]:010d}"
        assert row["form"] == "8-K" and ex["confirmed_item"] == "2.02"
        assert ex["filed"] == stamp and ex["symbol"] == symbol
        cover, receipt = raw(CACHE, symbol + stamp + ".8k", row["cover"])
        assert ex["cover_sha256"] == receipt["sha256"] and ex["url"].split("/")[-1] in cover.decode()
        exhibit, receipt = raw(CACHE, symbol + stamp + ".ex", ex["url"])
        assert ex["sha256"] == receipt["sha256"]
        text = words(exhibit)
        d = day(stamp)
        pattern = rf"(?:{d:%B}|{d:%b}\.?|Sept\.?) 0?{d.day} *, {d.year}"
        assert re.search(pattern, text[:2800], re.I), (stamp, symbol)
        try:
            target, lo, hi = guidance(symbol, text, stamp) if not settlement else ("", "", "")
            (end, current), (prior_end, prior) = statement(symbol, text)
        except (ValueError, AssertionError) as exc:
            raise ValueError(f"Unverified statement {symbol} {stamp}") from exc
        results.append(dict(symbol=symbol, cik=row["cik"], released=stamp, accession=ex["accession"],
                            quarter_end=end, prior_end=prior_end, sales_usd=current, prior_usd=prior,
                            target=target, low_usd=lo, high_usd=hi))
    assert len(results) == (3 if settlement else 48)
    return results


if __name__ == "__main__":
    if (ROOT / "predictions.sha256").exists():
        raise SystemExit("Run study.py --sources to check the sealed calls.")
    save(ROOT / "inputs/releases.csv", extract(ROOT / "inputs"))
