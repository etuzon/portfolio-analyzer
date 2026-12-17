"""Post-grade bound for evidence processed but not retained in the recruitment panels."""

from sources10 import HERE, store, rows, ids


def attempted():
    records = [r for p in (HERE / "recruit").glob("**/attempts.csv") for r in rows(p)]
    return {r["cik"] for r in records if r["current_sic"]}


def indirect():
    seen = attempted()
    assert len(seen) == 1184
    cases = []
    for r in store.entries("final-grades.csv"):
        if r["sample"] != "final" or r["strict"] != "1":
            continue
        if r["actual"]:
            assert r["year"] == "2025"
        overlap = sorted(seen.intersection(ids(r)))
        cases.append(
            {
                **{
                    k: r[k]
                    for k in (
                        "year",
                        "cik",
                        "name",
                        "peers",
                        "third",
                        "accel",
                        "actual",
                    )
                },
                "screened_members": " ".join(overlap),
                "isolated": int(not overlap),
            }
        )
    return cases


if __name__ == "__main__":
    store.recorded("final", "final-results.sha256")
    data = indirect()
    assert len(data) == 211
    out = [r for r in data if r["isolated"]]
    paired = [r for r in out if r["actual"]]
    print(
        "Outside recruitment",
        len(out),
        "graded",
        len(paired),
        "hits",
        {m: sum(r[m] == r["actual"] for r in paired) for m in ("third", "accel")},
    )
    store.write("recruitment-exposure.csv", data)
