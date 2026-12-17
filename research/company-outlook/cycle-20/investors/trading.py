"""Printed-value return illustrations with no forecasting or network calls."""
import csv
from decimal import Decimal as D
from pathlib import Path
def read(name):
    with Path(name+'.csv').open() as f:
        return list(csv.DictReader(f))
def write(name,rows):
    with Path(name+'.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,6) if isinstance(v,(D,float)) else v for k,v in row.items()})
def returns():
    prices={(r['ticker'],r['t']):r for r in read('prices')}
    dividends=read('payouts')
    assert len({(r['ticker'],r['ex_date']) for r in dividends})==len(dividends)
    dist=[]
    # Primary annual dividend tables. Keep the provider series independently.
    tables={'POLP':('po25 p119','0.09357 0.09356 0.09356 0.09356'),
            'RIMO':('rm23 p8 and rm25 p6','1.10 1.15 1.15 .72 .45 .75 .60 .64 .96 1.20 1.50 1.20 1.10 1.31 1.80 1.20'),
            'PLRM':('pa25 p6','3.89')}
    for t,(source,values) in tables.items():
        rows=sorted([r for r in dividends if r['ticker']==t],key=lambda r:r['ex_date'])
        for r,value in zip(rows,values.split(),strict=True):
            r.update(issuer=source,reported=value)
    for r in dividends:
        assert r['previous']<r['ex_date']<=r['paid']
        implied=(D(r['before_raw'])-D(r['before_adj'])*D(r['ex_raw'])/D(r['ex_adj']))/100
        residual=implied-D(r['ils'])
        assert abs(residual)<D('.0001')
        change=D(r['ils'])-D(r['reported'])
        assert abs(change)<=D('.005' if r['ticker']=='PLRM' else '.00001')
        dist.append(dict(ticker=r['ticker'],ex_date=r['ex_date'],implied_ils=implied,residual_ils=residual,
                         issuer_ils=r['reported'],provider_minus_issuer_ils=change,evidence=r['issuer']))
    write('distribution_checks',dist)
    out=[]
    for issuer,source,release in [('POLP','poq24t','2024-11-12'),('RIMO','rmq24t','2024-11-27'),('PLRM','paq24t','2024-11-27')]:
        for case,date in [('next','2024-11-13' if issuer=='POLP' else '2024-11-28'),('common','2024-11-28')]+([('block','2022-02-07')] if issuer=='RIMO' else []):
            a=prices[issuer,date]
            b=prices[issuer,'2025-12-31']
            assert D(b['l'])<=D(b['c'])<=D(b['h']) and D(b['v'])>0
            if case=='block':
                start=D('80.50')
            else:
                assert release<date and D(a['l'])<=D(a['o'])<=D(a['h']) and D(a['v'])>0
                start=D(a['o'])/100
            end=D(b['c'])/100
            dvs=[r for r in dividends if r['ticker']==issuer and date<r['ex_date']<=b['t']]
            assert all(r['paid']<=b['t'] for r in dvs)
            div=sum(D(r['ils']) for r in dvs)
            def ret(bp):
                k=D(bp)/10000
                return 100*((end*(1-k)+div)/(start*(1+k))-1)
            # Check only. Reinvestment convention differs from the held-cash calculation.
            adj=100*((D(b['a'])/100)/(start*D(a['a'])/D(a['c']))-1) if case!='block' else None
            out.append(dict(ticker=issuer,case=case,entry=date,exit=b['t'],opened_ils=start,closed_ils=end,
                            dividends_ils=div,price_only_pct=100*(end/start-1),gross_pct=ret(0),
                            ten_bp_pct=ret(10) if case!='block' else None,fifty_bp_pct=ret(50) if case!='block' else None,
                            reinvest_proxy_pct=adj,opening_session_volume=a['v'] if case!='block' else None,
                            closing_session_volume=b['v'],source='rm23 p7' if case=='block' else source))
    return out
if __name__=='__main__':
    write('positions',returns())
