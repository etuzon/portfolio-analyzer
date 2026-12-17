"""Additional checks after freezing forecasts. Keep relative sales direction separate from v6."""
from datetime import date
from decimal import Decimal
from statistics import mean, median

from extract import ROOT, CIKS, read, save


def millions(release, key="sales"):
    divisor = dict(millions=1, thousands=1000)[release["usd_unit"]]
    return Decimal(release[key]) / divisor


def sign(value, baseline):
    change = 100 * (value - baseline)
    return "up" if change > baseline else "down" if change < -baseline else "flat"


def check_rows():
    releases = read(ROOT/"inputs/releases.csv")
    predictions = read(ROOT/"predictions.csv")
    cases = read(ROOT/"cases.csv")
    reports = read(ROOT/"inputs/facts.csv")
    for symbol in CIKS:
        rows = [r for r in releases if r["symbol"] == symbol]
        history = []
        for left, right in zip(rows, rows[1:]):
            p, = (r for r in predictions if r["accession"] == left["accession"])
            case, = (r for r in cases if r["release"] == right["accession"])
            assert p["issued"] == case["issued"] == left["released"]
            assert case["announced"] == right["released"]
            observed = millions(right)
            assert Decimal(case["actual_m"]) == observed
            raw = (Decimal(left["next_low_m"]) + Decimal(left["next_high_m"])) / 2
            assert raw == Decimal(p["raw_m"])

            # Recover the original prior-year amount from the accession and duration.
            def amount(accession, lower, upper):
                item, = (r for r in reports if r["accn"] == accession and r["symbol"] == symbol
                         and lower <= (date.fromisoformat(r["end"])-date.fromisoformat(r["start"])).days+1 <= upper
                         and r["filed"] < p["issued"] and (date.fromisoformat(r["filed"])-date.fromisoformat(r["end"])).days < 90)
                return Decimal(item["val"])/1_000_000

            year = (amount(p["year_report"],335,395)-amount(p["subtract_9m"],250,300)
                    if p["subtract_9m"] else amount(p["year_report"],75,105))
            forecasts = dict(last=millions(left), year=year, raw=raw,
                             growth=millions(left)*year/millions(left,"comparable_prior"))
            assert case["actual_direction"] == sign(observed, year)
            earlier = [ratio for day,ratio in history if day < p["issued"]]
            assert len(earlier) == int(p["prior_settled"])
            if p["split"] == "final":
                forecasts["corrected"] = raw / median(earlier)
            else:
                assert not p["corrected_m"]
            for key, point in forecasts.items():
                assert abs(point-Decimal(p[key+"_m"])) < Decimal("1e-9")
                assert abs(100*(point/observed-1)-Decimal(case[key+"_error_pct"])) < Decimal("1e-10")
                assert sign(point, year) == case[key+"_direction"]
            history.append((case["announced"], raw/observed))
    print("80 paired rows verified in decimal arithmetic")


def classes():
    output = []
    for item in read(ROOT/"summary.csv"):
        if item["group"] != "all":
            continue
        labels = ("up","flat","down")
        counts = {(a,p):int(item[a+"_pred_"+p]) for a in labels for p in labels}
        assert sum(counts.values()) == int(item["n"])
        for d in labels:
            tp = counts[d,d]
            fn = sum(counts[d,p] for p in labels if p!=d)
            fp = sum(counts[a,d] for a in labels if a!=d)
            output.append(dict(phase=item["phase"], model=item["model"], direction=d, tp=tp, fp=fp, fn=fn,
                               recall=tp/(tp+fn), f1=2*tp/(2*tp+fp+fn)))
        for r in output[-3:]:
            r["balanced_accuracy"] = mean(x["recall"] for x in output[-3:])
            r["macro_f1"] = mean(x["f1"] for x in output[-3:])
    save(ROOT/"direction.csv",output)


if __name__ == "__main__":
    check_rows()
    classes()
