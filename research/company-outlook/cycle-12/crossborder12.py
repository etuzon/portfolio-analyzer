"""Input-year, metadata-only availability audit. Never join to subsequent survival or outcomes."""

import json
import sys
from datetime import UTC, datetime

import httpx

from checkpoint12 import D, sha, write

A = D.parents[2] / ".runtime/f011-cycle12-int"


def main():
    src = []
    overall = []
    used = set()
    for year in (2021, 2022, 2023, 2024):
        url0 = f"https://filings.xbrl.org/indexes/filings-{year}.json"
        file = A / f"index{year}"
        time0 = A / f"stamp{year}"
        if sys.argv[1:] == ["--collect"] and not file.exists():
            r = httpx.get(url0, timeout=90, follow_redirects=True)
            r.raise_for_status()
            assert "data" in r.json()
            file.write_bytes(r.content)
            time0.write_text(datetime.now(UTC).isoformat())
        raw = file.read_bytes()
        rows = json.loads(raw)
        src.append(
            dict(
                year=year,
                url=url0,
                sha256=sha(raw),
                records=len(rows["data"]),
                retrieved=time0.read_text(),
            )
        )
        entities = {r["id"]: r["attributes"]["identifier"] for r in rows["included"]}
        cut = f"{year + 1}-06-30"
        views = {
            t: set()
            for t in ["december", "indexed", "authority", "same_country_date", "both", "clear"]
        }
        entries = 0
        for r in rows["data"]:
            x = r["attributes"]
            if x["period_end"] != f"{year}-12-31":
                continue
            entries += 1
            lei = entities[r["relationships"]["entity"]["data"]["id"]]
            views["december"].add(lei)
            indexed = x["period_end"] < x["date_added"][:10] <= cut
            published = x.get("published") and x["period_end"] < x["published"][:10] <= cut
            if indexed:
                views["indexed"].add(lei)
            if published:
                views["authority"].add(lei)
                views["same_country_date"].add((x["country"], lei))
                if indexed:
                    views["both"].add(lei)
                if not x["error_count"] and not x["inconsistency_count"]:
                    views["clear"].add(lei)
        fresh = views["authority"] - used
        used.update(fresh)
        overall.append(
            dict(
                year=year,
                dec_records=entries,
                dec_entities=len(views["december"]),
                indexed=len(views["indexed"]),
                authority=len(views["authority"]),
                authority_triples=len(views["authority"]) // 3,
                authority_clear=len(views["clear"]),
                both=len(views["both"]),
                not_seen_at_an_earlier_authority_date=len(fresh),
                cumulative=len(used),
                cumulative_ceiling=len(used) // 3,
            )
        )
    write(D / "international.csv", overall)
    write(D / "international_sources.csv", src)
    print(overall)


if __name__ == "__main__":
    main()
