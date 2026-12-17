"""Post-grade case review. Only public actual and input filings. Never read these for forecasts."""

import concurrent.futures
import gzip
import hashlib
import html
import json
import os
import re
import threading

import httpx

import documents11 as docs
from inputs11 import R, dump, ids, read

CASES = [
    ("annual", "PAR PACIFIC", 2025),
    ("annual", "ZOOMINFO", 2024),
    ("annual", "INTEGRA LIFESCIENCES", 2024),
    ("q1", "HALLADOR", 2025),
    ("q1", "TOPGOLF", 2025),
    ("q1", "EXLSERVICE", 2024),
    ("q1", "JAZZ PHARMA", 2025),
    ("q1", "TYLER TECHNOLOGIES", 2024),
    ("q1", "DIODES", 2025),
    ("annual", "LIBERTY MEDIA", 2024),
    ("q1", "ALBEMARLE", 2023),
    ("annual", "APPLOVIN", 2023),
]
E = R / "f011-cycle11/errors"


def source():
    a = {}
    for d in read("../cycle-7/submissions.csv"):
        p = R / "f011-cycle7/sec" / (d["archive"] + ".gz")
        raw = gzip.decompress(p.read_bytes())
        assert hashlib.sha256(raw).hexdigest() == d["sha256"]
        v = json.loads(raw)
        v = v["filings"]["recent"] if "filings" in v else v
        for i, acc in enumerate(v["accessionNumber"]):
            if v["form"][i] in ("10-K", "10-Q"):
                a[d["cik"], acc] = dict(
                    url=f"https://www.sec.gov/Archives/edgar/data/{int(d['cik'])}/{acc.replace('-', '')}/{v['primaryDocument'][i]}",
                    filed=v["filingDate"][i],
                    period=v["reportDate"][i],
                )
    return a


def panels():
    p = read("replay.csv")
    g = {
        "annual": read("../cycle-7/final-grades.csv"),
        "q1": read("../cycle-8/final-grades.csv"),
    }
    byid = {(r["year"], r["cik"]): r for r in read("inputs.csv")}
    for mode, name, year in CASES:
        year = str(year)
        (r,) = [
            z
            for z in p
            if z["name"].startswith(name) and z["year"] == year and z["mode"] == mode
        ]
        (t,) = [z for z in g[mode] if z["year"] == year and z["cik"] == r["cik"]]
        actual = t["annual_filings" if mode == "annual" else "q1_accessions"].split()
        assert len(actual) == len(ids(r))
        for k in dict.fromkeys(ids(r) + r["proposed"].split()):
            u = byid[year, k]
            for role, acc in [("input", u["a" if mode == "annual" else "q"])] + (
                [("actual", actual[ids(r).index(k)])] if k in ids(r) else []
            ):
                yield dict(
                    mode=mode,
                    year=year,
                    target=r["cik"],
                    company=u["name"],
                    cik=k,
                    role=role,
                    acc=acc,
                )


def get(r):
    p = E / (r["acc"] + ".gz")
    receipt = p.with_suffix(".receipt")
    if not p.exists():
        other = docs.CACHE / p.name
        if other.exists():
            old = json.loads(other.with_suffix(".receipt").read_text())
            assert old["url"] == r["url"]
            p.write_bytes(other.read_bytes())
            receipt.write_text(json.dumps([old["time"], old["sha256"]]))
        else:
            import datetime
            import time

            with lock:
                time.sleep(0.4)
            b = client.get(r["url"])
            b.raise_for_status()
            p.write_bytes(gzip.compress(b.content, mtime=0))
            receipt.write_text(
                json.dumps(
                    [
                        datetime.datetime.now(datetime.UTC).isoformat(),
                        hashlib.sha256(b.content).hexdigest(),
                    ]
                )
            )
    time0, sha = json.loads(receipt.read_text())
    b = gzip.decompress(p.read_bytes())
    assert hashlib.sha256(b).hexdigest() == sha
    s = re.sub(
        r"<(?:ix:header|style|script)\b[^>]*>.*?</(?:ix:header|style|script)>",
        " ",
        b.decode("utf-8", "replace"),
        flags=re.S | re.I,
    )
    p.with_suffix(".txt").write_text(
        " ".join(html.unescape(re.sub(r"<[^>]*>", " ", s)).split())
    )
    return dict(time=time0, digest=sha)


if __name__ == "__main__":
    E.mkdir(exist_ok=True)
    a = source()
    cases = [dict(**r, **a[r["cik"], r["acc"]]) for r in panels()]
    jobs = {r["acc"]: r for r in cases}
    print(len(jobs), flush=True)
    lock = threading.Lock()
    with (
        httpx.Client(
            headers={
                "User-Agent": os.environ.get(
                    "SEC_USER_AGENT", "Accounts Manager public financial research"
                )
            },
            timeout=40,
        ) as client,
        concurrent.futures.ThreadPoolExecutor(4) as pool,
    ):
        res = dict(zip(jobs, pool.map(get, jobs.values()), strict=True))
    dump("case-sources.csv", [dict(**r, **res[r["acc"]]) for r in cases])
