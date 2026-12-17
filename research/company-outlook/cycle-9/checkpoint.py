"""Reproduce this dated no-result assessment only. Stop if anything needs adjudication."""
from collections import Counter
import csv
from datetime import UTC, date, datetime, timedelta
import gzip
from hashlib import sha256
from io import StringIO
import json

from submissions9 import HERE, CHECKS, ARCHIVE, DAY, address, issuer_list, rows

BASE = HERE.parent
OBSERVATION = date.fromisoformat(DAY)
START = date(2026, 12, 12)
PANELS = {
    "original": ("cycle-2/forward-predictions.csv", 95, 29),
    "screened": ("cycle-3/prospective-predictions.csv", 50, 31),
}
GOAL = {"q1": ("31/03/2027", "30/06/2027"), "q2": ("30/06/2027", "30/09/2027")}


def show(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def save(name, records):
    output = StringIO()
    writer = csv.DictWriter(output, list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    data = output.getvalue().encode()
    path = HERE / name
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Conflicting dated artifact {name}")
    else:
        with path.open("xb") as f:
            f.write(data)


def standard_receipts():
    for n in range(2, 9):
        where = BASE / f"cycle-{n}"
        for line in (where / "checksums.sha256").read_text().splitlines():
            digest, name = line.split("  ", 1)
            assert sha256((where / name).read_bytes()).hexdigest() == digest, name
    receipts = []
    for panel, folder in CHECKS.items():
        receipt = (folder / "complete.json").read_bytes()
        for name, digest in json.loads(receipt).items():
            assert sha256((folder / name).read_bytes()).hexdigest() == digest, name
        receipts.append(dict(panel=panel, snapshot=folder.name, sha256=sha256(receipt).hexdigest()))
    save("annual-receipts.csv", receipts)


def hash_log(path):
    with path.open() as f:
        data = list(csv.reader(f))
    by_cik = {k: (stamp, url, digest) for k, stamp, url, digest in data}
    assert len(data) == len(by_cik)
    return by_cik


def submissions():
    log = hash_log(ARCHIVE / "receipt.csv")
    facts = hash_log(CHECKS["original"] / "observations.csv")
    first_lock = datetime.fromisoformat(
        json.loads((BASE / "cycle-2/forward-record.json").read_text())["recorded_utc"]
    )
    assert len(facts) == 95 and len(log) == 99
    result, verified = [], {}
    for cik, roles in sorted(issuer_list().items()):
        if "screened" in roles:
            path = CHECKS["screened"] / (cik + "-submissions.gz")
            # The original reader retained UTC run start plus per-file write time.
            raw = gzip.decompress(path.read_bytes())
            stamp = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
            digest = sha256(raw).hexdigest()
            timing = "archive_write"
        else:
            raw = gzip.decompress((ARCHIVE / (cik + ".gz")).read_bytes())
            stamp, url, digest = log[cik]
            assert url == address(cik) and digest == sha256(raw).hexdigest()
            timing = "download"
        assert stamp.startswith(DAY)
        obj = json.loads(raw)
        assert str(obj["cik"]).zfill(10) == cik
        filings = obj["filings"]
        assert not any(f["filingTo"] > START.isoformat() for f in filings["files"])
        keys = "filingDate form accessionNumber reportDate primaryDocument acceptanceDateTime".split()
        events = sorted(zip(*(filings["recent"][k] for k in keys), strict=True),
                        key=lambda r: (r[0], datetime.fromisoformat(r[5]), r[2]), reverse=True)
        # Calendar filing date is authoritative. On the same date, prefer the last
        # SEC acceptance. Check the UTC timestamp separately for the weekend gap.
        if any(datetime.fromisoformat(r[5]) > first_lock for r in events):
            raise ValueError(f"Review acceptance after the first freeze for {cik}")
        posts = [r for r in events if START.isoformat() < r[0] <= DAY]
        if posts or any(date.fromisoformat(r[0]) > OBSERVATION for r in events):
            raise ValueError(f"Inspect new or future submissions for {cik}")
        for group, accession in roles.items():
            entry, = [r for r in events if r[2] == accession]
            assert entry[0] <= START.isoformat()
            if group in PANELS:
                assert entry[1] == "10-K" and entry[3] == "2025-12-31"
                assert not any(
                    form == "10-K" and end and 335 <= (date.fromisoformat(end) -
                    date.fromisoformat(entry[3])).days <= 395 for _, form, _, end, _, _ in events
                )
            else:
                assert entry[1] == "8-K"
        latest = next(r for r in events if r[1] in ("10-K", "10-Q"))
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{latest[2].replace('-', '')}"
        row = dict(cik=cik, name=obj["name"], panels=" ".join(roles),
                   observed_utc=stamp, timestamp_basis=timing, url=address(cik), sha256=digest,
                   latest_filed=show(events[0][0]), latest_form=events[0][1],
                   latest_accession=events[0][2], latest_accepted_utc=events[0][5], post_freeze=len(posts),
                   last_periodic=latest[1], periodic_filed=show(latest[0]),
                   indexed_period=show(latest[3]) if latest[3] else "",
                   periodic_accession=latest[2], periodic_url=base + "/" + latest[4])
        if "original" in roles:
            t, u, d = facts[cik]
            data = gzip.decompress((CHECKS["original"] / (cik + ".gz")).read_bytes())
            assert u == f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
            assert t.startswith(DAY) and sha256(data).hexdigest() == d
            assert str(json.loads(data)["cik"]).zfill(10) == cik
        else:
            t = u = d = ""
        row.update(facts_utc=t, facts_url=u, facts_sha256=d)
        result.append(row)
        verified[cik] = {r[2]: r[1] for r in events}
    assert len(result) == 149
    save("sec.csv", result)
    return verified


def indexed(records):
    data = {r["cik"]: r for r in records}
    assert len(data) == len(records)
    return data


def inventory(verified):
    result = []
    flags = indexed(rows(BASE / "cycle-7/finance/affected.csv"))
    recast = {r["cik"] for r in rows(BASE / "cycle-8/finance/amounts.csv") if r["changed_sales"] == "1"}
    sales = indexed(rows(BASE / "cycle-3/prior-ledger-sales.csv"))

    def add(horizon, panel, r, reason, deadline, paired=False):
        k = r["cik"]
        members = [k, *r.get("peers", "").split()]
        assert all(m in verified for m in members)
        assert len(set(members)) == len(members) in ((1,) if horizon == "guidance" else (3, 4))
        risks = flags[k] if horizon != "guidance" else {}
        result.append(dict(as_of=show(DAY), horizon=horizon, panel=panel, cik=k,
                           name=r.get("name", r.get("symbol")), peers=r.get("peers", ""),
                           status="pending", actual="", reason=reason, deadline=deadline,
                           announce_by="31/03/2027" if horizon == "guidance" else "",
                           quarterly_pair=int(paired), control_or_reporting=risks.get("control_or_reporting", ""),
                           asset_event=risks.get("assets", ""), reverse_acquisition=risks.get("reverse_acquisition", ""),
                           bought_out=risks.get("bought_out", ""), successor=risks.get("new_cik", ""),
                           annual_sales_flag=sales[k]["conflicting_sales"] if panel == "original" else "",
                           q3_recast=" ".join(m for m in members if m in recast) if paired else ""))

    for panel, (source, n, count) in PANELS.items():
        calls = indexed(rows(BASE / source))
        grades = indexed(rows(CHECKS[panel] / "grades.csv"))
        assert len(calls) == n and set(calls) == set(grades)
        paired = indexed(rows(BASE / f"cycle-8/annual-{panel}.csv"))
        assert len(paired) == count
        for k, c in calls.items():
            g = grades[k]
            assert not g["actual"] and g["status"].startswith("pending_target_")
            assert c["peers"] == flags[k]["peers"] and c["fiscal"] == "31/12/2025"
            assert c["deadline"] == "06/03/2028"
            add("annual", panel, c, g["status"], c["deadline"], k in paired)
        for h, (end, due) in GOAL.items():
            quarter = indexed(rows(BASE / f"cycle-8/{h}-{panel}.csv"))
            assert set(quarter) == set(paired) and show(DAY) == "13/12/2026"
            for k, q in quarter.items():
                assert q["end"] == end and q["by"] == due and q["status"] == "pending"
                assert OBSERVATION < datetime.strptime(end, "%d/%m/%Y").date()
                assert all(q[x] == calls[k][x] for x in ["v6", "accession", "peers", "persistence"])
                keys = [k, *q["peers"].split()]
                for m, acc in zip(keys, q["interim_accessions"].split(), strict=True):
                    assert verified[m][acc] == "10-Q"
                assert all(q[x] == paired[k][x] for x in ("growth", "margin", "both", "third", "nine"))
                add(h, panel, q, "window_not_open", due, True)
    for panel, cycle in (("software", 4), ("holiday", 6)):
        for r in rows(BASE / f"cycle-{cycle}/events/forward/forecasts.csv"):
            start = date.fromisoformat(r.get("target_start", r.get("start")))
            end = r.get("target_end", r.get("end"))
            earliest = date.fromisoformat(end) if end else start + timedelta(days=74)
            assert start <= OBSERVATION < earliest and r["status"] == "pending"
            add("guidance", panel, r, "quarter_in_progress", "30/04/2027")
    assert len(result) == len({(r["horizon"], r["cik"]) for r in result}) == 271
    save("status.csv", result)
    print(Counter((x["panel"], x["horizon"]) for x in result))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    standard_receipts()
    inventory(submissions())
