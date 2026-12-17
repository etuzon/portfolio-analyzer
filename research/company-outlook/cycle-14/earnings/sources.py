"""Optional archive audit and fixture reconstruction. Requires the dated SEC caches."""

from datetime import date
from hashlib import sha256
import gzip
import json
import re
from acquire import CACHE, OLD, SYMS, releases
from bridge import amounts, starts, cents
from study import save

PEP_END = [29, 28, 27, 26, 31, 30, 29, 28, 26, 25, 31, 30, 28, 27]


def family(text, y):
    s = text.lower().lstrip("- ")
    if s == "other items":
        return f"unspecified_{y}"
    groups = [
        ("tax", r"\btax\b|legal entity restructuring"),
        ("pension", r"pension|multi-employer"),
        (
            "restructuring",
            r"restructuring|productivity|workforce|strategic realignment",
        ),
        ("derivatives", r"mark[- ]to[- ]market"),
        ("litigation", r"legal|litigation"),
        ("debt", r"debt|deferred financing|tender|exchange offer"),
        (
            "deal",
            r"transaction|acquisition|merger|integration|ghost|inventory step|sale of equity|separation related|ccba unrecognized",
        ),
        ("amortization", r"amortization of intangibles"),
        ("impairment", r"impairment"),
        ("currency", r"venezuela"),
        ("equity", r"equity investees"),
        ("recall", r"product recall"),
        ("pandemic", r"covid"),
        ("cyber", r"malware"),
        ("project", r"foundational"),
        ("compensation", r"stock compensation"),
        ("lease", r"capital lease"),
    ]
    for name, expr in groups:
        if re.search(expr, s):
            return name
    raise ValueError(text)


def metadata(f):
    raw = gzip.decompress(f.read_bytes())
    meta = json.loads(f.with_suffix(".json").read_text())
    assert sha256(raw).hexdigest() == meta["sha256"]
    return meta


def audit():
    annual = {}
    artifacts = []
    for s, c in SYMS.items():
        history = {}
        for p in sorted(CACHE.glob("CIK" + c + "*.gz")):
            m = metadata(p)
            artifacts.append(
                dict(
                    id=s,
                    kind="submissions",
                    url=m["url"],
                    received=m["utc"],
                    sha256=m["sha256"],
                )
            )
            doc = json.loads(gzip.decompress(p.read_bytes()))
            h = doc.get("filings", {}).get("recent", doc)
            for t in map(
                lambda vals: dict(zip(h.keys(), vals)), zip(*h.values(), strict=True)
            ):
                if t["form"] == "10-K" and "2013" <= t["filingDate"][:4] <= "2026":
                    history.setdefault(t["reportDate"], []).append(
                        (
                            t["filingDate"],
                            t["acceptanceDateTime"],
                            t["accessionNumber"],
                            t["primaryDocument"],
                        )
                    )
        q = OLD / ("CIK" + c + "-facts.json.gz")
        stamp, url, digest = q.with_suffix(".receipt").read_text().split()
        raw = gzip.decompress(q.read_bytes())
        assert sha256(raw).hexdigest() == digest
        artifacts.append(
            dict(id=s, kind="companyfacts", url=url, received=stamp, sha256=digest)
        )
        doc = json.loads(raw)
        assert str(doc["cik"]).zfill(10) == c
        facts = doc["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"][
            "USD/shares"
        ]
        for end, docs in history.items():
            y = int(end[:4])
            d, t, a, f = min(docs)
            expected = f"{y}-12-{PEP_END[y - 2012] if s == 'PEP' else 31}"
            assert end == expected
            found = {
                (r["start"], cents(str(r["val"])))
                for r in facts
                if r["form"] == "10-K"
                and r["filed"] == d
                and r["accn"] == a
                and r["end"] == end
                and r["fp"] == ("Q4" if s == "KDP" and y == 2018 else "FY")
                and 335
                <= (date.fromisoformat(end) - date.fromisoformat(r["start"])).days + 1
                <= 395
            }
            assert len(found) == 1, (s, y, end, d, a, found)
            start, val = found.pop()
            annual[s, y] = dict(
                audit_label=("Q4" if s == "KDP" and y == 2018 else "FY"),
                audit_start=start,
                audit_end=end,
                audit_filed=d,
                audit_accepted=t,
                audit_eps=val,
                audit_url=f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-', '')}/{f}",
            )
    return annual, artifacts


def run():
    releases_ = {}
    for s, y, d, t, e, url in releases():
        assert (s, y) not in releases_
        releases_[s, y] = (d, t, url)
    assert len(releases_) == 41
    reports, artifacts = audit()
    items = []
    series = []
    for s, c in SYMS.items():
        for y in range(2012, 2026):
            g, a, rows, issue = amounts(s, y)
            day, t, url = releases_.get((s, y), ("", "", ""))
            basis = s
            if s == "KDP":
                basis = "DPS" if y < 2017 else "gap" if y <= 2018 else "KDP"
            m = metadata(CACHE / f"{s}{y}-ex0.gz") if day else {}
            if day:
                assert url.rsplit("/", 1)[0] == m["url"].rsplit("/", 1)[0]
                assert g == reports[s, y]["audit_eps"], (s, y)
            end = f"{y}-12-{PEP_END[y - 2012] if s == 'PEP' else 31}"
            series.append(
                dict(
                    id=s,
                    cik=c,
                    year=y,
                    basis=basis,
                    end=end,
                    filed=day,
                    accepted=t,
                    reported=g,
                    adjusted=a,
                    rounding=(a - g - sum(v for k, v in rows)) if a != "" else "",
                    issue=issue,
                    bridge_start=starts[s][y - 2012],
                    url=m.get("url", ""),
                    filing=url,
                    received=m.get("utc", ""),
                    sha256=m.get("sha256", ""),
                    **reports[s, y],
                )
            )
            for i, (label, val) in enumerate(rows, 1):
                items.append(
                    dict(id=s, year=y, position=i, family=family(label, y), cents=val)
                )
    save("annual.csv", series)
    save("items.csv", items)
    save("receipts.csv", artifacts)


if __name__ == "__main__":
    run()
