"""Verify the eBay correction, strict paired estimates and exploratory bias comparisons."""

from statistics import mean, median
from quarterly import EVENTS, CACHE, ISSUERS, D, indexed, records, same, stamp, words
import sys


def check():
    assert stamp(EVENTS, "scope") > stamp(EVENTS, "results")
    cases, calls, flags = [indexed(x) for x in ("cases", "predictions", "scope")]
    assert flags.keys() == calls.keys() == cases.keys()
    bad = {
        k
        for k, r in cases.items()
        if r["symbol"] == "EBAY" and r["issued"] <= "2023-07-26"
    }
    if "--sources" in sys.argv:
        found = set()
        for k, c in calls.items():
            text = words(CACHE / (c["symbol"] + c["issued"] + ".ex")).lower()
            if "revenue guidance is provided on an fx-neutral basis" in text:
                found.add(k)
        assert found == bad
    settled = {(cases[k]["symbol"], cases[k]["announced"]): k for k in bad}
    strict = set()
    for k, c in calls.items():
        f = flags[k]
        lag = [
            settled[c["symbol"], t]
            for t in c["past_results"].split()
            if c["adjusted_m"] and (c["symbol"], t) in settled
        ]
        assert f["ambiguous_basis"] == str(k in bad) and f["nominal_available"] == str(
            k not in bad
        )
        assert f["affected_lagged_calls"].split() == lag
        assert f["eligible_for_paired_test"] == str(k not in bad and not lag)
        if k not in bad and not lag:
            strict.add(k)
    assert len(strict) == 41 and len(bad) == 5
    for name, valid in (("paired", strict), ("nominal", calls.keys() - bad)):
        for r in records(EVENTS / f"scope-{name}.csv"):
            g, model = r["group"], r["model"]
            sub = [
                c
                for k, c in cases.items()
                if k in valid
                and c["phase"] == r["phase"]
                and (
                    g
                    in (
                        "all",
                        c["symbol"],
                        c["issued"][:4],
                        "Q" + str(int(c["end"][5:7]) // 3),
                    )
                    or g.startswith("without ")
                    and g.split()[-1] != c["symbol"]
                )
            ]
            assert int(r["n"]) == len(sub)
            assert int(r["direction_hits"]) == sum(
                c[model + "_direction"] == c["actual_direction"] for c in sub
            )
            if model != "always_up":
                same(r["mape_pct"], mean(abs(D(c[model + "_error_pct"])) for c in sub))
    base = [k for k in strict if cases[k]["announced"] < "2024-07-01"]

    def ratio(data):
        return median([D(calls[k]["raw_m"]) / D(cases[k]["actual_m"]) for k in data])

    final = {
        (c["symbol"], c["issued"]): k
        for k, c in calls.items()
        if c["phase"] == "final" and k in strict
    }
    assert len(final) == 22
    bias = records(EVENTS / "bias.csv")
    for r in bias:
        k = final.pop((r["symbol"], r["issued"]))
        c = calls[k]
        issuer = [i for i in base if cases[i]["symbol"] == r["symbol"]]
        assert len(issuer) == int(r["prior_count"])
        raw, actual = D(c["raw_m"]), D(cases[k]["actual_m"])
        expected = dict(
            raw=raw,
            rolling=D(c["adjusted_m"]),
            high=D(c["high_m"]),
            fixed=raw / ratio(issuer),
            pooled=raw / ratio(base),
        )
        for m, guess in expected.items():
            same(guess, r[m + "_m"], "1e-9")
            same(100 * abs(guess - actual) / actual, r[m + "_ape_pct"])
    assert not final
    for r in records(EVENTS / "bias-summary.csv"):
        sub = [c for c in bias if r["group"] in ("all", c["symbol"])]
        errors = [D(c[r["method"] + "_ape_pct"]) for c in sub]
        same(mean(errors), r["mape_pct"])
        assert int(r["rolling_wins"]) == sum(
            D(c["rolling_ape_pct"]) < e for c, e in zip(sub, errors)
        )
    gains = {
        s: mean(
            D(r["raw_ape_pct"]) - D(r["rolling_ape_pct"])
            for r in bias
            if s in ("all", r["symbol"])
        )
        for s in ("all", *ISSUERS)
    }
    assert min(gains.values()) > 0 and gains["all"] >= D(".5")
    print("Verified 43 nominal, 41 paired, 22 final, gains", gains)


if __name__ == "__main__":
    check()
