"""Recompute historical warnings and compare them on common outcomes."""
from collections import Counter
from math import sqrt
import csv
from issue import HERE, D, day, rows, change, flag, METHODS, issue

def save(file, output):
    with (HERE/file).open("w",newline="") as f:
        w=csv.DictWriter(f, list(output[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(output)

frozen=rows('warnings.csv')
assert frozen==[{k:('' if v is None else str(v)) for k in frozen[0] for v in [rec.get(k)]} for rec in issue()]
samples=rows('sample.csv')
documents={r["id"]:r for r in rows("output_sources.csv")}
grades=[]
for x, c, a in zip(samples, frozen, rows("annual.csv"), strict=True):
    assert x["id"]==c["id"]==a["id"]
    delta=actual=severe=days=None
    if a['original']:
        base=(D(a['prior_sales']),D(a['prior_ebit']))
        matches=base==(D(a['first_sales']),D(a['first_ebit']))
        assert int(a["qualifies"])==matches
        release=day(documents[a['release']]['document_date'])
        cutoff=day(x['cutoff'])
        assert release.year==cutoff.year+2 and day(documents[a["original"]]["document_date"]).year==cutoff.year+1
        days=(release-cutoff).days
        now=D(a['ebit'])
        delta=change((D(a['sales']),base[0],now,base[1]))
        if matches:
            actual=flag(delta)
            severe=int(now<0<base[1])
        delta=round(delta,6)
    grades.append(dict(id=x["id"],cutoff=x["cutoff"],days=days,reported_pp=delta,event=actual,crossing=severe,
                      **{k:int(c[k]) if c[k] else None for k in METHODS}))

def rate(a,n):
    if n: return a/n

def wilson(a,n):
    if not n: return None,None
    p=a/n
    z=1.959963984540054
    c=p+z*z/2/n
    b=z*sqrt(p*(1-p)/n+z*z/(4*n*n))
    return tuple(max(0,min(v/(1+z*z/n),1)) for v in (c-b,c+b))

def summary(year,rows,method):
    issued=[r for r in rows if r[method]!=None]
    graded=[r for r in issued if r["event"]!=None]
    count=Counter((r["event"],r[method]) for r in graded)
    tp,fn,fp,tn=map(count.__getitem__,((1,1),(1,0),(0,1),(0,0)))
    n=len(graded)
    low,high=wilson(tp+tn,n)
    rl,rh=wilson(tp,tp+fn)
    fl,fh=wilson(fp,fp+tn)
    balanced=macro=None
    if tp+fn and fp+tn:
        balanced=(tp/(tp+fn)+tn/(tn+fp))/2
    if 2*tp+fp+fn and 2*tn+fp+fn:
        macro=tp/(2*tp+fp+fn)+tn/(2*tn+fp+fn)
    return dict(cutoff=year,indicator=method,attempts=len(rows),issued=len(issued),ungraded=len(issued)-n,graded=n,
                ids=''.join(r['id'] for r in graded),TP=tp,FN=fn,FP=fp,TN=tn,severe_miss=sum(r["crossing"] and r["event"] and not r[method] for r in graded),
                accuracy=rate(tp+tn,n),low=low,high=high,precision=rate(tp,tp+fp),recall=rate(tp,tp+fn),recall_low=rl,recall_high=rh,
                false_rate=rate(fp,fp+tn),false_low=fl,false_high=fh,balanced=balanced,macro_f1=macro)

def pair(cutoff,rows,indicator,control):
    issued=[r for r in rows if None not in (r[indicator],r[control])]
    graded=[r for r in issued if r["event"]!=None]
    A=summary(cutoff,graded,indicator)
    B=summary(cutoff,graded,control)
    def switches(e,f):
        return sum(r["event"]==e and r[indicator]==f and r[control]!=f for r in graded)
    extra,lost,alarm,saved=(switches(e,f) for e,f in [(1,1),(1,0),(0,1),(0,0)])
    delta=extra-lost-alarm+saved
    unknown=sum(r['event']==None and r[indicator]!=r[control] for r in issued)
    assert delta==A["TP"]+A["TN"]-B["TP"]-B["TN"]
    return dict(cutoff=cutoff,indicator=indicator,control=control,issued=len(issued),graded=len(graded),ids=A["ids"],
        candidate_hits=A["TP"]+A["TN"],control_hits=B["TP"]+B["TN"],caught_new=extra,lost=lost,
        added_alarms=alarm,removed_alarms=saved,new_reviews=extra+alarm-lost-saved,
        alarm_per_net_catch=rate(alarm-saved,extra-lost) if extra>lost else None,
        delta=rate(delta,len(graded)),unresolved_differences=unknown,
        lower_bound=rate(delta-unknown,len(issued)),upper_bound=rate(delta+unknown,len(issued)))

rates=[]
pairs=[]
for when in ("12/12/2010","12/12/2008"):
    cohort=[r for r in grades if r["cutoff"]==when]
    rates.extend(summary(when,cohort,k) for k in METHODS)
    pairs.extend(pair(when,cohort,k,b) for k in METHODS[:3] for b in METHODS[3:])
save("graded.csv",grades)
save("rates.csv",rates)
save("order_pairs.csv",pairs)

# Later reporting-basis sensitivities only. Never used in the locked calls or grades.
print("Vestas later FY2009 minus FY2008",change(tuple(map(D,("5079","5904","251","614")))))
print("Gamesa inconsistent denominators",change(tuple(map(D,("3187.085","3646.175","173.355","204.864")))))
print("Peab lower bound with nearest million",change(tuple(map(D,("43539.5","38044.5","1504.5","1503.5")))))
