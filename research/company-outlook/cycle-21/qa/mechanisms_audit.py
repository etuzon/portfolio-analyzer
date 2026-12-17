"""After-grading economic descriptions checked against an independent FY registration table."""
from common import *
from economic_audit import focus,L,C,k,group,read,audit
from collections import defaultdict
from itertools import product
statement=group('../cycle-19/inputs')
paired=group('economic_pairs',lambda r:(k(r),r['measure']))
result=group('economic_counts',lambda r:(r['measure'],r['status']))
sources='q1_pp q2_pp q3_pp nine_pp annual_pp q3_margin q3_sales gross_pp peer_pp peer_sales'.split()
def measure(t,name):
    if name in sources:
        return numeric(t[name])
    period=statement[k(t)]
    assert period['url']==t['q3_url']
    sales=numeric(period['ytd_sales'])
    if sales is None or sales<=0 or not set(period['ytd_tags'].split()).intersection(period['prev_ytd_tags'].split()):
        return
    c,p=numeric(t['m9_cfo']),numeric(t['m9_ppe'])
    if name=='cash_margin' and c!=None:return 100*c/sales
    if name=='ppe_margin' and p!=None:return 100*p/sales
    if name=='after_margin' and None not in (c,p):return 100*(c-p)/sales
def check():
    links=defaultdict(list)
    for r in read('rivals'):
        links[k(r)].append((r['other'],r['year']))
    n=len(paired)
    for name,status in product(sources+'cash_margin ppe_margin after_margin'.split(),('fp','miss_severe')):
        gaps=[]
        for key in focus:
            t=L[key]
            if t['status']!=status:continue
            differences={c:measure(L[c,y],name) for c,y in links[key]}
            available={c:v for c,v in differences.items() if v!=None}
            expected=median(available.values()) if available else None
            original=measure(t,name)
            delta=original-expected if None not in (original,expected) else None
            if delta is not None:gaps.append(delta)
            r=paired.pop((key,name))
            audit('economic pair',r,dict(original=original,other_median=expected,gap=delta,other_count=len(available),status=status))
            assert set(r['ids'].split())==available.keys()
        ties=sum(x==0 for x in gaps)
        audit('economic counts',result.pop((name,status)),dict(total=312 if status=='fp' else 5,matched=len(gaps),tied=ties,
             higher=sum(x>0 for x in gaps),lower=sum(x<0 for x in gaps),median_gap=median(gaps) if gaps else None))
    assert not paired and not result
    axes=defaultdict(list)
    for r in read('omit'):axes[r['sample'],r['method'],r['axis']].append(r)
    groups=len(axes)
    for r in read('omission_ranges'):
        data=axes.pop((r['sample'],r['method'],r['axis']))
        vals=[numeric(t['delta']) for t in data]
        audit('ranges',r,dict(n=len(data),low=min(vals),high=max(vals),losses=sum(numeric(t['gained'])<numeric(t['lost']) for t in data),
            severe_loss=sum(bool(numeric(t['severe_lost'])) for t in data),not_fewer=sum(numeric(t['removed'])<=numeric(t['added']) for t in data)))
    assert not axes and groups==70 and n==4121
    print(n,'matched economic attempts and',groups,'omission groups',C)
if __name__=='__main__':check()
