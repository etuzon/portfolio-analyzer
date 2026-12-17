"""Trace the standalone report's links and embedded data to fixed local evidence."""

import re
from collections import Counter
from urllib.parse import urlsplit
from support import *


def tests():
    html = (C / "report/index.html").read_text()
    payload = html.split('<script id="data" type="application/json">')[1].split(
        "</script>"
    )[0]
    body = json.loads(payload)
    assert body["following"] == read("following_metrics.csv")
    addresses = set(re.findall(r'https?://[^"\s<>]+', payload))
    sources = set()
    for n in (
        "finance/statements",
        "finance/sources",
        "peers/historical-sources",
        "forward/documents",
        "forward/covers",
        "international_sources",
    ):
        sources.update(r["url"] for r in read(n + ".csv"))
    for r in body["peer"]["issuers"]:
        h = json.loads(
            gzip.decompress(
                (CACHE / "f011-cycle12-check" / (r["cik"] + ".gz")).read_bytes()
            )
        )["filings"]["recent"]
        index = h["accessionNumber"].index(r["annual_accession"])
        assert (
            r["annual_filed"] == h["filingDate"][index] and h["form"][index] == "10-K"
        )
        url = f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{r['annual_accession'].replace('-', '')}/{h['primaryDocument'][index]}"
        assert r["annual_url"] == url
        sources.add(url)
    members = read("forward/members.csv")
    for m in members:
        for field in ["annual_url", "q2_url", "q3_url"]:
            assert body["members"][m["cik"]][field] == m[field]
            sources.add(m[field])
    refs = [r for r in read("link_checks.csv") if r["status"] == "200"]
    for r in refs:
        assert int(r["bytes"]) and len(r["sha256"]) == 64 and iso(r["utc"]) < CUT
        sources.add(r["url"])
    for cycle in [4, 6]:
        p = C.parent / ("cycle-" + str(cycle)) / "events/forward"
        for r in read(p / "forecasts.csv"):
            v = body["guidance"][r["cik"]]
            assert (
                v["url"] in (p / "README.md").read_text()
                and r["accession"].replace("-", "") in v["url"]
            )
            assert (
                r["issued"] == v["date"]
                and r.get("target_start", r.get("start")) == v["start"]
                and r.get("target_end", r.get("end")) == v["end"]
            )
            close(v["midpoint"], (num(r["low_m"]) + num(r["high_m"])) / 2)
            sources.add(v["url"])
    count = Counter()
    for file, folder in (
        ("annual_match", "f011-cycle11/annual"),
        ("quarter_match", "f011-cycle12-known"),
        ("legacy", "f011-cycle12-legacy"),
        ("failures", "f011-cycle12-cases"),
    ):
        for x in read(file + ".csv"):
            k = x["cik"]
            acc = x.get("accession", x.get("acc"))
            u = x["url"]
            if not u:
                continue
            assert u.startswith(
                f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/"
            ), u
            sources.add(u)
            if file in ("annual_match", "quarter_match"):
                exact = body["inputs"][file.split("_")[0] + "-" + x["year"] + "-" + k]
                assert all(x.get(t, "") == v for t, v in exact.items())
            if x["sha256"]:
                repo = "f011-cycle12-known" if x.get("mode") == "interim" else folder
                raw(repo + "/" + acc + ".gz", x["sha256"])
                count[file] += 1
    for t in (
        "loss",
        "power",
        "metrics",
        "lag_metrics",
        "calibration",
        "overlap",
        "matched_calibration",
        "no_reuse",
        "stability",
        "abstention",
        "regime",
    ):
        assert body[t] == read(t + ".csv")
    for v in addresses:
        u = urlsplit(v)
        assert (
            u.scheme == "https"
            and u.hostname
            and not u.username
            and not u.password
            and not u.port
        )
    diff = addresses - sources
    print(
        "Report addresses",
        len(addresses),
        "recaptured original input digests",
        dict(count),
        "unresolved",
        len(diff),
        sorted(diff)[:6],
    )
    assert not diff


if __name__ == "__main__":
    tests()
