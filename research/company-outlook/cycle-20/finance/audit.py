"""Finance challenge. Recalculate from delivered fields, no parent code."""
import csv, collections, statistics as stat
from pathlib import Path
from fractions import Fraction as F
from datetime import date

def read(fn):
    with open('../'+fn+'.csv') as f:return list(csv.DictReader(f))
def key(x):return (x['sample'],x['id'],x['year'])
def number(x):return F(x) if x else None
def warning(x):return '' if x is None else str(int(x<F(-1,2)))
def check(x,y):
    assert (x=='' and y is None) or (x!='' and y is not None and abs(F(x)-y)<F('1e-10')),(x,y)
def score(f,c,label='actual'):
    t=[x for x in f if x[c] and x[label]]
    tp,fp,tn,fn=(sum(x[c]+x[label]==s for x in t) for s in ('11','10','00','01'))
    sv=sum(x['severe']=='1' for x in t)
    capture=sum(x['severe']==x[c]=='1'for x in t)
    return (len(t),tp,fp,tn,fn,sv,capture)
def audit():
    rows=read('ledger')
    frozen={key(x):x for x in read('predictions')}
    assert len(rows)==len(frozen)==len(set(map(key,rows)))
    assert {key(x) for x in read('withdrawals')}=={key(x)for x in rows if x['safe']!=x['base']}
    raw={(x['id'],x['year'],x['period']):x for x in read('br_first_input')+read('br_second_input')}
    target={(x['id'],x['year'],x['period']):x for x in read('br_target')}
    br=collections.Counter()
    for r in rows:
        assert all(r[k]==v for k,v in frozen[key(r)].items())
        if r['sample']=='BR':
            for q in ['q1','q2','q3','nine','annual','fy']:
                y=str(int(r['year'])+{'annual':-1,'fy':1}.get(q,0))
                doc=(target if q=='fy' else raw)[r['id'],y,'fy' if q=='annual' else q]
                a,b,c,d=map(number,(doc[k]for k in ('sales','prev_sales','op','prev_op')))
                if None in (a,b,c,d) or min(a,b)<=0:continue
                assert doc['version']=='1' and doc['filed']<= (str(int(y)+1)+'-06-30' if q=='fy' else r['decision'])
                if q=='fy':
                    assert all(r[k]==doc[k] for k in ('sales','prev_sales','op','prev_op'))
                else:
                    check(r[q+'_pp'],100*(c/a-d/b))
                    check(r[q+'_sales'],100*(a/b-1))
                    check(r[q+'_margin'],100*c/a)
                br[q]+=1
        periods=['q1','q2','q3']
        for q in ['q3','nine','annual','peer']:
            assert warning(number(r[q+'_pp']))==r[q],(r['name'],q,r[q])
        evidence=[bool(r[q+'_pp'] and r[q+'_sales'] and r[q+'_margin'] and min(F(r[q+'_pp']),F(r[q+'_sales']))>=0 and F(r[q+'_margin'])>0)for q in periods]
        assert r['proof']==str(int(all(evidence)))
        first=r['v6'] if r['sample']=='US' else r['annual']
        if first and r['q3']:
            core='1' in [first,r['q3']]
            base=core or r['peer']=='1'
            checks=dict(base=base,isolated=core,safe=base and not all(evidence),durable=base and not all(evidence[1:]),demand=core or (r['peer']=='1' and F(r['peer_sales'])<0))
            assert all(r[k]==str(int(v))for k,v in checks.items())
        else:assert r['safe']==r['base']==''
        fields=['sales','margin','netmargin','profit','net']
        for label in fields:
            quarters=[number(r['c_'+label+'_'+q])for q in periods]
            check(r['c_'+label+'_median'],stat.median(quarters) if None not in quarters else None)
        if r['actual']:
            a,b,c,d,n,m=map(number,(r[k]for k in ('sales','prev_sales','op','prev_op','net','prev_net')))
            assert min(a,b)>0
            bad=200*(c*b-d*a)<-a*b
            assert str(int(bad))==r['actual'] and str(int(bad and d>0>c))==r['severe']
            delta=(date.fromisoformat(r['published'])-date.fromisoformat(r['decision'])).days
            assert delta==int(r['lead'])>0
            if None not in (m,n):
                for label,v in zip(fields,[(a-b)/b,c/a-d/b,n/a-m/b,(c-d)/b,(n-m)/b]):check(r['out_'+label],100*v)
    print('Attempts retained',len(rows),'Brazilian complete comparisons',dict(br))
    print('Method / n TP FP TN FN total-severe detected-severe')
    for country in ('US','BR'):
        f=[r for r in rows if r['sample']==country]
        print(country,len(f))
        for c in ['base','safe','durable','isolated','demand','repeat','rescue','logit','tree','industry','q3','never','always']:print(c,*score(f,c))
        for v in ('op','fcf'):
            methods=[v+'_'+x for x in ('last','both','persistent')]
            support=[r for r in f if r[v+'_failure'] and all(r[c] for c in methods)]
            if support:print(v,'durability on complete inputs / n, correct by method',len(support),*[sum(r[c]==r[v+'_failure']for r in support)for c in methods])
        for v in fields:
            methods=['c_'+v+'_'+p for p in ['median','q3','nine','annual','flat']]
            support=[r for r in f if r['out_'+v] and all(r[c]for c in methods)]
            print(v,'complete n and MAE median, Q3, nine, annual, flat',len(support),*[round(float(stat.mean(abs(F(r[c])-F(r['out_'+v]))for r in support)),4)for c in methods])
        for label,g in [('all',f),('stable', [r for r in f if r['strict']=='1'])]:
            omitted=[r for r in g if r['base']=='1' and r['safe']=='0']
            print(label,'withdrawals',dict(collections.Counter(r['actual'] or 'unknown'for r in omitted)))
            for r in omitted:
                if r['severe']=='1':print('severe',r['name'],r['year'],r['delta'],r['first_days'],r['lead'])
if __name__=='__main__':audit()
