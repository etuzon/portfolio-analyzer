"""Independent check of annual note cases and five primary Israeli filing spot checks."""
from datetime import datetime, date
from fractions import Fraction as F
from math import isclose
from collections import Counter
from audit import read,here

folder=here/'finance'
sources={r['id']:r for r in read('sources',folder)}
amounts={r['id']:{k:int(v) for k,v in r.items() if k!='id' and v!=''} for r in read('statements',folder)}
assert len(sources)==len(amounts)==36
# Original reported amounts, USD thousands. First block followed by previous period.
for key,cols,values in [
    ('t23','raw wip finished inventory',[36934,13493,853,51280,30410,14525,824,45759]),
    ('k21','sales oi',[103642,-696,133246,19237]),
    ('s22','raw wip finished',[503257,23407,202537,247386,13863,118894]),
    ('sq23','sales oi',[725305,-16726,836723,84407]),
    ('s24','sales oi',[901456,-1708288,2976528,40205]),
]:
    assert [amounts[key][p+suffix] for suffix in ('','_p') for p in cols.split()]==values

def delta(record,k='oi'):
    return 100*(F(record[k],record['sales'])-F(record[k+'_p'],record['sales_p']))

rows=read('notes',folder)
assert len(rows)==len(set((r['issuer'],r['origin']) for r in rows))==15
for r in rows:
    cutoff=datetime.strptime(r['origin'],'%d/%m/%Y').date()
    y=cutoff.year
    for key,expected in [('notes_id',date(y-1,12,31)),('q3_id',date(y,9,30)),('result_id',date(y+1,12,31))]:
        s=sources[r[key]]
        assert s['issuer']==r['issuer'] and date.fromisoformat(s['period_end'])==expected
        publication=date.fromisoformat(s['public'][:10])
        assert expected<publication
        assert publication<=cutoff if key!='result_id' else cutoff<publication<=date(y+2,6,30)
    annual,q3,later=[amounts[r[j]] for j in ('notes_id','q3_id','result_id')]
    event=delta(later)<F(-1,2)
    assert isclose(delta(later),float(r['delta_pp']),abs_tol=1e-10)
    checks=dict(none=0,all=1,event=event,severe=event and later['oi_p']>0>later['oi'],
                q3=delta(q3)<F(-1,2),annual=delta(annual)<F(-1,2),gross=delta(annual,'gross')<0,
                receivables=delta(annual,'receivables')>0)
    for suffix in ('','_p'):
        assert annual['inventory'+suffix]==sum(annual.get(k+suffix,0) for k in ('raw','finished','wip','other'))
    for k in ('raw','finished','wip','inventory'):
        checks[k]=delta(annual,k)>0
        checks[k+'_amount']=annual[k]>annual[k+'_p']
    assert all(int(r[k])==v for k,v in checks.items())

def ratio(a,b):
    return a/b if b else None

for m in read('metrics',folder):
    k=m['method']
    pairs=[r for r in rows if r[k]]
    c=Counter((r['event'],r[k]) for r in pairs)
    t,w,f,n=(c[a,b] for a,b in (('1','1'),('1','0'),('0','1'),('0','0')))
    expected=dict(n=len(pairs),tp=t,fn=w,fp=f,tn=n,severe_misses=sum(r['severe']=='1' and r[k]=='0' for r in pairs),
                  accuracy=(t+n)/len(pairs),balanced=.5*(ratio(t,t+w)+ratio(n,f+n)),precision=ratio(t,t+f),
                  recall=ratio(t,t+w),specificity=ratio(n,f+n),
                  q3_fn=sum(r['event']=='1' and r['q3']=='0' for r in pairs),
                  q3_fp=sum(r['event']=='0' and r['q3']=='1' for r in pairs))
    for key,value in expected.items():
        assert m[key]=='' if value is None else isclose(float(m[key]),value,abs_tol=1e-12)
print('36 source records, five SEC originals, 15 Israeli exposures and 14 methods pass')
