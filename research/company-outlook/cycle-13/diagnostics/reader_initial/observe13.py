"""Offline, per-issuer evidence intake. No forecast, grade or application imports."""

import argparse
import json
import re
from collections import defaultdict
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from extract13 import FIELDS, amounts, index, location
from files13 import read, sha

WINDOWS = {
    "base": ("FY", 2026, "2027-01-01", "2027-06-30"),
    "q1": ("Q1", 2027, "2027-04-01", "2027-06-30"),
    "fy": ("FY", 2027, "2028-01-01", "2028-06-30"),
}


def require(x, message):
    if not x:
        raise ValueError(message)


def instant(s):
    t = datetime.fromisoformat(s)
    require(t.tzinfo is not None and "T" in s, "Missing timestamp or zone")
    return t.astimezone(UTC)


def day(t):
    return t.astimezone(UTC).date().isoformat()


def identity(v):
    require(isinstance(v, str) and v == v.strip() and len(v) > 1, "Missing identity")
    return v.casefold()


def target(c):
    require(
        bool(re.fullmatch(r"[0-9]{10}", c))
        and any(r["cik"] == c and r["sample"] == "pending" for r in read("population.csv")),
        "Unknown issuer",
    )


def start(k, now):
    require(day(now) >= WINDOWS[k][2], "Filing period has not opened")


def packet(folder, c, k, now):
    target(c)
    start(k, now)
    fp, y, first, last = WINDOWS[k]
    receipt = (folder / "receipt.json").read_bytes()
    meta = json.loads(receipt)
    who = identity(meta["custodian"])
    stamp = instant(meta["received_utc"])
    require(first <= day(stamp) <= last and stamp <= now, "Ineligible receipt")
    require(meta["window"] == k and meta["cik"] == c, "Wrong receipt")

    def load(name):
        raw = (folder / name).read_bytes()
        require(sha(raw) == meta["sha256"][name] and raw, "Changed or blank artifact")
        return raw

    sub = json.loads(load("submissions.json"))
    facts = json.loads(load("facts.json"), parse_float=Decimal)
    require(all(str(x["cik"]).zfill(10) == c for x in (sub, facts)), "Wrong company")
    # For these recent originals require complete coverage in the SEC recent file itself.
    per = f"{y}-" + ("03-31" if fp == "Q1" else "12-31")
    for x in sub["filings"]["files"]:
        require(x["filingTo"] < per or x["filingFrom"] > last, "Incomplete history")
    hist = defaultdict(list)
    rec = sub["filings"]["recent"]
    form = "10-Q" if fp == "Q1" else "10-K"
    for f, filed, end, acc, t, name in zip(*(rec[x] for x in FIELDS), strict=True):
        if f != form or end != per:
            continue
        require(
            date.fromisoformat(filed).isoformat() == filed and first <= filed <= day(stamp),
            "Impossible filing",
        )
        require(first <= day(instant(t)) and instant(t) <= stamp, "Impossible acceptance")
        require(
            bool(re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", acc))
            and bool(re.fullmatch(r"[A-Za-z0-9_.-]+[.]html?", name)),
            "Invalid filing key",
        )
        hist[f, end].append((filed, t, acc, name))
    base = location(c, hist, [], fp, y)
    require(
        not base["problem"] and meta["url"] == base["url"],
        "First original unavailable or wrong link",
    )
    load(base["acc"] + ".htm")
    out = amounts(index(facts, {base["acc"]}), base)
    return dict(cik=c, **base, **out), dict(
        custodian=who, received_utc=stamp.isoformat(), receipt_sha256=sha(receipt)
    )


def pair(folder, c, h, now):
    require(h in ("q1", "fy"), "Bad outcome horizon")
    r, source = packet(folder / h, c, h, now)
    if h == "fy":
        p, old = packet(folder / "base", c, "base", now)
        sources = [source, old]
    else:
        (p,) = [
            x
            for x in read("amounts.csv")
            if x["cik"] == c
            and x["sample"] == "pending"
            and x["year"] == "2026"
            and x["period"] == "Q1"
        ]
        sources = [source]
    return [r, p], sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("window", choices=WINDOWS)
    parser.add_argument("cik")
    parser.add_argument("folder", type=Path)
    a = parser.parse_args()
    now = datetime.now(UTC)
    start(a.window, now)
    result = (
        packet(a.folder / "base", a.cik, "base", now)
        if a.window == "base"
        else pair(a.folder, a.cik, a.window, now)
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
