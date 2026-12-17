"""Independent post-lock review of supplemental standalone quarterly isolation experiment."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256

from audit import normalize
from extracts import HERE, SALES, rows, save
from foreign import check, decode, seal
from obtain import R

B = HERE.parent / "quarter"
YEARS = (2011, 2019, 2026)
V = R / "f011-cycle11/second-vault"


def audit(item, quarter, sources):
    y = item["y"]
    k = item["k"]
    r = sources[k]
    if r["status"] != "ok":
        assert not item["values"]
        return
    raw = gzip.decompress((V / f"{k}.gz").read_bytes())
    assert sha256(raw).hexdigest() == r["digest"]
    metadata = json.loads(raw)
    assert int(k) == int(metadata["cik"])
    instant = ["Assets", "PropertyPlantAndEquipmentNet"]
    evidence = []
    for tag in (*instant, *SALES, "NetIncomeLoss", "ProfitLoss"):
        units = metadata["facts"].get("us-gaap", {}).get(tag, {}).get("units", {})
        for z in units.get("USD") or units.get("usd") or []:
            t = int(z["end"][:4])
            if t not in (y - 1, y) or z["accn"] != item["acc"] or z["form"] != "10-Q":
                continue
            if (
                z["filed"].replace("-", "") != item["filed"]
                or z.get("fp") != f"Q{quarter}"
            ):
                continue
            if tag in instant:
                if z.get("start") is not None or z["end"] != f"{y - 1}-12-31":
                    continue
            else:
                if (
                    z.get("start") != f"{t}-0{3 * quarter - 2}-01"
                    or z["end"] != f"{t}-0{3 * quarter}-30"
                ):
                    continue
            evidence.append(("us-gaap", "USD", tag, t, z["val"]))
    assert Counter(tuple(t) for t in item["values"]) == Counter(evidence)


def wave(y, raw=False):
    roster = {
        r["k"]: r
        for r in rows(B / "population.csv")
        if not r["reason"] and int(r["y"]) == y
    }
    assert set(roster).isdisjoint((B.parent / "excluded.txt").read_text().split())
    assert set(roster).isdisjoint(
        r["k"] for r in rows(B.parent / "blind/population.csv")
    )
    sources = {r["k"]: r for r in rows(B / "sources.csv")}
    base = json.loads(gzip.decompress((B / f"base-{y}.json.gz").read_bytes()))
    results = json.loads(gzip.decompress((B / f"outcome-{y}.json.gz").read_bytes()))
    assert set(roster) == {r["k"] for r in base}
    ledger = [
        {k: str(v) if v is not None else "" for k, v in r.items()}
        for r in results["rows"]
    ]
    sectors = defaultdict(list)
    valid = {}
    for entry in base:
        k = entry["k"]
        assert entry["y"] == y and all(
            entry[k2] == roster[k][k2] for k2 in ["acc", "filed", "sic"]
        )
        assert f"{y}0701" <= entry["filed"] <= f"{y}0915"
        if raw:
            audit(entry, 2, sources)
        d = decode(entry)
        if d:
            sectors[d["sic"]].append(d)
            valid[k] = d
    issued = {}
    for pool in sectors.values():
        unique = Counter(d["sales"] for d in pool)
        usable = [d for d in pool if unique[d["sales"]] == 1]
        if len(usable) < 3:
            continue
        for d in usable:
            issued[d["k"]] = [x for x in usable if d != x]
    assert set(issued) == set(results["data"]) == {r["cik"] for r in ledger}
    done = {}
    for k, r in results["data"].items():
        if not r.get("values"):
            assert "error" in r
            continue
        assert (
            r["y"] == y
            and f"{y}1001" <= r["filed"] <= f"{y}12{13 if y == 2026 else 31}"
        )
        if raw:
            audit(r, 3, sources)
        d = decode(r)
        if d and d["tags"] & valid[k]["tags"]:
            assert "error" not in r
            done[k] = d
        else:
            assert "error" in r
    yield from check(y, valid, done, ledger, roster, issued)


if __name__ == "__main__":
    seal(B, YEARS)
    ledger = []
    for year in YEARS:
        panel = list(wave(year, "--sources" in sys.argv))
        good = [r for r in panel if r["actual"]]
        print(year, len(panel), len(good), len({r["member_set"] for r in good}))
        for method in [
            "persistence",
            "normalized",
            "strict",
            "peer",
            "combined",
            "agree",
            "neutral",
        ]:
            print(
                method,
                sum(r[method] == r["actual"] for r in good),
                sum(bool(r[method]) for r in good),
            )
        ledger.extend(panel)
    save("quarter-checks.csv", map(normalize, ledger))
