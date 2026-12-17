"""Recompute each comparison on identical company, year, target and clock support."""
from methods import *
from evaluate import Cross,compare,allnames,interval
from grade import pct,measure,mid,wil
import numpy as np
from itertools import product
from statistics import mean
new=['product_rule','earned','collected']
extra22=new+['gp_down','receipts_down','product_signal','priority','no_q2','follow_alarm','pressure_release']
models22=list(dict.fromkeys(['base','pressure','memory','exchange']+extra22+allnames))
def comparison(rs,m,k,w=None,t='actual'):
 a=compare(rs,m,k,w,t)
 a.update(specificity=pct(a['tn'],a['n_neg']),coverage=pct(a['n'],len(rs)),issuance=pct(a['issued'],len(rs)),clock='Q1'if m in ['staged','release','follow_alarm','pressure_release']else'December')
 if m in ['follow_alarm','pressure_release','release'] and t=='actual':
  matched=[r for r in rs if r[m]==r[t]=='1' and r[k]]
  # Dates of first alert. The later keep/drop decision has a different clock.
  for field in ['lead','first_days']:
   a[field]=mid(int(r[field])-(int(r['wait_days'])if m=='follow_alarm'and r['pressure_up']=='1'else 0)for r in matched if r[field])
   a['reassessment_'+field]=mid(int(r[field])-int(r['wait_days'])for r in matched if r[field]and r['wait_days'])
 if w and m in new and k=='pressure' and t=='actual' and min(a['years'],a['groups'])>1:
  pair=[r for r in rs if r[m]and r[k]and r[t]]
  den,x=w.rep(pair,[np.ones(len(pair)),[int(r[t]==r[m])-int(r[t]==r[k])for r in pair]])
  with np.errstate(invalid='ignore'):a['family22_lo'],a['family22_hi']=interval(100*x/den,.05/3)
 return a
def forecast(rows,w,spec,field):
 methods='flat q3 nine annual median shared'.split()
 if spec=='product':methods+=['product']
 if spec=='sector':methods+=['product','sector']
 if spec=='mean':methods+=['history_mean']
 if spec=='sector'and field not in ['sales','margin']:return
 y='out_'+field;col='c_'+field+'_'
 if spec=='mean':
  for r in rows:
   a=[number(r[col+k])for k in ('q1','q2','q3')]
   r[col+'history_mean']=mean(a)if None not in a else ''
 p=[r for r in rows if r[y]!=''and all(r[col+k]!=''for k in methods)]
 if not p:return
 obs=np.array([float(r[y])for r in p])
 for m in methods:
  pred=np.array([float(r[col+m])for r in p]);err=pred-obs
  delta=abs(err)-abs(obs)
  r=dict(sample=p[0]['sample'],panel=spec,metric=field,method=m,n=len(p),available=sum(t[col+m]!=''for t in rows),mae=abs(err).mean(),medae=np.median(abs(err)),bias=err.mean(),direction=100*np.mean(np.sign(obs)==np.sign(pred)),vs_flat=delta.mean())
  if min(len({x[a]for x in p})for a in ['group','year'])>1:
   den,tot,d=w.rep(p,[np.ones(len(p)),abs(err),delta])
   with np.errstate(invalid='ignore',divide='ignore'):r['diff_lo'],r['diff_hi']=interval(d/den)
  yield r
def analyze(study):
 d=defaultdict(list)
 for sample in ['US','CN']:
  rs=[r for r in study if r['sample']==sample]
  if not rs:continue
  w=Cross(rs)
  for r in rs:
   for m in models22+['fcf_failure','op_failure','cross','fcf_check','fcf_last','fcf_both','fcf_persistent']:
    r.setdefault(m,'')
  print(sample,len(rs),flush=True)
  for m,k in product(models22,repeat=2):
   a=comparison(rs,m,k,w if m in new or k in ['base','pressure','product_signal']or m in ['gp_down','receipts_down','priority','product_signal']else None)
   d['pairs'].append(a)
   if k=='pressure':d['summary'].append(a)
  for tag,keep in dict(fixed=['base','pressure'],main=['base','q3','nine','peer','annual','memory','safe','logit','tree','industry']+(['v6','v7','early']if sample=='US'else[]),special=['base','v6','v7','early','stream','wrate','peer','q3','nine','annual'],product=['base','product_signal','peer'],complete=['base','central','gp_down'],origin_only=['base','memory','exchange','pressure'],every=models22).items():
   p=[r for r in rs if all(r[k]for k in keep)]
   if not p:d['common'].append(dict(sample=sample,panel=tag,method='unavailable',n=0))
   for m in models22:
    if p and all(r[m]for r in p):d['common'].append(dict(panel=tag,**comparison(p,m,'pressure')))
  for target in ['op','fcf']:
   t=target+'_failure'
   z=[r for r in rs if sample!='US'or r['year']<='2023']
   ms=[target+'_'+k for k in ['last','both','persistent','check']]+(['cross']if target=='op'else[])+['always','never']
   for k,m in product(ms,repeat=2):
    d['quality'].append(comparison(z,m,k,w,t))
   for s in ['all','no_repeat','stable','2015','2019']:
    if sample!='CN' or t!='op_failure':continue
    ids={r['id']for r in z if r['year']=='2015'}
    p=[r for r in z if s=='all'or (s=='no_repeat'and(r['year']=='2015'or r['id']not in ids))or (s=='stable'and r['second_stable']=='1')or s==r['year']]
    for m in ['op_check','op_last']:d['quality_checks'].append(dict(panel=s,**comparison(p,m,'op_last'if m=='op_check'else'op_check',None,t)))
  for spec in ('financial','sector','product','mean'):
   for field in metrics:d['growth']+=list(forecast(rs,w,spec,field))
  for axis in ['year','sector','group','id','block','product','light','run_length','initial_flag']:
   for level in sorted({r[axis]for r in rs}):
    p=[r for r in rs if r[axis]==level]
    for m in ['base','pressure','memory','exchange','release',*new,'priority','follow_alarm','pressure_release']:
     if not any(r[m]for r in p):continue
     d['slices'].append(dict(axis=axis,level=level,**comparison(p,m,'pressure')))
    if axis not in ['id','sector','year','group']:continue
    rest=[r for r in rs if r[axis]!=level]
    if not rest:continue
    for m in new:
     if sample=='US' and m=='collected':continue
     a=comparison(rest,m,'pressure')
     d['omit'].append(dict(axis=axis,level=level,**{k:a[k]for k in 'sample method n delta gained lost added removed severe_gained severe_lost'.split()}))
  for field,start in [('after_q1','color'),('update_proxy','light'),('next_light','light')]:
   for i,j in product('GYR?','GYR?'):
    p=[r for r in rs if (r[start]or'?')==i and(r[field]or'?')==j]
    if field=='next_light':p=[r for r in p if (r['id'],int(r['year'])+1)in {key(x)for x in rs}]
    if not p:continue
    z=[r for r in p if r['actual']]
    d['changes'].append(dict(sample=sample,field=field,start=i,end=j,observed=len(p),n=len(z),declines=sum(r['actual']=='1'for r in z),non_events=sum(r['actual']=='0'for r in z),severe=sum(r['severe']=='1'for r in z),wait=mid(r['wait_days']for r in z)if field!='next_light'else None))
  if sample=='CN':
   ids={r['id']for r in rs if r['year']=='2015'}
   for tag,s in [('fresh_codes',[r for r in rs if r['id']not in ids]),('once',[r for r in rs if r['id']not in ids or r['year']=='2015']),('both_peers',[r for r in rs if r['both_peers']=='1']),('q2_present',[r for r in rs if r['path'][1]!='?']),('no_q2',[r for r in rs if r['pressure']==r['no_q2']])]:
    for m in new+['base','pressure','memory','no_q2','product_signal','peer']:
     if s:d['checks'].append(dict(panel=tag,**comparison(s,m,'pressure')))
  d['switches']+=[r for r in rs if r['disagree']=='1'or r['economic_switch']=='1']
  d['errors']+=[r for r in rs if r['initial_flag']in ['fp','severe_miss']]
 for k,rows in d.items():
  if rows:save(k+'.csv',rows)
if __name__=='__main__':analyze(read(sys.argv[1]if len(sys.argv)>1 else 'ledger.csv'))
