"""Diagnostics on the frozen Australian call records. No rules selected."""
from common import *
rows=read('graded.csv')
names='write asset overdue warranty'.split()
omit={
    'all': set(),
    # Include suspects liberally. No substitute observation belongs in the earlier prediction.
    'presentation':set('BKN08 BKN09 BXB09 AAX09 EHL09 HIL08 PBG08 DOW09 NWH09 EHL08'.split()),
    'finance':{'DOW09','NWH09'},
    'no_down_or_nrw':{'DOW08','DOW09','NWH08','NWH09'},
}
changed=[]
for r in rows:
    if not r['annual'] or not r['event']:continue
    for name in names:
        if not r[name] or r[name]==r['annual']:continue
        label=('gain' if r['event']=='1' else 'add') if r[name]=='1' else ('loss' if r['event']=='1' else 'remove')
        changed.append(dict(signal=name,key=r['key'],change=label,severe=r['severe'],days_to_result=r['days_from_decision'],
                            input=r['url'],result=r['result_url']))
write('switches.csv',changed)
res=[]
for title,bad in omit.items():
    for m in names:
        ss=[r for r in rows if r['key'] not in bad and r['annual'] and r[m] and r['event']]
        assert len(ss)==sum(bool(r[m]) and r['key'] not in bad for r in rows)
        counts=[sum(r[p]==r['event'] for r in ss) for p in (m,'annual')]
        shifts=[sum(r['change']==e and r['signal']==m and r['key'] not in bad for r in changed) for e in ['gain','loss','add','remove']]
        a,b,c,d=shifts
        assert counts[0]-counts[1]==a-b-c+d
        res.append(dict(basis=title,method=m,known=len(ss),correct=counts[0],annual=counts[1],
                        gained=a,lost=b,added=c,removed=d,union=counts[1]+a-c,concurrence=counts[1]-b+d))
write('checks.csv',res)
assert not any(all(r[n] for n in names) for r in rows)
for r in rows:
    if not r['annual'] or not r['event']:continue
    assert all(date.fromisoformat(r[key])<=date.fromisoformat(r[after]) for key,after in [('announced','cutoff'),('target_end','result_published')])
    assert (date.fromisoformat(r['target_end'])-date.fromisoformat(r['cutoff'])).days>365
for name in names:
    ss=[r for r in rows if r[name]]
    print(name, 'reported conflicts with annual',sum(r['annual']!=r[name] for r in ss),
          'days to annual',min(int(r['days_from_decision']) for r in ss),max(int(r['days_from_decision']) for r in ss))
print('No common all-four sample')
