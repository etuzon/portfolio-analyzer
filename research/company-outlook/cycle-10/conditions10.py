"""Descriptive after-grading check using the initial September G.17 releases."""

from html import unescape
from collections import defaultdict
from datetime import date, UTC, datetime
from hashlib import sha256
import re, gzip, sys
import httpx
from sources10 import SEVEN, store, RUNTIME, rows, save
from statistics10 import sets, summary

DATES = ["20201016", "20211018", "20221018", "20231017", "20241017", "20251203"]
SECTORS = ["manufacturing", "mining", "utilities"]


def observations(fetch):
    folder = RUNTIME / "f011-cycle10/g17"
    folder.mkdir(exist_ok=True)
    for d in DATES:
        day = date.fromisoformat(d)
        year = day.year
        assert day < date(year, 12, 12)
        url = "https://www.federalreserve.gov/releases/g17/" + d + "/"
        file = folder / (d + ".gz")
        if fetch and not file.exists():
            r = httpx.get(url, timeout=45, follow_redirects=True)
            r.raise_for_status()
            save(file, gzip.compress(r.content, mtime=0))
            save(file.with_suffix(".utc"), datetime.now(UTC).isoformat().encode())
        raw = gzip.decompress(file.read_bytes())
        text = unescape(raw.decode("utf-8"))

        def strip(t):
            return " ".join(re.sub(r"<[^>]*>", " ", t).split())

        assert day.strftime("%B %-d, %Y") in strip(text)
        fields = {}
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I):
            item = strip(tr)
            prefix = item.split(" ")[0].lower()
            if prefix not in SECTORS or prefix in fields:
                continue
            values = re.findall(r"(?<![\d])[-−]?(?:\d*)\.\d+", item)
            if len(values) != 13:
                continue
            assert item.endswith(values[-1]), item
            fields[prefix] = float(values[-1].replace("−", "-"))
        assert set(fields) == set(SECTORS), (d, fields)
        assert "Sept" in text
        yield dict(
            origin=year,
            date=day.strftime("%d/%m/%Y"),
            **fields,
            url=url,
            utc=file.with_suffix(".utc").read_text(),
            sha256=sha256(raw).hexdigest(),
        )


def sector(s):
    if 20 <= int(s[:2]) <= 39:
        return "manufacturing"
    if 10 <= int(s[:2]) <= 14:
        return "mining"
    if s in ("4911", "4922", "4923", "4924", "4931", "4932"):
        return "utilities"


def diagnostics(obs):
    lookup = {int(r["origin"]): r for r in obs}
    country = {
        (r["year"], r["cik"]): r["country"] for r in rows(SEVEN / "predictions.csv")
    }
    from sources10 import annual

    country.update({(str(r["year"]), r["cik"]): r["country"] for r in annual()})
    for sample, pool in sets().items():
        if sample not in ("final", "q3final", "known"):
            continue
        bins = defaultdict(list)
        for r in pool:
            sector_name = sector(r["sic"])
            y = int(r["year"])
            if (
                not sector_name
                or y not in lookup
                or country.get((r["year"], r["cik"])) != "US"
            ):
                continue
            x = float(lookup[y][sector_name])
            for group in [str(y), "falling" if x < 0 else "flat_or_rising"]:
                bins[sector_name, group].append(r)
        for (group, key), cases in sorted(bins.items()):
            for m in (
                "accel",
                "third",
                "industry",
                "nine",
                "neutral",
                "persistence",
                "v6",
                "growth",
                "margin",
                "both",
            ):
                valid = [r for r in cases if r["actual"] and r["accel"] and r[m]]
                yield dict(
                    sample=sample,
                    sector=group,
                    origin_or_sign=key,
                    issued=len(cases),
                    model=m,
                    **summary(valid, m),
                )


if __name__ == "__main__":
    store.recorded("final", "final-results.sha256")
    data = list(observations("--fetch" in sys.argv))
    print(data)
    store.write("g17.csv", data)
    store.write("industry-conditions.csv", diagnostics(data))
