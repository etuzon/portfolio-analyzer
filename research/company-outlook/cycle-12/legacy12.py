"""Original annual inputs for earlier US panels, including older guidance issuers."""

import gzip
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import httpx

from checkpoint12 import ARCH, D, read, sha, write
from inline12 import CFO, NCI, PPE, REV, parse
from originals12 import R

BASE = R / "f011-cycle12-legacy"


def roster():
    lookup = {r["cik"]: r for r in read(D / "checkpoint.csv")}
    selected = {}
    for f in [
        "cycle-2/forward-predictions.csv",
        "cycle-3/prospective-predictions.csv",
        "cycle-4/events/forward/forecasts.csv",
        "cycle-6/events/forward/forecasts.csv",
    ]:
        for r in read(D.parent / f):
            selected.setdefault(r["cik"], (r.get("year_report", r["accession"]), f))
    assert len(selected) == 149
    for k, (a, f) in sorted(selected.items()):
        b = gzip.decompress((ARCH / (k + ".gz")).read_bytes())
        assert sha(b) == lookup[k]["sha256"]
        h = json.loads(b)["filings"]["recent"]
        i = h["accessionNumber"].index(a)
        if h["form"][i] == "10-Q" and f.startswith("cycle-4"):
            i = max(
                (
                    j
                    for j, t in enumerate(h["form"])
                    if t == "10-K" and h["filingDate"][j] <= "2026-12-12"
                ),
                key=lambda j: h["reportDate"][j],
            )
            a = h["accessionNumber"][i]
        assert h["form"][i] == "10-K" and h["filingDate"][i] <= "2026-12-12"
        url = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{a.replace('-', '')}/{h['primaryDocument'][i]}"
        yield dict(
            cik=k,
            name=lookup[k]["name"],
            sic=lookup[k]["sic"],
            ledger=f,
            acc=a,
            end=h["reportDate"][i],
            filed=h["filingDate"][i],
            url=url,
        )


def collect(rows):
    BASE.mkdir(exist_ok=True)
    last = 0
    lock = threading.Lock()
    with httpx.Client(
        timeout=40,
        headers={
            "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
    ) as cli:

        def fetch(r):
            nonlocal last
            p = BASE / (r["acc"] + ".gz")
            if p.exists():
                return
            for delay in (0, 4, 15):
                time.sleep(delay)
                with lock:
                    time.sleep(max(0, last + 0.4 - time.monotonic()))
                    last = time.monotonic()
                try:
                    resp = cli.get(r["url"])
                    resp.raise_for_status()
                    assert b"10-k" in resp.content.lower()
                    p.write_bytes(gzip.compress(resp.content, mtime=0))
                    p.with_suffix(".json").write_text(
                        json.dumps(
                            dict(
                                url=r["url"],
                                time=datetime.now(UTC).isoformat(),
                                sha256=sha(resp.content),
                            )
                        )
                    )
                    return
                except httpx.HTTPError:
                    if delay == 15:
                        raise

        with ThreadPoolExecutor(3) as pool:
            list(pool.map(fetch, rows))


def report(r):
    p = BASE / (r["acc"] + ".gz")
    h = json.loads(p.with_suffix(".json").read_text())
    raw = gzip.decompress(p.read_bytes())
    assert sha(raw) == h["sha256"] and h["url"] == r["url"]
    end = r["end"]
    # Require the exact dated year or the actual non-calendar annual duration.
    from xml.etree import ElementTree as E

    root = E.fromstring(re.sub(rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.S | re.I))

    def date(s):
        return datetime.fromisoformat(s)

    contexts = {
        (c.findtext(".//{*}startDate", ""), c.findtext(".//{*}endDate", ""))
        for c in root.findall(".//{*}context")
        if c.find(".//{*}segment") is None
        and c.find(".//{*}scenario") is None
        and c.findtext(".//{*}identifier", "").zfill(10) == r["cik"]
    }
    eligible = sorted(
        (a, b) for a, b in contexts if a and b and 335 <= (date(b) - date(a)).days + 1 <= 395
    )
    current = [v for v in eligible if v[1] == end]
    prev = [v for v in eligible if 335 <= (date(end) - date(v[1])).days <= 395]
    spans = {("", end): 2}
    if len(current) == 1:
        spans[current[0]] = 0
    if len(prev) == 1:
        spans[prev[0]] = 1
    facts = parse(raw, r["cik"], spans)

    def field(i, *tags):
        vals = set().union(*(facts.get((i, t), set()) for t in tags))
        if len(vals) == 1:
            return vals.pop()

    s, b, n, g, m, ocf, cap, tot, c, z = (
        field(0, *REV),
        field(1, *REV),
        field(0, "NetIncomeLoss"),
        field(0, "ProfitLoss"),
        field(0, NCI),
        field(0, CFO),
        field(0, PPE),
        field(2, "LongTermDebt"),
        field(2, "LongTermDebtCurrent"),
        field(2, "LongTermDebtNoncurrent"),
    )
    return dict(
        **r,
        sha256=h["sha256"],
        time=h["time"],
        start=current[0][0] if len(current) == 1 else "",
        prior_end=prev[0][1] if len(prev) == 1 else "",
        sales=s,
        prior_sales=b,
        parent=n,
        consolidated=g,
        minority=m,
        ocf=ocf,
        capex=cap,
        fcf=ocf - cap if ocf is not None and cap is not None and cap >= 0 else None,
        debt_explicit=tot,
        debt_current=c,
        debt_noncurrent=z,
        debt_conflict=int(None not in (tot, c, z) and tot != c + z),
        current_assets=field(2, "AssetsCurrent"),
        current_liabilities=field(2, "LiabilitiesCurrent"),
        interest=field(0, "InterestExpenseNonoperating"),
    )


if __name__ == "__main__":
    rows = list(roster())
    if sys.argv[1:] == ["--collect"]:
        collect(rows)
    out = [report(r) for r in rows]
    print("annual", len(out), sum(r["debt_conflict"] for r in out))
    write(D / "legacy.csv", out)
