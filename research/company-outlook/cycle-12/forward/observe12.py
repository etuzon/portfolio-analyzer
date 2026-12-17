"""Future outcome custodian only. Default is an offline inventory. Never modify frozen files."""

import argparse
import gzip
import json
import os
import time
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256

from collect12 import CUT, D, R, link, rows, save
from register12 import digest, verify
from selection12 import foreign_fy

# selection12 first resolves the frozen Cycle 11 reader.
# isort: off
from entries11 import amounts, first, flagged, history, unique, values
from entries11 import link as source
# isort: on

ROOT = R / "followups"
QUARTERS = {"Q1": ("01-01", "03-31"), "Q2": ("04-01", "06-30"), "Q3": ("07-01", "09-30")}
FIELDS = ("sales", "prior_sales", "net_income", "tags")


def inventory():
    stamps = []
    for label in ("design", "membership", "registration"):
        verify(label)
        stamps.append(datetime.fromisoformat((D / f"{label}.utc").read_text().strip()))
    assert stamps == sorted(set(stamps)) and stamps[-1].date().isoformat() == CUT
    panels = rows(D / "panels.csv")
    assert len(panels) == 127
    return {p["panel"]: p for p in panels}


def members(panel):
    ids = {r["cik"] for r in rows(D / "forecasts.csv") if r["panel"] == panel["panel"]}
    group = [r for r in rows(D / "members.csv") if r["target"] in ids]
    assert len(ids) == int(panel["calls"]) and len(group) == len({r["cik"] for r in group}) == int(
        panel["companies"]
    )
    return {r["cik"]: r for r in group}


def window(panel, day):
    starts, stops = (datetime.strptime(panel[k], "%d/%m/%Y").date() for k in ["open", "deadline"])
    if not starts <= day <= stops:
        raise ValueError("Outside original UTC filing window")
    return starts.isoformat(), stops.isoformat()


def timely(source_record, stamp, *, registered=False):
    """Reject an impossible period, a later correction, or a missing time zone."""
    try:
        accepted = datetime.fromisoformat(source_record["acceptanceDateTime"])
        period_end = datetime.strptime(source_record["reportDate"], "%Y-%m-%d").date()
        if not accepted.tzinfo or not stamp.tzinfo or accepted > stamp:
            return False
        day = accepted.astimezone(UTC).date()
        if day <= period_end:
            return False
        if registered:
            cutoff = datetime.fromisoformat((D / "registration.utc").read_text().strip())
            return accepted <= cutoff
        return day.isoformat() > CUT
    except (KeyError, TypeError, ValueError):
        return False


def residual(fy, nine):
    tags = sorted(set(fy["tags"].split()) & set(nine["tags"].split()))
    if not tags:
        return "scope_change"
    out = {key: fy[key] - nine[key] for key in ("sales", "prior_sales", "net_income")}
    if min(out["sales"], out["prior_sales"]) <= 0:
        return "nonpositive_residual"
    if fy.get("prior_net") is None or nine.get("prior_net") is None:
        return "missing_comparative_income"
    out["prior_net"] = fy["prior_net"] - nine["prior_net"]
    return dict(**out, tags=" ".join(tags))


def extract(member, panel, sub, data, stamp):
    k = member["cik"]
    if any(str(rec["cik"]).zfill(10) != k for rec in [sub, data]):
        raise ValueError("Issuer mismatch")
    day = stamp.astimezone(UTC).date()
    start, _ = window(panel, day)
    term, year = panel["horizon"].split("_")
    y = int(year)
    row = {
        "cik": k,
        "horizon": panel["horizon"],
        "reason": "",
        "event_accessions": "",
        "filed": "",
        "accepted": "",
        "accession": "",
        "url": "",
        "nine_accession": "",
        "nine_url": "",
        "sales": "",
        "prior_sales": "",
        "net_income": "",
        "prior_net": "",
        "tags": "",
        "currency": member["currency"],
        "taxonomy": member["taxonomy"],
        "operands": "",
    }

    def reject(reason):
        return {**row, "reason": reason}

    files = history(sub, "2026-12-14", day.isoformat())
    if files is None:
        return reject("incomplete_history")
    row["event_accessions"] = " ".join(r["accessionNumber"] for r in flagged(files))
    annual = term in ("Q4", "FY")
    src = first(files, member["form"] if annual else "10-Q", start, day.isoformat())
    if not src:
        return reject("no_original")
    row.update(
        filed=src["filingDate"],
        accepted=src["acceptanceDateTime"],
        accession=src["accessionNumber"],
        url=source(k, src),
    )
    if not timely(src, stamp):
        return reject("acceptance")
    if member["form"] != "10-K":
        if term != "FY":
            return reject("foreign_period")
        vals = foreign_fy(data, src, y)
        if isinstance(vals, str):
            return reject(vals)
        if vals["currency"] != member["currency"] or vals["taxonomy"] != member["taxonomy"]:
            return reject("basis_change")
    else:
        vals = amounts(
            data, src, "FY" if annual else term, y, *(("01-01", "12-31") if annual else QUARTERS[term])
        )
        if isinstance(vals, str):
            return reject(vals)
        if term == "Q4":
            if y == 2026:
                # 2026 Q3 predates registration. Require the original registered accession and same values.
                extra = history(sub, "2026-10-01", "2026-12-31")
                if extra is None:
                    return reject("incomplete_q3_history")
            else:
                extra = files
            third = first(extra, "10-Q", f"{y}-10-01", f"{y}-12-31")
            if not third:
                return reject("missing_nine")
            row.update(nine_accession=third["accessionNumber"], nine_url=source(k, third))
            if y == 2026:
                if (
                    third["accessionNumber"] != member["q3"]
                    or third["filingDate"] != member["q3_filed"]
                    or source(k, third) != member["q3_url"]
                ):
                    return reject("q3_replaced")
            if not timely(third, stamp, registered=y == 2026):
                return reject("q3_acceptance")
            nine = amounts(data, third, "Q3", y, "01-01", "09-30")
            if isinstance(nine, str):
                return reject("nine_" + nine)
            if y == 2026 and any(
                float(member["nine_" + key]) != nine[key]
                for key in ("sales", "prior_sales", "net_income")
            ):
                return reject("changed_nine")
            for p, filing, fp, end in [(vals, src, "FY", "12-31"), (nine, third, "Q3", "09-30")]:
                p["prior_net"] = unique(
                    values(data, filing, fp, "NetIncomeLoss", f"{y - 1}-01-01", f"{y - 1}-{end}")
                )[0]
            row["operands"] = json.dumps({"fy": vals, "nine": nine}, sort_keys=True, allow_nan=False)
            vals = residual(vals, nine)
            if isinstance(vals, str):
                return reject(vals)
            row["prior_net"] = vals["prior_net"]
    original = set.intersection(
        *(
            set(member[p + "_tags"].split())
            for p in ("annual", "q2", "q3", "nine")
            if member[p + "_tags"]
        )
    )
    if not original.intersection(vals["tags"].split()):
        return reject("sales_concept_change")
    row.update({name: vals[name] for name in FIELDS})
    return row


def requests(registry):
    for k in sorted(registry):
        for mode in ("sub", "facts"):
            yield k, mode, link(k, mode)


def seal(folder, panel):
    return {
        "panel": panel["panel"],
        "registration": digest("registration.sha256"),
        "reader": digest("observe12.py"),
        "files": {
            name: sha256((folder / name).read_bytes()).hexdigest()
            for name in ["observed.csv", "sources.csv"]
        },
    }


def replay(folder, panel, day):
    registry = members(panel)
    records = rows(folder / "sources.csv")
    observed = []
    for info, (k, kind, url) in zip(records, requests(registry), strict=True):
        if (info["cik"], info["kind"], info["url"]) != (k, kind, url):
            raise ValueError("Unexpected source")
        raw = gzip.decompress((folder / f"{k}-{kind}.gz").read_bytes())
        if sha256(raw).hexdigest() != info["sha256"]:
            raise ValueError("Changed archive")
        stamp = datetime.fromisoformat(info["utc"])
        if not stamp.tzinfo or stamp.astimezone(UTC).date() != day:
            raise ValueError("Receipt date")
        if kind == "sub":
            sub, earlier = json.loads(raw), stamp
        else:
            if earlier > stamp:
                raise ValueError("Receipt order")
            observed.append(extract(registry[k], panel, sub, json.loads(raw), earlier))
    save(folder / "observed.csv", observed)
    return observed


def inspect(folder, panel):
    day = datetime.strptime(folder.name, "%Y%m%dT%H%M%S%fZ").date()
    window(panel, day)
    if day > datetime.now(UTC).date():
        raise ValueError("Future receipt")
    if json.loads((folder / "complete.json").read_text()) != seal(folder, panel):
        raise ValueError("Changed snapshot")
    return replay(folder, panel, day)


def collect(panel):
    import httpx

    now = datetime.now(UTC)
    window(panel, now.date())
    registry = members(panel)
    folder = ROOT / panel["panel"] / now.strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    info = []
    with httpx.Client(
        headers={
            "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
        },
        timeout=45,
    ) as client:
        for k, kind, url in requests(registry):
            time.sleep(0.45)
            if datetime.now(UTC).date() != now.date():
                raise ValueError("One UTC day per snapshot")
            response = client.get(url)
            response.raise_for_status()
            raw = response.content
            stamp = datetime.now(UTC).isoformat()
            with (folder / f"{k}-{kind}.gz").open("xb") as f:
                f.write(gzip.compress(raw, mtime=0))
            info.append(
                {"cik": k, "kind": kind, "url": url, "utc": stamp, "sha256": sha256(raw).hexdigest()}
            )
    save(folder / "sources.csv", info)
    replay(folder, panel, now.date())
    with (folder / "complete.json").open("x") as f:
        json.dump(seal(folder, panel), f)
    return folder


if __name__ == "__main__":
    panels = inventory()
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", choices=panels)
    mode.add_argument("--inspect", choices=panels)
    args = parser.parse_args()
    if args.collect or args.inspect:
        panel = panels[args.collect or args.inspect]
        paths = (
            [collect(panel)]
            if args.collect
            else sorted(p.parent for p in (ROOT / args.inspect).glob("*/complete.json"))
        )
        for folder in paths:
            print(
                folder.name,
                Counter(r["reason"] or "requires_verification" for r in inspect(folder, panel)),
            )
    else:
        print(
            len(panels),
            "frozen panels,",
            sum(int(p["calls"]) for p in panels.values()),
            "pending calls. Offline.",
        )
