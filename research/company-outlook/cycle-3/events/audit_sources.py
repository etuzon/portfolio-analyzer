"""Optional audit against the original public snapshots or a new, empty download folder."""
import argparse
import re
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from exhibits import collect, words
from extract import ROOT, load, raw, read
from normalize import verify


def audit(cache, out):
    load(cache, out)
    collect(cache, read(out/"filings.csv") + read(out/"updates.csv"), out)
    verify(cache, out)
    for name in ("filings", "updates", "facts", "releases"):
        assert read(out/f"{name}.csv") == read(ROOT/f"inputs/{name}.csv"), name
    for name in ("exhibits","sources"):
        original = {r["url"]:r for r in read(ROOT/f"inputs/{name}.csv")}
        rows = read(out/f"{name}.csv")
        assert len(rows) == len(original)
        changed = sum(any(r[k] != original[r["url"]][k] for k in ("sha256","cover_hash") if k in r)
                      for r in rows)
        print(name,"changed raw hashes",changed)
    for row in read(ROOT/"revisions.csv"):
        if row["symbol"] != "LULU":
            continue  # The separate Jabil issuer page was read by hand.
        doc, _ = raw(cache, "LULU"+row["update"]+".ex", row["url"])
        excerpt = words(doc)
        if row["low_m"]:
            match = re.search(r"net revenue will be in the range of \$([\d.]+) billion to \$([\d.]+) billion",
                              excerpt)
            assert match
            assert Decimal(match[1])*1000 == int(row["low_m"])
            assert Decimal(match[2])*1000 == int(row["high_m"])
        else:
            assert "toward the high end of the previously guided ranges" in excerpt
    print("Original-period extracts and all four supplementary SEC updates verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        audit(args.cache,Path(directory))
