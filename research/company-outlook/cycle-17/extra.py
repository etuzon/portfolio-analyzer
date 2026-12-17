"""Extend only exposed first originals. Source manifest and checks from Cycle 16."""
import csv, os, sys
from datetime import date
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from decimal import Decimal as D
ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / 'cycle-16'
OUT = Path(os.environ.get('OUT17',ROOT)).resolve()
sys.path.insert(0,str(OLD))
import archive as arc
assert __debug__

def read(path):
    with (ROOT/path).open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def save(path, rows):
    rows=list(rows)
    with (OUT/path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def verify(name):
    for line in (ROOT/name).read_text().splitlines():
        h,file=line.split('  ')
        if arc.digest((ROOT/file).read_bytes())!=h:raise ValueError(file)

STOCK=dict(ar='AccountsReceivableNetCurrent',allowance='AllowanceForDoubtfulAccountsReceivableCurrent',
           ap='AccountsPayableCurrent',rpo='RevenueRemainingPerformanceObligation',adv='CustomerAdvancesCurrent',
           maturity='LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo',
           raw='InventoryRawMaterials',wip='InventoryWorkInProcess',finished='InventoryFinishedGoods')
STOCK |= {k+'_net':STOCK[k]+'NetOfReserves' for k in ('raw','wip','finished')}
FLOW=dict(bad='ProvisionForDoubtfulAccounts',restruct='RestructuringCharges',sbc='ShareBasedCompensation',
          interest='InterestExpense',eps='EarningsPerShareDiluted',op='OperatingIncomeLoss',
          gross='GrossProfit',cfo='NetCashProvidedByUsedInOperatingActivities',ppe='PaymentsToAcquirePropertyPlantAndEquipment')

def collect(job):
    c,refs,periods,years,phase=job
    facts=arc.raw(refs[0])['facts'].get('us-gaap',{})
    history,missing=arc.history(c,refs[1:])
    idx=defaultdict(set)
    for k,tag in (STOCK|FLOW).items():
        for t in facts.get(tag,{}).get('units',{}).get('USD/shares' if k=='eps' else 'USD',[]):
            if t['accn'] not in periods:continue
            x=t['val']
            if type(x) not in (int,D) or not D(x).is_finite():x=None
            idx[t['accn'],t['form'],t['filed'],t.get('fp'),t.get('start',''),t['end'],k].add(x)
    rows=[]
    for acc,b in sorted(periods.items()):
        p,y=b['period'],int(b['year'])
        assert all(b[k]==str(v) for k,v in arc.first(c,p,y,history,missing).items())
        r=dict(cik=c,period=p,year=y,acc=acc)
        start,end,_=arc.WINDOWS[p]
        for pref,j in [('',y),('prev_',y-1)]:
            def get(k,s):
                return arc.one(idx.get((acc,b['form'],b['filed'],p,f'{j}-{s}' if s else '',f'{j}-{end}',k)))
            r[pref+'eps']=get('eps',start)
            for k in STOCK:r[pref+k]=get(k,'')
            for k in FLOW:r[pref+'ytd_'+k]=get(k,'01-01')
            assert get('op',start)==b[pref+'op']
        rows.append(r)
    events=[]
    for y in years:
        a=y+(phase=='later')
        begin,cut=f'{a-1}-12-31',f'{a}-'+('12-31' if phase=='later' else '12-12')
        assert cut<='2025-12-31'
        ok=not any(dt<=cut and last>begin for dt,last in missing)
        selected=[]
        for day,tm,acc,doc,items in sorted(history['8-K','event']):
            if begin<day<=cut:
                if not arc.valid(tm,begin,cut):ok=False
                keep=set(items.replace(' ','').split(',')) & ({'1.03','2.04','3.01','2.01','5.01'} if phase=='later' else {'4.01','4.02','2.05','2.06'})
                if keep:selected.append((day,tm,acc,doc,keep))
        for day,tm,acc,doc,keep in selected or [('','','','',set())]:
            events.append(dict(cik=c,year=y,begin_exclusive=begin,cut=cut,complete=int(ok),items=' '.join(sorted(keep)),
                               filed=day,accepted=tm,acc=acc,url=arc.url(c,acc,doc) if acc else ''))
    return rows,events

def expand(phase):
    verify('protocol.sha256' if phase=='inputs' else 'predictions.sha256')
    roster=read(OLD/'calls.csv')
    ys=defaultdict(set)
    for t in roster:
        if t['h']=='current':ys[t['cik']]
        if t['h']==('future' if phase=='later' else 'current'):ys[t['cik']].add(int(t['year']))
    refs=defaultdict(list)
    for r in read(OLD/'sources.csv'):refs[r['cik']].append(r)
    chosen=defaultdict(dict)
    for r in read(OLD/(phase+'.csv')):
        c,p,y=r['cik'],r['period'],int(r['year'])
        # Only the years necessary for the declared research at each origin.
        if not r['problem'] and c in ys and (phase=='later' or any(
                (p=='Q3' and j-1<=y<=j) or (p=='FY' and j-2<=y<=j-1) for j in ys[c])):
            chosen[c][r['acc']]=r
    with ProcessPoolExecutor(4) as pool:
        pairs=list(pool.map(collect,[(c,refs[c],chosen[c],sorted(ys[c]),phase) for c in sorted(ys)],chunksize=5))
    for i,fn in enumerate(['facts','events']):
        block=[r for pair in pairs for r in pair[i]]
        save(f'{phase}_{fn}.csv',block)
        print(phase,fn,len(block))

if __name__=='__main__':
    assert sys.argv[1] in ('inputs','later')
    expand(sys.argv[1])
