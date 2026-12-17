"""Print a short surrounding statement context for manual review of selected tags."""

import sys
from archive import HERE, MAT, INTEREST, IX, O, root, verify, population, records


def display(selected, kind, before=125, after=70):
    matched = {"maturity": MAT, "interest": INTEREST, "cash": O}[kind]
    refs = {(r["cik"], r["fact"], r["ref"]) for r in records(HERE / "ledger.csv") if r["tag"] == matched}
    for job in population():
        k = job[0]["cik"]
        if k not in selected:
            continue
        s, raw = verify(job)
        body = root(raw).find("{*}body")
        for f in body.iter(IX + "nonFraction"):
            if f.get("name") == "us-gaap:" + matched and (k, f.get("id", ""), f.get("contextRef")) in refs:
                f.text = " @" + (f.text or "")
        text = " ".join(" ".join(body.itertext()).split())
        print(int(k), s["name"][:15], s[kind], end=" ")
        print(" | ".join(text[max(0, i - before):i + after] for i, t in enumerate(text)
                         if t == "@" and text[i - 1:i] == " "))


if __name__ == "__main__":
    kind = sys.argv[1]
    selected = {r["cik"] for r in records(HERE / "sources.csv") if r[kind]}
    if sys.argv[2:]:
        selected &= {k.zfill(10) for k in sys.argv[2:]}
    display(selected, kind, 160 if kind == "maturity" else 50)
