"""Independent arithmetic on simulation and recording-day fixtures. No follow-up or network."""

import json
from collections import Counter
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256

from review import BASE as ROOT
from review import MATH, MODELS, read, statements
from review import models as forecast


def verify(folder, name):
    manifest = folder / (name + ".sha256")
    for line in manifest.read_text().splitlines():
        check, relative = line.split("  ", 1)
        assert sha256((folder / relative).read_bytes()).hexdigest() == check, relative
    return sha256(manifest.read_bytes()).hexdigest()


def synthetic(r):
    sales, income, ocf, capex, debt, assets, liabilities = (
        D(r[key])
        for key in ("sales", "profit", "ocf", "outlay", "debt", "assets", "liabilities")
    )
    previous, last = D(r["previous_sales"]), D(r["previous_earnings"])
    ratio = 100 * income / sales
    return {
        "sales": 100 * (sales - previous) / previous,
        "earnings": 100 * (income - last) / last,
        "margin": ratio,
        "change": ratio - 100 * last / previous,
        "cash": 100 * (ocf - abs(capex)) / sales,
        "leverage": -100 * debt / sales,
        "liquidity": assets / liabilities,
    }


def simulations():
    verify(ROOT, "controls")
    inputs = read(ROOT / "simulations.csv")
    results = read(ROOT / "simulation-results.csv")
    peers = [synthetic(p) for p in read(ROOT / "simulation-peers.csv")]
    assert (
        len(inputs)
        == len(results)
        == len({tuple(r.values())[1:10] for r in inputs})
        == 4410
    )
    anchor = forecast([peers[1]] * 4)[0]
    assert anchor["score"] == 50 and anchor["v6"] == "neutral"
    count = Counter()
    for r, actual in zip(inputs, results, strict=True):
        assert r["case"] == actual["case"] and actual["passed"] == "True"
        expected, gaps = forecast([synthetic(r), *peers])
        assert abs(gaps["change"] - D(r["gap_pp"])) < D("1e-10")
        for key in ("score", "v6", "persistence", "change_persistence"):
            assert str(expected[key]) == actual[key] == r["expected_" + key]
        count["change_conflicts"] += (
            expected["persistence"] != expected["change_persistence"]
        )
        count["opposite_v6"] += {expected["v6"], expected["persistence"]} == {
            "positive",
            "negative",
        }
    print(len(inputs), "simulated cases", dict(count))


def original(panel, prefix, n, when):
    folder = ROOT.parent / ("cycle-2" if panel == "original" else "cycle-3")
    digest = verify(folder, prefix)
    receipt = json.loads((folder / (prefix + "-record.json")).read_text())
    assert digest == receipt.get("seal", receipt.get("forecast_sha256"))
    assert receipt["pending"] == n and receipt["validation_credit"] == 0
    assert datetime.fromisoformat(receipt["recorded_utc"]) < when
    old = read(folder / (prefix + "-predictions.csv"))
    overlay = read(ROOT / f"shadow-{panel}.csv")
    assert len(old) == len(overlay) == n
    ids = {r["cik"] for r in old}
    records = {
        r["cik"]: r
        for r in statements(folder / (prefix + "-baseline.jsonl.gz"))
        if r["cik"] in ids
    }
    assert ids == set(records) and len(ids) == n
    for r in records.values():
        assert r["end"] == "2025-12-31" and r["filed"] <= when.date().isoformat()
    # Each calculation keeps its original financial inputs, including original panel sales choices.
    vectors = {k: MATH["metrics"](r)[0] for k, r in records.items()}
    count = Counter()
    for source, call in zip(old, overlay, strict=True):
        assert "actual" not in call
        for field, value in call.items():
            if field != "change_persistence" and (
                field != "change_spread" or field in source
            ):
                assert value == source[field]
        assert call["as_of"] == "12/12/2026" and call["deadline"] == "06/03/2028"
        assert call["accession"] == records[call["cik"]]["accession"]
        members = [call["cik"], *call["peers"].split()]
        assert 3 <= len(members) == len(set(members)) <= 4
        expected, gaps = forecast([vectors[k] for k in members])
        assert D(call["score"]) == expected["score"]
        assert abs(D(call["change_spread"]) - gaps["change"]) < D("1e-10")
        assert all(call[k] == expected[k] for k in MODELS)
        count[call["change_persistence"]] += 1
        count["conflicts"] += call["change_persistence"] != call["persistence"]
        count["vs_v6"] += call["change_persistence"] != call["v6"]
    print(panel, n, "pending", dict(count))
    return ids


def prospective():
    time, digest, name = (ROOT / "shadow.utc").read_text().strip().split("  ")
    assert name == "shadow.sha256" and digest == verify(ROOT, "shadow")
    when = datetime.fromisoformat(time)
    assert when.date().isoformat() == "2026-12-12"
    first = original("original", "forward", 95, when)
    second = original("screened", "prospective", 50, when)
    assert first.isdisjoint(second)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    simulations()
    prospective()
