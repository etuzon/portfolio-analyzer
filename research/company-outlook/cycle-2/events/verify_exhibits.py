"""Optional online verification of the 16 hand-read 8-K releases against EDGAR."""
import csv
import hashlib
import html
import re
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx


def verify(row):
    url = row["exhibit"]
    assert re.fullmatch(r"https://www.sec.gov/Archives/edgar/data/(2488|1045810)/\d{18}/\w+\.htm", url)
    time.sleep(1)
    response = httpx.get(url, headers={"User-Agent": "AccountsManager-Research/1.0"}, timeout=40)
    response.raise_for_status()
    assert hashlib.sha256(response.content).hexdigest() == row["sha256"], url
    words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", response.content.decode())).split())
    day = date.fromisoformat(row["released"])
    dateline = rf"(?:{day:%B}|{day:%b}\.?) {day.day}, {day.year}"
    assert re.search(dateline, words[:1500], flags=re.I), url
    amount = re.search(r"(?:Net revenue|Revenue) \$ ([\d,]+) \$", words)
    assert amount and int(amount[1].replace(",", "")) == int(row["revenue_m"]), url
    if row["next_mid_m"]:
        guidance = re.search(
            r"(?:expects revenue to be approximately|Revenue is expected to be) \$([\d.]+) billion, "
            r"plus or minus \$?(\d+) (million|percent)", words,
        )
        assert guidance and Decimal(guidance[1]) * 1000 == int(row["next_mid_m"]), url
        assert guidance[2] == row["half_width"] and guidance[3] == {"USDm": "million", "pct": "percent"}[row["unit"]], url
    print(row["symbol"], row["quarter"], "verified")


if __name__ == "__main__":
    with (Path(__file__).resolve().parent / "inputs/releases.csv").open() as file:
        for release in csv.DictReader(file):
            verify(release)
