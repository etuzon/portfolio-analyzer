"""Independent US outcome-price, calendar, coverage and round trip checks."""
from common import *
from collections import Counter, defaultdict
from datetime import timedelta
from math import isclose
import json
import pyarrow.parquet as parquet

identity=lambda r:(r['id'],r['year'])
bykey=lambda name:{identity(r):r for r in rows(STUDY/(name+'.csv'))}
counter=Counter()

def check(actual,expected,kind,label):
    for key,v in expected.items():
        obs=actual[key]
        if v is None or isinstance(v,str):
            passed=obs==('' if v is None else v)
        else:
            passed=obs and isclose(float(obs),float(v),rel_tol=3e-10,abs_tol=3e-10)
        assert passed,(label,key,v,obs)
        counter[kind]+=1

def calendar():
    # Weekday sessions including short days, observed holidays, Good Friday and Carter closure.
    holidays = {
        2020:'1225', 2021:'0101 0118 0215 0402 0531 0705 0906 1125 1224',
        2022:'0117 0221 0415 0530 0620 0704 0905 1124 1226',
        2023:'0102 0116 0220 0407 0529 0619 0704 0904 1123 1225',
        2024:'0101 0115 0219 0329 0527 0619 0704 0902 1128 1225',
        2025:'0101 0109 0120 0217 0418 0526 0619 0704 0901 1127 1225'}
    d=date(2020,12,12)
    while d<date(2026,1,1):
        if d.weekday()<5 and d.strftime('%m%d') not in holidays[d.year].split():
            yield d.isoformat()
        d+=timedelta(days=1)

def getmarkets(names):
    data=defaultdict(dict)
    for i,record in enumerate((STUDY/'../cycle-19/quotes.sha256').read_text().splitlines()[:4]):
        path=STUDY/f'../cycle-20/.work/prices/{i}.parquet'
        assert digest(path)==record.split()[0]
        q=parquet.read_table(path,columns=['date','symbol','open','close','adj_close','volume'],
             filters=[('symbol','in',sorted(names)),('date','>=','2020-12-12'),('date','<','2026-01-01')])
        for d,t,*vs in zip(*(x.to_pylist() for x in q.columns)):
            assert d not in data['hf',t]
            data['hf',t][d]=vs
    for r in rows(STUDY/'market_sources.csv'):
        if r['status']!='200':
            continue
        t=r['symbol']
        path=STUDY/f'.work/markets/{t}.json'
        assert digest(path)==r['sha256']
        for p in json.loads(path.read_text())['data']:
            if '2020-12-12'<=p['t']<'2026-01-01':
                assert p['t'] not in data['sa',t]
                data['sa',t][p['t']]=[p.get(f) for f in 'ocav']
    return data

def audit():
    cal=list(calendar())
    decisions={identity(r):r for r in rows(STUDY/'ledger.csv') if r['sample']=='US' and r['color']}
    out=bykey('returns')
    assert len(decisions)==len(out)==749 and decisions.keys()==out.keys()
    old=bykey('../cycle-20/returns')
    assert len(old)==41 and old.keys()<=out.keys()
    symbols=bykey('symbols')
    entry1,entry2=bykey('finance/covers'),bykey('other_covers')
    exitdoc=bykey('exit_covers')
    bysymbol=defaultdict(set)
    for k,r in out.items():
        if r['ticker']:
            bysymbol[r['ticker']].add(k[0])
    assert {t for t,g in bysymbol.items() if len(g)>1}=={'CLB'}
    assert {int(y) for (c,y),r in out.items() if r['ticker']=='CLB'}=={2020,2021,2024}
    daily=getmarkets(set(bysymbol)|{'AAPL'})
    actual_cal=list(rows(STUDY/'sessions.csv'))
    assert [r['date'] for r in actual_cal]==cal
    for r in actual_cal:
        check(r,{feed:int(r['date'] in daily[feed,'AAPL']) for feed in ('sa','hf')},'calendar',r['date'])
    quotes={(identity(r),r['feed']):r for r in rows(STUDY/'quotes.csv')}
    assert len(quotes)==1498
    actions={(identity(r),r['feed'],r['day']):r for r in rows(STUDY/'factors.csv')}
    actual_actions=0
    values={}
    big=[]
    excluded={('ARIS','2024'):'merger',('MDU','2022'):'spin',('MDU','2023'):'spin',('BWA','2022'):'spin'}
    for k,warning in decisions.items():
        issue,y=k
        ticker=out[k]['ticker']
        known=ticker in symbols[k]['symbols'].split()
        candidates=(entry1[k]['symbols'] if k in entry1 else entry2[k]['symbol']).split()
        if k in old:
            assert ticker==old[k]['ticker']
        elif 'LIBERTY MEDIA COR' in warning['name'] or not candidates:
            assert not ticker
        else:
            assert ticker in candidates
        fields={f:warning[f] for f in 'id year name decision color status severe recover escalate split pressure staged'.split()}
        info=warning['next1_date'] if warning['next1_event'] else ''
        sessions=[d for d in cal if warning['decision']<d<f'{int(y)+2}-01-01']
        wait=next((d for d in sessions if info and d>info),'')
        a,b=sessions[0],sessions[-1]
        fields.update(ticker=ticker,entry=a,wait=wait,exit=b,after=info,event=warning['actual'],current=int(known))
        multiples={}
        for feed in ['hf','sa']:
            q=quotes[k,feed]
            price=daily[feed,ticker]
            seen=[d for d in sessions if d in price]
            steps=0
            prior=None
            bad=0
            for d in seen:
                o,c,z,v=price[d]
                if not c or not z or min(c,z)<=0:
                    bad=1
                    continue
                f=z/c
                if prior and abs(f-prior)>.0002*prior:
                    change=(f-prior)/prior
                    check(actions[k,feed,d],dict(prior=prior,factor=f,change=change,ticker=ticker),'action',(k,d))
                    steps+=1
                    if abs(change)>.1:
                        big.append((ticker,y,d,feed,change))
                prior=f
            actual_actions+=steps
            m=dict(**fields,feed=feed,sessions=len(sessions),missing=len(sessions)-len(seen),first=seen[0] if seen else None,
                   last=seen[-1] if seen else None,actions=steps,invalid=bad)
            for tag,d in [('entry',a),('wait',wait),('exit',b)]:
                m.update({tag+'_'+ch:n for ch,n in zip('ocav',price.get(d,[None]*4))})
            check(q,m,'quotes',(k,feed))
            if len(sessions)==len(seen) and not bad:
                for d in [a,wait]:
                    if not d:
                        continue
                    opening,close,adj,vol=map(lambda x:Fraction(str(x)),price[d])
                    if min(opening,close,adj,vol,*price[b][1:])>0:
                        invested=opening*adj/close
                        multiples[d,feed]=Fraction(str(price[b][2]))/invested
        sa=multiples.get((a,'sa'))
        hf=multiples.get((a,'hf'))
        gap=abs(sa-hf) if sa and hf else None
        use='sa' if sa else 'hf' if hf else ''
        price=sa or hf
        dropped='unknown_share' if not ticker else 'no_window' if price is None else 'conflict' if gap and gap>Fraction(1,1000) else ''
        if k in old:
            p=old[k]
            assert p['entry']==a and p['exit']==b
            legacy=numeric(p['adjusted_close'])/numeric(p['adjusted_open'])
            assert abs(100*(legacy-1)-numeric(p['gross']))<Fraction(1,10**9)
            if not price:
                use='C20'
                price=legacy
                dropped=''
            elif abs(legacy-price)>Fraction(1,1000):
                dropped='conflict'
        dropped=excluded.get((ticker,y),dropped)
        if dropped:
            price=None
        elif not known and k not in old:
            doc=exitdoc[k]
            assert ticker==doc['ticker'] and f'/data/{int(issue)}/' in doc['checked']
            assert doc['line'] or ticker in ('SQSP','AVNS')
        delay=multiples.get((wait,use)) if price else None
        if delay and gap is not None and (wait,'sa') in multiples and (wait,'hf') in multiples:
            if abs(multiples[wait,'sa']-multiples[wait,'hf'])>Fraction(1,1000):
                delay=None
        def pct(p,bps):
            if p:
                return 100*(p*Fraction(10000-bps,10000+bps)-1)
        entry=pct(price,10)
        later=pct(delay,10)
        values[k]=dict(**fields,feed=use,covered=int(bool(price)),strict=int(bool(price and (known or k in old))),reason=dropped,
                   disagreement=gap,gross=pct(price,0),net=entry,stress=pct(price,50),later=later,
                   wait_minus_buy=later-entry if delay else None)
        check(out[k],values[k],'returns',k)
    assert actual_actions==len(actions)
    assert {t for t,y,d,g,f in big}=={'ONTF','MDU','BWA'}
    correction=bykey('corrections/quotes_before_identity')
    touched={k for k in out if correction[k]!=out[k]}
    print('Before identity corrections',len(touched),sorted((out[k]['ticker'],k[1],correction[k]['net'],out[k]['reason']) for k in touched))
    assert all(any((out[k]['ticker'],k[1])==i for k in touched) for i in excluded)
    groups=dict()
    for r in values.values():
        tags={'all',r['status'],'alerts' if r['color']!='G' else 'green'}
        if r['color']=='R':tags.add('red')
        if r['color']=='Y':tags.add('yellow')
        if r['escalate']=='1':tags.add('up')
        if r['recover']=='1':tags.add('down')
        if r['color']!='G' and r['split']=='0':tags.add('split_drop')
        if r['color']=='G' and r['pressure']=='1':tags.add('pressure_add')
        if r['severe']=='1':
            tags.add('loss')
            if r['color']=='Y':tags.add('severe_yellow')
        for t in tags:
            groups.setdefault(t,[]).append(r)
    cases={(g,t,o) for g in groups for t in ('all','strict','overlap') for o in ['','2020','2021','2022','2023','2024']}
    for actual in rows(STUDY/'payoffs.csv'):
        g,t,o=case=actual['group'],actual['mode'],actual['omit']
        cases.remove(case)
        allrows=[r for r in groups[g] if r['year']!=o]
        data=[r for r in allrows if r['covered'] and (t=='all' or t=='strict' and r['strict'] or t=='overlap' and r['disagreement'] is not None)]
        pairs=[r for r in data if r['later'] is not None]
        v=[r['net'] for r in data]
        avg=lambda x,k:sum(r[k] for r in x)/len(x) if x else None
        check(actual,dict(n=len(data),attempts=len(allrows),gross=avg(data,'gross'),net=avg(data,'net'),stress=avg(data,'stress'),
                median=median(v) if v else None,wins=sum(x>0 for x in v),losses=sum(x<0 for x in v),
                saved=sum(max(0,-x)/100 for x in v) if v else None,missed=sum(max(0,x)/100 for x in v) if v else None,
                wait_n=len(pairs),paired_entry=avg(pairs,'net'),later=avg(pairs,'later'),change=avg(pairs,'wait_minus_buy')),'payoffs',case)
    assert not cases
    print(len(cal),'market sessions',len(quotes),'quotes',len(actions),'action adjustments',len(values),'outcomes',len(groups)*18,'aggregate rows')
    print('Outcome status',Counter(r['reason'] for r in values.values()))
    print('Verified cells',counter)
    print('Large distributions',big)
if __name__=='__main__':audit()
