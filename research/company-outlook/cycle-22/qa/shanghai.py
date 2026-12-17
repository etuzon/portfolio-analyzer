"""Independent units, action, availability and matched returns on the archived market data."""
from distributions import bars,parts,M
from economics import check,keyed,order,read,Path,filehash,Counter,D
from statistics import mean
from collections import defaultdict
from datetime import date

def run():
    folder=M.parent
    assert filehash(folder/'protocol.md')==(folder/'protocol.sha256').read_text().split()[0]
    calls={k:r for k,r in keyed('predictions').items() if r['sample']=='CN'}
    grades=keyed('qa/primary')
    sessions={y:bars('510300',str(y)) for y in (2015,2019)}
    assert len(sessions[2015])==258 and len(sessions[2019])==256
    assert sessions[2015][0][0]=='2015-12-14' and sessions[2015][-1][0]=='2016-12-30'
    assert sessions[2019][0][0]=='2019-12-13' and sessions[2019][-1][0]=='2020-12-31'
    prices=defaultdict(list)
    files={order(r):r for r in read(folder/'sources.csv') if r['feed']=='raw'}
    paths=keyed(str(folder/'windows'))
    bench=keyed(str(folder/'benchmark'))
    assert set(calls)==set(paths) and len(paths)==182 and len(bench)==2
    assert set(files)==set(paths)|set(bench)
    for row in read(folder/'bars.csv'):
        prices[order(row)].append([row[col] for col in ('date','open','close','high','low','volume')])
    validated={}; actions={}; terms=Counter()
    for key,row in {**bench,**paths}.items():
        c,y=key
        raw=bars(c,str(y))
        assert filehash(M/f'{c}-{y}-raw.json')==files[key]['sha256']
        assert [s for s in prices[key] if s[0]>f"{y}-12-12"]==[d[:6] for d in raw]
        hist={d[0]:d for d in raw}
        assert len(hist)==len(raw)
        wanted=[p[0] for p in sessions[y]]
        a,b=wanted[0],wanted[-1]
        assert (a,b)==(row['entry'],row['exit'])
        assert c in row['source'] and files[key]['url']==row['source']
        eligible=set(hist)==set(wanted) and c not in ('600090','600882')
        if key in calls:
            for k,v in calls[key].items():
                if k in row and k not in ('gross','net'):assert row[k]==v,(key,k)
            assert row['actual']==grades[key]['actual'] and row['severe']==grades[key]['severe']
        check(row,'observed',len(raw));check(row,'missing',len(set(wanted)-set(hist)))
        if a not in hist or b not in hist:eligible=False
        else:
            for t in (a,b):
                u=hist[t]
                if min(D(x) for x in u[1:6])<=0 or D(u[3])==D(u[4]):eligible=False
        stock=D(1);cash=D(0);prior=None
        for d in raw:
            stamp=d[0]
            bonus=inc=D(0)
            if c=='510300' and stamp=='2016-01-20':inc=D('.051')
            for detail in d[6:]:
                if not detail.get('FHcontent'):
                    eligible=False;continue
                assert detail['cqr']==stamp
                x,z,unknown=parts(detail)
                assert not unknown
                if detail['djr']<a:continue
                if detail['nd']!=str(y) and eligible:
                    # Hand-read first target FY notes for interim dividends
                    # AN201704270536818074 lines 1874–1878, AN202103291478057816
                    # lines 2065–2067, AN202103251476308612 lines 9742–9743.
                    assert x==D({'600285':'1.5','600273':'2','601857':'.8742'}[c])
                inc+=D(x)/10
                bonus+=D(z)/10
            if prior and eligible:
                change=(D(d[2])*(1+bonus)+inc)/prior-1
                assert abs(change)<D('.11'),(key,stamp,change)
            prior=D(d[2])
            if bonus or inc:actions[c,y,stamp]=(bonus+1,inc)
            cash+=stock*inc
            stock*=1+bonus
        assert eligible==bool(row['net']),(key,eligible,row['why'])
        if not eligible:
            assert not row['gross'] and not row['stress']
            continue
        opening=D(hist[a][1]);exit=D(hist[b][2])
        for name,x in [('cash',cash),('shares',stock),('open',opening),('close',exit)]:check(row,name,x)
        values=[]
        for name,fee in [('gross',D(0)),('net',D('.001')),('stress',D('.005'))]:
            value=100*((cash+exit*stock*(1-fee))/(opening*(1+fee))-1)
            check(row,name,value)
            if fee:values.append(value)
        validated[key]=values
        if key in paths:
            terms[y]+=1
            check(row,'passive',validated['510300',y][0])
            check(row,'passive50',validated['510300',y][1])
    for a in read(folder/'actions.csv'):
        if not a['factor']:continue
        factor,cash=actions.pop((*order(a),a['date']))
        check(a,'per_share',cash)
        check(a,'factor',factor)
    assert not actions
    print('Shanghai attempts, raw sessions, screened company paths',len(paths),sum(map(len,prices.values())),terms)
    print('510300',*[list(map(float,validated['510300',y])) for y in (2015,2019)])
    for i,r in enumerate(read(folder/'methods.csv'),1):
        m=r['method'].rstrip('*')
        def include(k):
            if not calls[k][m] or not calls[k]['pressure']:return False
            if r['panel'] in ('2015','2019'):return int(r['panel'])==k[1]
            if r['panel'] in ('true','false'):return grades[k]['initial_flag']==('tp' if r['panel']=='true' else 'fp')
            return r['panel']=='all'
        universe=[k for k in calls if include(k)]
        have=[k for k in universe if k in validated]
        alarms={k for k in have if calls[k][m]=='1'}
        for field,v in zip(('available','priced','alerts','difference_count'),(len(universe),len(have),len(alarms),sum(calls[k][m]!=calls[k]['pressure'] for k in have))):
            check(r,field,v)
        if not have:continue
        check(r,'gains_skipped',sum(max(validated[k][0],0) for k in alarms)/100 if alarms else None)
        check(r,'losses_avoided',sum(max(-validated[k][0],0) for k in alarms)/100 if alarms else None)
        for ix,end in enumerate(('','50')):
            def avg(policy):
                return mean(policy(k,validated[k][ix],validated['510300',k[1]][ix]) for k in have)
            vals=dict(buy=avg(lambda k,x,y:x),fund=avg(lambda k,x,y:y),avoid=avg(lambda k,x,y:0 if k in alarms else x),
                      rotate=avg(lambda k,x,y:y if k in alarms else x))
            vals['vs_pressure']=vals['avoid']-avg(lambda k,x,y:0 if calls[k]['pressure']=='1' else x)
            for name,v in vals.items():check(r,name+end,v)
    print('Matched investment screens',i)
    delays=keyed(str(folder/'delayed'))
    assert set(delays)=={k for k in paths if k in validated and calls[k]['pressure'] and grades[k]['next1_date']}
    models=['staged','release','pressure_release','follow_alarm','pressure']
    for (c,y),r in delays.items():
        k=(c,y)
        d=grades[k]
        assert r['next1_date']==d['next1_date'] and r['next1_url']==d['next1_url']
        expected=min(s[0] for s in sessions[y] if s[0]>d['next1_date'])
        assert r['entry']==expected and r['exit']==paths[k]['exit']
        for m in models:
            assert r[m]==(calls[k][m] if m=='pressure' else d[m])
        for suffix,fee,ix in [('',D('.001'),0),('50',D('.005'),1)]:
            check(r,'dec'+suffix,validated[k][ix])
            for field,code in [('stock',c),('fund','510300')]:
                seq=[s for s in bars(code,str(y)) if s[0]>=expected]
                assert seq[0][0]==expected and D(seq[0][5])>0 and D(seq[0][3])>D(seq[0][4])
                assert expected>'2016-01-20'
                units=D(1)
                cash=D(0)
                for bar in seq[1:]:
                    for ex in bar[6:]:
                        x,z,other=parts(ex)
                        assert expected<=ex['djr'] and not other
                        cash+=units*D(x)/10
                        units*=1+D(z)/10
                amount=(D(seq[-1][2])*units*(1-fee)+cash)/(D(seq[0][1])*(1+fee))
                check(r,field+suffix,100*(amount-1))
    for row in read(folder/'later.csv'):
        name=row['method'].rstrip('*')
        assert name in models
        models.remove(name)
        kset=[r for r in delays.values() if r[name]]
        check(row,'eligible',len(kset))
        check(row,'priced',len(kset))
        check(row,'alerts',sum(int(r[name]) for r in kset))
        for s in ('','50'):
            for c in ['dec','stock','fund']:check(row,c+s,mean(D(r[c+s]) for r in kset))
            check(row,'avoid'+s,mean(D(r['stock'+s]) if r[name]=='0' else 0 for r in kset))
            check(row,'rotate'+s,mean(D(r[('stock' if r[name]=='0' else 'fund')+s]) for r in kset))
    assert not models
    print('First exchange open after following Q1 release and 5 methods',len(delays))
if __name__=='__main__':run()
