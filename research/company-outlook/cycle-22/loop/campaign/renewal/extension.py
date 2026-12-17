"""Supplement the unchanged sensitivity protocol. Run only after the Director's test gate."""
import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sensitivity import collect, rows, report, compare, clusters, DRAWS, SEED


def extend(pairs):
    for r, p, y in pairs:
        p["history_mean"] = sum(float(r["c_profit_"+k]) for k in ("q1","q2","q3"))/3
    scores = compare(pairs)
    controls = sorted(scores.keys() - {"candidate"})
    y = np.array([v for _,_,v in pairs])
    x = np.array([[p[k] for k in ["candidate", *controls]] for _,p,_ in pairs])
    error = x-y[:,None]
    absolute = abs(error)
    diff = absolute[:,[0]] - absolute[:,1:]
    sign = (np.sign(x) == np.sign(y[:,None])).astype(float)
    groups = [clusters(pairs,k) for k in ("group","year")]
    rng = np.random.default_rng(SEED)
    samples = []
    for _ in range(DRAWS):
        weights = np.ones(len(pairs),dtype=int)
        for ix in groups:
            n = int(ix.max())+1
            weights *= np.bincount(rng.integers(n,size=n), minlength=n)[ix]
        if not weights.sum():
            continue
        idx = np.repeat(np.arange(len(weights)),weights)
        values = np.array([absolute[idx].mean(0),np.median(absolute[idx],axis=0),
                           error[idx].mean(0),sign[idx].mean(0)*100])
        samples.append(values[:,[0]] - values[:,1:])
    bounds = np.quantile(samples,[.025,.975],axis=0)
    intervals = {k:dict(zip(["mae","median","bias","direction_pp"],bounds[:,:,j].T.tolist()))
                 for j,k in enumerate(controls)}
    omit = {}
    for key in ("id","sector","group","year"):
        ids = clusters(pairs,key)
        changes = np.array([diff[ids!=i].mean(axis=0) for i in np.unique(ids)])
        omit[key] = {k:[float(changes[:,j].min()),float(changes[:,j].max())]
                     for j,k in enumerate(controls)}
    per_year = {year:compare([t for t in pairs if t[0]["year"]==year])
                for year in sorted({r["year"] for r,_,_ in pairs})}
    return dict(history_mean=scores["history_mean"],intervals=intervals,omit=omit,per_year=per_year)


if __name__ == "__main__":
    from campaign import GATES
    gate = (HERE/"30-gate.json").read_bytes()
    if sha256(gate).hexdigest()!=GATES[30] or json.loads(gate)["decision"]["action"]!="test":
        raise ValueError("Director decision required")
    data=rows()
    primary=report(data)
    if primary.get("skip") or primary["matched"]!=332:
        raise ValueError("Coverage changed")
    pairs,_=collect(data)
    extra=extend(pairs)
    if not np.allclose(extra["intervals"]["flat"]["mae"],primary["stability"]["interval"]):
        raise ValueError("Uncertainty mismatch")
    print(json.dumps(dict(primary=primary,extra=extra),indent=2,allow_nan=False))
