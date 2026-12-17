"""Point-in-time historical calls. Reads published inputs, never outcome fields."""
from baseline import *
from decimal import Decimal as D
from statistics import median
import sys
from collections import defaultdict
class Missing(Exception):pass
def need(x,msg):
    if not x: raise Missing(msg)
def num(row,k,signed=False):
    v=row.get(k,'')
    need(v not in ('','conflict'),k+('_conflict' if v else '_missing'))
    d=D(v)
    need(d.is_finite() and (signed or d>=0),k+'_domain')
    return d
def ratio(r,pre):
    a=num(r,pre+'sales')
    need(a>0 and r[pre+'tags'],'sales_basis')
    return a
def sales(r,per=''):
    now,then=ratio(r,per),ratio(r,'prev_'+per)
    need(set(r[per+'tags'].split())&set(r['prev_'+per+'tags'].split()),'concept')
    return now,then
def delta(q):
    a,b=sales(q)
    return 100*(num(q,'op',True)/a-num(q,'prev_op',True)/b)
def flag(d):return d<D('-.5000000001')
def basis(r):return r['cik'],r['period'],r['year'],r['acc']
def take(f,k):
    return {k(r):r for r in read(f)}
def makebook():
    extended=take('extended.csv',basis)
    prior=take('../cycle-17/inputs_facts.csv',basis)
    old=take('../cycle-16/inputs.csv',basis)
    printeds=take('../cycle-17/printed_sources.csv',basis)
    out={}
    for r in read('../cycle-18/inputs.csv'):
        if r['period']!='Q3':continue
        k=basis(r)
        v=old[k]|prior[k]|extended[k]|r
        assert v['accepted'][:10]<=v['cut'] and v['filed']<=v['cut'] and not v['problem']
        if k in printeds:
            for pre in ('','prev_','ytd_','prev_ytd_'):
                if v[pre+'sales'] not in ('','conflict'):
                    v[pre+'sales']=str(int(printeds[k][pre+'sales_thousands'])*1000)
        out[key(v)]=v
    # Other peers were used in the published historical cohorts. Only their Q3 comparator is needed.
    for k,r in old.items():
        if r['period']=='Q3' and not r['problem'] and key(r) not in out:out[key(r)]=r
    return out
raw='baddebt assetcur warranty'.split()
focus='wrate crate wrtyrate'.split()
other='netwrite absorption provision reserve arload payments reestimate standardrate assetloss remaining unbilled debtgap rentgap creditgap intrate overhead gross salesdown fixed'.split()
factors=focus+raw+other
bench='v6 v7 early stream q3own nineown annual frequency sectorcall always never'.split()
def calculate(r,q,p,peers):
    a={};miss={}
    def test(k,fn):
        try:
            val=fn()
            a[k]=str(int(val)) if isinstance(val,bool) else str(val)
        except Missing as e:
            a[k]='';miss[k]=str(e)
    def flow(k):
        s,t=sales(q,'ytd_')
        def get(pre):
            if k=='netwrite':return num(q,pre+'baddebt')-num(q,pre+'recover')
            return num(q,pre+k,k in ('drain','ytd_bad'))
        return get('')*t>get('prev_')*s
    def stock(k):
        s,t=sales(q,'ytd_')
        need(t==ratio(p,'ytd_') and set(p['ytd_tags'].split())&set(q['prev_ytd_tags'].split())&set(q['ytd_tags'].split()),'recast')
        return num(q,k)*t>num(p,k)*s
    def reserve(t):
        b=num(t,'allowance')
        v=b+num(t,'ar')
        need(v>0,'zero_gross')
        return b/v
    def burden(k):
        s,t=sales(q)
        return num(q,k,k=='gross')*t-num(q,'prev_'+k,k=='gross')*s
    def pressure():
        s,t=sales(q)
        # sales multiplier s/t, fixed dollar operating expenses below gross
        return 100*(num(q,'gross',True)-num(q,'op',True))*(s-t)/(s*s)
    def sector():
        need(len(peers)>=2 and len({b.get('cik') for b in peers+[q]})==len(peers)+1,'peers')
        need(len({b.get('acc') for b in peers+[q]})==len(peers)+1,'shared')
        return flag(median(delta(b) for b in peers))
    for k,field in zip(['wrate','wrtyrate','netwrite','absorption','provision','payments','standardrate','assetloss','intrate'],
                        ['baddebt','warranty','netwrite','drain','ytd_bad','pay','standard','badasset','interest']):
        test(k,lambda:flow(field))
    test('crate',lambda:stock('assetcur'))
    test('arload',lambda:stock('ar'))
    test('reserve',lambda:reserve(q)>reserve(p))
    test('reestimate',lambda:num(q,'adjust',True)>0)
    test('debtgap',lambda:num(q,'debt')>num(q,'funds'))
    test('rentgap',lambda:num(q,'debt')+num(q,'lease')>num(q,'funds'))
    test('creditgap',lambda:num(q,'debt')>num(q,'funds')+num(q,'line'))
    test('overhead',lambda:burden('sga')>0)
    test('gross',lambda:burden('gross')<0)
    test('salesdown',lambda:sales(q)[0]<sales(q)[1])
    test('fixed_pp',pressure)
    test('fixed',lambda:pressure()<D('-0.5'))
    test('sectorcall',sector)
    test('quarter_pp',lambda:delta(q))
    a.update({k:r[k] for k in raw+['remaining','unbilled']})
    # Source-specific support of the preserved dollar controls
    for k in raw+['remaining','unbilled']:
        if not a[k]:miss[k]='original_unavailable'
    return a,' '.join(k+'='+v for k,v in miss.items())
def run():
    b=makebook()
    old=take('../cycle-18/calls.csv',k3)
    prev=take('../cycle-17/predictions.csv',k3)
    # Old printed sensitivity, select only the original pre-decision call columns.
    printed={k3(r):{k:r[k+'_printed'] for k in ('q3own','annual','early','nineown')} for r in read('../cycle-17/printed_check.csv')}
    issued=[];inputs={};sectors=[]
    for s in read('roster.csv'):
        c,y=key(s);k=k3(s)
        t=old[k];q=b[c,y];p=b.get((c,str(int(y)-1)),{})
        assert q['acc']==s['q_acc'] and q['filed']==s['filed'] and q['url']==prev[k]['url']
        peers=[b.get((i,y),{}) for i in s['members'].split()]
        a,why=calculate(t,q,p,peers)
        z={m:t[m] for m in bench if m!='sectorcall'}
        for m,v in printed.get(k,{}).items():
            if z[m]:z[m]=v
        if z['q3own']:assert int(z['q3own'])==flag(D(a['quarter_pp']))
        issued.append(s|dict(decision=y+'-12-12',accepted=q['accepted'],url=q['url'],prev_url=p.get('url',''),reasons=why)|a|z)
        for x in (q,p):
            if not x:continue
            fields='cik year filed accepted acc url tags prev_tags sales prev_sales op prev_op gross prev_gross sga prev_sga ytd_sales prev_ytd_sales ytd_tags prev_ytd_tags debt funds ar allowance assetcur rpo unbilled lease line'.split()
            fields += [pre+m for pre in ('','prev_') for m in 'baddebt warranty ytd_bad recover drain pay adjust standard badasset interest'.split()]
            inputs[key(x)]={m:x[m] for m in fields}
        if s['horizon']=='current':
            for i,x in zip(s['members'].split(),peers):
                sectors.append(dict(target=c,origin=y,peer=i,**{m:x.get(m) for m in 'url filed acc accepted op prev_op sales prev_sales tags prev_tags'.split()}))
    assert len(issued)==len({k3(r) for r in issued})==3100
    save('inputs.csv',inputs.values())
    save('sector_inputs.csv',sectors)
    save('predictions.csv',issued)
    print([(m,sum(bool(r[m]) for r in issued if r['horizon']=='future')) for m in factors+bench])
if __name__=='__main__':run()
