"""Post-lock correction for the eBay footnote and diagnostic for a common guidance bias."""
from statistics import mean, median
import sys

import study as s
from sources import ROOT, CACHE, words, read
from predict import seal
import sensitivity

FX = "revenue guidance is provided on an fx-neutral basis"


def check_archive():
    return [r["accession"] for r in read(s.INPUT / "releases.csv")
            if FX in words((CACHE / (r["symbol"] + r["released"] + ".ex")).read_bytes()).lower()]


def main(record=False, archive=False):
    assert s.digest_receipt("method") < s.digest_receipt("predictions") < s.digest_receipt("results")
    if not record:
        assert s.digest_receipt("results") < s.digest_receipt("scope")
    calls = {r["accession"]: r for r in read(ROOT / "predictions.csv")}
    data = read(ROOT / "cases.csv")
    flags = [r["accession"] for r in data if r["symbol"] == "EBAY" and r["issued"] <= "2023-07-26"]
    assert len(flags) == 5
    if archive:
        assert flags == check_archive()
    affected = {(r["symbol"], r["announced"]): r["accession"] for r in data if r["accession"] in flags}
    inventory, strict, nominal = [], [], []
    for r in data:
        call = calls[r["accession"]]
        lag = [affected[r["symbol"], stamp] for stamp in call["past_results"].split()
               if (r["symbol"], stamp) in affected and r["phase"] == "final"]
        conflict = r["accession"] in flags
        inventory.append(dict(symbol=r["symbol"], issued=r["issued"], phase=r["phase"], accession=r["accession"],
                              ambiguous_basis=conflict, affected_lagged_calls=" ".join(lag),
                              nominal_available=not conflict, eligible_for_paired_test=not (conflict or lag)))
        if conflict:
            continue
        for k, v in r.items():
            if k.endswith("_error_pct") and v:
                r[k] = float(v)
        nominal.append(r)
        if not lag:
            strict.append(r)
    paired = list(s.metrics(strict))
    # The standalone midpoint does not use any lagged corrections.
    midpoint = [r for r in s.metrics(nominal) if r["model"] != "adjusted"]
    paired_limits = s.compare.decide(paired)
    nominal_limits = s.compare.decide(midpoint + [r for r in paired if r["model"] == "adjusted"])
    limits = [dict(sample="paired", **r) for r in paired_limits]
    limits += [dict(sample="all nominal", **r) for r in nominal_limits if r["model"] == "raw"]
    reuse = [r for r in read(ROOT / "overlap.csv") if any(
        (r["symbol"], r["issued"]) == (c["symbol"], c["issued"]) for c in strict)]
    samples = sensitivity.diagnostics(strict, reuse)
    bias = []
    for group in ("all", *s.CIKS):
        # Hold the numerator/denominator convention fixed. No tuning or final-period fitting.
        early = [r for r in strict if r["announced"] < s.SPLIT and (group == "all" or r["symbol"] == group)]
        ratios = [float(calls[r["accession"]]["raw_m"]) / float(r["actual_m"]) for r in early]
        ratio = median(ratios)
        if group == "all":
            pooled = ratio
        for r in strict:
            if r["phase"] != "final" or group != r["symbol"]:
                continue
            c = calls[r["accession"]]
            mid, actual = float(c["raw_m"]), float(r["actual_m"])
            estimates = dict(raw=mid, high=float(c["high_m"]), pooled=mid/pooled, fixed=mid/ratio,
                             rolling=float(c["adjusted_m"]))
            bias.append(dict(symbol=group, issued=c["issued"], prior_count=len(early), fixed_ratio=ratio,
                             pooled_ratio=pooled, **{k + "_m": v for k, v in estimates.items()},
                             **{k + "_ape_pct": 100 * abs(v-actual)/actual for k, v in estimates.items()}))
    stats = []
    for group in ("all", *s.CIKS):
        rows = [r for r in bias if group in ("all", r["symbol"])]
        for m in ("raw", "high", "pooled", "fixed", "rolling"):
            errors = [r[m+"_ape_pct"] for r in rows]
            stats.append(dict(group=group, method=m, n=len(errors), mape_pct=mean(errors),
                              rolling_wins=sum(r["rolling_ape_pct"] < r[m+"_ape_pct"] for r in rows)))
    files = ["scope.py", "results.sha256", "results.utc"]
    for name, rows in (("scope", inventory), ("scope-paired", paired), ("scope-nominal", midpoint),
                       ("scope-limits", limits), ("scope-sensitivity", samples),
                       ("bias", bias), ("bias-summary", stats)):
        files.append(s.reproduce(name, rows, record))
    if record:
        seal("scope.sha256", files)
    print(len(nominal), "nominal ranges,", len(strict), "paired comparisons.", limits)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    main(sys.argv[1:] == ["--record"], "--sources" in sys.argv)
