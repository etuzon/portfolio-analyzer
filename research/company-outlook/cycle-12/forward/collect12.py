"""Cycle 12 dated public acquisition. Offline unless explicitly collecting, never an outcome reader."""

import csv
import gzip
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

D = Path(__file__).resolve().parent
B = D.parents[1]
A = B.parents[1] / ".runtime"
R = A / "f011-cycle12-forward"
C10 = B / "cycle-10/recruit"
C11 = B / "cycle-11/forward"
CUT = "2026-12-13"

if not __debug__:
    raise RuntimeError("Assertions required")


def rows(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(p, data):
    records = list(data)
    stream = io.StringIO(newline="")
    w = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    b = stream.getvalue().encode()
    if p.exists():
        assert b == p.read_bytes(), p
    else:
        with p.open("xb") as f:
            f.write(b)


def readfile(r):
    raw = gzip.decompress((A / r["path"]).read_bytes())
    assert r["sha256"] == hashlib.sha256(raw).hexdigest()
    assert "2026-12-12" <= r["utc"][:10] <= CUT
    return raw


def receipt(k, kind, src, stamp, url, sha, state="ok"):
    return {
        "cik": k,
        "kind": kind,
        "path": src,
        "utc": stamp,
        "url": url,
        "sha256": sha,
        "status": state,
    }


def archives():
    records = {}
    for p in [*(B / f"cycle-{n}/sources.csv" for n in range(2, 8)), C10 / "extension/sources.csv"]:
        for r in rows(p):
            k = r["cik_or_quarter"]
            folder = r.get("archive") or f"f011-{p.parent.name.replace('-', '')}"
            kind = "roster" if "q" in k else "facts"
            records[k, kind] = receipt(
                k,
                kind,
                f"{folder}/{k}.gz",
                r["retrieved_utc"],
                r["url"],
                r["sha256_raw_json_or_sub_txt"],
            )
    for group, folder in [("blind", "vault"), ("quarter", "second-vault")]:
        for r in rows(B / f"cycle-11/{group}/sources.csv"):
            k = r["k"]
            if r["status"] == "ok":
                records[k, "facts"] = receipt(
                    k, "facts", f"f011-cycle11/{folder}/{k}.gz", r["time"], r["url"], r["digest"]
                )
    for sub in ("", "international/", "extension/"):
        for r in rows(C10 / f"{sub}submissions.csv"):
            k = r["cik"]
            if r["archive"] == f"CIK{k}.json":
                records[k, "sub"] = receipt(
                    k,
                    "sub",
                    f"f011-cycle10-recruit/{r['archive']}.gz",
                    r["retrieved_utc"],
                    r["url"],
                    r["sha256"],
                )
    for file, folder in [
        ("sources", "submissions"),
        ("checkpoint", "histories"),
        ("originals", "statements"),
    ]:
        for r in rows(C11 / f"{file}.csv"):
            if file == "sources" and r["source"] != "submissions":
                continue
            k = r["cik"]
            kind = "doc" if file == "originals" else "sub"
            records[k, kind] = receipt(
                k,
                kind,
                f"f011-cycle11-forward/{folder}/{k}.gz",
                r["retrieved_utc"],
                r["url"],
                r["sha256"],
            )
    for r in rows(C10 / "originals.csv"):
        if r["period"] == "q3":
            k = r["cik"]
            records[k, "doc"] = receipt(
                k,
                "doc",
                f"f011-cycle10-recruit/html/{k}-q3.gz",
                r["retrieved_utc"],
                r["url"],
                r["sha256"],
            )
    return records


def prior():
    groups = {}
    old = set()
    for r in rows(C11 / "pending.csv") + rows(C11 / "forecasts.csv"):
        members = (r["cik"], *r["peers"].split())
        old.update(members)
        old.update(r.get("alternate", "").split())
        p = r["panel"]
        group = (
            "c10"
            if p.startswith("forward")
            else "c8"
            if p.startswith("q1-")
            else "c11"
            if p.startswith("Q")
            else None
        )
        if group:
            groups[members[0]] = group, members, p
    assert len(old) == 592 and len(groups) == 198
    return old, groups


def frame(index):
    old, groups = prior()
    groupby = {k: label for label, members, _ in groups.values() for k in members}
    exclude = {
        "0001618755",
        "0001618756",
        *(r["cik"] for r in rows(B / "cycle-5/finance/affiliates.csv")),
    }
    known = set((B / "cycle-11/excluded.txt").read_text().split())
    for s in ["blind", "quarter"]:
        known.update(r["k"] for r in rows(B / f"cycle-11/{s}/sources.csv"))
    new = {r["cik"] for r in rows(C11 / "attempts.csv") if r["reason"] == "unpaired_or_cap"}
    new.update(
        r["cik"]
        for r in rows(C10 / "extension/attempts.csv")
        if r["reason"] in ("annual_sparse", "complete")
    )
    f = {}
    for q in ["2026q1", "2026q2"]:
        raw = readfile(index[q, "roster"])
        for r in csv.DictReader(raw.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
            if (r["fp"], r["period"]) != ("FY", "20251231") or r["form"] not in {
                "10-K",
                "20-F",
                "40-F",
            }:
                continue
            k = r["cik"].zfill(10)
            if r["form"] == "10-K" and k not in new and k not in groupby:
                continue
            cohort = groupby.get(k, "new") if r["form"] == "10-K" else "foreign"
            rec = {
                "cik": k,
                "cohort": cohort,
                "name": r["name"],
                "sic": r["sic"].zfill(4),
                "country": r["countryba"],
                "form": r["form"],
                "filed": r["filed"],
                "accepted": r["accepted"],
                "accession": r["adsh"],
                "filers": r["nciks"],
                "reason": "",
            }
            if k not in f or (r["filed"], r["accepted"], r["adsh"]) < (
                f[k]["filed"],
                f[k]["accepted"],
                f[k]["accession"],
            ):
                f[k] = rec
    assert groupby.keys() <= f.keys() and new <= f.keys()
    for k, r in f.items():
        if k not in known:
            r["reason"] = "reserved"
        elif k in exclude:
            r["reason"] = "affiliate"
        elif r["cohort"] in {"new", "foreign"} and k in old:
            r["reason"] = "already_open"
        elif r["filers"] != "1":
            r["reason"] = "multiple_filers"
        elif not ("0100" <= r["sic"] < "6000" or "7000" <= r["sic"] < "9000"):
            r["reason"] = "sector"
        elif not r["country"] and r["cohort"] == "new":
            r["reason"] = "no_country"
    sizes = Counter((r["cohort"], r["sic"]) for r in f.values() if not r["reason"])
    for r in f.values():
        if not r["reason"] and r["cohort"] in {"new", "foreign"} and sizes[r["cohort"], r["sic"]] < 3:
            r["reason"] = "sparse"
    return dict(sorted(f.items()))


def link(k, kind):
    return (
        "https://data.sec.gov/submissions/"
        if kind == "sub"
        else "https://data.sec.gov/api/xbrl/companyfacts/"
    ) + f"CIK{k}.json"


def local(k, kind, url):
    item = R / kind / f"{k}.json"
    if item.exists():
        record = json.loads(item.read_text())
        assert record["url"] == url and record["kind"] == kind and record["cik"] == k
        return record


def obtain(jobs):
    import httpx

    assert not (D / "membership.sha256").exists() and datetime.now(UTC).date().isoformat() == CUT
    lock = threading.Lock()
    last = 0

    def get(job):
        nonlocal last
        k, kind, url = job
        assert re.fullmatch(r"[0-9]{10}", k)
        if kind in {"doc", "exhibit"}:
            assert re.fullmatch(
                rf"https://www\.sec\.gov/Archives/edgar/data/{int(k)}/[0-9]{{18}}/[a-zA-Z0-9._-]+\.html?",
                url,
            ), url
        else:
            assert kind in ["facts", "sub"] and url == link(k, kind)
        ready = local(k, kind, url)
        if ready:
            return ready["status"]
        out = R / kind
        out.mkdir(parents=True, exist_ok=True)
        digest = ""
        for delay in [0, 3, 10]:
            time.sleep(delay)
            with lock:
                time.sleep(max(0, last + 0.272 - time.monotonic()))
                last = time.monotonic()
            try:
                res = client.get(url)
                res.raise_for_status()
                raw = res.content
                if kind not in {"doc", "exhibit"}:
                    if str(res.json().get("cik")).zfill(10) != k:
                        raise ValueError("identity")
                elif b"<html" not in raw[:32000].lower():
                    raise ValueError("html")
                digest = hashlib.sha256(raw).hexdigest()
                with (out / f"{k}.gz").open("xb") as f:
                    f.write(gzip.compress(raw, compresslevel=3, mtime=0))
                state = "ok"
                break
            except (ValueError, httpx.HTTPError) as e:
                state = type(e).__name__
                if isinstance(e, httpx.HTTPStatusError):
                    state = str(e.response.status_code)
                    if state in ("403", "429"):
                        raise
        stamp = datetime.now(UTC).isoformat()
        assert stamp.startswith(CUT)
        r = receipt(k, kind, f"{R.name}/{kind}/{k}.gz", stamp, url, digest, state)
        with (out / f"{k}.json").open("x") as f:
            json.dump(r, f)
        return state

    print("eligible outstanding", Counter(j[1] for j in jobs), flush=True)
    with (
        httpx.Client(
            headers={
                "User-Agent": os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
            },
            timeout=35,
        ) as client,
        ThreadPoolExecutor(5) as pool,
    ):
        print(Counter(pool.map(get, jobs)), flush=True)


EXHIBITS = {
    "0001308648": "exhibit99-2.htm",
    "0001341335": "tmb-20251231xex99d2.htm",
    "0000918608": "ego-20251231.htm",
    "0001832928": "crlbf-20251231_d2.htm",
    "0001848731": "glasf-20251231_d2.htm",
    "0001756770": "curlf-20251231_d2.htm",
}


def exhibit(k, src):
    file = EXHIBITS[k]
    assert ('href="' + file + '"').encode() in readfile(local(k, "doc", src))
    return src.rsplit("/", 1)[0] + "/" + file


if __name__ == "__main__":
    inv = archives()
    pop = frame(inv)
    save(D / "frame.csv", pop.values())
    print(Counter((r["cohort"], r["reason"]) for r in pop.values()), flush=True)
    jobs = [
        (k, b, link(k, b))
        for k, r in pop.items()
        if not r["reason"]
        for b in ("sub", "facts")
        if (k, b) not in inv
    ]
    print(Counter(b for _, b, _ in jobs), flush=True)
    if sys.argv[1:] == ["--collect"]:
        obtain(jobs)
    elif sys.argv[1:] == ["--documents"]:
        obtain(
            [
                (r["cik"], "doc", r["source"])
                for r in rows(R / "selected.csv")
                if (r["cik"], "doc") not in inv
            ]
        )
    elif sys.argv[1:] == ["--exhibits"]:
        obtain(
            [
                (r["cik"], "exhibit", exhibit(r["cik"], r["source"]))
                for r in rows(R / "selected.csv")
                if r["form"] == "40-F"
            ]
        )
    else:
        assert not sys.argv[1:]
