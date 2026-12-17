"""Ex post attribution. Never import this diagnostic into forecast construction."""
from model import *
from common import put
from math import isclose

def audit():
    previous={(r["year"],r["cik"]):r for r in read("../cycle-8/final-grades.csv")}
    before=book("inputs.csv")
    real=book("later.csv")
    for r in read(OUT/"ledger.csv"):
        if not r["actual"]:continue
        y=int(r["year"])
        c,h=r["cik"],r["h"]
        old=previous[r["year"],c]
        assert old["peers"]==r["peers"] and DIR[old["v6"]]==r["v6"]
        parts=list(map(D,old["annual_parts"].split()))
        assert len(parts)==7 and abs(100*sum(parts)/45-D(old["v6_score"]))<D("0.051")
        keys=members(r)
        actual,g,m,err,docs=outcome(real,h,y,keys)
        assert actual==r["actual"] and not err
        realized=[basic(f) for f in docs]
        inputs=[rows_for(before,k,y) for k in keys]
        def estimate(b):
            if r["fallback"]=="1":return basic(b[0],"ytd_" if h=="current" else "")
            return project(h,*b)
        est=list(map(estimate,inputs))
        x,z=compare(est)
        assert abs(x-D(r["predG"]))<D("1e-7") and abs(z-D(r["predM"]))<D("1e-7")
        assert label(x,z)==r["v7"]
        # Impossible information tests separate numerical sources of missed calls.
        def replace(target,peers):return label(*compare([target[0],*peers[1:]]))
        d=dict(h=h,year=y,cik=c,name=r["name"],actual=actual,v7=r["v7"],v6=r["v6"],
               fallback=r["fallback"],outcome_axes_changed=r["axis"] or "neither",
               v6score=old["v6_score"],annual_parts=old["annual_parts"],prior_year=r["persistence"],
               q3=r["q3"],nine=r["nine"],other_correct=r["caughtBy"],
               available_warnings=r["warnings"],unsupported=r["unknown"],
               only_target_known=replace(realized,est),only_peers_known=replace(est,realized),
               only_growth_known=label(g,z),only_margin_known=label(x,m))
        for i,k in enumerate(("growth","margin")):
            t=100*est[0][i]
            u=100*realized[0][i]
            pe=100*median(a[i] for a in est[1:])
            pr=100*median(a[i] for a in realized[1:])
            d.update({k+"_forecast":t,k+"_actual":u,k+"_peer_forecast":pe,k+"_peer_actual":pr,
                      k+"_target_error":t-u,k+"_peer_error":pe-pr})
        yield dict(d,source=r["source"],result=r["outcome"],peer_results=" ".join(a["url"] for a in docs[1:]))
if __name__=="__main__":
    entries=list(audit())
    save("explanations.csv",entries)
    lines=[]
    for h in H:
        part=[t for t in entries if t["h"]==h]
        bad=[t for t in part if t["v7"]!=t["actual"]]
        orig=[t for t in part if t["v6"]!=t["actual"]]
        flags=Counter((r["only_target_known"]==r["actual"],r["only_peers_known"]==r["actual"]) for r in bad)
        lines.append(dict(h=h,graded=len(part),v7_wrong=len(bad),target_only=flags[True,False],peers_only=flags[False,True],
           either=flags[True,True],neither=flags[False,False],
           mixed_hit=sum(t["v7"]==t["actual"]=="flat" for t in part),
           mixed_wrong_band=sum(t["v7"]==t["actual"]=="flat" and t["outcome_axes_changed"]!="neither" for t in part),
           mixed_both_wrong=sum(t["v7"]==t["actual"]=="flat" and t["outcome_axes_changed"]=="growth margin" for t in part),
           v6_wrong=len(orig),v6_wrong_prior_right=sum(t["actual"]==t["prior_year"] for t in orig),
           v6_wrong_q3_right=sum(t["actual"]==t["q3"] for t in orig)))
    save("attribution.csv",lines)
