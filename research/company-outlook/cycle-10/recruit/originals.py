"""Dated original filing checks on proposed triplets."""

import gzip
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from hashlib import sha256
from threading import Lock

import httpx
from recruit import HERE, SEC, rows, store

HTML = SEC / "html"


def check_body(raw, k):
    assert b"<html" in raw[:12000].lower()
    assert k.encode() in raw or str(int(k)).encode() in raw


def read_html(k, label):
    name = HTML / (k + "-" + label)
    raw = gzip.decompress(name.with_suffix(".gz").read_bytes())
    observed, link, digest = name.with_suffix(".txt").read_text().split()
    assert sha256(raw).hexdigest() == digest
    check_body(raw, k)
    return raw, {"cik": k, "period": label, "retrieved_utc": observed, "url": link, "sha256": digest}


def fetch(requests):
    assert datetime.now(UTC).date().isoformat() == "2026-12-13"
    HTML.mkdir(parents=True, exist_ok=True)
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": ua}, timeout=45) as client:
        last = 0
        lock = Lock()

        def retrieve(job):
            nonlocal last
            k, label, link = job
            name = HTML / (k + "-" + label)
            if name.with_suffix(".txt").exists():
                assert read_html(k, label)[1]["url"] == link
                return
            assert re.fullmatch(
                r"https://www\.sec\.gov/Archives/edgar/data/\d+/\d{18}/[a-zA-Z0-9_.-]+\.htm[l]?", link
            )
            for delay in [0, 3, 9]:
                time.sleep(delay)
                with lock:
                    time.sleep(max(0, last + 0.28 - time.monotonic()))
                    last = time.monotonic()
                try:
                    reply = client.get(link)
                    reply.raise_for_status()
                    raw = reply.content
                    check_body(raw, k)
                    stamp = datetime.now(UTC).isoformat()
                    name.with_suffix(".gz").write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
                    name.with_suffix(".txt").write_text(f"{stamp} {link} {sha256(raw).hexdigest()}\n")
                    return
                except (httpx.HTTPError, AssertionError) as exc:
                    print(k, label, type(exc).__name__, flush=True)
            raise RuntimeError(f"Missing document {k} {label}")

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(retrieve, requests))


def normalize(raw):
    from html import unescape

    doc = raw.decode("utf-8", errors="replace")
    doc = re.sub(r"<(ix:header|script|style)\b.*?</\1>", " ", doc, flags=re.IGNORECASE | re.DOTALL)
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", doc)).split())


def material(panel, root):
    base = root if panel == "core" else root / panel
    labels = ["q3"] if panel == "extension" else ["q3", "annual"]
    if panel == "international":
        labels += ["q2"]
    return [
        (r["cik"], label, r[label + "_url"]) for label in labels for r in rows(base / "filings.csv")
    ]


def compact(name):
    return " ".join(re.findall("[A-Z0-9]+", name.upper()))


def screen(root, panels):
    filings = [
        r for panel in panels for r in rows((root if panel == "core" else root / panel) / "filings.csv")
    ]
    old = list(rows(HERE.parents[1] / "cycle-9/sec.csv"))
    words = {r["cik"]: " ".join(compact(r["name"]).split()[:2]) for r in filings + old}
    by_key = {r["cik"]: r for r in filings}
    output = []
    for panel in panels:
        for k, label, url in material(panel, root):
            raw, ref = read_html(k, label)
            assert ref["url"] == url
            doc = normalize(raw)
            # Preserve only counts and IDs. A match needs source review.
            clean = " " + compact(doc) + " "
            others = sorted(
                q for q, w in words.items() if q != k and len(w) >= 7 and " " + w + " " in clean
            )
            members = [q for q in others if q in by_key and by_key[q]["target"] == by_key[k]["target"]]
            controls = len(
                re.findall(
                    r"(?:controlling stockholder|controlled company|our (?:sole|controlling|majority) (?:shareholder|stockholder|member)|wholly[- ]owned subsidiary of|majority[- ]owned subsidiary of|ultimate parent|our parent company|controlled by)",
                    doc,
                    flags=re.IGNORECASE,
                )
            )
            deals = len(
                re.findall(
                    r"(?:reverse acquisition|merger agreement|pending merger|take[- ]private|plan of merger|change in control)",
                    doc,
                    flags=re.IGNORECASE,
                )
            )
            output.append(
                dict(
                    panel=panel,
                    **ref,
                    controls=controls,
                    deals=deals,
                    within_group=" ".join(members),
                    other_names=" ".join(others),
                )
            )
    return output


if __name__ == "__main__":
    panels = ["core", "international", "extension"]
    if sys.argv[1:] == ["--collect"]:
        if (HERE / "members.utc").exists():
            raise ValueError("Collection closed")
        fetch([request for panel in panels for request in material(panel, HERE)])
    else:
        assert not sys.argv[1:]
        store.HERE = HERE
        store.write("originals.csv", screen(HERE, panels))
