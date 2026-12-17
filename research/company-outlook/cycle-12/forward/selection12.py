"""Offline population replay and dated-accession filter, with no forecast or outcome fields."""

import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime

from collect12 import (
    C11,
    CUT,
    B,
    D,
    R,
    archives,
    frame,
    link,
    local,
    prior,
    readfile,
    save,
)

sys.path[:0] = [str(C11), str(B / "cycle-11/blind")]
from entries11 import amounts, contacts, first, flagged, history
from entries11 import link as document
from method import REVENUE, parse

PERIODS = {
    "annual": ("FY", 2025, "01-01", "12-31"),
    "q2": ("Q2", 2026, "04-01", "06-30"),
    "q3": ("Q3", 2026, "07-01", "09-30"),
    "nine": ("Q3", 2026, "01-01", "09-30"),
}
FIELDS = ("sales", "prior_sales", "net_income", "profit_loss", "tags")


def foreign_fy(data, src, y):
    if src["reportDate"] != f"{y}-12-31":
        return "period"
    values = []
    for tax in ["us-gaap", "ifrs-full"]:
        for t in (
            *REVENUE,
            "Revenue",
            "RevenueFromContractWithCustomerIncludingAssessedTax",
            "NetIncomeLoss",
            "ProfitLossAttributableToOwnersOfParent",
            "ProfitLoss",
        ):
            for unit, entries in data["facts"].get(tax, {}).get(t, {}).get("units", {}).items():
                if not re.fullmatch("[A-Za-z]{3}", unit):
                    continue
                for item in entries:
                    if (item.get("accn"), item.get("form"), item.get("filed"), item.get("fp")) != (
                        src["accessionNumber"],
                        src["form"],
                        src["filingDate"],
                        "FY",
                    ):
                        continue
                    for z in [y, y - 1]:
                        if item.get("end") == f"{z}-12-31" and item.get("start") == f"{z}-01-01":
                            values.append([tax, unit.upper(), t, z, item["val"]])
    m = parse({"y": y, "values": values})
    if "error" in m:
        return m["error"]
    return {
        "taxonomy": m["typ"],
        "currency": m["unit"],
        "sales": m["sales"],
        "prior_sales": m["prior"],
        "net_income": m["ni"],
        "profit_loss": m["group"],
        "tags": " ".join(m["tags"]),
    }


def registered(k, kind, index):
    url = link(k, kind)
    rec = index.get((k, kind)) or local(k, kind, url)
    assert rec and rec["url"] == url, (k, kind)
    return rec


def checked(rec):
    if rec["status"] != "ok":
        return None
    obj = json.loads(readfile(rec))
    assert str(obj["cik"]).zfill(10) == rec["cik"]
    return obj


def valid_time(row, receipt):
    try:
        p = datetime.fromisoformat(row["acceptanceDateTime"])
        return (
            p.tzinfo is not None
            and p <= datetime.fromisoformat(receipt)
            and p.astimezone(UTC).date().isoformat() <= CUT
        )
    except (TypeError, ValueError):
        return False


def screen(job):
    r, s, f = job
    k = r["cik"]
    result = {
        "cik": k,
        "cohort": r["cohort"],
        "reason": r["reason"],
        "flags": "",
        "sales": "",
        "currency": "",
        "taxonomy": "",
        "shared": "",
        "annual": "",
        "q2": "",
        "q3": "",
    }

    def reject(why):
        return {**result, "reason": why}, None, []

    if r["reason"]:
        return reject(r["reason"])
    sub = checked(s)
    if not sub:
        return reject("no_submission")
    records = history(sub, "2026-01-01", CUT)
    if records is None:
        return reject("history_incomplete")
    if sub["sic"] != r["sic"]:
        return reject("sic_change")
    result["flags"] = " ".join(a["accessionNumber"] for a in flagged(records))
    if result["flags"]:
        return reject("event")
    fy = first(records, r["form"], "2026-01-01", "2026-06-30")
    if (
        not fy
        or fy["accessionNumber"] != r["accession"]
        or fy["filingDate"].replace("-", "") != r["filed"]
    ):
        return reject("roster_conflict")
    filed = {"annual": fy}
    foreign = r["cohort"] == "foreign"
    if not foreign:
        filed["q2"] = first(records, "10-Q", "2026-07-01", "2026-09-30")
        filed["q3"] = first(records, "10-Q", "2026-10-01", CUT)
    details = {t: r[t] for t in ("cik", "name", "sic", "country", "form")}
    for field in ("annual", "q2", "q3"):
        record = filed.get(field)
        if field in filed and not record:
            return reject(field + "_missing")
        result[field] = details[field] = record["accessionNumber"] if record else ""
        if record and not valid_time(record, s["utc"]):
            return reject(field + "_acceptance")
        details[field + "_filed"] = record["filingDate"] if record else ""
        details[field + "_url"] = document(k, record) if record else ""
    details["source"] = details["q3_url"] or details["annual_url"]
    data = checked(f)
    if not data:
        return reject("no_facts")
    periods = {}
    for key, args in PERIODS.items():
        if foreign and key != "annual":
            continue
        source = filed["q3" if key == "nine" else key]
        if not valid_time(source, f["utc"]):
            return reject(key + "_late")
        p = foreign_fy(data, fy, 2025) if foreign else amounts(data, source, *args)
        if isinstance(p, str):
            return reject(key + "_" + p)
        periods[key] = p
    if not foreign:
        if not set.intersection(*(set(p["tags"].split()) for p in periods.values())):
            return reject("sales_basis")
        if min(periods["q3"]["sales"], periods["q3"]["prior_sales"]) < 1000000:
            return reject("small_denominator")
    for key in PERIODS:
        for field in FIELDS:
            details[key + "_" + field] = periods.get(key, {}).get(field)
    for field, default in [("currency", "USD"), ("taxonomy", "us-gaap")]:
        details[field] = result[field] = periods["annual"].get(field, default)
    result["sales"] = periods["annual"]["sales"]
    return result, details, list(contacts(sub))


def partition(details):
    return details["sic"], details["taxonomy"], details["currency"]


def ratio(ks, details):
    sales = [details[k]["annual_sales"] for k in ks]
    return max(sales) / min(sales)


def triples(ks, details):
    ks = sorted(ks, key=lambda k: (details[k]["annual_sales"], k))
    while len(ks) >= 3:
        group = min([ks[i : i + 3] for i in range(len(ks) - 2)], key=lambda g: (ratio(g, details), g))
        if ratio(group, details) > 10:
            break
        a, b, c = group
        for k in group:
            ks.remove(k)
        yield b, a, c


def build():
    index = archives()
    source = {(x, "roster"): index[x, "roster"] for x in ("2026q1", "2026q2")}
    old, groups = prior()
    pop = frame(index)
    save(D / "frame.csv", pop.values())
    shared = defaultdict(set)
    for k in old:
        s = source[k, "sub"] = registered(k, "sub", index)
        for ident in contacts(checked(s)):
            shared[ident].add(k)
    jobs = []
    for k, r in pop.items():
        if not r["reason"]:
            for t in ("sub", "facts"):
                source[k, t] = registered(k, t, index)
        jobs.append((r, source.get((k, "sub")), source.get((k, "facts"))))
    attempts, details = {}, {}
    duplicates = defaultdict(set)
    with ProcessPoolExecutor(5) as pool:
        for row, item, contact in pool.map(screen, jobs, chunksize=6):
            k = row["cik"]
            attempts[k] = row
            if item:
                details[k] = item
                for ident in contact:
                    shared[ident].add(k)
                duplicates[partition(item), item["annual_sales"]].add(k)
    for reason, clusters in [("duplicate", duplicates), ("contact", shared)]:
        for ids in clusters.values():
            if len(ids) > 1:
                for k in ids:
                    if k in details:
                        attempts[k].update(reason=reason, shared=" ".join(sorted(ids - {k})))
                        del details[k]
    selected = []
    used = set()
    skipped = []

    def assign(label, ks, panel=""):
        assert not used.intersection(ks) and len(set(ks)) == len(ks)
        assert len({partition(details[k]) for k in ks}) == 1
        spread = ratio(ks, details)
        cohort = "wide" if spread > 10 else label
        for k in ks:
            used.add(k)
            role = "target" if k == ks[0] else "peer"
            attempts[k]["reason"] = role
            selected.append(
                dict(
                    target=ks[0],
                    cohort=cohort,
                    role=role,
                    origin=label,
                    prior_panel=panel,
                    size_ratio=spread,
                    **details[k],
                )
            )

    ready = []
    for k, (label, ks, panel) in sorted(groups.items()):
        missing = [c for c in ks if c not in details]
        if missing:
            skipped.append(
                {
                    "cik": k,
                    "cohort": label,
                    "peers": " ".join(ks[1:]),
                    "reason": "failed_screen",
                    "missing": " ".join(missing),
                }
            )
        else:
            ready.append((ratio(ks, details), k, label, ks, panel))
    for _, k, label, ks, panel in sorted(ready):
        if used.intersection(ks):
            skipped.append(
                {
                    "cik": k,
                    "cohort": label,
                    "peers": " ".join(ks[1:]),
                    "reason": "overlap",
                    "missing": "",
                }
            )
        else:
            assign(label, ks, panel)
    cells = defaultdict(list)
    for k, item in details.items():
        label = pop[k]["cohort"]
        if label in ("new", "foreign"):
            assert k not in old
            cells[label, partition(item)].append(k)
    for (label, _), ks in sorted(cells.items()):
        for keys in triples(ks, details):
            assign(label, keys)
    for k, r in attempts.items():
        if not r["reason"]:
            r["reason"] = "reserve" if k not in old else "group_ineligible"
    assert len(used) == len(selected)
    print(Counter(r["cohort"] for r in selected if r["role"] == "target"))
    print(Counter((r["cohort"], r["reason"]) for r in attempts.values()))
    print("needs originals", sum((r["cik"], "doc") not in index for r in selected))
    save(R / "selected.csv", selected)
    save(D / "attempts.csv", attempts.values())
    save(D / "excluded-groups.csv", skipped)
    save(D / "sources.csv", [source[t] for t in sorted(source)])


if __name__ == "__main__":
    build()
