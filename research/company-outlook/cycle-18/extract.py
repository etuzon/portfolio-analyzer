"""Replay with Cycle 16 public snapshots. No new downloads or application access."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
from concurrent.futures import ProcessPoolExecutor
import sys,csv,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'cycle-16'))
import archive as a
assert __debug__
def read(f):
    with open(f,newline='',encoding='utf-8-sig') as file:return list(csv.DictReader(file))
def save(f,rows):
    rows=list(rows)
    with open(f,'w',newline='',encoding='utf-8') as file:
        w=csv.DictWriter(file,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def check(name):
    for line in Path(name).read_text().splitlines():
        h,f=line.split('  ')
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
def key(r):return r['cik'],r['period'],int(r['year'])
S=dict(total='ContractWithCustomerLiability',current='ContractWithCustomerLiabilityCurrent',
       noncurrent='ContractWithCustomerLiabilityNoncurrent',asset='ContractWithCustomerAssetNet',
       assetcur='ContractWithCustomerAssetNetCurrent',unbilled='UnbilledReceivablesCurrent',
       rpo='RevenueRemainingPerformanceObligation',obligation='PurchaseObligationDueInNextTwelveMonths',
       cost='CapitalizedContractCostNet')
F=dict(convert='ContractWithCustomerLiabilityRevenueRecognized',passed='ContractWithCustomerAssetReclassifiedToReceivable',
       stockloss='InventoryWriteDown',warranty='ProductWarrantyAccrualWarrantiesIssued',loss='ProvisionForLossOnContracts',
       baddebt='AllowanceForDoubtfulAccountsReceivableWriteOffs',catchup='ContractWithCustomerPerformanceObligationSatisfiedInPreviousPeriod')
T=dict(op='OperatingIncomeLoss',gross='GrossProfit',cogs='CostOfGoodsAndServicesSold',expense='CostsAndExpenses')
def run(job):
    c,src,org,phase=job
    facts=a.raw(src[0])['facts'].get('us-gaap',{})
    hist,missing=a.history(c,src[1:])
    eligible={r['acc'] for r in org}
    assert len(eligible)==len(org)
    idx=defaultdict(set)
    for k,t in (S|F|T).items():
        if phase=='later' and k not in T:continue
        for e in facts.get(t,{}).get('units',{}).get('USD',[]):
            if e['accn'] not in eligible:continue
            val=e['val']
            idx[e['accn'],e['form'],e['filed'],e.get('fp'),e.get('start',''),e['end'],k].add(
                val if type(val) in (int,D) and D(val).is_finite() else None)
    out=[]
    for b in org:
        c,p,y=key(b);r=a.first(c,p,y,hist,missing)
        assert not r['problem'] and all(str(v)==b[k] for k,v in r.items())
        del r['problem']
        start,end,_=a.WINDOWS[p]
        for prefix,j in [('',y),('prev_',y-1)]:
            def get(k,s):
                return a.one(idx[b['acc'],b['form'],b['filed'],p,f'{j}-{s}' if s else '',f'{j}-{end}',k])
            if phase=='inputs':
                for k in S:r[prefix+k]=get(k,'')
                for k in F:r[prefix+k]=get(k,'01-01')
            for period,day in [('',start),('ytd_','01-01')]:
                for k in T:r[prefix+period+k]=get(k,day)
                for k in ['sales','tags']:r[prefix+period+k]=b[prefix+period+k]
            for k in ('gross','op'):assert r[prefix+k]==b[prefix+k]
            for k in ('cfo','net','ppe'):r[prefix+k]=b[prefix+k]
        out.append(r)
    return out
def main(phase):
    check('protocol.sha256' if phase=='inputs' else 'freeze.sha256')
    assert phase in ('inputs','later')
    refs=defaultdict(list);org=defaultdict(list)
    base={key(r):r for r in read('../cycle-16/'+phase+'.csv')}
    for r in read('../cycle-16/sources.csv'):refs[r['cik']].append(r)
    for r in read('../cycle-17/'+phase+'_facts.csv'):
        b=base[key(r)]
        assert r['acc']==b['acc'] and r['acc']
        org[r['cik']].append(b)
    with ProcessPoolExecutor(4) as pool:
        rows=[x for block in pool.map(run,[(c,refs[c],org[c],phase) for c in sorted(org)],chunksize=5) for x in block]
    print(phase,len(rows),len(org))
    save(phase+'.csv',rows)
if __name__=='__main__':main(sys.argv[1])
