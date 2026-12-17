"""Review control changes in the prospective groups, outside all historical tests."""

import csv
import gzip
import json
import sys
from hashlib import sha256
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = HERE.parents[3] / ".runtime/f011-cycle7-finance"
sys.path.append(str(ROOT / "cycle-6/finance"))
import documents as doc

doc.CACHE, doc.INDEX = CACHE, CACHE / "sources.csv"
TODAY = "2026-12-12"


def save(name, data):
    stream = StringIO()
    writer = csv.DictWriter(stream, data[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    path = HERE / name
    if path.exists():
        assert path.read_text() == stream.getvalue()
    else:
        path.write_text(stream.getvalue())


def read(file):
    with file.open() as stream:
        return list(csv.DictReader(stream))


def panels():
    for tag, source in (
        ("original", "cycle-2/forward-predictions.csv"),
        ("screened", "cycle-3/prospective-predictions.csv"),
    ):
        for record in read(ROOT / source):
            yield {**record, "panel": tag}


def index(name):
    archive = HERE.parents[3] / ".runtime/f011-cycle7/sec" / name
    stamp, url, digest = Path(str(archive) + ".receipt").read_text().split()
    raw = gzip.decompress(Path(str(archive) + ".gz").read_bytes())
    assert sha256(raw).hexdigest() == digest
    assert stamp[:10] == TODAY and url == doc.SUB + name
    return json.loads(raw)


def submissions(cik):
    raw = index(f"CIK{cik}.json")
    assert int(raw["cik"]) == int(cik)
    history = raw["filings"]
    latest = history["recent"]
    parts = [latest]
    for part in history["files"]:
        if part["filingTo"] >= "2026-01-01":
            parts.append(index(part["name"]))
    seen = set()
    for rows in parts:
        keys = [
            "filingDate",
            "form",
            "accessionNumber",
            "reportDate",
            "items",
            "primaryDocument",
            "acceptanceDateTime",
        ]
        for row in zip(*(rows[k] for k in keys), strict=True):
            filed, form, acc, end, items, page, accepted = row
            if not "2026-01-01" <= filed <= TODAY or acc in seen:
                continue
            seen.add(acc)
            url = f"{doc.SEC}{int(cik)}/{acc.replace('-', '')}/{page}"
            yield {
                "cik": cik,
                "filed": filed,
                "form": form,
                "accession": acc,
                "period": end,
                "items": items,
                "accepted": accepted,
                "url": url,
            }


def review():
    summary, alerts = [], []
    records = list(panels())
    # Check cases with plausible economic links first, then the entire roster.
    priority = {
        "0001005757",
        "0001549346",
        "0001898496",
        "0001372020",
        "0001522727",
        "0001276187",
    }
    for r in sorted(records, key=lambda v: (v["cik"] not in priority, v["cik"])):
        cik = r["cik"]
        docs = sorted(submissions(cik), key=lambda x: (x["filed"], x["accession"]))
        assert any(
            d["form"] == "10-K"
            and d["accession"] == r["accession"]
            and d["period"] == "2025-12-31"
            for d in docs
        )
        reports = [
            d for d in docs if d["form"] == "10-Q" and d["period"] == "2026-09-30"
        ]
        signals = []
        for d in docs:
            if (
                d["form"].startswith(("25", "15-"))
                or d["form"] in ("8-K", "8-K/A")
                and set(d["items"].split(",")) & {"5.01", "3.01", "2.01", "1.03"}
            ):
                signals.append(d)
        line = {
            "panel": r["panel"],
            "cik": cik,
            "name": r["name"],
            "annual": r["accession"],
            "q3": reports[0]["accession"] if reports else "",
            "filings": len(docs),
            "signals": len(signals),
            "latest": docs[-1]["filed"],
        }
        summary.append(line)
        alerts.extend(signals)
    assert len(summary) == len({r["cik"] for r in summary}) == 145
    save("prospective.csv", summary)
    save("alerts.csv", alerts)
    print(len(summary), "issuers", len(alerts), "filings flagged", flush=True)


def verify():
    with doc.INDEX.open() as handle:
        listed = [
            dict(zip(("file", "retrieved_utc", "url", "sha256_raw"), row))
            for row in csv.reader(handle)
        ]
    for item in listed:
        assert sha256(doc.content(item["url"])).hexdigest() == item["sha256_raw"]
    save("sources.csv", listed)
    print("Verified", len(listed), "raw files.")


def referenced():
    extra = {
        "0001276187-26-000013",  # ownership
        "0001522727-26-000015",
        "0001522727-26-000110",
        "0001549346-26-000034",  # proposed combination
        "0001213900-26-111193",  # reorganization
        "0000866829-26-000034",
        "0001276187-26-000070",
    }
    for record in panels():
        for d in submissions(record["cik"]):
            if (
                d["form"] in ("8-K", "8-K/A")
                and (set(d["items"].split(",")) & {"5.01", "1.03", "3.01"})
                or d["accession"] in extra
                or d["form"] == "15-12G"
            ):
                yield d


def originals(fetch=False):
    items = list(referenced())
    for d in items:
        raw = doc.content(d["url"], fetch)
        assert len(raw) > 100
    save("documents.csv", items)


def reports(fetch):
    required = {
        "0001018724-26-000004": "0001018724",
        "0001628280-26-068200": "0001043509",
        "0001628280-26-010570": "0001043509",
        "0000866829-26-000008": "0000866829",
        "0001026655-26-000076": "0001026655",
        "0001628280-26-074191": "0001898496",
        "0001628280-26-003942": "0001326801",
        "0001692819-26-000025": "0001692819",
    }
    for acc, k in required.items():
        (result,) = [r for r in submissions(k) if r["accession"] == acc]
        yield result
    for k, acc, start in [
        ("0000866829", "0000866829-25-000024", None),
        ("0002126198", "0001437749-26-034661", "2026-11-03"),
    ]:
        if not start:
            part = index(f"CIK{k}.json")["filings"]["recent"]
            n = part["accessionNumber"].index(acc)
            assert part["form"][n] == "10-Q"
            yield {
                "cik": k,
                "filed": part["filingDate"][n],
                "form": "10-Q",
                "accession": acc,
                "period": part["reportDate"][n],
                "items": "",
                "accepted": part["acceptanceDateTime"][n],
                "url": f"{doc.SEC}{int(k)}/{acc.replace('-', '')}/{part['primaryDocument'][n]}",
            }
        else:
            filed, period, url = doc.link(k, acc, fetch, "10-Q")
            assert filed == start and period == "2026-09-30"
            yield {
                "cik": k,
                "filed": filed,
                "form": "10-Q",
                "accession": acc,
                "period": period,
                "items": "",
                "accepted": "",
                "url": url,
            }


def supplemental(fetch=False):
    items = list(reports(fetch))
    for source in items:
        data = doc.content(source["url"], fetch)
        assert len(data) > 100
    save("supplement.csv", items)


def incidence():
    events = read(HERE / "alerts.csv")
    fields = {
        "control_or_reporting": {"5.01", "15-12G", "15-12B", "15-15D"},
        "ownership_item": {"5.01"},
        "reporting": {"15-12G", "15-12B", "15-15D"},
        "listing": {"25", "25-NSE", "25-NSE/A"},
        "assets": {"2.01"},
        "distress": {"1.03"},
    }
    labels = {
        name: {
            e["cik"]
            for e in events
            if codes.intersection([e["form"], *e["items"].split(",")])
        }
        for name, codes in fields.items()
    }
    # Manual reading of the linked exhibits and filings. Classes are intentionally distinct.
    labels.update(
        bought_out={"0001005757", "0001372020", "0000944148", "0001847590"},
        reverse_acquisition={"0000866829"},
        new_cik={"0001575828"},
        officer_only={"0001026655"},
    )
    manual = ["bought_out", "reverse_acquisition", "new_cik", "officer_only"]
    assert labels["control_or_reporting"] == set.union(*(labels[n] for n in manual))
    rows, counts = [], []
    for panel in ("original", "screened"):
        calls = [r for r in panels() if r["panel"] == panel]
        for r in calls:
            members = {r["cik"], *r["peers"].split()}
            assert not {"0001276187", "0001522727"} <= members
            rows.append(
                dict(
                    panel=panel,
                    cik=r["cik"],
                    name=r["name"],
                    peers=r["peers"],
                    **{
                        f: " ".join(sorted(group & members))
                        for f, group in labels.items()
                    },
                )
            )
        for label, affected in labels.items():
            counts.append(
                {
                    "panel": panel,
                    "event": label,
                    "issuers": sum(r["cik"] in affected for r in calls),
                    "calls": sum(r["panel"] == panel and bool(r[label]) for r in rows),
                }
            )
    save("affected.csv", rows)
    save("incidence.csv", counts)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions.")
    if "--collect" in sys.argv or "--sources" in sys.argv:
        review()
        originals("--collect" in sys.argv)
        supplemental("--collect" in sys.argv)
        verify()
    incidence()
