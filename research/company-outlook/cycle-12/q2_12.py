"""Use disclosed Q2 standalone sales only at the existing known origin and accession."""

import gzip
import json
from collections import defaultdict

from checkpoint12 import OLD, D, read, sha, write
from inline12 import REV
from originals12 import R


def run():
    ac = {}
    for r in read(D.parent / "cycle-10/known-predictions.csv"):
        ids = [r["cik"], *r["peers"].split()]
        for c, a in zip(ids, r["second_accessions"].split(), strict=True):
            assert ac.setdefault((r["year"], c), a) == a
    inputs = read(OLD.parent / "inputs.csv")
    by = defaultdict(list)
    for r in inputs:
        if r["year"] < "2026":
            by[r["cik"]].append(r)
    rows = []
    for c, rr in sorted(by.items()):
        for arc in sorted(set(r["source"] for r in rr)):
            raw = gzip.decompress((R / arc / (c + ".gz")).read_bytes())
            obj = json.loads(raw)
            assert int(obj["cik"]) == int(c)
            data = defaultdict(list)
            for t in REV:
                amounts = obj["facts"].get("us-gaap", {}).get(t, {}).get("units", {})
                for v in amounts.get("USD", []) or amounts.get("usd", []):
                    y = v["end"][:4]
                    if (
                        ac.get((y, c)) == v["accn"]
                        and v.get("start") == y + "-04-01"
                        and v["end"] == y + "-06-30"
                        and v["form"] == "10-Q"
                        and v["filed"] <= y + "-12-12"
                    ):
                        data[y].append((t, v["val"]))
            for r in rr:
                if arc != r["source"]:
                    continue
                assert sha(raw) == r["digest"]
                y = r["year"]
                v = {x for t, x in data[y]}
                rows.append(
                    dict(
                        year=y,
                        cik=c,
                        acc=ac[y, c],
                        sales=v.pop() if len(v) == 1 else None,
                        tags=" ".join(sorted({t for t, x in data[y]})),
                        source=arc,
                        digest=r["digest"],
                    )
                )
    write(D / "q2.csv", rows)


if __name__ == "__main__":
    run()
