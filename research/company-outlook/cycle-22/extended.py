"""Post-lock diagnostics. The original predictions, eligibility and reported statement layer stay intact."""
from observe import china
from evaluate22 import *
from math import comb
from decimal import Decimal as D
def recovered(rs):
 qa={r['art']:r for r in read('qa/targets_read.csv')}
 seen=[]
 reports={}
 ids='AN201704210521842867 AN201703240435189764 AN201704140506814600 AN201803301115278944 AN202104111483667281 AN202104191486459716'.split()
 for d in read('reported.csv'):
  if d['art']in ids:
   alt=qa[d['art']]
   assert alt['tie_op']==alt['tie_net']=='1'
   for f in 'sales prev_sales op prev_op net prev_net'.split():
    assert not d[f] or D(d[f])==D(alt[f])
    if not d[f]:d[f]=alt[f]
   d['reason']='recovered'
  reports[d['code'],int(d['year']),d['period']]=d
 out=[]
 for r in rs:
  x=r.copy()
  if any(x[k] and any(t in x[k]for t in ids)for k in ('outcome','second_url')):
   z=china(r,reports)
   x.update({k:str(v)if v!=None else ''for k,v in z.items()})
   x['old_event']=r['actual'];x['old_net']=r['out_net']
   seen.append(x)
  out.append(x)
 save('layout_recovered.csv',seen)
 return out
def contrast(rs,panel):
 for m in new+['base','pressure','memory','exchange']:
  if m=='collected'and rs[0]['sample']=='US':continue
  a=comparison(rs,m,'pressure')
  x=a['gained']+a['removed'];y=a['lost']+a['added'];n=x+y
  a.update(panel=panel,better=x,worse=y,exact_independent_only=min(1,2*sum(comb(n,i) for i in range(min(x,y)+1))/(2**n)) if n else None)
  yield a
def run():
 study=read('ledger.csv');tests=[];b=[];tiers=[]
 for smp in ['US','CN']:
  rs=[r for r in study if r['sample']==smp]
  samples=dict(locked=rs,both_peers=[r for r in rs if r['both_peers']=='1'],gp_support=[r for r in rs if r['gp_down']],earlier=[r for r in rs if '1'in r['path'][:2]and r['base']=='0'])
  if smp=='CN':
   more=recovered(rs)
   samples.update(extended=more,receipts_source=[r for r in rs if r['receipts_down']],receipts_active=[r for r in rs if r['receipts_down'] and '1'in r['path'][:2]and r['base']=='0'],unchanged_following=[r for r in rs if r['second_stable']=='1'],identity_diagnostic=[r if r['missing']!='identity'else next(t for t in read('rejected_identity.csv')if key(t)==key(r))for r in rs])
   already={r['id']for r in rs if r['year']=='2015'}
   for a in ('locked','extended'):
    q=samples[a]
    samples[a+'_disjoint']=[r for r in q if r['year']=='2015'or r['id']not in already]
    for m in ['op_check','op_last']:b.append(dict(panel=a,**comparison(q,m,'op_last'if m=='op_check'else'op_check',None,'op_failure')))
  for k,s in samples.items():
   if s:tests+=list(contrast(s,k))
  for r in rs:
   t=r['light']or'?';u=r['update_proxy']or'?'
   # A return to profitable growth is eligible for review only. Keep the warning open.
   held='R' if u=='R' else 'Y' if t in ('Y','R')and u=='G'else t
   tiers.append(dict(sample=smp,id=r['id'],year=r['year'],original=t,after_signal=u,under_review=held,review_date=r['next1_date'],apparent=r['apparent'],actually_cleared=0,observed=r['actual'],serious=r['severe'],new_target=r['next_light']))
 save('diagnostic_panels.csv',tests);save('extra_quality.csv',b);save('retained.csv',tiers)
if __name__=='__main__':run()
