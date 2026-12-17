"""Exploration suggested by the joint misses. No reranking or alteration of original forecasts."""
from score import *

def build():
    dates=take('timeline.csv',key)
    a=[];audit=[]
    for r in read('ledger.csv'):
        if r['horizon']!='future':continue
        t=dates[key(r)]
        for k in ['origQ1','priorQ3']:
            r[k]=t[k]
        r['either']=max(r['v6'],r['q3own']) if r['v6'] and r['q3own'] else ''
        a.append(r)
        audit.append({k:r[k] for k in 'cik year name decision origQ1 priorQ3 q3own v6 either sectorcall actual severe'.split()}|{k:t[k] for k in ['origQ1_date','origQ1_source','priorQ3_date','priorQ3_source']})
    save('past_quarter.csv',audit)
    rows=[]
    for k in ['origQ1','priorQ3','sectorcall','arload','salesdown','absorption','wrate','crate','wrtyrate','early','stream','v7','nineown','annual']:
        for b in ['either','q3own','v6']:
            for mode in ['add','replace','veto','silent']:
                set_=[dict(r) for r in a if mode!='silent' or r[b]=='0']
                for r in set_:
                    r['proposal']=r[k] if mode in ['silent','replace'] else (max if mode=='add' else min)(r[k],r[b]) if r[k] and r[b] else r[b]
                rows.append(dict(factor=k,mode=mode,**measure(set_,'proposal',b,ci=(b=='either' and mode=='add' or k=='origQ1'))))
    save('memory.csv',rows)
    s=take('../cycle-18/ledger.csv',k3)
    x=take('inputs.csv',key)
    data=[]
    topics={}
    for line in Path('switch_notes.txt').read_text().splitlines():
        i,v=line.split(' ',1);topics[int(i)]=v
    for i,v in enumerate(read('../cycle-18/switches.csv')):
        t=dates[key(v)];p=s['future',*key(v)];q=x[key(v)]
        def verdict(z):
            if v['stream']==v[z]:return 'agree'
            return ('found' if v['stream']=='1' else 'missed') if v['actual']=='1' else ('added' if v['stream']=='1' else 'cleared')
        data.append(dict(row_id=i,**v,q3_change=verdict('q3own'),v6_change=verdict('v6'),accepted=q['accepted'],next_weekday=t['next_weekday'],decision=t['decision'],recognized=p['convert'],prior_recognized=p['prior'],difference=D(p['convert'])-D(p['prior']),sales_9m=q['ytd_sales'],half_point_scale=D('.005')*D(q['ytd_sales']) if q['ytd_sales'] else '',
            **{k:t[k] for k in ['origQ1','origQ1_date','origQ1_source','first_grid','first_grid_basis','first_later','first_later_basis','first_target','first_target_basis']},
            check=topics.get(i,'Concordant non-event. No incremental warning to explain.')))
    save('revisit.csv',data)
if __name__=='__main__':build()
