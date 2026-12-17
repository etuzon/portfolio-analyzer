"""Offline quarterly replay, decision checks and supplemental disclosure comparisons."""
from collections import Counter
from hashlib import sha256
from statistics import mean, median

from calendar_check import check, span
from extract import CIKS, CUT, DAY, ROOT, read, save
from predict import predict

MODELS = ("last", "year", "growth", "raw", "corrected")
DIRECTIONS = ("down", "flat", "up")


def verify():
    for file in ("predictions.sha256", "revisions.sha256"):
        for line in (ROOT/file).read_text().splitlines():
            digest, path = line.split()
            assert sha256((ROOT/path).read_bytes()).hexdigest() == digest, path


def delta(a, b):
    return (DAY(a) - DAY(b)).days


def direction(value, year):
    return "up" if value > 1.01*year else "down" if value < 0.99*year else "flat"


def error(estimate, actual):
    assert min(estimate, actual) > 0
    return (estimate-actual)*100/actual


def grade(prediction, actual):
    issued, announced = prediction["issued"], actual["released"]
    assert actual["start"] <= issued < actual["end"] < announced <= CUT
    assert prediction["year_filed"] < issued
    assert 350 <= delta(actual["end"], prediction["year_end"]) <= 380
    observed = int(actual["released_usd"])/1e6
    year = float(prediction["year_m"])
    calls = dict(symbol=prediction["symbol"], split=prediction["split"], issued=issued,
                 announced=announced, end=actual["end"], days_in_quarter=span(actual),
                 days_to_end=delta(actual["end"], issued), days_to_result=delta(announced, issued),
                 filing_lag=delta(actual["filed"],announced), release=actual["accession"],
                 actual_m=observed, actual_direction=direction(observed, year),
                 position=("below" if observed<float(prediction["low_m"]) else
                           "above" if observed>float(prediction["high_m"]) else "inside"))
    for model in MODELS:
        point = prediction[model+"_m"]
        assert bool(point) == (model!="corrected" or prediction["split"] == "final")
        calls[model+"_error_pct"] = error(float(point),observed) if point else None
        calls[model+"_direction"] = direction(float(point),year) if point else None
    return calls


def stats(name, rows, model):
    observed = [r for r in rows if r[model+"_error_pct"] is not None]
    errors = [r[model+"_error_pct"] for r in observed]
    raw = [r["raw_error_pct"] for r in observed]
    matrix = Counter((r["actual_direction"], r[model+"_direction"]) for r in observed)
    result = dict(group=name, model=model, n=len(errors), signed=mean(errors), mape=mean(map(abs, errors)),
                  mape_minus_raw=mean(abs(x)-abs(y) for x,y in zip(errors, raw)),
                  beats_raw=sum(abs(x)<abs(y) for x,y in zip(errors, raw)),
                  ties_raw=sum(abs(x)==abs(y) for x,y in zip(errors, raw)),
                  direction_hits=sum(matrix[d,d] for d in DIRECTIONS),
                  reversals=matrix["up","down"]+matrix["down","up"],
                  **{f"{a}_pred_{p}":matrix[a,p] for a in DIRECTIONS for p in DIRECTIONS})
    return {k:round(v,7) if isinstance(v,float) else v for k,v in result.items()}


def compare(cases):
    groups = []
    for phase in ("early","final"):
        panel = [r for r in cases if r["split"]==phase]
        assert len(panel)==40
        selections = [("all",panel)]
        selections.extend((s,[r for r in panel if r["symbol"]==s]) for s in sorted(CIKS))
        selections.extend((y,[r for r in panel if r["issued"].startswith(y)]) for y in sorted(
            {r["issued"][:4] for r in panel}))
        selections.extend(("without "+s,[r for r in panel if r["symbol"]!=s]) for s in sorted(CIKS))
        for label,rows in selections:
            for model in MODELS if phase=="final" else MODELS[:-1]:
                groups.append(dict(phase=phase,**stats(label,rows,model)))
    save(ROOT/"summary.csv",groups)
    final = {(g["group"],g["model"]):g for g in groups if g["phase"]=="final"}
    gain = lambda s,m: final[s,m]["mape_minus_raw"]
    raw_min = min(gain("all",m) for m in MODELS[:3])
    wins = sum(min(gain(s,m) for m in MODELS[:3])>0 for s in CIKS)
    corrected = -gain("all","corrected")
    better = sum(gain(s,"corrected")<0 for s in CIKS)
    save(ROOT/"limits.csv", [
        dict(model="raw",gain_pp=raw_min,required_pp=1,issuers= wins,required=4,passes=raw_min>=1 and wins>=4),
        dict(model="corrected",gain_pp=corrected,required_pp=.5,issuers=better,required=5,passes=corrected>=.5 and better==5)])
    for split in ("early","final"):
        subset = [r for r in cases if r["split"]==split]
        print(split,Counter(r["position"] for r in subset), Counter(r["actual_direction"] for r in subset))
    for k in ("days_to_end","days_to_result","filing_lag"):
        values = [r[k] for r in cases]
        print(k,min(values),median(values),max(values),"positive",sum(v>0 for v in values))


def revisions(cases, predictions):
    events = []
    exhibits = {r["url"]:r for r in read(ROOT/"inputs/exhibits.csv")}
    for row in read(ROOT/"revisions.csv"):
        pred, = (p for p in predictions if (p["symbol"],p["issued"])==(row["symbol"],row["issued"]))
        case, = (r for r in cases if (r["symbol"],r["issued"])==(row["symbol"],row["issued"]))
        if row["symbol"]=="LULU":
            assert exhibits[row["url"]]["filed"] == row["update"]
        assert row["issued"] < row["update"] < case["end"]
        new = (int(row["low_m"])+int(row["high_m"]))/2 if row["low_m"] else None
        events.append(dict(symbol=row["symbol"], issued=row["issued"], update=row["update"],
                           days_left=delta(case["end"],row["update"]), original_m=pred["raw_m"],
                           revised_m=new, actual_m=case["actual_m"], original_error=case["raw_error_pct"],
                           revised_error=error(new,case["actual_m"]) if new else None))
    save(ROOT/"update-results.csv",events)
    matched = [r for r in events if r["revised_m"]]
    print("updates",len(matched),"paired MAPE",*[mean(abs(r[f+"_error"]) for r in matched)
                                                for f in ("original","revised")])


if __name__=="__main__":
    verify()
    predict()
    verify()
    check()
    actuals = read(ROOT/"reconciliation.csv")
    predictions = read(ROOT/"predictions.csv")
    cases = [grade(p,min((r for r in actuals if r["symbol"]==p["symbol"] and r["released"]>p["issued"]),
                         key=lambda r:r["released"])) for p in predictions]
    assert len(cases)==len({(r["symbol"],r["end"]) for r in cases})==80
    save(ROOT/"cases.csv",cases)
    compare(cases)
    revisions(cases,predictions)
