"""Check sensitivities of earlier and still ungraded groups without any new observations."""

import gzip
from hashlib import sha256
from statistics import median
import sys

from review import C2, C3, C4, DAY, HERE, TEMP, inputs, label, records, same
from finance_check import alternatives, forecast

FIN = HERE / "finance"
MILLION = 1_000_000


def scenario(items, amount, model):
    group = [v[model] for v in items]
    for name, value in forecast(group).items():
        field = name if model == "base" else model + "_" + name
        assert str(value) == amount[field]
    cash = group[0]["cash"]
    reference = median(r["cash"] for r in group[1:])
    if model == "base":
        assert label(group) == amount["persistence"]
        same(cash, amount["fcf_margin_pct"], "0.00000051")
        same(reference, amount["peer_median_pct"], "0.00000051")
    same(cash - reference, amount["fcf_gap_pp" if model == "base" else model + "_gap_pp"], "0.00000051")


def historical():
    data = {r["cik"]: r for r in records(FIN / "capital-spending.csv")}
    raw = {
        r["cik"]: r
        for r in inputs(C4 / "final-baseline.jsonl.gz")
        if r["year"] == 2022 and r["cik"] in data
    }
    actual = {
        r["cik"]: r
        for r in records(C4 / "final-predictions.csv")
        if r["year"] == "2022" and r["cik"] in data
    }
    assert raw.keys() == actual.keys() == data.keys()
    members, tickers = {}, {}
    for k, line in data.items():
        tickers[line["issuer"]] = k
        assert (
            raw[k]["accession"] == line["accession"] and DAY(line["filed"]).isoformat() == raw[k]["filed"]
        )
        item = alternatives(raw[k])
        core = item["base"]
        capex = float(line["tangible_usd_m"])
        cash = float(line["operating_cash_usd_m"])
        same(core["rev"] / MILLION, line["sales_usd_m"])
        same(core["prior"] / MILLION, line["prior_sales_usd_m"])
        same(core["leverage"] * core["rev"] / MILLION / 100, line["model_debt_usd_m"])
        same(core["fcf"] / MILLION, cash - capex)
        all_outlays = capex + float(line["additional_usd_m"])
        broad = dict(core, cash=100 * (cash - all_outlays) * MILLION / core["rev"])
        members[k] = {"v6": core, "broader_Maxar_only": item["capex"], "broader_all": broad}
    checks = records(FIN / "capital-results.csv")
    for row in checks:
        k = tickers[row["issuer"]]
        group = [k, *actual[k]["peers"].split()]
        assert set(group) == data.keys()
        scenario([{"base": members[c][row["scenario"]]} for c in group], row, "base")
    print(len(data), "historical firms,", len(checks), "capital spending scenarios")


def pending(study, prefix, panel):
    calls = {r["cik"]: r for r in records(HERE / f"shadow-{panel}.csv")}
    source = {r["cik"]: r for r in inputs(study / f"{prefix}-baseline.jsonl.gz") if r["cik"] in calls}
    manual = {r["cik"]: r for r in records(FIN / "forward-inputs.csv") if r["panel"] == panel}
    reviewed = {r["cik"]: r for r in records(FIN / "forward-sensitivity.csv") if r["panel"] == panel}
    members, affected = {}, set()
    for k, row in source.items():
        values = alternatives(dict(roster_end=row["end"]) | row)
        core = values["base"]
        filing = core
        if values["capex_diff"]:
            affected.add(k)
            r = manual[k]
            assert row["accession"] == r["accession"] and DAY(r["filed"]).isoformat() == row["filed"]
            same(core["rev"] / MILLION, r["sales"])
            same(core["prior"] / MILLION, r["prior_sales"])
            same(core["leverage"] * core["rev"] / MILLION / 100, r["model_debt"])
            cash = core["cfo"] * core["rev"] / 100 / MILLION
            same(cash, r["operating_cash"])
            for tag, model in [("property_equipment_tag", "base"), ("productive_assets_tag", "capex")]:
                same(cash - values[model]["cash"] * core["rev"] / 100 / MILLION, r[tag])
            filing = dict(
                core, cash=(cash - float(r["cash_flow_statement_capex"])) * MILLION / core["rev"] * 100
            )
        members[k] = {"m": core, "swap": values["capex"], "statement": filing}
    assert manual.keys() == affected
    exposed = set()
    for k, c in calls.items():
        group = [k, *c["peers"].split()]
        if affected.intersection(group):
            exposed.add(k)
            row = reviewed[k]
            assert row["affected"].split() == sorted(affected.intersection(group))
            for model in ("m", "swap", "statement"):
                scenario([members[a] for a in group], row, model)
    assert reviewed.keys() == exposed
    print(panel, len(affected), "conflicting firms,", len(exposed), "exposed calls")


if __name__ == "__main__":
    historical()
    pending(C2, "forward", "original")
    pending(C3, "prospective", "screened")
    if "--sources" in sys.argv:
        for name in ("capital", "forward", "filings"):
            for f in records(FIN / f"{name}-sources.csv"):
                path = TEMP / "f011-cycle5-finance" / (f["url"].split("/")[-1] + ".gz")
                alternate = path.with_name(f["url"].split("/")[-2] + "_" + path.name)
                if alternate.exists():
                    path = alternate
                assert sha256(gzip.decompress(path.read_bytes())).hexdigest() == f["sha256_raw_htm"]
