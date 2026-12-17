"""Independent recount using the dated public submission indexes only."""

import csv
import gzip
from collections import defaultdict

from preserve import ROOT, P, digest, rows


def universes():
    before = set((P / "cycle-11/excluded.txt").read_text().split())
    for sample in ("quarter", "blind"):
        before |= {r["k"] for r in rows(P / "cycle-11" / sample / "population.csv")}
    before.update(
        r["cik"]
        for r in rows(P / "cycle-12/forward/sources.csv")
        if (r["kind"], r["status"]) == ("facts", "ok")
    )
    before.update(
        r["cik"] for r in rows(P / "cycle-13/receipts.csv") if "/companyfacts/" in r["url"]
    )
    reserved = {
        r["cik"] for r in rows(P / "cycle-12/forward/attempts.csv") if r["reason"] == "reserved"
    }
    assert len(reserved) == 312
    before |= reserved
    cases = {f"{i:010d}" for i in (897322, 1296445, 1067983, 1044863)}
    for old in (
        "cycle-12/prior_calls.csv",
        "cycle-12/forward/forecasts.csv",
        "cycle-13/forward.csv",
        "cycle-14/roster.csv",
        "cycle-14/earnings/annual.csv",
    ):
        for r in rows(P / old):
            for k in ("cik", "peers", "alternate"):
                cases.update(r.get(k, "").split())
    return {"raw": set(), "prior_screen": before, "protected": before | cases}


def matches():
    source = {}
    for cycle in range(4, 8):
        for item in rows(P / f"cycle-{cycle}/sources.csv"):
            key = item["cik_or_quarter"]
            if "q" in key:
                source.setdefault(key, item)
    assert set(source) == {
        f"{y}q{q}"
        for y in range(2011, 2027)
        for q in range(1, 5)
        if (2011, 3) <= (y, q) <= (2026, 3)
    }
    logs = {r["quarter"]: r for r in rows("indexes.csv")}
    assert source.keys() == logs.keys()
    # Keep only first comparable metadata per identifier, date and form.
    by_company = defaultdict(dict)
    sub_count = 0
    for key in sorted(source):
        rec, log = source[key], logs[key]
        blob = gzip.decompress((ROOT / ".runtime" / rec["archive"] / (key + ".gz")).read_bytes())
        assert digest(blob) == log["sha256_sub"] == rec["sha256_raw_json_or_sub_txt"]
        assert rec["url"] == log["url"] and rec["retrieved_utc"] == log["fetched"]
        serial = csv.reader(blob.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE)
        header = next(serial)
        cols = [
            header.index(k)
            for k in (
                "cik",
                "form",
                "fp",
                "sic",
                "period",
                "filed",
                "nciks",
                "countryinc",
                "countryba",
                "adsh",
            )
        ]
        for i, line in enumerate(serial, 1):
            cik, form, fp, sic, day, stamp, joint, inc, office, acc = (line[j] for j in cols)
            if joint != "1" or not sic.isdigit() or len(day) != 8 or stamp <= day:
                continue
            code = int(sic)
            if not (100 <= code < 6000 or 7000 <= code < 9000):
                continue
            fiscal = int(day[:4])
            if form == "10-Q" and (fp, day[4:]) in (("Q3", "0930"), ("Q1", "0331")):
                y = fiscal
                if stamp > str(y) + {"Q3": "1212", "Q1": "0630"}[fp]:
                    continue
                tags = [fp]
            elif form in ("10-K", "20-F") and fp == "FY" and day.endswith("1231"):
                y = fiscal + 1
                if stamp > str(y) + "0630":
                    continue
                early = stamp <= str(y) + "0331"
                if form == "10-K":
                    tags = ["K", "M"] if early else ["K"]
                else:
                    tags = ["A"] if office == "IL" else []
                    if inc == "IL":
                        tags += ["I", "IM"] if early else ["I"]
            else:
                continue
            if not 2011 <= y <= 2025:
                continue
            idx = by_company[cik.zfill(10)]
            for t in tags:
                data = (stamp, acc, 2000 <= code < 4000)
                idx[y, t] = min(idx.get((y, t), data), data)
        assert i == int(log["rows"])
        sub_count += i
    print(
        "SEC filing metadata:",
        len(logs),
        "quarter indexes,",
        sub_count,
        "submissions including excluded rows.",
    )
    return by_company


def recount():
    frames = universes()
    firms = matches()
    stages = {
        "q3": "Q3",
        "q3_repeat": "Q3 -Q3",
        "q3_q1": "Q3 Q1",
        "q3_repeat_q1": "Q3 Q1 -Q3",
        "fy": "K",
        "fy_repeat": "K -K",
        "march": "M",
        "march_repeat": "M -M",
        "q3_fy": "Q3 K",
        "il_inc": "I",
        "il_address": "A",
        "il_march": "IM",
        "il_repeat": "I -I",
        "il_march_repeat": "IM -IM",
    }
    keys = {(label, stage, yr) for label in frames for stage in stages for yr in range(2012, 2026)}

    def empty():
        return [0, set(), set(), set()]

    count = defaultdict(empty)
    for c, meta in firms.items():
        selected = [label for label in frames if c not in frames[label]]
        for y in {t[0] for t in meta if t[0] >= 2012}:
            dates = {
                ("-" if j == y - 1 else "") + form: m[2]
                for (j, form), m in meta.items()
                if j in (y - 1, y)
            }
            for tag, terms in stages.items():
                names = terms.split()
                if not dates.keys() >= set(names):
                    continue
                for label in selected:
                    for year in (y, 0):
                        acc = count[label, tag, year]
                        acc[0] += 1
                        acc[1].add(c)
                        if dates[names[0]]:
                            acc[2].add(c)
                            if all(dates[t] for t in names):
                                acc[3].add(c)
    output = rows("by_year.csv") + rows("screens.csv")
    assert len(output) == len(keys) + len(stages) * len(frames)
    for x in output + rows("capacity.csv"):
        y = int(x.get("year", 0))
        key = x.get("screen", "protected"), x["stage"], y
        if y:
            keys.remove(key)
        n, a, b, d = count[key]
        assert [n, len(a), len(b)] == list(
            map(int, (x["rows"], x["issuers"], x["manufacturers"]))
        ), key
        if "all_dates_manufacturers" in x:
            assert len(d) == int(x["all_dates_manufacturers"])
        if y == 2012 and key[1] in ("march_repeat", "fy_repeat", "il_march_repeat", "il_repeat"):
            assert n == 0
    assert not keys
    print(
        len(output),
        "annual and pooled screens, plus five report cells. Annual consecutive rows in 2012 structurally unknown.",
    )
    for stage in ("q3_repeat", "fy_repeat", "march_repeat", "il_repeat", "il_march_repeat"):
        found = [len(count[f, stage, 0][1]) for f in frames]
        print(stage, "identifier counts raw, prior and protected:", *found)


if __name__ == "__main__":
    recount()
