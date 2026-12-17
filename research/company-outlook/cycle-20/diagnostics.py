"""Descriptive checks after the lock. Never used to change or select forecasts."""
from shared import *
from itertools import groupby
import math
from collections import Counter
def sub(rows,**attrs):
 return [r for r in rows if all(r[k]==v for k,v in attrs.items())]
def project(r,names):return {k:r[k]for k in names.split()}
def npos(rows,key):return sum(r[key]=='1'for r in rows)
def main():
 rows=read('ledger.csv');panels=[];gaps=[];tail=[];clocks=[];checks=[];paired=[];look=[]
 for s in ('US','BR'):
  z=sub(rows,sample=s)
  eligible=[r for r in z if r['base'] and r['actual']]
  assert all(r['central']==r['repeat']and r['isolated']==r['prior']for r in z)
  assert all((r['peer_date']<=r['decision'])for r in z)
  for y in ['all',*sorted({r['year']for r in z})]:
   part=[r for r in z if y=='all'or r['year']==y]
   for stage,obs in [('roster',part),('result',[r for r in part if r['actual']]),('base issued',[r for r in part if r['base']]),('base graded',[r for r in part if r['base']and r['actual']]),('base issued but only revision in target extract',[r for r in part if r['base'] and r['missing']=='revised']),('result without both inputs',[r for r in part if r['actual']and not r['base']]),('all three quarters known and graded',[r for r in part if r['actual']and r['base']and r['complete']=='1'])]:
    panels.append(dict(sample=s,year=y,stage=stage,n=len(obs),issuers=len({r['id']for r in obs}),sectors=len({r['sector']for r in obs}),groups=len({r['group']for r in obs}),known=sum(bool(r['actual'])for r in obs),event=npos(obs,'actual'),severe=npos(obs,'severe')))
  for path in ['all',*sorted({r['path'] for r in eligible})]:
   t=eligible if path=='all'else sub(eligible,path=path)
   for src in ('all','base silence','base warning'):
    e=t if src=='all' else sub(t,base=str(int(src=='base warning')))
    if not e:continue
    gaps.append(dict(sample=s,path=path,source=src,n=len(e),declines=npos(e,'actual'),severe=npos(e,'severe'),base=npos(e,'base'),cleared=sum(r['base']!=r['safe']for r in e),activity=npos(e,'memory')))
  for r in z:
   if not r['base']:continue
   first=min((r['q'+str(j)+'_date']for j in (1,2,3)if r['path'][j-1]=='1'),default='')
   rec=project(r,'sample id year name sector decision path base safe memory annual peer actual severe')
   rec.update(first_earlier=first,days_before_decision=dday(r['decision'],first),q3_date=r['q3_date'],last_peer=r['peer_date'],latest_peer_vs_own=dday(r['peer_date'],r['q3_date']),first_target_quarter=r['first_date'],quarter_days=r['first_days'],annual_days=r['lead'],q1=r['q1_url'],q2=r['q2_url'],q3=r['q3_url'],result=r['outcome'])
   clocks.append(rec)
   if r['severe']=='1'and r['safe']=='0':look.append(rec)
  for k in metrics:
   t=[r for r in z if r['out_'+k] and all(r['c_'+k+'_'+m]for m in ['flat','median','annual','q3','nine'])]
   out=lambda r:D(r['out_'+k])
   f=lambda r:D(r['c_'+k+'_median'])
   miss=lambda r:abs(f(r)-out(r))
   err=lambda r:miss(r)-abs(out(r))
   worst=max(t,key=miss)
   diff=lambda a:float(mean(map(err,a)))
   other=[r for r in t if r['id']!=worst['id']]
   record=dict(metric=k,**project(worst,'sample name id year q1_url q2_url q3_url outcome sales prev_sales op prev_op net prev_net'),forecast=f(worst),actual=out(worst),absolute_error=miss(worst),n=len(t),excess_mae=diff(t),median_abs_err=median(map(miss,t)),median_flat=median(abs(out(r))for r in t),better_than_flat=sum(err(r)<0 for r in t),same_as_flat=sum(err(r)==0 for r in t),n_without_worst_issuer=len(other),excess_omit_issuer=diff(other))
   for axis in ['year','group']:
    v=[diff([r for r in t if r[axis]!=val])for val in {r[axis]for r in t}]
    record['min_omit_'+axis]=min(v);record['max_omit_'+axis]=max(v)
   tail.append(record)
  for k in ('base','safe','memory','durable','demand','industry','logit','tree'):
   for target in ('actual','severe'):
    common=[r for r in z if r['base']and r[k]]
    obs=[r for r in common if r[target]]
    un=[r for r in common if not r[target]]
    switches=[r for r in un if r[k]!=r['base']]
    lost=sum(r['base']=='1'and r[k]=='0'and r[target]=='1'for r in obs)
    gained=sum(r['base']=='0'and r[k]=='1'and r[target]=='1'for r in obs)
    checks.append(dict(sample=s,method=k,target=target,paired=len(common),graded=len(obs),missing=len(un),unknown_switch=len(switches),detected_gain=gained,detected_loss=lost,min_net_detected=gained-lost-sum(r[k]=='0'for r in switches),max_net_detected=gained-lost+sum(r[k]=='1'for r in switches)))
  for field in ('wrate','arload','absorption','stream','overhead','gross','remaining','debtgap','creditgap','annual','q3','peer','v6','v7','early','logit','industry','tree'):
   # Restrict to warnings. No new policy, no new tuning.
   for kind in ['1','0','']:
    p=[r for r in eligible if r['base']=='1'and r[field]==kind]
    if not p or all(r[field]==''for r in z):continue
    paired.append(dict(sample=s,warning_detail=field,other_signal=kind or 'unknown',n=len(p),issuers=len(set(r['id']for r in p)),event=npos(p,'actual'),false_alarms=len(p)-npos(p,'actual'),severe=npos(p,'severe')))
 for file,obs in [('attrition',panels),('paths',gaps),('growth_tail',tail),('clocks',clocks),('severe_review',look),('missing_bounds',checks),('warning_context',paired)]:
  save(file+'.csv',obs)
if __name__=='__main__':main()
