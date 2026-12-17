"""Material examples. One-input sensitivities are separate from all locked estimates."""

from sys import argv

from documents import SEC, Prose, content
from interim import SOURCE, report
from review import (
    BASE,
    HERE,
    MATH,
    PRIMARY,
    D,
    baseline,
    key,
    models,
    read,
    save,
    statements,
)

PDEX, RMD, ARAY = "0000788920", "0000943819", "0001138723"
EXTREME, FOXX = "0001078271", "0002013807"
GROUPS = {
    202112: (PDEX, RMD, ARAY),
    202412: ("0000858877", "0000854775", EXTREME, FOXX),
}


def takeover():
    ungraded = [
        r for r in read(HERE / "calls.csv") if r["panel"] == "final" and not r["actual"]
    ]
    assert len(ungraded) == 3
    for r in ungraded:
        assert r["year"] == "202112" and "0000743316" in [r["cik"], *r["peers"].split()]
    for cik, accession in (
        ("0000743316", "0001193125-21-257603"),
        ("0000006281", "0001193125-21-257596"),
    ):
        (url,) = [r["url"] for r in SOURCE if accession.replace("-", "") in r["url"]]
        if "--archives" in argv:
            parser = Prose()
            parser.feed(content(url).decode())
            assert url.startswith(SEC + str(int(cik)) + "/")
            assert any(
                "On August 26, 2021" in line and "Maxim" in line and "completed" in line
                for line in parser.lines()
            )


def selected(path):
    return {
        key(r): r for r in statements(path) if r["cik"] in GROUPS.get(r["year"], ())
    }


def review():
    takeover()
    before = selected(BASE / "final-baseline.jsonl.gz")
    after = selected(BASE / "final-actual.jsonl.gz")
    rows, tests = [], []
    for slot, members in GROUPS.items():
        metrics = {}
        for k in members:
            record, next_year = before[slot, k], after[slot, k]
            item = baseline(record)
            metrics[k] = item["m"]
            _, prior, net = MATH["from_usd"](record, True)
            _, now, profit = MATH["from_usd"](next_year)
            _, comp, old = MATH["from_usd"](next_year, True)
            assert comp[-1] == item["sales"]
            rows.append(
                {
                    "slot": slot,
                    "cik": k,
                    "base_filed": record["filed"],
                    "fiscal": record["end"],
                    "url": report(record, record["end"], "10-K"),
                    "prior_sales": prior[-1],
                    "prior_income": net[-1],
                    "sales": item["sales"],
                    "income": item["net"],
                    "ocf": item["cash"],
                    "outlay": item["capex"],
                    "debt": round(item["debt"]),
                    "change_pp": round(metrics[k]["change"], 6),
                    "next_filed": next_year["filed"],
                    "next_fiscal": next_year["end"],
                    "next_url": report(next_year, next_year["end"], "10-K"),
                    "next_sales": now[-1],
                    "next_income": profit[-1],
                    "comparison_income": old[-1],
                }
            )
        calls = {
            r["cik"]: r
            for r in read(HERE / "calls.csv")
            if r["panel"] == "final" and int(r["year"]) == slot and r["cik"] in members
        }
        assert set(calls) == set(members)
        # Each stress changes the same company's amount across the group, one field at a time.
        changes = [("as_filed", None, None, D(0))]
        if slot == 202112:
            assert rows[0]["comparison_income"] == D(5821000) and rows[0][
                "income"
            ] == D(4450000)
            changes += [
                ("future_revision_forbidden", PDEX, "income", D(5821000 - 4450000)),
                ("tax_reserve", RMD, "income", D(248773000)),
                ("include_property", PDEX, "cash", D(-6499000)),
                ("notes_carrying", PDEX, "leverage", D(12835000 - 1236000 - 11535000)),
            ]
        else:
            assert 190000000 - 674000 - 1735000 == 9326000 + 178265000
            changes += [("debt_carrying", EXTREME, "leverage", D(674000 + 1735000))]
        for name, target, field, delta in changes:
            altered = {k: values.copy() for k, values in metrics.items()}
            if target:
                (row,) = [r for r in rows if r["slot"] == slot and r["cik"] == target]
                difference = 100 * delta / row["sales"]
                if field == "income":
                    for component in ("change", "margin"):
                        altered[target][component] += difference
                    altered[target]["earnings"] += 100 * delta / row["prior_income"]
                else:
                    altered[target][field] += difference
            for cik, c in calls.items():
                keys = [cik, *c["peers"].split()]
                assert set(keys) == set(members)
                expected, gaps = models([altered[k] for k in keys])
                if name == "as_filed":
                    assert all(c[k] == str(v) for k, v in expected.items())
                tests.append(
                    {
                        "slot": slot,
                        "scenario": name,
                        "cik": cik,
                        "score": expected["score"],
                        "v6": expected["v6"],
                        "persistence": expected["persistence"],
                        "candidate": expected[PRIMARY],
                        "actual": c["actual"],
                        "change_gap": round(gaps["change"], 6),
                        "fcf_margin": round(altered[cik]["cash"], 6),
                        "debt_to_sales": round(-altered[cik]["leverage"], 6),
                    }
                )
    save("examples.csv", rows)
    save("sensitivities.csv", tests)
    print(len(rows), "annual issuers and", len(tests), "comparisons including as filed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions.")
    review()
