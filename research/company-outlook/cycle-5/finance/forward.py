"""Read the frozen panels and test two capital spending definitions without observing results."""

import sys
from decimal import Decimal as D

from capital import MILLION, verify_archive
from recording import prospective
from review import CAPEX, CASH, HERE, MATH, ROOT, day, forecast, read, save, statements


def audit_panel(panel, folder, prefix):
    calls = read(ROOT / f"shadow-{panel}.csv")
    inputs = {r["cik"]: r for r in read(HERE / "forward-inputs.csv") if r["panel"] == panel}
    links = read(HERE / "forward-sources.csv")
    ids = {call["cik"] for call in calls}
    raw = {
        r["cik"]: r
        for r in statements(ROOT.parent / folder / f"{prefix}-baseline.jsonl.gz")
        if r["cik"] in ids
    }
    members = {}
    conflicts = set()
    for k, r in raw.items():
        m, sales, _ = MATH["metrics"](r)
        members[k] = {"m": m, "swap": m, "statement": m}
        get, rev, _ = MATH["from_usd"](r)
        first, other = [get(tag) for tag in CAPEX]
        if first[:2] != rev[:2] or other[:2] != rev[:2] or abs(first[-1]) == abs(other[-1]):
            continue
        conflicts.add(k)
        manual = inputs[k]
        assert manual["accession"] == r["accession"] and manual["filed"] == day(r["filed"])
        path = f"/data/{int(k)}/" + r["accession"].replace("-", "") + "/"
        assert sum(path in row["url"] for row in links) == 1
        _, prior_sales, _ = MATH["from_usd"](r, True)
        assert sales == MILLION * D(manual["sales"])
        assert prior_sales[-1] == MILLION * D(manual["prior_sales"])
        assert abs(first[-1]) == MILLION * D(manual["property_equipment_tag"])
        assert abs(other[-1]) == MILLION * D(manual["productive_assets_tag"])
        assert -100 * MILLION * D(manual["model_debt"]) / sales == m["leverage"]
        cash = get(CASH)[-1]
        assert cash == MILLION * D(manual["operating_cash"])
        assert m["cash"] == 100 * (cash - abs(first[-1])) / sales
        members[k]["swap"] = dict(m, cash=100 * (cash - abs(other[-1])) / sales)
        statement = MILLION * D(manual["cash_flow_statement_capex"])
        members[k]["statement"] = dict(m, cash=100 * (cash - statement) / sales)

    assert set(inputs) == conflicts
    for call in calls:
        keys = [call["cik"], *call["peers"].split()]
        affected = sorted(conflicts.intersection(keys))
        if not affected:
            continue
        row = {"panel": panel, "cik": call["cik"], "name": call["name"], "affected": " ".join(affected)}
        for name in ("m", "swap", "statement"):
            result, gaps = forecast([members[k] for k in keys], name)
            if name == "m":
                assert result["cash_persistence"] == call["cash_persistence"]
                assert result["score"] == D(call["score"])
            row[name + "_gap_pp"] = round(gaps["cash"], 6)
            row.update({name + "_" + k: result[k] for k in ("score", "v6", "cash_persistence")})
        yield row


def run():
    prospective()
    assert D("74.690") - D("11.133") == D("63.557")
    assert D("144.018") - D("7.416") - D("1.440") == D("135.162")
    assert D("454.3") - D("140.6") == D("313.7")
    assert D("3532.0") + D("54.7") == D("3586.7")
    output = []
    for kind, folder, prefix in (
        ("original", "cycle-2", "forward"),
        ("screened", "cycle-3", "prospective"),
    ):
        results = list(audit_panel(kind, folder, prefix))
        for case in ("swap", "statement"):
            print(
                kind,
                len(results),
                "groups exposed",
                case,
                {
                    k: sum(r["m_" + k] != r[case + "_" + k] for r in results)
                    for k in ("score", "v6", "cash_persistence")
                },
            )
        output.extend(results)
    save("forward-sensitivity.csv", output)
    if sys.argv[1:] == ["--sources"]:
        verify_archive("forward-sources.csv")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    run()
