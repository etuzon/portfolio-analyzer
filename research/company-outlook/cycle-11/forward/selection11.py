"""Reconstruct eligibility from pre-origin public SEC sources. No outcome inputs."""

import csv
import gzip
import io
import json
import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256

from acquire11 import EXT, RECRUIT, archived, universe
from checkpoint11 import CHECK, CUT, DATA, HERE, PRIOR, load, read, registry, save, url
from entries11 import (
    PPE,
    amounts,
    contacts,
    first,
    flagged,
    history,
    link,
    unique,
    values,
)


def old_roles():
    past = defaultdict(set)
    for k in (PRIOR / "cycle-2/excluded-ciks.txt").read_text().split():
        past[k].add("cycle1_roster")
    plans = ["graded-cases.csv"]
    plans += [
        f"cycle-{n}/{phase}-{extra}predictions.csv"
        for n in range(2, 7)
        for phase in ("early", "final")
        for extra in (["", "extra-"] if n == 6 else [""])
    ]
    plans += [
        "cycle-6/interim/predictions.csv",
        "cycle-7/predictions.csv",
        "cycle-8/predictions.csv",
        "cycle-10/predictions.csv",
    ]
    for plan in plans:
        cycle = plan.split("/")[0].replace("-", "") if "/" in plan else "cycle1"
        for r in read(PRIOR / plan):
            past[r["cik"]].add(cycle + "_target")
            for field in ("peers", "other_group"):
                for k in r.get(field, "").split():
                    past[k].add(cycle + "_peer")
    for n in range(2, 8):
        for r in read(PRIOR / f"cycle-{n}/events/inputs/filings.csv"):
            past[r["cik"].zfill(10)].add(f"cycle{n}_events")
    return past


def read_archive(path, digest):
    raw = gzip.decompress(path.read_bytes())
    assert sha256(raw).hexdigest() == digest
    return raw


def check_roster(sources, pop):
    found, other_forms = set(), defaultdict(list)
    for period in ("2026q1", "2026q2"):
        src = sources[period]
        raw = read_archive(DATA.parent / src["archive"] / (period + ".gz"), src["sha256_raw_json_or_sub_txt"])
        for r in csv.DictReader(io.StringIO(raw.decode("latin-1")), delimiter="\t"):
            k = r["cik"].zfill(10)
            if k in pop and r["adsh"] == pop[k]["accession"]:
                x = pop[k]
                assert (r["form"], r["period"], r["fp"], r["nciks"]) == ("10-K", "20251231", "FY", "1")
                assert r["sic"].zfill(4) == x["sic"] and r["countryba"] == x["country"]
                assert r["filed"] == x["filed"].replace("-", "")
                found.add(k)
            if r["form"] in {"20-F", "40-F"}:
                other_forms[r["form"]].append(r)
    assert found == set(pop)
    return [
        {
            "form": t,
            "filings": len(rr),
            "issuers": len({r["cik"] for r in rr}),
            "calendar_annual": len({r["cik"] for r in rr if r["period"] == "20251231" and r["fp"] == "FY"}),
            "status": "separate_basis",
        }
        for t, rr in sorted(other_forms.items())
    ]


def filings(k, sub):
    if sub:
        raw = read_archive(RECRUIT / (sub["archive"] + ".gz"), sub["sha256"])
        assert sub["url"] == url(k)
        info = {
            "cik": k,
            "source": "cycle10_submissions",
            "url": url(k),
            "sha256": sub["sha256"],
            "retrieved_utc": sub["retrieved_utc"],
        }
    else:
        raw, info = archived(k, "submissions", url(k))
    obj = json.loads(raw)
    assert str(obj["cik"]).zfill(10) == k and info["retrieved_utc"].startswith(CUT)
    return obj, info


def screen(job):
    k, rec, src, sub = job
    info = {
        "cik": k,
        "name": rec["name"],
        "sic": rec["sic"],
        "country": rec["country"],
        "old_reason": rec["reason"],
        "reason": "",
        "gaps": rec["gaps"],
        "annual_sales": rec["revenue"],
        "annual": "",
        "q2": "",
        "q3": "",
        "flags": "",
        "duplicate_with": "",
        "contact_with": "",
    }
    receipts = []

    def reject(reason):
        info["reason"] = reason
        return info, receipts, None, []

    if not rec["country"]:
        return reject("missing_country")
    obj, receipt = filings(k, sub)
    receipts.append(receipt)
    if obj["sic"] != rec["sic"]:
        return reject("sic_change")
    reports = history(obj, "2026-01-01", CUT)
    if reports is None:
        return reject("incomplete_filing_history")
    info["flags"] = " | ".join(f"{r['form']} {r['items']} {r['accessionNumber']}" for r in flagged(reports))
    if info["flags"]:
        return reject("event")
    fy = first(reports, "10-K", "2026-01-01", "2026-06-30")
    second = first(reports, "10-Q", "2026-07-01", "2026-09-30")
    third = first(reports, "10-Q", "2026-10-01", CUT)
    if not fy or fy["accessionNumber"] != rec["accession"] or fy["filingDate"] != rec["filed"]:
        return reject("annual_conflict")
    if not second or not third:
        return reject("missing_interim")
    details = {f: rec[f] for f in ("cik", "name", "sic", "country", "gaps")}
    for key, record in [("annual", fy), ("q2", second), ("q3", third)]:
        info[key] = details[key] = record["accessionNumber"]
        details[key + "_url"] = link(k, record)
        details[key + "_filed"] = record["filingDate"]
        if rec[key]:
            assert rec[key] == details[key] and rec[key + "_url"] == details[key + "_url"]
    assert src["retrieved_utc"][:10] <= CUT
    data = json.loads(
        read_archive(DATA.parent / src["archive"] / (k + ".gz"), src["sha256_raw_json_or_sub_txt"])
    )
    assert str(data["cik"]).zfill(10) == k
    receipts.append(
        {
            "cik": k,
            "source": src["archive"],
            "url": src["url"],
            "sha256": src["sha256_raw_json_or_sub_txt"],
            "retrieved_utc": src["retrieved_utc"],
        }
    )
    periods = {
        "fy": amounts(data, fy, "FY", 2025, "01-01", "12-31"),
        "second": amounts(data, second, "Q2", 2026, "04-01", "06-30"),
        "third": amounts(data, third, "Q3", 2026, "07-01", "09-30"),
        "nine": amounts(data, third, "Q3", 2026, "01-01", "09-30"),
    }
    for label, numbers in periods.items():
        if isinstance(numbers, str):
            return reject(label + "_" + numbers)
    if not set.intersection(*(set(p["tags"].split()) for p in periods.values())):
        return reject("concept_change")
    if min(periods["third"]["sales"], periods["third"]["prior_sales"]) < 1e6:
        return reject("small_denominator")
    assert periods["fy"]["sales"] == float(rec["revenue"])
    for field, tag in (("assets", "Assets"), ("ppe", PPE)):
        val, status = unique(values(data, fy, "FY", tag, None, "2025-12-31"))
        details[field] = val
        details[field + "_status"] = status
    p, a = details["ppe"], details["assets"]
    details["intensity"] = p / a if p is not None and a is not None and a > 0 and 0 <= p <= a else None
    details["periods"] = periods
    return info, receipts, details, list(contacts(obj))


def select(accepted):
    by_sic = defaultdict(list)
    for k, x in accepted.items():
        by_sic[x["sic"]].append(k)

    def size(k):
        return accepted[k]["periods"]["fy"]["sales"]

    def ratio(indices):
        sales = list(map(size, indices))
        return max(sales) / min(sales)

    for sic, ids in sorted(by_sic.items()):
        ids.sort(key=lambda k: (size(k), k))
        triples = []
        while len(ids) >= 3 and len(triples) < 6:
            triple = min((ids[i : i + 3] for i in range(len(ids) - 2)), key=lambda keys: (ratio(keys), keys))
            if ratio(triple) > 10:
                break
            for k in triple:
                ids.remove(k)
            triples.append(triple)
        parity = sha256(sic.encode()).digest()[-1] % 2
        for number, (low, k, high) in enumerate(triples):
            keys = (k, low, high)
            candidates = [m for m in ids if ratio([*keys, m]) <= 10]
            if candidates:
                fourth = min(candidates, key=lambda m: (abs(math.log(size(k) / size(m))), m))
                ids.remove(fourth)
                keys += (fourth,)
            quarter = (parity + number) % 2 + 1
            region = "mixed" if any(accepted[m]["country"] != "US" for m in keys[:3]) else "US"
            yield f"Q{quarter}_{region}", keys


def build(preview):
    pop = universe()
    _, old = registry()
    assert set(pop).isdisjoint(old) and set(pop).isdisjoint(
        r["cik"] for r in read(PRIOR / "cycle-5/finance/affiliates.csv")
    )
    src = {r["cik_or_quarter"]: r for r in read(EXT / "sources.csv")}
    historical = old_roles()
    context = check_roster(src, pop)
    subs = {r["cik"]: r for r in read(EXT / "submissions.csv")}
    duplicates, shared = defaultdict(set), defaultdict(set)
    for k in sorted(old):
        for c in contacts(load(CHECK / (k + ".gz"), k)[0]):
            shared[c].add(k)
    for k, r in pop.items():
        duplicates[(r["sic"], float(r["revenue"]))].add(k)
    attempts, receipts, entries = {}, [], {}
    jobs = [(k, r, src[k], subs.get(k)) for k, r in sorted(pop.items())]
    with ProcessPoolExecutor(4) as pool:
        for info, files, member, contact in pool.map(screen, jobs, chunksize=8):
            k = info["cik"]
            receipts.extend(files)
            attempts[k] = info
            if not member:
                continue
            others = duplicates[(info["sic"], float(info["annual_sales"]))] - {k}
            if others:
                info.update(reason="duplicate_sales", duplicate_with=" ".join(sorted(others)))
                continue
            for c in contact:
                shared[c].add(k)
            entries[k] = member
    conflicts = defaultdict(set)
    for same in shared.values():
        if len(same) > 1:
            for k in same - set(old):
                conflicts[k].update(same - {k})
    for k, links in conflicts.items():
        attempts[k].update(reason="contact_match", contact_with=" ".join(sorted(links)))
        del entries[k]

    tent = []
    for panel, keys in select(entries):
        for role, k in zip(("target", "peer", "peer", "alternate"), keys):
            x = entries[k]
            attempts[k].update(reason=role)
            row = dict(
                panel=panel,
                target=keys[0],
                role=role,
                history=" ".join(sorted(historical[k])),
                **{label: value for label, value in x.items() if label != "periods"},
            )
            for label, p in x["periods"].items():
                prefix = "" if label == "third" else label + "_"
                row.update({prefix + f: v for f, v in p.items()})
            tent.append(row)
    assert len(tent) == len({r["cik"] for r in tent})
    for info in attempts.values():
        if not info["reason"]:
            info["reason"] = "unpaired_or_cap"
    print(Counter(r["reason"] for r in attempts.values()))
    print(Counter(r["panel"] for r in tent if r["role"] == "target"), len(tent), context)
    if preview:
        save(DATA / "tentative.csv", tent)
    else:
        save(HERE / "sources.csv", receipts)
        save(HERE / "foreign-annual.csv", context)
        save(HERE / "attempts.csv", list(attempts.values()))
        save(HERE / "members.csv", tent)


if __name__ == "__main__":
    assert sys.argv[1:] in [[], ["--preview"]]
    build(bool(sys.argv[1:]))
