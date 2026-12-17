"""Read only eligible published quarterly keys in the previously exposed US snapshot."""
from baseline import *
import sys
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from decimal import Decimal as D
sys.path.insert(0,'../cycle-16')
import archive as a

STOCK=dict(lease='OperatingLeaseLiabilityCurrent',line='LineOfCreditFacilityRemainingBorrowingCapacity')
FLOW=dict(recover='AllowanceForDoubtfulAccountsReceivableRecoveries',drain='IncreaseDecreaseInAccountsReceivable',
 pay='ProductWarrantyAccrualPayments',adjust='ProductWarrantyAccrualPreexistingIncreaseDecrease',
 standard='StandardProductWarrantyAccrualWarrantiesIssued',badasset='ContractWithCustomerAssetCreditLossExpense',
 interest='InterestPaidNet',baddebt='AllowanceForDoubtfulAccountsReceivableWriteOffs',
 warranty='ProductWarrantyAccrualWarrantiesIssued')
def one(job):
    c,refs,qs=job
    book=a.raw(refs[0])['facts'].get('us-gaap',{})
    hist,missing=a.history(c,refs[1:])
    allow={r['acc'] for r in qs}
    ix=defaultdict(set)
    for k,tag in (STOCK|FLOW).items():
        for e in book.get(tag,{}).get('units',{}).get('USD',[]):
            if e['accn'] not in allow or e['form']!='10-Q' or e.get('fp')!='Q3':continue
            x=e['val']
            ix[e['accn'],e['filed'],e.get('start',''),e['end'],k].add(x if type(x) in (D,int) and D(x).is_finite() else None)
    for r in qs:
        b=a.first(c,'Q3',int(r['year']),hist,missing)
        assert not b.pop('problem') and all(r[k]==str(v) for k,v in b.items())
        for p,y in [('',b['year']),('prev_',b['year']-1)]:
            for k in STOCK|FLOW:
                v=a.one(ix[r['acc'],r['filed'],f'{y}-01-01' if k in FLOW else '',f'{y}-09-30',k])
                if p+k in r:assert r[p+k]==v
                b[p+k]=v
        r.clear()
        r.update(b)
    return qs
if __name__=='__main__':
    items=defaultdict(list);ref=defaultdict(list)
    for r in read('../cycle-18/inputs.csv'):
        if r['period']=='Q3':items[r['cik']].append(r)
    for r in read('../cycle-16/sources.csv'):
        if r['cik'] in items:ref[r['cik']].append(r)
    with ProcessPoolExecutor(4) as pool:
        save('extended.csv',[r for b in pool.map(one,[(c,ref[c],items[c]) for c in sorted(items)],chunksize=6) for r in b])
