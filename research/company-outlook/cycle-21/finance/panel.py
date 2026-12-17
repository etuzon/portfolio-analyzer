"""Rebuild original September context using exact Cycle 19 accessions only."""
from pathlib import Path
import csv, gzip, hashlib, json, sys
from collections import Counter, defaultdict
from decimal import Decimal as D
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
HERE=Path(__file__).resolve().parent
FLOW=dict(cfo='NetCashProvidedByUsedInOperatingActivities',ppe='PaymentsToAcquirePropertyPlantAndEquipment',
          ar_use='IncreaseDecreaseInAccountsReceivable',inv_use='IncreaseDecreaseInInventories',
          ap_source='IncreaseDecreaseInAccountsPayable')
STOCK=dict(cash='CashAndCashEquivalentsAtCarryingValue',current_debt='LongTermDebtCurrent',
           line='LineOfCreditFacilityRemainingBorrowingCapacity',rpo='RevenueRemainingPerformanceObligation')
def rows(fname):
    with (HERE/fname).open(newline='',encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def write(fname, data):
    with (HERE/fname).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def facts(job):
    src,issue=job
    blob=gzip.decompress((HERE.parents[3]/'.runtime'/src['path']).read_bytes())
    assert hashlib.sha256(blob).hexdigest()==src['sha256']
    obj=json.loads(blob,parse_float=D)
    assert str(obj['cik']).zfill(10)==src['cik']
    book=obj['facts'].get('us-gaap',{})
    vals=defaultdict(set)
    for k,tag in (STOCK|FLOW).items():
        for item in book.get(tag,{}).get('units',{}).get('USD',[]):
            if item['accn'] not in issue or item['form']!='10-Q' or item.get('fp')!='Q3':continue
            x=item['val']
            vals[item['accn'],item['filed'],item.get('start',''),item['end'],k].add(
                D(x) if type(x) in (D,int) and D(x).is_finite() else None)
    output=[]
    for acc,r in issue.items():
        out={k:r[k] for k in 'id year name sector q3_url q3_date acc accepted'.split()}
        out['archive_sha256']=src['sha256']
        out['archive_retrieved']=src['retrieved']
        out['archive_source']=src['url']
        errors=[]
        for p,y in [('',int(r['year'])),('prior_',int(r['year'])-1)]:
            for k in (FLOW if p else FLOW|STOCK):
                z=vals[acc,r['q3_date'],f'{y}-01-01' if k in FLOW else '',f'{y}-09-30',k]
                v=next(iter(z)) if len(z)==1 else None
                if v is None or ((k=='ppe' or k in STOCK) and v<0):
                    if z:errors.append(p+k)
                    v=None
                out[p+k]=v
            def calc(ks,fn):
                a=[out[p+k] for k in ks.split()]
                return fn(*a) if None not in a else None
            out[p+'fcf']=calc('cfo ppe',lambda a,b:a-b)
            out[p+'fcf_ex_three']=calc('fcf ar_use inv_use ap_source',lambda a,b,c,d:a+b+c-d)
        out['conflicts_or_invalid']=' '.join(errors)
        output.append(out)
    return output
def key(r):return r['id'],r['year']
def historical_us():
    with (HERE/'../../cycle-20/ledger.csv').open(newline='',encoding='utf-8-sig') as f:
        us=list(islice(csv.DictReader(f),781))
    assert len(us)==len(set(map(key,us)))==781 and all(r['sample']=='US' for r in us)
    return us
def main():
    cohort=[r for r in historical_us() if
            ((r['base']=='1' and r['actual']=='0') or (r['base']=='0' and r['severe']=='1'))]
    assert len(cohort)==len(set(map(key,cohort)))==317
    sources={r['cik']:r for r in rows('../../cycle-16/sources.csv') if r['kind']=='facts'}
    q={(r['cik'],r['year']):r for r in rows('../../cycle-19/inputs.csv')}
    issue=defaultdict(dict)
    for r in cohort:
        t=q[key(r)]
        assert t['url']==r['q3_url'] and t['filed']==r['q3_date']<=r['decision'] and t['accepted'][:10]<=r['decision']
        issue[r['id']][t['acc']]=r|{'acc':t['acc'],'accepted':t['accepted']}
    if '--archive' in sys.argv:
        with ProcessPoolExecutor(3) as exe:
            results=[r for data in exe.map(facts,[(sources[c],v) for c,v in issue.items()],chunksize=4) for r in data]
        results.sort(key=lambda r:(r['sector'],*key(r)))
        for r in results:
            a=q[key(r)]
            for k,j in [('cash','funds'),('line','line'),('current_debt','debt'),('rpo','rpo'),('ar_use','drain'),('prior_ar_use','prev_drain')]:
                assert r[k]==(None if a[j] in ('','conflict') else D(a[j])),(key(r),k,j,a[j],r[k])
        write('cash.csv',results)
    panel=rows('cash.csv')
    assert set(map(key,panel))==set(map(key,cohort))
    for k in [*FLOW,*STOCK,'fcf','fcf_ex_three']:print(k,sum(bool(r[k]) for r in panel),sum(bool(r[k] and r.get('prior_'+k)) for r in panel))
    for k in ['fcf','fcf_ex_three']:
        sample=[r for r in panel if r[k] and r['prior_'+k]]
        print(k,Counter((D(r['prior_'+k])>0,D(r[k])>0) for r in sample))
    def sign(x):return 1 if x>0 else -1 if x<0 else 0
    print('change including → excluding AR inventory AP',Counter((sign(D(r['fcf'])-D(r['prior_fcf'])),sign(D(r['fcf_ex_three'])-D(r['prior_fcf_ex_three']))) for r in sample))
    if '--merge' in sys.argv:
        evidence=rows('markets.csv')
        assert len(evidence)==len(panel)
        for i,(r,t) in enumerate(zip(panel,evidence,strict=True)):
            assert r['q3_url']==t['url'] and i==int(t['idx'])
            r.update({k:t[k] for k in ['en','he','lines','reader_time']})
        write('context.csv',panel)
if __name__=='__main__':main()
