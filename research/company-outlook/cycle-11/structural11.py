"""Post-result parser stress test after Finance identified misleading cross-references.
Never replaces the registered results or forecasts."""

import collections
import concurrent.futures
import gzip
import hashlib
import html
import math
import re

import known11 as orig
import words11 as word
from statistics11 import measure


def extract(r):
    path = (
        word.R / "f011-cycle10-recruit/html" / (r["cik"] + "-annual.gz")
        if r["status"] == "archived"
        else word.CACHE / (r["acc"] + ".gz")
    )
    b = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(b).hexdigest() == r["sha256"]
    s = b.decode("utf8", "replace").lower()
    s = re.sub(
        r"<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        s,
        flags=re.S,
    )
    s = re.sub(r"</?(?:div|p|br|tr|h\d|li|hr)\b[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]*>", "", s))
    s = "\n".join(" ".join(t.split()) for t in s.splitlines() if t.strip())
    pieces = []
    for m in re.finditer(
        r"(?m)^item\s*1[. :–—\-\n]*(?:description of (?:our )?)?business[ .:]*$", s
    ):
        a = m.end()
        end = re.search(r"(?m)^item\s*1[. ]*a[. :–—\-\n]*risk factors[ .:]*$", s[a:])
        if end and end.start() > 1300:
            pieces.append(s[a : a + end.start()])
    if not pieces:
        return {}
    z = re.sub("[^a-z0-9]+", " ", max(pieces, key=len))[:160000]
    terms = re.findall(r"\b[a-z]{4,25}\b", z)
    if len(terms) < 200:
        return {}
    return dict(
        words=len(terms),
        opening=" ".join(z.split()[:16]),
        tokens=collections.Counter(t for t in terms if t not in word.STOP),
    )


def run():
    docs = word.read("documents.csv") + word.read("extra.csv")
    src = orig.profiles()
    with concurrent.futures.ProcessPoolExecutor(6) as pool:
        records = list(pool.map(extract, docs, chunksize=6))
    groups = collections.defaultdict(dict)
    rows = []
    by = {(v["year"], v["cik"]): v for v in word.read("inputs.csv")}
    for d, v in zip(docs, records, strict=True):
        item = by[d["year"], d["cik"]]
        groups[int(d["year"]), item["sic"]][d["cik"]] = v
        rows.append(
            dict(
                year=d["year"],
                cik=d["cik"],
                tokens=v.get("words", 0),
                opening=v.get("opening", ""),
            )
        )
    orig.dump("structural-passages.csv", rows)
    similarity = {}
    for (year, sic), g in sorted(groups.items()):
        df = collections.Counter(w for v in g.values() for w in v.get("tokens", {}))
        for v in g.values():
            v["vector"] = {
                k: (1 + math.log(n)) * (1 + math.log((1 + len(g)) / (1 + df[k])))
                for k, n in v.get("tokens", {}).items()
                if df[k] > 1
            }
        for k, v in sorted(g.items()):
            for t, b in sorted(g.items()):
                if k >= t:
                    continue
                similarity[year, k, t] = {"peer": word.cos(v["vector"], b["vector"])}
    out = []
    panels = collections.defaultdict(list)
    for r in word.read("replay.csv") + [
        v for v in word.read("calls.csv") if v["mode"] == "open"
    ]:
        y = int(r["year"])
        if y < 2020:
            continue
        k = r["cik"]
        m = r["mode"]
        bank = src[y, r["sic"]]
        alt, _ = orig.select(y, bank, orig.ids(r), similarity, set())
        call = orig.call(m, [bank[a] for a in [k, *alt["peer"]]])
        v = dict(
            mode=m,
            year=y,
            cik=k,
            prior=r["proposed"],
            proposed=" ".join(alt["peer"]),
            text=r["peer"],
            anchored=call,
            actual=r.get("actual"),
        )
        out.append(v)
        if m != "open":
            panels[m].append(dict(r, anchored=call, choices={"anchored": alt["peer"]}))
    orig.dump("structural-calls.csv", out)
    stats = []
    for key, panel in panels.items():
        base = "v6" if key == "annual" else "third"
        stats.append(measure(key, panel, "anchored", base, []))
    orig.dump("structural-metrics.csv", stats)
    print(
        sum(bool(v["tokens"]) for v in rows),
        [(s["dataset"], s["n"], s["hits"], s["ref_hits"]) for s in stats],
    )


if __name__ == "__main__":
    run()
