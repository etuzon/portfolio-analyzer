"""Run in order: lock, predict, early, final. Replay uses only the portable extracts."""
import sys
from records import PHASES, actuals, baselines, recorded, seal, stamp, verify
from predictions import freeze
from assessment import run
import controls


def lock():
    verify("controls.sha256")
    files = ["protocol.md","conditions.csv","universe.py","records.py","predictions.py","assessment.py",
             "annual.py","controls.sha256","simulation-results.csv","finance/diagnostic.md","events/protocol.md",
             "../graded-cases.csv","../cycle-2/excluded-ciks.txt","../cycle-2/labor.csv",
             "../cycle-3/conditions.csv","../cycle-3/additional-sources.csv"]
    for cycle, forward, scripts in [
        (2,"forward",("collect","roster","evidence","engine","forecast","evaluate","metrics")),
        (3,"prospective",("sources","panel","calls","study","prospective")),
    ]:
        prefix = f"../cycle-{cycle}/"
        files.extend(prefix + name + ".py" for name in scripts)
        files.extend(prefix + name for name in ("sources.csv","events/inputs/filings.csv",
                                                 forward+"-record.json",forward+".sha256"))
        files.extend(prefix + stage + "-" + part + ".csv" for stage in (*PHASES,forward)
                     for part in ("attempts","predictions","grades") if part != "grades" or stage != forward)
    files.extend("../../../app/"+name+".py" for name in ("main","providers","outlook_scoring","local_portfolio"))
    seal("protocol.sha256",files)
    print("Method locked",stamp("method","protocol.sha256"), flush=True)


def main(mode):
    if mode=="lock":
        lock()
    elif mode=="predict":
        baselines()
        freeze()
    elif mode in PHASES:
        actuals(mode)
        run(mode)
    elif mode in ("replay","archives"):
        times = [recorded(k,v+".sha256") for k,v in [
            ("method","protocol"),("forecasts","predictions"),("early","early-results"),("final","final-results")]]
        assert all(a < b for a,b in zip(times,times[1:]))
        controls.run()
        if mode=="archives":
            baselines()
        freeze()
        for phase in PHASES:
            if mode=="archives":
                actuals(phase)
            run(phase)
    else:
        raise ValueError("Expected lock, predict, early, final, replay or archives")


if __name__=="__main__":
    main(sys.argv[1] if len(sys.argv)>1 else "replay")
