from prices_fetch import *
from decimal import Decimal as D
from statistics import mean,median
def returns():
    notes={r['id']:r for r in read('collections.csv') if r['wrate']=='1'}
    quotes=read('prices.csv');assert set(notes)=={r['id'] for r in quotes}
    payouts=read('cash.csv')+read('tru.csv')
    results=[]
    for r in quotes:
        i=r['id'];n=notes[i];t=r['ticker']
        assert n['filed']==r['filed']<r['start'] and int(n['year'])+1==int(r['end'][:4]) and tickers[int(i)]==t
        div=[p for p in payouts if p['id']==i]
        assert all(p['symbol']==t and r['start']<p['ex']<=r['end'] for p in div)
        assert sorted(p['ex'] for p in div)==r['hf_ex_dates'].split()
        if not div:
            assert (not r['hf_days'] or not int(r['hf_days']) or D(r['hf_adjustment_range'])==0) and (i=='11' or D(r['sa_ratio_range'])<D('.00001'))
        for s in ('open','close'):
            if r['hf_'+s] and r['sa_'+s]:assert abs(D(r['hf_'+s])-D(r['sa_'+s]))<=D('.005')
        assert D(r['sa_volume'] or r['hf_volume'])>0 and D(r['sa_exit_volume'])>0
        a=D(r['sa_open'] or r['hf_open']);b=D(r['sa_close']);d=sum(D(p['amount']) for p in div)
        gross=100*((b+d)/a-1)
        f=D('.001')
        net=100*((b*(1-f)+d)/(a*(1+f))-1)
        entry={'11':'ISDR','25':'FLT'}.get(i,t)
        results.append(dict(id=i,name=n['name'],cik=n['cik'],origin=n['year'],entry_symbol=entry,exit_symbol=t,
            share={'2':'common (GTN)','45':'A','41':'common','34':'NYSE common'}.get(i,'common'),filed=r['filed'],
            entry=r['start'],exit=r['end'],open_split=a,close_split=b,dividends=d,
            as_traded_open=a*(5 if t=='EXLS' else 1),as_traded_close=b*(5 if i=='30' else 1),split=5 if i=='32' else 1,
            gross_pct=gross,net_pct=net,cash_minus_net=-net,actual=n['actual'],severe=n['severe'],q3=n['q3'],v6=n['v6'],scope=n['scope'],
            both_silent=int(n['q3']==n['v6']=='0'),two_quotes=int(bool(r['sa_open'] and r['hf_open'] and r['hf_close'])),
            input_url=n['url'],outcome_url=n['outcome'],price_link=r['source'] if r['sa_open'] else 'https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price'))
    save('returns.csv',results)
    summaries=[]
    for label,u in [('all',results),('dual',[r for r in results if r['two_quotes']]),('separate',[r for r in results if r['scope'] in ['separate','gross']]),('silent',[r for r in results if r['both_silent']]),('dual_silent',[r for r in results if r['two_quotes'] and r['both_silent']])]:
        for z in ['all','1','0']:
            a=[r for r in u if z=='all' or r['actual']==z]
            if a:summaries.append(dict(scope=label,decline=z,n=len(a),issuers=len({r['cik'] for r in a}),cash_wins=sum(r['net_pct']<0 for r in a),
                mean_gross=mean(r['gross_pct'] for r in a),mean_net=mean(r['net_pct'] for r in a),median_net=median(r['net_pct'] for r in a)))
    save('return_summary.csv',summaries)
if __name__=='__main__':returns()
