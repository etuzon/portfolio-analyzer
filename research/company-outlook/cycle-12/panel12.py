"""Provide only annual Item 1 and pre-origin 10-K references to an outcome-blind classifier."""

import gzip
import html
import re
from pathlib import Path

from checkpoint12 import OLD, D, read, sha, write


def business(raw):
    s = raw.decode("utf-8", "replace")
    s = re.sub(
        r"<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        s,
        flags=re.I | re.S,
    )
    s = re.sub(r"</?(?:div|p|br|tr|h\d|li|hr)\b[^>]*>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]*>", "", s))
    s = "\n".join(" ".join(t.split()) for t in s.splitlines() if t.strip())
    pat = r"(?im)^item\s*1[. :–—\-\n]*(?:description of (?:our )?)?business[ .:]*$"
    pieces = []
    for m in re.finditer(pat, s):
        end = re.search(r"(?im)^item\s*1[. ]*a[. :–—\-\n]*risk factors[ .:]*$", s[m.end() :])
        if end and end.start() > 1300:
            pieces.append(s[m.end() : m.end() + end.start()])
    if not pieces:
        matches = list(re.finditer("item +1[. ]+business", s, re.I))
        if matches:
            return s[matches[-1].start() :][:50000]
        return s[:60000]
    return max(pieces, key=len)


if __name__ == "__main__":
    p = Path("/tmp/c12-expert")
    p.mkdir(exist_ok=True)
    annual = {r["acc"]: r for r in read(OLD.parent / "documents.csv")}
    roster = []
    for r in read(OLD.parent / "inputs.csv"):
        if r["year"] != "2024" or r["sic"] not in ("4213", "1389", "3714", "7389"):
            continue
        src = annual[r["a"]]
        raw = gzip.decompress(
            (D.parents[2] / ".runtime/f011-cycle11/annual" / (r["a"] + ".gz")).read_bytes()
        )
        assert src["sha256"] == sha(raw) and src["cik"] == r["cik"] and r["afiled"] <= "2024-12-12"
        body = business(raw)
        (p / (r["cik"] + ".txt")).write_text(body)
        roster.append(
            {k: r[k] for k in ("cik", "name", "sic", "a", "afiled")}
            | dict(url=src["url"], sha256=sha(raw), passage=sha(body.encode()))
        )
    write(p / "inputs.csv", roster)
    write(D / "expert_inputs.csv", roster)
    print(len(roster))
