"""Record each retained identifier once per input-year without reading or joining later outcomes."""

import json
from collections import defaultdict

from checkpoint12 import D, read, sha, write
from crossborder12 import A


def run():
    rows = []
    unique = set()
    timely = set()
    both = set()
    for result in read(D / "international_sources.csv"):
        year = int(result["year"])
        b = (A / f"index{year}").read_bytes()
        assert sha(b) == result["sha256"]
        docs = json.loads(b)
        keys = {x["id"]: x["attributes"]["identifier"] for x in docs["included"]}
        cutoff = f"{year + 1}-06-30"
        pool = defaultdict(set)
        early = defaultdict(set)
        for r in docs["data"]:
            x = r["attributes"]
            end = f"{year}-12-31"
            if (
                x["period_end"] != end
                or not x["published"]
                or not end < x["published"][:10] <= cutoff
            ):
                continue
            k = keys[r["relationships"]["entity"]["data"]["id"]]
            unique.add(k)
            if x["error_count"] or x["inconsistency_count"]:
                continue
            timely.add(k)
            pool[x["country"]].add(k)
            if end < x["date_added"][:10] <= cutoff:
                both.add(k)
                early[x["country"]].add(k)
        for country, m in sorted(pool.items()):
            rows.append(
                dict(
                    year=year,
                    country=country,
                    entities=len(m),
                    timely_index=len(early[country]),
                    distinct_authority=len(unique),
                    cumulative_without_recorded_errors=len(timely),
                    bound=len(timely) // 3,
                    cumulative_also_indexed=len(both),
                    indexed_bound=len(both) // 3,
                )
            )
    write(D / "reserve_limits.csv", rows)
    print(rows[-1])


if __name__ == "__main__":
    run()
