"""Original input and outcome 10-Qs solely for three previously known forecast errors."""

import gzip
import json
import os
import sys
import time
from statistics import median

import httpx

from checkpoint12 import UTC, D, datetime, read, sha, write
from experiments12 import sign
from inline12 import REV, parse
from originals12 import CACHE, R


def work(collect):
    dest = R / "f011-cycle12-cases"
    dest.mkdir(exist_ok=True)
    wanted = {}
    tests = []
    for r in read(D.parent / "cycle-10/known-grades.csv"):
        if r["year"] != "2024" or r["cik"] not in ("0001958086", "0001062231", "0000884219"):
            continue
        assert r["actual"] and r["actual"] != r["third"]
        tests.append(r)
        for mode in ["interim", "outcome"]:
            for c, a in zip(
                [r["cik"], *r["peers"].split()], r[mode + "_accessions"].split(), strict=True
            ):
                wanted[a] = (mode, r["cik"], c)
    lookup = {}
    for src in read(D.parent / "cycle-7/submissions.csv"):
        raw = gzip.decompress((R / "f011-cycle7/sec" / (src["archive"] + ".gz")).read_bytes())
        assert sha(raw) == src["sha256"]
        history = json.loads(raw)
        h = history.get("filings", {}).get("recent", history)
        for i, a in enumerate(h["accessionNumber"]):
            if a not in wanted:
                continue
            mode, k, c = wanted[a]
            assert src["cik"] == c and h["form"][i] == "10-Q"
            lookup[a] = (
                h["reportDate"][i],
                h["filingDate"][i],
                f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-', '')}/{h['primaryDocument'][i]}",
            )
    out = []
    with httpx.Client(
        timeout=40,
        headers={
            "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
    ) as cli:
        for a, (mode, k, c) in wanted.items():
            end, filed, url = lookup[a]
            t = mode == "interim"
            assert end == ("2024-09-30" if t else "2025-03-31")
            p = (CACHE if t else dest) / (a + ".gz")
            if not p.exists() and collect and not t:
                time.sleep(0.5)
                resp = cli.get(url)
                resp.raise_for_status()
                p.write_bytes(gzip.compress(resp.content, mtime=0))
                p.with_suffix(".json").write_text(
                    json.dumps(
                        dict(url=url, time=datetime.now(UTC).isoformat(), sha256=sha(resp.content))
                    )
                )
            meta = json.loads(p.with_suffix(".json").read_text())
            raw = gzip.decompress(p.read_bytes())
            assert sha(raw) == meta["sha256"] and meta["url"] == url
            data = parse(
                raw,
                c,
                {
                    (str(y) + ("-07-01" if t else "-01-01"), str(y) + end[4:]): i
                    for i, y in enumerate([int(end[:4]), int(end[:4]) - 1])
                },
            )

            def get(i, tags):
                v = set().union(*(data.get((i, z), set()) for z in tags))
                if len(v) == 1:
                    return v.pop()
                if v:
                    print(a, i, tags, v)

            s, b, n, g = get(0, REV), get(1, REV), get(0, ["NetIncomeLoss"]), get(0, ["ProfitLoss"])
            out.append(
                dict(
                    target=k,
                    mode=mode,
                    cik=c,
                    accession=a,
                    filed=filed,
                    end=end,
                    url=url,
                    time=meta["time"],
                    sha256=sha(raw),
                    sales=s,
                    prior=b,
                    net=n,
                    group=g,
                    growth=100 * (s / b - 1),
                    margin=100 * n / s,
                )
            )
    for r in tests:
        for mode in ("interim", "outcome"):
            rows = [v for v in out if v["target"] == r["cik"] and v["mode"] == mode]

            def diff(field):
                return rows[0][field] - median(v[field] for v in rows[1:])

            g, m = diff("growth"), diff("margin")
            assert sign(g, m) == r["third" if mode == "interim" else "actual"]
            print(r["cik"], mode, g, m)
    write(D / "failures.csv", out)


if __name__ == "__main__":
    work(sys.argv[1:] == ["--collect"])
