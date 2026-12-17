"""Read-only source replay. The only network path is explicit, pre-freeze acquisition."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
ROOT = STUDY.parents[1]
SEC = ROOT / ".runtime/f011-cycle10-recruit"
sys.path.insert(0, str(STUDY / "cycle-7"))
# isort: off
# Loading population first initializes the isolated cycle 2–7 import paths.
from population import inventory, prior, rows, member, parsed, duplicates, sales, store
import collect7
from periods import amounts
from sources7 import first, fact_rows
from evidence import pack
# isort: on

collect7.CACHE = SEC
collect7.HERE = HERE
store.HERE = HERE
OPEN = {r["cik"] for r in rows(STUDY / "cycle-9/sec.csv")}
KNOWN = {r["cik"] for r in rows(STUDY / "cycle-5/finance/affiliates.csv")} | prior.RELATED
assert len(OPEN) == 149


def universe():
    records = [r for r in prior.annual(2026) if r["roster_end"] == "2025-12-31"]
    reasons = {}
    for r in records:
        k = r["cik"]
        reasons[k] = (
            "non_US"
            if r["country"] != "US"
            else "pending"
            if k in OPEN
            else "affiliate"
            if k in KNOWN
            else ""
        )
    unsaturated(records, reasons, "sparse")
    return {r["cik"]: r for r in records}, reasons


def unsaturated(records, reasons, label):
    counts = Counter(r["sic"] for r in records if not reasons[r["cik"]])
    for r in records:
        if not reasons[r["cik"]] and counts[r["sic"]] < 3:
            reasons[r["cik"]] = label


def acquire(keys, facts):
    if (HERE / "members.utc").exists():
        raise ValueError("Recruitment closed")
    wanted = set(keys) - (inventory().keys() if facts else set())
    collect7.collect({k: "2026-01-01" for k in wanted}, facts)
    if facts:
        for k in sorted(wanted):
            dest = SEC / (k + ".gz")
            src = SEC / f"CIK{k}-facts.json.gz"
            if not dest.exists() and src.exists():
                dest.hardlink_to(src)


def check_rows(records, reasons):
    places = inventory()
    for k in ("2026q1", "2026q2"):
        _, _, digest, folder = places[k]
        raw = gzip.decompress((ROOT / ".runtime" / folder / (k + ".gz")).read_bytes())
        assert sha256(raw).hexdigest() == digest
    for k in records:
        if k == "0001790169" and not reasons[k]:
            raw = (SEC / "id-review.json").read_bytes()
            assert (
                sha256(raw).hexdigest()
                == "bc5632209a865c6f0e5abeec8e77fbf6173074aa55ec3d9de25a436703de78e6"
            )
            assert json.loads(raw).get("cik") is None
            reasons[k] = "unverified_identity"
        if k not in places and not reasons[k]:
            _, info = collect7.load(f"CIK{k}-facts.json")
            places[k] = tuple(info[t] for t in ("retrieved_utc", "url", "sha256")) + (SEC.name,)
    files = {
        k: {
            "cik_or_quarter": k,
            "retrieved_utc": places[k][0],
            "url": places[k][1],
            "sha256_raw_json_or_sub_txt": places[k][2],
            "archive": places[k][3],
        }
        for k in ["2026q1", "2026q2", *(k for k in records if not reasons[k])]
    }
    jobs = [(k, [r], files[k]) for k, r in records.items() if not reasons[k]]
    with ProcessPoolExecutor(5) as pool:
        base = {r["cik"]: r for batch in pool.map(store.extract, jobs, chunksize=8) for r in batch}
    info = {k: {} for k in records}
    by_sic = defaultdict(dict)
    for k, r in base.items():
        p = parsed(r)
        c = member(p)
        latest = p["latest"]
        by_sic[r["sic"]][k] = latest
        error, tags = sales(r, p)
        info[k] = {"gaps": " ".join(c["gaps"]), "tags": tags, "revenue": latest.get("revenue")}
        reasons[k] = error or (
            "off_calendar"
            if r["end"] != "2025-12-31" or latest.get("comparison_fiscal_date") != "2024-12-31"
            else "incomplete"
            if c["gaps"]
            else ""
        )
    for batch in by_sic.values():
        for k, others in duplicates(batch).items():
            reasons[k] = "matching_sales"
            info[k]["duplicated_with"] = others
    unsaturated(records.values(), reasons, "annual_sparse")
    print("Annual", Counter(reasons.values()), flush=True)
    return files, base, info


def archive_url(k, data):
    if not data.get("document"):
        return ""
    return "https://www.sec.gov/Archives/edgar/data/{}/{}/{}".format(
        int(k), data["accession"].replace("-", ""), data["document"]
    )


def contacts(obj):
    from re import sub

    address = obj["addresses"]["business"]
    phone = sub(r"\D", "", obj["phone"] or "")[-10:]
    street = sub("[^A-Z0-9]", "", (address["street1"] or "").upper())
    postal = (address["zipCode"] or "")[:5]
    return [
        x
        for x in (
            ("phone", phone) if len(phone) == 10 and len(set(phone)) > 1 else None,
            ("street", street, postal) if street and postal else None,
        )
        if x
    ]


def old_contacts():
    for r in rows(STUDY / "cycle-9/sec.csv"):
        k = r["cik"]
        loc = (
            f"f011-cycle3/prospective/followups/20261213T182414723352Z/{k}-submissions.gz"
            if "screened" in r["panels"]
            else f"f011-cycle9/2026-12-13/{k}.gz"
        )
        raw = gzip.decompress((ROOT / ".runtime" / loc).read_bytes())
        assert sha256(raw).hexdigest() == r["sha256"]
        yield k, contacts(json.loads(raw))


def read_index(k):
    from sources7 import submissions

    name = f"CIK{k}.json"
    obj, first_file = collect7.load(name)
    assert first_file["retrieved_utc"].startswith("2026-12-13")
    receipts = [dict(cik=k, **first_file)]
    for part in obj["filings"]["files"]:
        if part["filingTo"] >= "2026-01-01":
            assert part["name"].startswith("CIK" + k + "-submissions-")
            _, info = collect7.load(part["name"])
            receipts.append(dict(cik=k, **info))
    history = submissions([r["archive"] for r in receipts])
    # Sunday 13/12. The cycle 7 dated reader ends on the 12th.
    assert all(item[1] <= "2026-12-12" for item in history)
    return history, obj, receipts


def periodic(job):
    k, source = job
    history, obj, receipts = read_index(k)
    names = [r["archive"] for r in receipts]
    annual = first(history, 2025, "annual")
    second, third = (fact_rows((k, [2026], names, source, mode))[0] for mode in ("seasonal", "interim"))
    flags = []
    for acc, filed, form, items, period, doc in history:
        if filed < "2026-01-01":
            continue
        base = form.removesuffix("/A")
        events = (
            {"1.03", "2.01", "4.02", "5.01"}.intersection(x.strip() for x in items.split(","))
            if base == "8-K"
            else set()
        )
        if base.startswith(("15-", "25")):
            events.add(base)
        if events:
            flags.append(
                {
                    "cik": k,
                    "accession": acc,
                    "filed": filed,
                    "form": form,
                    "items": items,
                    "flags": " ".join(sorted(events)),
                    "url": archive_url(k, {"document": doc, "accession": acc}),
                }
            )
    return k, annual, second, third, obj["sic"], contacts(obj), flags, receipts


def quarters(base, files, info, reasons, prior_selected=frozenset()):
    contacts_seen = defaultdict(set)
    for k, entries in old_contacts():
        for e in entries:
            contacts_seen[e].add(k)
    for k in sorted(prior_selected):
        for e in contacts(read_index(k)[1]):
            contacts_seen[e].add(k)
    jobs = [(k, files[k]) for k in sorted(base) if not reasons[k]]
    second, third, all_flags, sources = {}, {}, [], []
    with ProcessPoolExecutor(4) as pool:
        for k, a, q2, q3, sic, contact, events, receipts in pool.map(periodic, jobs):
            second[k], third[k] = q2, q3
            all_flags.extend(events)
            sources.extend(receipts)
            info[k].update(current_sic=sic, events=" | ".join(r["flags"] for r in events))
            for label, f in [("annual", a), ("q2", q2), ("q3", q3)]:
                info[k].update(
                    {
                        label: f.get("accession", ""),
                        label + "_filed": f.get("filed", ""),
                        label + "_url": archive_url(k, f),
                        label + "_indexed": f.get("report_date", ""),
                    }
                )
            values = [amounts(q2, "second"), amounts(q3, "third"), amounts(q3, "nine")]
            failures = [
                key + "_" + v for key, v in zip(["q2", "q3", "nine"], values) if isinstance(v, str)
            ]
            reasons[k] = (
                "annual_conflict"
                if any(a.get(f) != base[k][f] for f in ("accession", "filed"))
                else "sic_change"
                if sic != base[k]["sic"]
                else "event"
                if events
                else failures[0]
                if failures
                else "concept_change"
                if not set.intersection(*(set(v["tags"].split()) for v in values))
                else ""
            )
            if not reasons[k]:
                for e in contact:
                    contacts_seen[e].add(k)
    for linked in contacts_seen.values():
        if len(linked) > 1:
            for k in sorted(linked - OPEN - prior_selected):
                reasons[k] = "contact_match"
                info[k]["contact_with"] = " ".join(sorted(linked - {k}))
    print("Quarterly", Counter(reasons.values()), flush=True)
    return second, third, all_flags, sources


def groups(base, info, reasons, panel="core"):
    from math import log

    sic_groups = defaultdict(list)
    for k in sorted(base):
        if not reasons[k]:
            sic_groups[base[k]["sic"]].append(k)
    for sic, ids in sorted(sic_groups.items()):
        revenue = {k: info[k]["revenue"] for k in ids}
        ids = sorted(ids, key=lambda k: (revenue[k], k))
        if panel == "extension":
            if len(ids) >= 3:
                high, k, low = sorted(ids, key=lambda k: (-revenue[k], k))[:3]
                yield k, low, high
            continue
        while len(ids) >= 3:
            choices = [ids[i : i + 3] for i in range(len(ids) - 2)]
            if panel == "international":
                choices = [seq for seq in choices if any(base[k]["country"] != "US" for k in seq)]
                if not choices:
                    break
            low, k, high = min(choices, key=lambda seq: (log(revenue[seq[2]] / revenue[seq[0]]), seq))
            for m in [low, k, high]:
                ids.remove(m)
            yield k, low, high


def expanded():
    records, _ = universe()
    reasons = {k: "pending" if k in OPEN else "affiliate" if k in KNOWN else "" for k in records}
    unsaturated(records.values(), reasons, "sparse")
    return records, reasons


def extra_screen(base, info, reasons):
    for k, r in base.items():
        if reasons[k] != "incomplete" or r["country"] != "US":
            reasons[k] = reasons[k] or "complete"
            continue
        full = amounts(dict(r, fiscal_year=2025), "annual")
        latest = parsed(r)["latest"]
        reasons[k] = (
            "invalid_annual"
            if isinstance(full, str)
            or full["current"] != latest["revenue"]
            or full["profit"] != latest.get("net_income")
            else ""
        )
    unsaturated(base.values(), reasons, "incomplete_sparse")
    print("Additional", Counter(reasons.values()), flush=True)


def history():
    earlier = defaultdict(set)
    for k in (STUDY / "cycle-2/excluded-ciks.txt").read_text().split():
        earlier[k].add("cycle1_roster")
    for r in rows(STUDY / "graded-cases.csv"):
        earlier[r["cik"]].add("cycle1_target")
    paths = [
        f"cycle-{n}/{phase}-{extra}predictions.csv"
        for n in range(2, 7)
        for phase in ("early", "final")
        for extra in (["", "extra-"] if n == 6 else [""])
    ]
    paths += ["cycle-6/interim/predictions.csv", "cycle-7/predictions.csv", "cycle-8/predictions.csv"]
    for name in paths:
        cycle = name.split("/")[0].replace("-", "")
        for r in rows(STUDY / name):
            earlier[r["cik"]].add(cycle + "_target")
            for key in ("peers", "other_group"):
                for k in r.get(key, "").split():
                    earlier[k].add(cycle + "_peer")
    for n in range(2, 8):
        for r in rows(STUDY / f"cycle-{n}/events/inputs/filings.csv"):
            earlier[r["cik"].zfill(10)].add(f"cycle{n}_events")
    return earlier


def write_panel(panel, folder, records, reasons, base, files, info, prior_selected):
    folder.mkdir(parents=True, exist_ok=True)
    store.HERE = folder
    if panel == "international":
        main = {r["cik"]: r for r in rows(folder.parent / "attempts.csv")}
        for k in base:
            if k in prior_selected:
                reasons[k] = "already_selected"
            elif main[k]["q3"] and main[k]["reason"] != "unpaired" and not reasons[k]:
                reasons[k] = "main_exclusion"
    if panel == "extension":
        extra_screen(base, info, reasons)
    q2, q3, events, receipts = quarters(base, files, info, reasons, prior_selected)
    selected = list(groups(base, info, reasons, panel))
    chosen = {k for seq in selected for k in seq}
    assert len(chosen) == len(selected) * 3 and not chosen.intersection(OPEN | prior_selected)
    earlier = history()
    roster, filings = [], []
    for keys in selected:
        k, low, high = keys
        row = base[k]
        assert all(bool(info[m]["gaps"]) == (panel == "extension") for m in keys)
        assert all(base[m]["sic"] == row["sic"] for m in keys)
        assert all(info[m]["annual_url"] and info[m]["q2_url"] and info[m]["q3_url"] for m in keys)
        roster.append(
            {
                "year": 2026,
                "cik": k,
                "name": row["name"],
                "sic": row["sic"],
                "as_of": "13/12/2026",
                "peers": f"{low} {high}",
                "accession": row["accession"],
                "fiscal": "31/12/2025",
                "annual_accessions": " ".join(base[m]["accession"] for m in keys),
                "interim_accessions": " ".join(q3[m]["accession"] for m in keys),
                "second_accessions": " ".join(q2[m]["accession"] for m in keys),
                "size_ratio": info[high]["revenue"] / info[low]["revenue"],
                "historical_members": sum(bool(earlier[m]) for m in keys),
            }
        )
        for m in keys:
            reasons[m] = "target" if k == m else "peer"
            filings.append(
                dict(
                    cik=m,
                    name=base[m]["name"],
                    sic=row["sic"],
                    role=reasons[m],
                    target=k,
                    country=base[m]["country"],
                    **info[m],
                    history=" ".join(sorted(earlier[m])),
                )
            )
    store.write("sources.csv", files.values())
    store.write("submissions.csv", receipts)
    store.write("events.csv", events)
    store.write(
        "attempts.csv",
        [dict(**r, reason=reasons[k] or "unpaired", **info[k]) for k, r in records.items()],
    )
    store.write("roster.csv", roster)
    store.write("filings.csv", filings)
    for name, members in (("baseline", base), ("second", q2), ("inputs", q3)):
        pack(folder / f"{name}.jsonl.gz", [members[k] for k in sorted(chosen)])
    print(panel, len(roster), len({r["sic"] for r in roster}), "industries", flush=True)
    return chosen


def workflow(root, selected_panels):
    store.HERE = HERE
    store.verify("selection.sha256")
    store.verify("supplement.sha256")
    chosen = set()
    for panel in selected_panels:
        records, reasons = universe() if panel == "core" else expanded()
        files, base, info = check_rows(records, reasons)
        folder = root if panel == "core" else root / panel
        chosen.update(write_panel(panel, folder, records, reasons, base, files, info, chosen))
    print(len(chosen), "distinct members", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--acquire"]:
        records, reasons = expanded()
        acquire([k for k, v in reasons.items() if not v], True)
        files, base, info = check_rows(records, reasons)
        acquire([k for k, v in reasons.items() if not v], False)
        extra_screen(base, info, reasons)
        acquire([k for k, v in reasons.items() if not v], False)
    elif sys.argv[1:] == ["--preview"]:
        workflow(SEC / "screen", ["core", "international"])
    else:
        assert not sys.argv[1:]
        workflow(HERE, ["core", "international", "extension"])
