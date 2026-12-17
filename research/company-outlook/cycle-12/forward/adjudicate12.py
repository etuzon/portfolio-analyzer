"""Manual, offline evidence reconciliation and separate research grading. No grade without evidence."""

import argparse
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from zipfile import ZipFile

from collect12 import D, rows, save
from observe12 import ROOT, inspect, inventory, members
from predict12 import METHODS, signal

CHECKS = (
    "identity",
    "report_dates",
    "currency_units",
    "comparatives",
    "ownership",
    "scope",
    "attribution",
    "events",
    "restatements",
    "published_amounts",
)
TERMS = ("sales", "prior_sales", "net_income")
REASONS = ("unreviewed", "verified", "incompatible", "unavailable")


def worksheet(evidence):
    for row in evidence:
        yield dict(
            cik=row["cik"],
            horizon=row["horizon"],
            accession=row["accession"],
            url=row["url"],
            nine_accession=row["nine_accession"],
            nine_url=row["nine_url"],
            status="unreviewed",
            reviewer="",
            reviewed_utc="",
            evidence_sha256="",
            note="",
            **dict.fromkeys(CHECKS + TERMS, ""),
        )


def checked(evidence, review, documents, now):
    raw = {r["cik"]: r for r in evidence}
    checks = {r["cik"]: r for r in review}
    if set(raw) != set(checks) or len(review) != len(raw) or len(raw) != len(evidence):
        raise ValueError("Rows do not match")
    checked = {}
    for k, s in checks.items():
        row = raw[k]
        if not all(
            row[t] == s[t] for t in ("horizon", "accession", "url", "nine_accession", "nine_url")
        ):
            raise ValueError("Changed filing key")
        if s["status"] not in REASONS:
            raise ValueError("Review status")
        if s["status"] != "verified":
            continue
        if row["reason"] or not row["accession"] or not row["url"]:
            raise ValueError("Unresolved record")
        if any(s[t] != "yes" for t in CHECKS):
            raise ValueError("Incomplete check")
        if not s["reviewer"].strip() or not s["note"].strip():
            raise ValueError("Unattributed finding")
        stamp = datetime.fromisoformat(s["reviewed_utc"])
        if stamp.tzinfo is None or not datetime.fromisoformat(row["accepted"]) <= stamp <= now:
            raise ValueError("Review timestamp")
        bundle = documents / (k + ".zip")
        if (
            bundle.is_symlink()
            or not bundle.is_file()
            or bundle.stat().st_size == 0
            or sha256(bundle.read_bytes()).hexdigest() != s["evidence_sha256"]
        ):
            raise ValueError("Evidence bundle")
        with ZipFile(bundle) as archive:
            entries = archive.infolist()
            names = {e.filename for e in entries if e.file_size > 0}
            if len(names) != len(entries):
                raise ValueError("Nonunique or empty evidence file")
            for field in ("accession", "nine_accession"):
                if row[field] and row[field] + ".htm" not in names:
                    raise ValueError("Missing original filing")

        if any(Decimal(str(row[t])) != Decimal(s[t]) for t in TERMS):
            raise ValueError("Statement disagreement")
        checked[k] = {t: float(s[t]) for t in TERMS} | {"profit_loss": None}
    return checked


def grades(calls, checked):
    for r in calls:
        ids = [r["cik"], *r["peers"].split()]
        missing = [k for k in ids if k not in checked]
        actual, g, m = (None, None, None) if missing else signal([checked[k] for k in ids])
        yield dict(
            panel=r["panel"],
            horizon=r["horizon"],
            cik=r["cik"],
            peers=r["peers"],
            verified=int(not missing),
            unconfirmed=" ".join(missing),
            direction=actual,
            growth_gap=g,
            margin_gap=m,
            **{
                t + "_hit": int(r[t] == actual) if r[t] and actual else None
                for t in ("primary", "benchmark", *METHODS)
            },
        )


def first_grades(panel, results, root=ROOT):
    # An existing verified comparison cannot be re-recorded or differently graded.
    old = {}
    for receipt in sorted((root / panel).glob("*/grades/*/receipt.sha256")):
        path = receipt.parent / "grades.csv"
        digest = receipt.read_text().splitlines()[0].split("  ")
        if digest != [sha256(path.read_bytes()).hexdigest(), "grades.csv"]:
            raise ValueError("Altered earlier grade")
        for r in rows(path):
            if r["verified"] == "1":
                k = r["cik"]
                if k in old or r["panel"] != panel:
                    raise ValueError("Duplicate earlier decision")
                old[k] = r
    for r in results:
        if r["cik"] in old:
            if r["verified"] and any(
                old[r["cik"]][f] != ("" if v is None else str(v)) for f, v in r.items()
            ):
                raise ValueError("Frozen grade disagreement")
            continue
        yield r


if __name__ == "__main__":
    panels = inventory()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=panels)
    parser.add_argument("snapshot")
    parser.add_argument("--grade", action="store_true")
    args = parser.parse_args()
    panel = panels[args.panel]
    dt = datetime.strptime(args.snapshot, "%Y%m%dT%H%M%S%fZ")
    folder = ROOT / args.panel / dt.strftime("%Y%m%dT%H%M%S%fZ")
    observations = inspect(folder, panel)
    assert len(observations) == len(members(panel))
    if not args.grade:
        save(folder / "worksheet.csv", worksheet(observations))
        print("Copy worksheet.csv to review.csv independently. Keep all evidence bundles.")
    else:
        now = datetime.now(UTC)
        review = rows(folder / "review.csv")
        accepted = checked(observations, review, folder / "documents", now)
        runs = [r for r in rows(D / "forecasts.csv") if r["panel"] == args.panel]
        results = list(first_grades(args.panel, grades(runs, accepted)))
        if not results:
            raise SystemExit("All results already registered")
        out = folder / "grades" / now.strftime("%Y%m%dT%H%M%S%fZ")
        out.mkdir(parents=True, exist_ok=False)
        save(out / "grades.csv", results)
        save(out / "review.csv", review)
        with (out / "receipt.sha256").open("x") as f:
            for p in (
                out / "grades.csv",
                out / "review.csv",
                folder / "complete.json",
                D / "registration.sha256",
                D / "adjudicate12.py",
            ):
                f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out, walk_up=True)}\n")
        print("Verified comparisons", sum(r["verified"] for r in results), "of", len(runs), str(out))
