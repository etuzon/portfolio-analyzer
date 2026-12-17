"""Check after-grade industry context from the actual dated Fed tables."""

import re
import sys
from collections import defaultdict
from datetime import datetime
from gzip import decompress
from hashlib import sha256
from html import unescape

from checks import RUNTIME, STUDY, D, records, save
from metrics import stats
from verify_calls import DATA, members, original


def dated(source):
    # Locate the column by caption in the first industrial production table.
    d = datetime.strptime(source["date"], "%d/%m/%Y")
    year = int(source["origin"])
    assert d.year == year and (9, 30) < (d.month, d.day) < (12, 12)
    assert source["url"] == f"https://www.federalreserve.gov/releases/g17/{d:%Y%m%d}/"
    doc = decompress((RUNTIME / f"f011-cycle10/g17/{d:%Y%m%d}.gz").read_bytes())
    assert sha256(doc).hexdigest() == source["sha256"]
    text = unescape(doc.decode())
    assert d.strftime("%B %-d, %Y") in " ".join(re.sub("<[^>]*>", " ", text).split())
    table = next(
        x for x in re.findall("<table.*?</table>", text, re.IGNORECASE | re.DOTALL) if "Manufacturing" in x
    )
    lines = [
        " ".join(re.sub("<[^>]*>", " ", s).split())
        for s in re.findall("<tr[^>]*>(.*?)</tr>", table, re.DOTALL | re.IGNORECASE)
    ]
    assert lines[0].endswith("Percent change")
    assert lines[1].endswith(f"Sept. '{year - 2001} to Sept. '{year - 2000}")
    assert lines[2].endswith("Sept. [p]")
    for k in ("manufacturing", "mining", "utilities"):
        (line,) = [s for s in lines if s.lower().startswith(k + " ")]
        assert D(line.split()[-1]) == D(source[k]), (line, source[k])


def sector(sic):
    value = int(sic)
    if 2000 <= value < 4000:
        return "manufacturing"
    if 1000 <= value < 1500:
        return "mining"
    if value in (4911, 4922, 4923, 4924, 4931, 4932):
        return "utilities"


def panels():
    release = {r["origin"]: r for r in records(STUDY / "g17.csv")}
    assert set(release) == set(map(str, range(2020, 2026)))
    if "--sources" in sys.argv:
        for r in release.values():
            dated(r)
    country = {(str(y), k): d["country"] for (y, k), d in original(DATA)}
    grouped = defaultdict(list)
    for phase in ("final", "known"):
        for r in records(STUDY / (phase + "-grades.csv")):
            sample, year = r["sample"], r["year"]
            group = sector(r["sic"])
            if not group or year not in release or country[year, r["cik"]] != "US":
                continue
            assert datetime.strptime(release[year]["date"], "%d/%m/%Y") < datetime.strptime(
                r["as_of"], "%d/%m/%Y"
            )
            r["overseas"] = any(country[year, k] != "US" for k in members(r)[1:])
            sign = "falling" if D(release[year][group]) < 0 else "flat_or_rising"
            for key in (year, sign):
                grouped[sample, group, key].append(r)
    for row in records(STUDY / "industry-conditions.csv"):
        rows = grouped[row["sample"], row["sector"], row["origin_or_sign"]]
        assert len(rows) == int(row["issued"])
        stats([r for r in rows if r["actual"] and r["accel"] and r[row["model"]]], row["model"], row)
    for (sample, group, sign), rows in sorted(grouped.items()):
        if sample != "final" or sign.isdigit():
            continue
        scored = [r for r in rows if r["actual"]]

        def gain(r):
            return int(r["actual"] == r["accel"]) - int(r["actual"] == r["third"])

        net = sum(map(gain, scored))
        missing = sum(r["accel"] != r["third"] and not r["actual"] for r in rows)
        yield {
            "sector": group,
            "regime": sign,
            "years": " ".join(sorted({r["year"] for r in rows})),
            "total": len(rows),
            "outside_or_unknown": sum(r["overseas"] for r in rows),
            "graded": len(scored),
            "net": net,
            "missing_disagreements": missing,
            "worst_hits": net - missing,
            "best_hits": net + missing,
        }


if __name__ == "__main__":
    save("economy.csv", panels())
