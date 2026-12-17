"""Immutable extensions of the existing panels. Only --quarter can request later public evidence."""

from argparse import ArgumentParser
from datetime import UTC, date, datetime
import gzip
import json
import os
import re
import time
from unittest.mock import patch
import httpx
from population import HERE, ROOT, store
from forecast7 import shadow
from periods import MAIN, ids, amounts, TAGS
from sources7 import KEYS, first, FORMS
from statistics7 import compare
from metrics import summarize
from outcomes import outcome
from evidence import FORWARD, digest, save, pack

START = date(2027, 7, 1)
DEADLINE = date(2027, 9, 30)
Q2 = ROOT / ".runtime/f011-cycle7/followups"


def enroll():
    end = store.recorded("final", "final-results.sha256")
    store.recorded("forecasts", "predictions.sha256")
    if not (HERE / "follow.utc").exists() and datetime.now(UTC).date() != FORWARD:
        raise ValueError("Registration date has passed")
    files = [
        "prospective.md",
        "follow.py",
        "predictions.sha256",
        "forecasts.utc",
        "final.utc",
        "final-results.sha256",
    ]
    # Preserve the first registration independently of the corrected settlement code.
    with patch.object(store, "HERE", HERE / "registration"):
        original = store.recorded("follow", "follow.sha256")
    files.extend(["registration/follow.utc", "registration/follow.sha256"])
    for panel, (module, prefix, n) in shadow.PANELS.items():
        items = list(store.entries(f"shadow-{panel}.csv"))
        base = list(module.frozen())
        assert len(items) == len(base) == n
        out = []
        for r, c in zip(items, base, strict=True):
            assert all(
                r[k] == c[k]
                for k in "cik accession peers fiscal as_of v6 persistence neutral deadline".split()
            )
            assert bool(r["nine"]) == bool(r["third"]) == (not r["unavailable"] and not r["excluded_by"])
            if r["nine"]:
                out.append(
                    dict(
                        panel=panel,
                        cik=r["cik"],
                        name=r["name"],
                        sic=r["sic"],
                        peers=r["peers"],
                        as_of=r["as_of"],
                        baseline=r["accession"],
                        interim_accessions=r["interim_accessions"],
                        start="01/04/2027",
                        end="30/06/2027",
                        by="30/09/2027",
                        **{k: r[k] for k in MAIN},
                        status="pending",
                    )
                )
        assert len(out) == {"original": 29, "screened": 31}[panel]
        files.append("q2-" + panel + ".csv")
        store.write(files[-1], out)
        assert digest(HERE / files[-1]) == digest(HERE / "registration" / files[-1])
        print(
            panel,
            n,
            "annual forecasts retained,",
            len(out),
            "paired signals,",
            sum(r["nine"] != r["third"] for r in out),
            "disagreements",
        )
    store.seal("follow.sha256", files)
    stamp = store.stamp("follow", "follow.sha256")
    assert end < original < stamp and stamp.date() == FORWARD


def annual(panel):
    store.recorded("forecasts", "predictions.sha256")
    module, _, size = shadow.PANELS[panel]
    receipts = sorted(module.HISTORY.glob("*/complete.json"))
    if not receipts:
        print(panel, "no later annual snapshot")
    for receipt in receipts:
        stamp = receipt.parent.name
        assert re.fullmatch(r"\d{8}T\d{6}(?:\d{6})?Z", stamp)
        when = datetime.strptime(stamp[:8], "%Y%m%d").date()
        with patch.object(shadow, "HERE", HERE):
            original = shadow.snapshot(panel, receipt.parent, when)
        paired = [r for r in original if r["nine"] and r["third"]]
        print(panel, stamp, len(original), "grades of", size, len(paired), "with comparable signals")
        if paired:
            for m in MAIN:
                print(json.dumps(dict(model=m, **summarize(paired, m))))


def parse(k, index, facts, day):
    assert START <= day
    assert str(index["cik"]).zfill(10) == str(facts["cik"]).zfill(10) == k
    until = min(DEADLINE, day).isoformat()
    filing = index["filings"]
    if any(f["filingTo"] > "2026-12-12" for f in filing["files"]):
        raise ValueError("Additional submission history required. Review the missing index files.")
    recent = filing["recent"]
    records = sorted(
        [v for v in zip(*(recent[key] for key in KEYS), strict=True) if "2026-12-12" < v[1] <= until],
        key=lambda v: (v[1], v[0]),
    )
    alerts = []
    for acc, d, form, items, _, doc in records:
        if form.removesuffix("/A") in FORMS | {"25", "25-NSE"} or (
            form in ("8-K", "8-K/A") and {"1.03", "2.01", "5.01"} & {s.strip() for s in items.split(",")}
        ):
            alerts.append(dict(accession=acc, filed=d, form=form, items=items, document=doc))
    record = dict(cik=k, fiscal_year=2027, **first(records, 2026, "next"), events=alerts, facts=[])
    if record.get("accession"):
        for t in (*TAGS, "NetIncomeLoss"):
            units = facts.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {})
            for v in units.get("USD") or units.get("usd") or ():
                if (
                    v.get("form") == "10-Q"
                    and v.get("fp") == "Q2"
                    and v.get("accn") == record["accession"]
                    and v.get("filed") == record["filed"]
                    and (v.get("start"), v.get("end"))
                    in {("2027-04-01", "2027-06-30"), ("2026-04-01", "2026-06-30")}
                ):
                    record["facts"].append([t, v["start"], v["end"], v["val"]])
    return record


def review(calls, observed, day):
    if not START <= day:
        raise ValueError("The observation window has not opened")
    assert {k for c in calls for k in ids(c)} == set(observed)
    assert all(
        k == v["cik"]
        and v["fiscal_year"] == 2027
        and (not v.get("accession") or START.isoformat() <= v["filed"] <= min(day, DEADLINE).isoformat())
        for k, v in observed.items()
    )
    values = {k: amounts(r, "second") for k, r in observed.items()}
    results = []
    for c in calls:
        keys = ids(c)
        assert len(set(keys)) == len(keys) and len(keys) in (3, 4)
        # Use explicit year + CIK keys for both targets and peers.
        keys2 = [(2027, k) for k in keys]
        r = outcome({(2027, k): values[k] for k in keys}, keys2, "actual")
        status = "manual_review" if r["actual"] else ("pending" if day <= DEADLINE else "ungraded")
        results.append(
            dict(
                **{k: c[k] for k in ("cik", "sic", "peers", *MAIN)},
                year="2026",
                **r,
                status=status,
                events=" ".join(k for k in keys if observed[k]["events"]),
                accessions=" ".join(observed[k].get("accession", "-") for k in keys),
            )
        )
    graded = [r for r in results if r["actual"]]
    summary = dict(
        verified=False, requires_manual_review=True, total=len(results), mechanical=len(graded)
    )
    if graded:
        stats = {m: summarize(graded, m) for m in MAIN}
        delta = compare([dict(r, nine=r["third"], benchmark=r["nine"]) for r in results], "benchmark")
        delta["reference"] = "nine"
        summary.update(methods=stats, third_minus_nine=delta)
    return results, summary


def quarter(panel):
    now = datetime.now(UTC)
    if now.date() < START:
        raise ValueError("Q2 2027 is still open or has not started")
    store.recorded("follow", "follow.sha256")
    calls = list(store.entries(f"q2-{panel}.csv"))
    folder = Q2 / panel / now.strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    observed, sources = {}, []
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager financial research")
    with httpx.Client(headers={"User-Agent": ua}, timeout=45) as client:
        for k in sorted({k for c in calls for k in ids(c)}):
            assert re.fullmatch("[0-9]{10}", k)
            payloads = []
            for endpoint in ("submissions", "api/xbrl/companyfacts"):
                time.sleep(0.4)
                url = f"https://data.sec.gov/{endpoint}/CIK{k}.json"
                response = client.get(url)
                response.raise_for_status()
                file = folder / (k + "-" + endpoint.split("/")[-1] + ".gz")
                save(file, gzip.compress(response.content, mtime=0))
                sources.append(
                    dict(
                        url=url,
                        retrieved=datetime.now(UTC).isoformat(),
                        name=file.name,
                        sha256_gz=digest(file),
                    )
                )
                payloads.append(response.json())
            observed[k] = parse(k, *payloads, now.date())
    results, stats = review(calls, observed, now.date())
    with patch.object(store, "HERE", folder):
        store.write("sources.csv", sources)
        pack(folder / "observed.jsonl.gz", observed.values())
        store.write("mechanical.csv", results)
        save(folder / "comparison.json", json.dumps(stats, allow_nan=False, indent=2).encode())
        store.seal("complete.sha256", sorted(p.name for p in folder.iterdir()))
    print(panel, stats["mechanical"], "mechanical outcomes requiring review in", folder)


if __name__ == "__main__":
    parser = ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--annual", choices=shadow.PANELS)
    mode.add_argument("--quarter", choices=shadow.PANELS)
    args = parser.parse_args()
    enroll()
    if args.annual:
        annual(args.annual)
    if args.quarter:
        quarter(args.quarter)
