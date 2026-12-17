"""Compute original and extended investment windows independently of implementation code."""
from claims import *
from statistics import mean
from collections import defaultdict
from datetime import datetime

def near(actual,want,context,tolerance=1e-7):
    assert (actual in (None,'') and want in (None,'')) or (actual not in (None,'') and want not in (None,'') and abs(float(actual)-float(want))<=tolerance),(context,actual,want)
def ratio(price,adj,close):
    return float(price)*float(adj)/float(close)
def wealth(x,cost):
    return 100*(x*(1-cost)/(1+cost)-1)

def investors():
    bars={(d['share'],d['bar']):d for d in read('investors/prices.csv')}
    aliases={('MTRN','MTRN'):'mm',('MTRN','MORE.S9'):'mt',('POOL','POOL'):'pp',('POOL','SPY'):'ps',('KMDA','KMDA'):'kk',('KMDA','SPY'):'ks'}
    for x in read('investors/returns.csv'):
        instrument=aliases[x['case'],x['asset']]
        entry=bars[instrument,x['entry']]
        exitbar=bars[instrument,'exit']
        assert min(int(entry['volume']),int(exitbar['volume']))>0
        assert datetime.strptime(x['date'],'%d/%m/%Y').date().isoformat()==entry['date']
        assert exitbar['date']=='2025-12-31'
        scale=100 if instrument.startswith('m') else 1
        buy=float(entry['open'])/scale
        sale=float(exitbar['close'])/scale
        distributions=[d for d in read('investors/cash.csv') if d['share']==instrument[1] and entry['date']<d['ex']<=exitbar['date']]
        div=sum(float(d['USD']) for d in distributions)
        unpaid=sum(float(d['USD']) for d in distributions if d['paid']>exitbar['date'])
        for name,val in [('open',buy),('exit',sale),('gross_dividend',div),('of_which_receivable',unpaid)]:
            near(x[name],val,(instrument,name))
        for k,fee in [('gross_pct',0),('net10_pct',.001),('net50_pct',.005)]:
            ret=100*((sale*(1-fee)+div)/(buy*(1+fee))-1)
            near(x[k],ret,(instrument,k),.00000051)
    raw={(d['issuer'],d['period']):d for d in read('investors/statements.csv')}
    for r in read('investors/operations.csv'):
        x=raw[r['issuer'],r['period']]
        a,b=[100*float(x[q+'_op'])/float(x[q+'_sales']) for q in ('earlier','later')]
        for name,want in [('earlier_pct',a),('later_pct',b),('change_pp',b-a),('decline',int(b-a<-.5)),('serious',int(b-a<-.5 and a>0>b))]:
            near(r[name],want,(r['issuer'],name),.00000051)
    print('Three issuer cases, twelve operating comparisons and twelve shareholder or index paths at both fee levels verified.')

def main():
    prior={order(r):r for r in read('../cycle-21/returns.csv')}
    pair={(order(r),r['feed']):r for r in read('../cycle-21/quotes.csv')}
    special={order(r):r for r in read('../cycle-20/returns.csv') if order(r) in prior and prior[order(r)]['feed']=='C20'}
    records={order(r):r for r in read('money/positions.csv')}
    base={order(r):r for r in read('us_calls.csv')}
    obs={order(r):r for r in read('qa/primary.csv') if order(r) in base}
    assert len(prior)==749 and len(records)==len(obs)==781 and len(special)==4 and set(records)==set(base)
    prices=defaultdict(dict)
    for d in read('money/prices.csv'):
        assert d['date'] not in prices[d['ticker']]
        prices[d['ticker']][d['date']]=d
    days=sorted(prices['SPY'])
    # Checked directly against five completion 8-Ks in money/merger_terms.csv.
    terms={'ANSS':('2025-07-17',199.91,.3399,'SNPS'),'ALXN':('2021-07-21',60,2.1243,'AZN'),'X':('2025-06-18',55,0,''),'CTXS':('2022-09-30',104,0,''),'ATVI':('2023-10-13',95,0,'')}
    for r in read('money/merger_terms.csv'):
        assert (r['date'],float(r['cash']),float(r['units']),r['listing'])==terms[r['ticker']]
    def adjusted(d):
        assert float(d['volume'])>0
        return ratio(d['open'],d['adj_close'],d['close'])
    def spy_multiple(a,b):
        return float(prices['SPY'][b]['adj_close'])/adjusted(prices['SPY'][a])
    checks=Counter()
    for ix,d in records.items():
        for k,v in base[ix].items():
            if k in d:assert d[k]==v,(ix,k,v,d[k])
        a=min(t for t in days if t>d['decision'])
        b=max(t for t in days if t[:4]==str(ix[1]+1))
        w=min(t for t in days if t>d['next1_date']) if obs[ix]['next1_event'] else ''
        assert (a,w,b)==(d['entry'],d['wait'],d['exit']),ix
        if w:assert d['next1_date']==obs[ix]['next1_date'] and a<w<b
        if d['pressure']=='1' and w:
            assert d['pressure_escalation']==obs[ix]['pressure_up'] and d['pressure_apparent']==obs[ix]['apparent']
        s=d['ticker']
        old=prior.get(ix,{})
        G=H=None
        label='missing'
        if old.get('net'):
            label='original'
            assert s==old['ticker']
            if ix in special:
                p=special[ix]
                G=float(p['adjusted_close'])/float(p['adjusted_open'])
            else:
                q=pair[ix,old['feed']]
                assert q['ticker']==s and q['entry']==a and q['exit']==b
                def earnings(kind):
                    assert min(float(q[k+'_v']) for k in [kind,'exit'])>0
                    return float(q['exit_a'])/ratio(q[kind+'_o'],q[kind+'_a'],q[kind+'_c'])
                G=earnings('entry')
                if w:H=earnings('wait')
        elif s in prices:
            t=prices[s]
            end=max(day for day in t if a<=day<=b)
            last=t[end]
            if end==b:
                label='added';terminal=float(last['adj_close'])
            else:
                stamp,cash,units,new=terms[s]
                assert days[days.index(stamp)-1]==end and w<=end
                if new:
                    buyer=prices[new]
                    cash+=units*float(buyer[stamp]['close'])*float(buyer[b]['adj_close'])/float(buyer[stamp]['adj_close'])
                label='merger';terminal=cash*float(last['adj_close'])/float(last['close'])
            G=terminal/adjusted(t[a])
            H=terminal/adjusted(t[w]) if w else None
        assert label==d['coverage'],ix
        checks[label]+=1
        for suffix,fee in [('',.001),('_50',.005)]:
            expected={'spy':wealth(spy_multiple(a,b),fee),'late_spy':wealth(spy_multiple(w,b),fee) if w else None,'hold':wealth(G,fee) if G else None,
                      'late':wealth(H,fee) if H else None,'sell':wealth(G/H,fee) if H else None,
                      'switch':100*((1+wealth(G/H,fee)/100)*(1+wealth(spy_multiple(w,b),fee)/100)-1) if H else None}
            for k,x in expected.items():near(d[k+suffix],x,(s,ix,k+suffix))
    print('Decision paths',checks)
    def eligible(panel,r):
        if panel=='strict':return r['coverage']=='original' and r['matched_origin']=='1'
        if panel=='overlap':return r['coverage']=='original' and r['overlap']=='1'
        if panel.startswith('omit_'):return r['year']!=panel[5:]
        return True
    def windows(panel):
        return [d for d in records.values() if (d['coverage']=='original' or (panel=='extended' and d['hold'])) and eligible(panel,d)]
    for i,r in enumerate(read('money/methods.csv'),1):
        m=r['method'].rstrip('*')
        panel=r['panel']
        eligible_calls=[d for d in records.values() if eligible(panel,d) and d[m] and d['pressure']]
        subset=[d for d in windows(panel) if d[m] and d['pressure']]
        alarm=[d for d in subset if d[m]=='1']
        misses=sum(d[m]=='1' for d in eligible_calls)-len(alarm)
        figures=dict(attempts=len(eligible_calls),n=len(subset),warnings=len(alarm),unknown_warnings=misses,changed=sum(d[m]!=d['pressure'] for d in subset),
                     avoided=sum(max(-float(d['hold']),0) for d in alarm)/100,forgone=sum(max(float(d['hold']),0) for d in alarm)/100,
                     missing_be=-sum(float(d['hold'])for d in alarm)/misses if misses else None)
        if subset:
            for ending in ['','_50']:
                hs=[float(d['hold'+ending]) for d in subset]
                ss=[float(d['spy'+ending]) for d in subset]
                figures['hold'+ending]=mean(hs)
                figures['spy'+ending]=mean(ss)
                for key,fallback in [('cash',[0]*len(subset)),('equity',ss)]:
                    def mix(label):
                        return mean(p if row[label]=='1' else h for row,p,h in zip(subset,fallback,hs))
                    figures[key+ending]=mix(m)
                    figures['vs_pressure_'+key+ending]=mix(m)-mix('pressure')
        for k,v in figures.items():near(r[k],v,(panel,m,k))
    print('Matched pricing rows',i)
    for j,r in enumerate(read('money/timing.csv'),1):
        subset=[d for d in windows(r['panel']) if d['late']]
        rule=r['rule']
        action='switch' if rule.startswith('rotate') else 'sell' if rule.startswith('sell') else 'late'
        gate={'trial_buy_base_apparent':'recover','trial_buy_apparent':'pressure_apparent','sell_yellow_escalation':'escalate'}.get(rule,'pressure_escalation')
        def value(d):
            if d[gate]=='1':return float(d[action])
            if action=='late' and d['base' if gate=='recover' else 'pressure']=='1':return 0
            return float(d['hold'])
        near(r['policy'],mean(value(d) for d in subset),(r['panel'],rule))
        assert int(r['n'])==len(subset) and int(r['changed'])==sum(d[gate]=='1' for d in subset)
    print('Follow-up scenarios',j)
    secondary={r['date']:r for r in read('money/passive_second.csv')}
    for j,r in enumerate(read('money/passive.csv'),1):
        a,b=r['entry'],r['exit']
        first=wealth(spy_multiple(a,b),.001)
        comp=None
        if a in secondary and b in secondary:
            u=secondary[a]
            comp=wealth(float(secondary[b]['adj_close'])/ratio(u['open'],u['adj_close'],u['close']),.001)
        near(r['spy'],first,a)
        near(r['second'],comp,a)
    print('Independent passive comparisons',j)
    sample=[r for r in windows('original') if r['actual']]
    for j,d in enumerate(read('money/choices.csv'),1):
        m=d['method'].rstrip('*')
        subset=[r for r in sample if r[m] and (d['cohort']=='all' or (r[m]=='1')==(d['cohort']=='warned'))]
        assert len(subset)==int(d['n'])
        over=[float(r['hold'])-(0 if d['alternative']=='cash' else float(r['spy'])) for r in subset]
        right=sum((v<0)==(r[m]=='1') for r,v in zip(subset,over))
        assert int(d['correct_choice'])==right
    print('Hindsight decisions',j)
    investors()

if __name__=='__main__':main()
