"""Offline submission metadata only. Never read a reserve filing, grade or outcome."""
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
from planning import HERE, keep

RECEIPTS = HERE.parents[2] / ".runtime"


def records(name):
    with (HERE.parent / name).open(encoding="utf-8-sig", newline="") as raw:
        yield from csv.DictReader(raw)


def exclusions():
    first = set((HERE.parent / "cycle-11/excluded.txt").read_text().split())
    for frame in ("quarter", "blind"):
        first |= {x["k"] for x in records(f"cycle-11/{frame}/population.csv")}
    first |= {x["cik"] for x in records("cycle-12/forward/sources.csv")
              if x["kind"] == "facts" and x["status"] == "ok"}
    first |= {x["cik"] for x in records("cycle-13/receipts.csv") if "companyfacts" in x["url"]}
    reserve = {x["cik"] for x in records("cycle-12/forward/attempts.csv") if x["reason"] == "reserved"}
    assert len(reserve) == 312
    first |= reserve
    other = set()
    for file in ("cycle-12/prior_calls.csv", "cycle-12/forward/forecasts.csv", "cycle-13/forward.csv",
                 "cycle-14/roster.csv", "cycle-14/earnings/annual.csv"):
        for row in records(file):
            for key in ["cik", "peers", "alternate"]:
                other.update(i.zfill(10) for i in row.get(key, "").split() if i.isdigit())
    # Gilat, Ormat Technologies, Berkshire, Tefron. Ham-Let is a local TASE illustration.
    other.update(["0000897322", "0001296445", "0001067983", "0001044863"])
    return {"raw": set(), "prior_screen": first, "protected": first | other}


def indexes():
    files = {}
    for cycle in range(7, 3, -1):
        for r in records(f"cycle-{cycle}/sources.csv"):
            if "q" in r["cik_or_quarter"]:
                files[r["cik_or_quarter"]] = r
    assert len(files) == 61
    yield from sorted(files.items())


def build():
    out = []
    labels = ("q1", "q3", "fy", "march", "il_inc", "il_address", "il_march")
    ids = {key: {} for key in labels}
    for k, src in indexes():
        data = gzip.decompress((RECEIPTS / src["archive"] / (k + ".gz")).read_bytes())
        assert sha256(data).hexdigest() == src["sha256_raw_json_or_sub_txt"]
        count = 0
        for row in csv.DictReader(data.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
            count += 1
            form, fp, day, filed = (row[x] for x in ("form", "fp", "period", "filed"))
            if row["nciks"] != "1" or len(day) != 8 or not day.isdigit() or not day < filed:
                continue
            sic = row["sic"].zfill(4)
            if not ("0100" <= sic < "6000" or "7000" <= sic < "9000"):
                continue
            y = int(day[:4]) + (fp == "FY")
            if not 2011 <= y <= 2025:
                continue
            key = (y, row["cik"].zfill(10))
            targets = []
            if (form, fp, day[4:]) == ("10-Q", "Q3", "0930") and filed <= f"{y}1212":
                targets.append("q3")
            if (form, fp, day[4:]) == ("10-Q", "Q1", "0331") and filed <= f"{y}0630":
                targets.append("q1")
            if fp == "FY" and day.endswith("1231") and filed <= f"{y}0630":
                if form == "10-K":
                    targets.append("fy")
                    if filed <= f"{y}0331":
                        targets.append("march")
                if form == "20-F":
                    if row["countryba"] == "IL":
                        targets.append("il_address")
                    if row["countryinc"] == "IL":
                        targets.append("il_inc")
                        if filed <= f"{y}0331":
                            targets.append("il_march")
            for t in targets:
                # Distinct issuer/origin. First in filing-day and accession order.
                value = (filed, row["adsh"], sic)
                if key not in ids[t] or value < ids[t][key]:
                    ids[t][key] = value
        out.append(dict(quarter=k, rows=count, url=src["url"], fetched=src["retrieved_utc"],
                        sha256_sub=src["sha256_raw_json_or_sub_txt"]))
    keep("indexes.csv", out)
    return ids


def summarize(ids):
    rows, byyear = [], []
    stages = {
        "q3": ("q3",), "q3_repeat": ("q3", "-q3"), "q3_q1": ("q3", "q1"),
        "q3_repeat_q1": ("q3", "-q3", "q1"),
        "fy": ("fy",), "fy_repeat": ("fy", "-fy"), "q3_fy": ("q3", "fy"),
        "march": ("march",), "march_repeat": ("march", "-march"),
        "il_inc": ("il_inc",), "il_address": ("il_address",), "il_march": ("il_march",),
        "il_repeat": ("il_inc", "-il_inc"), "il_march_repeat": ("il_march", "-il_march"),
    }
    for screen, skip in exclusions().items():
        for label, terms in stages.items():
            group = {}
            for (y, c), rec in ids[terms[0]].items():
                if y < 2012 or c in skip:
                    continue
                others = [ids[t.lstrip("-")].get((y - int(t.startswith("-")), c)) for t in terms[1:]]
                if not all(others):
                    continue
                group[y, c] = ["2000" <= s[2] < "4000" for s in [rec, *others]]
            for year in [0, *range(2012, 2026)]:
                cut = {k: v for k, v in group.items() if not year or k[0] == year}
                vals = dict(stage=label, rows=len(cut), issuers=len({c for y, c in cut}),
                            manufacturers=len({c for (y, c), v in cut.items() if v[0]}),
                            all_dates_manufacturers=len({c for (y, c), v in cut.items() if all(v)}))
                if year:
                    byyear.append(dict(screen=screen, year=year, **vals))
                else:
                    rows.append(dict(screen=screen, **vals))
    keep("screens.csv", rows)
    keep("by_year.csv", byyear)
    keep("capacity.csv", [{k: r[k] for k in ("stage", "rows", "issuers", "manufacturers")}
                          for r in rows if r["screen"] == "protected" and r["stage"] in
                          ("q3", "q3_repeat", "fy", "fy_repeat", "q3_fy")])


if __name__ == "__main__":
    assert __debug__
    summarize(build())
