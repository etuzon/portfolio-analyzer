"""Only the local receipts explicitly named in the cycle. No application imports."""

from pathlib import Path
from collections import defaultdict, Counter
from hashlib import sha256
from datetime import datetime, UTC
from math import isclose
from decimal import Decimal
import csv, gzip, json

here = Path(__file__).resolve().parent.parent
repo = here.parents[2]
runtime = repo / ".runtime"
assert __debug__


def rows(name):
    with (here / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def index(name, *cols):
    rr = rows(name)
    d = {tuple(r[k] for k in cols): r for r in rr}
    assert len(d) == len(rr), (name, cols)
    return d


def digest(raw):
    return sha256(raw).hexdigest()


def archive(path, expected):
    p = (runtime / path).resolve()
    assert p.is_relative_to(runtime)
    result = gzip.decompress(p.read_bytes())
    assert digest(result) == expected, path
    return result


def same(row, /, **fields):
    for k, expected in fields.items():
        if expected is None:
            expected = ""
        value = row[k]
        if isinstance(expected, str):
            ok = value == expected
        else:
            ok = value != "" and isclose(
                float(value), expected, abs_tol=2e-12, rel_tol=2e-12
            )
        assert ok, (k, expected, value, list(row.values())[:6])


def locks():
    for file in [
        "prior",
        "../cycle-12/qa/production",
        "protocol",
        "initial/inputs",
        "inputs",
        "train",
        "forward",
        "hindcasts",
        "known",
        "controls",
        "peers/selection",
        "peers/review",
        "peers/challenge",
        "finance/plan",
        "finance/second",
        "finance/controls",
        "finance/files",
        "handoff",
    ]:
        path = here / (file + ".sha256")
        lines = path.read_text().splitlines()
        for l in lines:
            d, name = l.split("  ", 1)
            base = (
                repo if file == "prior" or file.endswith("production") else path.parent
            )
            p = base / name
            if file.startswith("initial/") and not p.exists():
                p = here / name
            assert digest(p.read_bytes()) == d, (file, p)
        if file in ("prior", "../cycle-12/qa/production"):
            print(file, len(lines))
    for t in rows("reading.csv"):
        assert digest((repo / t["path"]).read_bytes()) == t["sha256"]
    stamps = [
        datetime.fromisoformat((here / (n + ".utc")).read_text().strip())
        for n in (
            "protocol",
            "initial/inputs",
            "inputs",
            "train",
            "forward",
            "hindcasts",
            "known",
        )
    ]
    assert sorted(set(stamps)) == stamps
    p = rows("../cycle-12/prior_calls.csv")
    n = rows("../cycle-12/forward/forecasts.csv")
    assert (
        len(p) == 409
        and len(n) == 1702
        and all(v["status"] == "pending" for v in p + n)
    )
    for r in n:
        assert datetime.strptime(r["open"], "%d/%m/%Y").date() > stamps[-1].date()
    active = [t for t in p if t["panel"].startswith(("annual", "guidance"))]
    assert len(active) == 151
    ids = {k for t in active for k in [t["cik"], *t["peers"].split()]}
    ck = rows("checkpoint.csv")
    assert {r["cik"] for r in ck} == ids and len(ids) == len(ck)
    for r in ck:
        c = r["cik"]
        key = Path("f011-cycle13-check") / (c + ".gz")
        raw = json.loads(archive(key, r["sha256"]))
        assert int(raw["cik"]) == int(c)
        recent = raw["filings"]["recent"]
        assert max(recent["acceptanceDateTime"]) == r["latest"] < "2026-12-12T18:29:09"
        assert max(recent["filingDate"]) == r["filed"] < "2026-12-12"
        assert all(u["filingTo"] < "2026-12-12" for u in raw["filings"]["files"])
        assert (runtime / key).with_suffix(".utc").read_text().strip() == r["received"]
        assert (
            r["received"].startswith("2026-12-13")
            and datetime.fromisoformat(r["received"]) < stamps[0]
        )
        assert r["url"] == f"https://data.sec.gov/submissions/CIK{c}.json"
    print(
        "Checkpoint histories",
        len(ids),
        "for",
        len(active),
        "eligible original panels’ calls. Latest",
        max(r["latest"] for r in ck),
    )
    f = rows("../cycle-12/forward/members.csv")
    m = {r["cik"]: r for r in f if r["role"] == "target" and r["form"] == "10-K"}
    old = index("../cycle-11/inputs.csv", "year", "cik")
    proxy = {
        (r["year"], r["cik"]): r
        for name in ("early", "final")
        for r in rows(f"../cycle-8/{name}-grades.csv")
    }
    orig = {r["cik"]: r for r in n if r["horizon"] == "Q3_2027"}
    allrows = index("population.csv", "year", "cik")
    assert set(allrows) == {k for k in old if k[0] not in ("2019", "2026")} | {
        ("2026", k) for k in m
    }
    for (y, c), r in allrows.items():
        forward = y == "2026"
        a, b = (m[c], orig[c]) if forward else (old[y, c], proxy[y, c])
        same(
            r,
            q3=a["q3" if forward else "q"],
            name=a["name"],
            sic=a["sic"],
            third=b["third"],
            peers=b["peers"],
            cohort=a["cohort"] if forward else "history",
        )
    linked = index("overlap.csv", "cik")
    assert len(m) == len(linked) == 181
    for (c,), r in linked.items():
        for h in ("q1", "fy"):
            (source,) = [t for t in p + n if t["panel"] == r[h] and t["cik"] == c]
            assert source["peers"] == r["peers"]
            assert source.get("horizon", h.upper() + "_2027") == h.upper() + "_2027"
            if "horizon" not in source:
                assert source["panel"].startswith(("Q1", "q1", "forward"))
        assert r["independent_increment"] == "0"
    print(
        "Reconciled prior calls",
        len(n) + len(p),
        "origin rows",
        len(allrows),
        "supplement targets",
        len(m),
    )


if __name__ == "__main__":
    locks()
