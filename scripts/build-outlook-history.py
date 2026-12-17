"""Package only the exposed, reviewed historical ledgers. Never walk research directories."""
import csv
from decimal import Decimal
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.outlook_statistics import study, adjust_family
from app.outlook_research_history import CASE_NOTES


def reviewed(name, digest):
    raw = (ROOT / "research/company-outlook" / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Historical source changed. Reconcile with the independent review first.")
    return csv.DictReader(io.StringIO(raw.decode()))


def number(raw):
    return float(raw) if raw else None


def factor(code, before, after):
    return dict(code=code, before=before, after=after)


def evidence(kind, date, url):
    if url and not url.startswith("https://www.sec.gov/Archives/edgar/data/"):
        raise ValueError("Unrecognized source")
    return dict(type=kind, date=date or None, url=url or None)


def record(r, horizon, predictions, actual, sources, published, reason=None, **extra):
    sic = r.get("sic") or r["sector"]
    if not reason:
        if None in predictions.values():
            reason = "missing_input"
        elif actual is None:
            reason = "missing_outcome"
    return dict(issuer=r.get("cik") or r["id"], company=r["name"], year=int(r["year"]),
                date=r["year"]+"-12-12", industry=sic, sector=sic[:2],
                group=r.get("linked") or r["group"], horizon=horizon, models=predictions,
                published=published or None, sources=sources, actual=actual, reason=reason,
                peers=(r.get("peers") or r.get("peer_ids") or "").split(), version=None,
                **{"serious": None, "lead_days": None, "factors": [], **extra})


def business():
    rows = [r for r in reviewed("cycle-22/ledger.csv",
            "35ba5e44b279fef97aeeed047bb00d4932bdb92794c061cfd72a1f7999bf6dba") if r["sample"] == "US"]
    later = {f["url"]: f for f in reviewed("cycle-16/later.csv",
             "f0d8c319f0df78aba46f96d7d9d57fc68b19cc7ff928d7f1d2a5c3fc7310e874") if f["url"]}
    leads = {(f["id"], f["year"]):f for f in reviewed("cycle-22/investigations.csv",
             "ec7a5e20d2e0b4e03c26daa6ef698d30ffda858e79350466abc9c8f1dc0616f4")
             if f["sample"] == "US" and f["en"] and f["he"] and f["q3_file"] == f["source_note"]}
    panels = {key: [] for key in ("warning", "quality", "profit", "sales", "net")}
    for r in rows:
        sources = [evidence(t, r[t+"_date"], r[t+"_url"]) for t in ("annual", "q1", "q2", "q3") if r[t+"_url"]]
        if r["outcome"]:
            sources.append(evidence("outcome", r["published"], r["outcome"]))
        facts = [factor("revenue", number(r["annual_sales"]), number(r["out_sales"])),
                 factor("operating_margin", number(r["annual_margin"]),
                        100*float(r["op"])/float(r["sales"]) if r["op"] and r["sales"] else None)]
        def append(key, calls, outcome, reason=None, **kwargs):
            panels[key].append(record(r, "FY+1", calls, number(r[outcome]), sources, r["published"],
                                      reason, factors=facts, **kwargs))
        append("warning", dict(combined=number(r["base"]), pressure=number(r["pressure"])), "actual",
               serious=bool(int(r["severe"])) if r["severe"] else None, lead_days=number(r["lead"]),
               warning_period=dict(prior=100*float(r["prev_op"])/float(r["prev_sales"]),
                                   current=100*float(r["op"])/float(r["sales"]),
                                   delta=number(r["delta"])) if r["actual"] else None)
        warning = panels["warning"][-1]
        warning["interim_days"] = number(r["first_days"])
        lead = leads.get((r["id"], r["year"]))
        if lead:
            if not (lead["q3_file"] == r["q3_url"] and lead["decision_evidence"] == r["q3_date"] < r["decision"]):
                raise ValueError("Unconfirmed dates in the historical filing notes")
            warning["filing_note"] = dict(en=lead["en"], he=lead["he"], date=r["q3_date"])
        if int(r["year"]) <= 2023:
            second = [evidence("second", r["second_date"], r["second_url"])] if r["second_url"] else []
            operating = [number(later.get(url,{}).get("op")) for url in (r["outcome"], r["second_url"])]
            if r["op_failure"] and (None in operating or (min(operating) <= 0) != bool(int(r["op_failure"]))):
                raise ValueError("Unreconciled two-year operating result")
            panels["quality"].append(record(r, "FY+2", dict(annual=number(r["op_last"]), both=number(r["op_check"])),
                                            number(r["op_failure"]), sources+second, r["second_date"], factors=facts, operating=operating))
        for metric in ("sales", "net", "profit"):
            prefix = "c_"+metric+"_"
            required = ["flat", "q3", "nine", "annual", "median", "shared"]
            if metric == "profit":
                required.extend(["q1", "q2"])
            reason = None if all(r[prefix+m] for m in required) else "missing_control"
            calls = {m: number(r[prefix+m]) for m in ("flat", "shared", "q3", "nine")}
            calls["prior"] = number(r[prefix+"annual"])
            if metric == "profit":
                # Exposed Cycle 30 reconstruction. These rules were never registered live.
                calls.update(overhead=None, gross=None)
                if r["raw_gross"] and r["raw_prev_gross"]:
                    calls["gross"] = float(Decimal(r["raw_prev_gross"])/Decimal(r["raw_prev_sales"])*Decimal(r["nine_sales"]))
                    calls["overhead"] = float(Decimal(r["raw_gross"])/Decimal(r["raw_sales"])*Decimal(r["q3_sales"]))
                else:
                    reason = "missing_input"
            append(metric, calls, "out_"+metric, reason)
    for key, panel in panels.items():
        objective = {"warning": "A", "quality": "B"}.get(key, "C")
        ref = {"warning": "combined", "quality": "annual"}.get(key, "flat")
        yield study(key, objective, key, list(panel[0]["models"]), ref, panel)


def peer():
    filings = {r["url"]: r for r in reviewed("cycle-16/inputs.csv",
               "ae413ac1988228923ef512a1a5bd981ba4b9f7a8a5f56a5f7e02015ecfa3fe72") if r["url"]}
    by_period = {(r["cik"], r["period"], r["year"]):r for r in filings.values()}
    later = list(reviewed("cycle-16/later.csv", "f0d8c319f0df78aba46f96d7d9d57fc68b19cc7ff928d7f1d2a5c3fc7310e874"))
    filings.update({r["url"]:r for r in later if r["url"]})
    results = {(r["cik"], r["period"], r["year"]):r for r in later}
    directions = {"up": 1, "down": -1, "flat": 0, "": None}
    panels = {"q1": [], "future": [], "current": [], "long": []}
    for r in reviewed("cycle-16/ledger.csv", "19385e5733fb45236effdb8ea91bf7f59cc52c49420d7b91b5705204fb8bcab7"):
        h = r["h"]
        if h not in panels:
            continue
        calls = {m: directions[r[m]] for m in ("v6", "v7", "q3", "nine", "neutral")}
        calls["prior"] = directions[r["persistence"]]
        sources = [evidence(kind, filings.get(r[k], {}).get("filed"), r[k])
                   for kind, k in (("q3", "source"), ("outcome", "outcome")) if r[k]]
        after = filings.get(r["outcome"], {})
        period = "Q1" if h == "q1" else "FY"
        year = int(r["year"])
        before = by_period.get((r["cik"], period, str(year if h == "q1" else year-1)), {})
        if before.get("url"):
            sources.insert(0, evidence("q1" if h == "q1" else "annual", before["filed"], before["url"]))
        for peer in r["peers"].split():
            f = results.get((peer, period, str(year+{"current":0,"long":2}.get(h,1))))
            if f and f["url"]:
                sources.append(dict(evidence("peer", f["filed"], f["url"]), symbol=peer))
        def pct(f, key):
            if f.get("sales", "").isdigit() and f.get(key, "").lstrip("-").isdigit() and Decimal(f["sales"]) > 0:
                return float(100*Decimal(f[key])/Decimal(f["sales"]))
        factors = [factor(code, pct(before, key), pct(after, key))
                   for code, key in (("net_margin", "net"), ("gross_margin", "gross"), ("operating_margin", "op"))]
        def growth(f):
            if f.get("sales","").isdigit() and f.get("prev_sales","").isdigit() and int(f["prev_sales"]) > 0:
                return 100*(int(f["sales"])/int(f["prev_sales"])-1)
        factors.append(factor("revenue", growth(before), growth(after)))
        panels[h].append(record(r, {"q1": "Q1", "future": "FY+1", "current": "FY","long":"FY+2"}[h],
                                calls, directions[r["actual"]], sources, after.get("filed"), factors=factors,
                                gaps=dict(growth=number(r["g"]), margin=number(r["m"])),
                                fallback=("nine" if h == "current" else "q3") if r["fallback"] == "1" else None,
                                reason="missing_"+r["reason"] if r["reason"] else None))
    for h, key, ref in (("q1", "q1", "q3"), ("future", "annual", "q3"), ("current", "underway", "nine"), ("long", "long", "q3")):
        panel = panels[h]
        yield study(key, "E" if h == "q1" else "D", "direction", list(panel[0]["models"]), ref, panel)


if __name__ == "__main__":
    studies = adjust_family([*business(), *peer()])
    for s in studies:
        for row in s["rows"]:
            key = (s["key"], row["issuer"], row["year"])
            if key in CASE_NOTES:
                row["notes"] = CASE_NOTES[key]
        print(s["key"], [(k, v["n"], v["correct"], v["mae"]) for k, v in s["stats"].items()])
    data = json.dumps(studies, separators=(",", ":"), allow_nan=False).encode()
    blob = gzip.compress(data, compresslevel=9, mtime=0)
    (ROOT/"reference-data/outlook-history.json.gz").write_bytes(blob)
    print(len(data), len(blob), hashlib.sha256(blob).hexdigest())
