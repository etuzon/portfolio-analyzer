"""After-grading checks only. No forecast is reissued or settled."""
from study import *
from collections import defaultdict
import json
archive=read('ledger.csv')
base=[x for x in archive if x['horizon']=='future']
common=sample(base,['stream']+controls+['actual'])
assert len(common)==69
# Comparisons, kept on their own eligible samples, plus equality checks.
rankings=[]
for k in methods:
    u=sample(base,[k]+controls+['actual'])
    m=measure(u,k,'q3own')
    other=' '.join(j for j in controls if u and all(r[k]==r[j] for r in u))
    severe_diff=[sum(r[k]==v and r['q3own']!=v and r['severe']=='1' for r in u) for v in ['1','0']]
    rankings.append(m|dict(issued_before_controls=len(sample(base,[k])),matches=other,
          net_detections=m['gained']-m['lost'],net_alarms=m['added']-m['removed'],new_severe=severe_diff[0],lost_severe=severe_diff[1]))
save('ranking.csv',sorted(rankings,key=lambda r: -r['delta'] if r['delta']!='' else 1e3))
# Print additional conflicted outcomes apart from the original study. Scale from the statement.
manual={('INSULET',2021):(1000000,'1305.3','1098.8','37.6','126.0'),('MDU',2022):(1000,'4657340','4441784','425978','369999'),('MDU',2023):(1000,'1757978','1803352','265642','224944')}
exits={'HILL':'https://www.sec.gov/Archives/edgar/data/1287808/000110465922130052/tm2233283d1_8k.htm','MRC':'https://www.sec.gov/Archives/edgar/data/1439095/000119312525269775/d265684d8k.htm'}
issues=[]
old={r['url']:r for r in read('later.csv')}
for x in sample(base,['stream']):
    if x['actual']:continue
    issuer=x['name'].split()[0]; k=(issuer,int(x['year']))
    row={j:x[j] for j in ['cik','name','year','filed','url','published','outcome','missing','stream','q3own','early']}
    row.update(all_calls=int(all(x[j] for j in controls)),exit_filing=exits.get(issuer,''),status='exit' if issuer in exits else 'no operating subtotal',
               scale='',sales='',prev_sales='',op='',prev_op='',diagnostic_pp='',diagnostic_event='')
    if k in manual:
        scale,r,b,y,a=manual[k]
        assert all(D(old[x['outcome']][j])==D(t)*scale for j,t in [('op',y),('prev_op',a)])
        pp=100*(D(y)/D(r)-D(a)/D(b))
        row.update(status='printed consolidated in later statement',scale=scale,sales=r,prev_sales=b,op=y,prev_op=a,diagnostic_pp=pp,diagnostic_event=int(pp<-D('.5')))
    issues.append(row)
assert len(issues)==8 and sum(r['all_calls'] for r in issues)==3
save('attrition.csv',issues)
# Every observed negative operating ratio below -100%. Check the largest loss relative to sales per CIK.
worst={}
for r in read('statement_screen.csv'):
    if r['op_pct'] and D(r['op_pct'])<-100:
        c=r['cik']
        if c not in worst or D(r['op_pct'])<D(worst[c]['op_pct']):worst[c]=r
for r in read('losses.csv'):
    assert r['interpretation'] and r['op_line'] and r['sales_line']
    assert all(r[k]==v for k,v in worst.pop(r['cik']).items())
assert not worst
# Verify additional total operating revenue lines, retaining missing shared filings.
totals={key(r):r for r in read('pipeline_checks.csv')}
for v in {key(a):a for side in ['inputs','later'] for a in read(side+'.csv') if a['cik'] in {x['cik'] for x in totals.values()} and a['tags']=='Revenues'}.values():
    r=totals.pop(key(v));assert v['url']==r['url']
    for p in ['','prev_']+(['ytd_','prev_ytd_'] if v['period']=='Q3' else []):
        assert D(v[p+'sales'])==1000*D(r[p+'sales_thousands'])
assert not totals
# Every disagreement and its dated source. Active and passive errors are symmetric.
changed=[]
for r in common:
    state=lambda j: ('caught' if r['actual']=='1' else 'false alarm') if r[j]=='1' else ('miss' if r['actual']=='1' else 'quiet')
    changed.append({k:r[k] for k in ['name','year','cik','filed','url','published','outcome','delta','actual','severe','stream','q3own','early','annual','v6','v7','lead','notice']}|
      dict(candidate=state('stream'),quarter=state('q3own'),switched=int(r['stream']!=r['q3own'])))
save('switches.csv',changed)
print('Results for the three conflicted originals',[(x['name'],round(x['diagnostic_pp'],3)) for x in issues if x['diagnostic_pp']!=''])
