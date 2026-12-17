"""Reconcile selected original statement figures. Amounts in millions of USD."""

from collections import Counter
from decimal import Decimal as D

from debt import CALC, inputs
from intervals import connected, estimates
from oversight import HERE, read, save
from review import BASE, MODELS


def measurements():
    # Manually read the original interim reports indexed by supplement.csv and documents.csv.
    data = [
        ("Sonic", "0001628280-26-068200", "total", "11282.3", "11611.3", "159.4"),
        ("Vistra", "0001692819-26-000025", "total", "13154", "16004", None),
        ("Vistra", "0001692819-26-000025", "contracts", "12781", "15394", None),
        (
            "Hornbeck",
            "0000866829-26-000034",
            "accounting_acquirer",
            "545.545",
            "649.316",
            "-55.451",
        ),
        (
            "Hornbeck",
            "0000866829-26-000034",
            "invalid_legacy_helix_comparison",
            "957.312",
            "649.316",
            "-55.451",
        ),
        (
            "Getty",
            "0001628280-26-074191",
            "consolidated_manual_only",
            None,
            "689.700",
            "-654.702",
        ),
        (
            "Getty",
            "0001628280-26-074191",
            "attributable_manual_only",
            None,
            "689.700",
            "-654.906",
        ),
    ]
    urls = {
        r["accession"]: r["url"]
        for f in ("supplement", "documents")
        for r in read(HERE / (f + ".csv"))
    }
    for n, a, t, p, s, i in data:
        yield {
            "company": n,
            "accession": a,
            "basis": t,
            "prior_sales": p,
            "current_sales": s,
            "net": i,
            "growth": 100 * (D(s) - D(p)) / D(p) if p else None,
            "margin": 100 * D(i) / D(s) if i else None,
            "url": urls[a],
        }


def operating():
    facts = {r["cik"]: r for r in read(HERE / "debt.csv")}

    def check(k, **expected):
        for name, x in expected.items():
            assert D(facts[k][name]) == D(x), (k, name)

    check(
        "0001018724",
        sales=716924,
        operating=139514,
        investment=131819,
        fcf=7695,
        baseline=68836,
        pair=68836 - 440,
        current=2748,
        noncurrent=65648,
    )
    check(
        "0001326801",
        sales=200966,
        operating=115800,
        investment=69691,
        fcf=46109,
        baseline=59000 - 256,
    )
    check("0000051253", baseline=5637, pair=5994, current=1254, noncurrent=4740)
    check("0001567683", baseline=8674, pair=8674 - 70 + 2, current=708, noncurrent=7898)
    check("0001898496", baseline="1270.888", pair="1967.362", current="696.474")
    check("0000891103", baseline="3549.099", pair="3972.953", current="423.854")
    check("0001276187", baseline=68333, operating=10149, investment=6303, fcf=3846)
    check(
        "0001522727",
        baseline="2523.970",
        operating="394.262",
        investment="117.277",
        fcf="276.985",
    )
    assert D("3998.854") - D("423.854") - D("1.043") - D("24.858") == D("3549.099")
    # These are individual measurement sensitivities. Leave other issuers and both panels fixed.
    options = [
        ("original", "0001018724", "issuer_cash", "cash", 7695 + 3499),
        ("screened", "0001326801", "issuer_cash", "cash", 46109 - 2524),
        (
            "screened",
            "0000891103",
            "carrying_debt",
            "leverage",
            D("3549.099") + D("423.580"),
        ),
        (
            "screened",
            "0001898496",
            "carrying_debt",
            "leverage",
            D("1270.888") + D("696.474"),
        ),
    ]
    for panel, k, definition, field, amount in options:
        current, raw = inputs(panel)
        all_metrics = {c: CALC["metrics"](raw[c])[0] for c in raw}
        replacement = (
            D(amount) * (-100 if field == "leverage" else 100) / D(facts[k]["sales"])
        )
        for c, row in current.items():
            keys = [c, *row["peers"].split()]
            if k not in keys:
                continue
            alternative = [dict(all_metrics[x]) for x in keys]
            before = alternative[keys.index(k)][field]
            alternative[keys.index(k)][field] = replacement
            score, direction = CALC["score"](CALC["spreads"](alternative))
            yield {
                "panel": panel,
                "definition": definition,
                "issuer": k,
                "amount": amount,
                "field": field,
                "old_value": before,
                "new_value": replacement,
                "cik": c,
                "name": row["name"],
                "score": row["score"],
                "v6": row["v6"],
                "test_score": score,
                "test_direction": direction,
            }


def registrations():
    for panel in ("original", "screened"):
        path = BASE / ("q2-" + panel + ".csv")
        assert path.read_bytes() == (BASE / "registration" / path.name).read_bytes()
        current = read(path)
        locked = {
            r["cik"]: r for r in read(BASE / ("shadow-" + panel + ".csv")) if r["nine"]
        }
        assert {x["cik"] for x in current} == set(locked)
        for r in current:
            x = locked[r["cik"]]
            assert all(
                r[q] == x[q]
                for q in ("cik", "sic", "peers", "interim_accessions", "as_of", *MODELS)
            )
            assert (r["start"], r["end"], r["by"], r["status"]) == (
                "01/04/2027",
                "30/06/2027",
                "30/09/2027",
                "pending",
            )
            assert r["baseline"] == x["accession"]
        # A power diagnostic only. Finite-sample upper bounds on the lower endpoint,
        # maximising every pair independently without asserting feasible joint outcomes.
        links = connected(current)
        different = [i for i, r in enumerate(current) if r["nine"] != r["third"]]
        assert all(
            "neutral" in (current[i]["nine"], current[i]["third"]) for i in different
        )
        ideal = [dict(x, test=x["third"]) for x in current]
        for omit in [None, *different]:
            rows = [dict(x) for x in ideal]
            if omit is not None:
                rows[omit]["test"] = "neither"
            a, b = [
                estimates(rows, "test", groups)
                for groups in ([x["cik"] for x in current], links)
            ]
            yield {
                "panel": panel,
                "n": len(rows),
                "components": len(set(links)),
                "largest": max(Counter(links).values()),
                "differences": len(different),
                "different_groups": len({links[i] for i in different}),
                "forced_tie": rows[omit]["cik"] if omit is not None else "",
                "gains_if_all_others_won": b["third"] - b["nine"],
                "best_issuer_lower_pp": -a["high_third"],
                "best_linked_lower_pp": -b["high_third"],
            }


if __name__ == "__main__":
    save("measurements.csv", list(measurements()))
    save("individual.csv", list(operating()))
    save("power.csv", list(registrations()))
