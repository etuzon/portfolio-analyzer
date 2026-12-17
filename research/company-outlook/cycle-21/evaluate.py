"""All historical comparisons use identical pairs. No training or retrospective parameter changes."""
from predict import *
from grade import measure,interval,mid,Weights
import numpy as np
from itertools import product
from math import isfinite
class Cross(Weights):
 def __init__(self,rs):
  rng=np.random.default_rng(2112)
  self.ids=[[v for v in sorted({r[k]for r in rs})]for k in ('group','year')]
  a,b=self.ids
  def draw(t):return rng.multinomial(len(t),[1/len(t)]*len(t),size=5000)
  self.w=(draw(a)[:,:,None]*draw(b)[:,None,:]).reshape(5000,-1).astype(float)
  self.ix={(j,k):i*len(b)+l for i,j in enumerate(a)for l,k in enumerate(b)}
family='split breadth pressure exchange joint'.split()
ours=family+['base','red','staged','release','consensus']
allnames=list(dict.fromkeys(ours+methods))
def compare(rs,m,k,w=None,t='actual'):
 out=measure(rs,m,k,w,t)
 mat=[r for r in rs if r[m]and r[k] and r[t]]
 out['reviews']=out['tp']+out['fp'];out['all_reviews']=sum(r[m]=='1' for r in rs)
 out['n_events']=out['tp']+out['fn'];out['n_neg']=out['tn']+out['fp']
 if m in family and k=='base'and w and out['years']>1 and out['groups']>1 and t=='actual':
  n,delta=w.rep(mat,[np.ones(len(mat)),[int(r[m]==r[t])-int(r[k]==r[t])for r in mat]])
  with np.errstate(invalid='ignore'):out['adj_lo'],out['adj_hi']=interval(100*delta/n,.01)
 if t=='actual'and m=='staged':
  timed=[r for r in mat if r[t]==r[m]=='1']
  def days(r):return int(r['wait_days'])if r['escalate']=='1' else 0
  for col in ['lead','first_days']:
   out[col]=mid(int(r[col])-days(r) for r in timed if r[col])
 return out
def growth_eval(rs,w,metric):
 out=[]
 for panel,model in [('financial','shared'),('peer','sector')]:
  if panel=='peer'and metric not in ['sales','margin']:continue
  keys=['flat','annual','nine','q3','median','shared']+(['sector']if panel=='peer'else[])
  names=['c_'+metric+'_'+k for k in keys]
  mat=[r for r in rs if r['out_'+metric]and all(r[k]for k in names)]
  if not mat:continue
  observed=np.array([float(r['out_'+metric]) for r in mat])
  for k,name in zip(keys,names):
   pred=np.array([float(r[name])for r in mat]);err=pred-observed;absd=abs(err)-abs(observed)
   rec=dict(sample=rs[0]['sample'],panel=panel,metric=metric,method=k,attempts=len(rs),issued=sum(bool(r[name])for r in rs),n=len(mat),mae=abs(err).mean(),medae=np.median(abs(err)),bias=err.mean(),direction=100*np.mean(np.sign(pred)==np.sign(observed)),vs_flat=absd.mean())
   if w and all(len({r[c]for r in mat})>=2 for c in ['year','group']):
    t,ae,d=w.rep(mat,[np.ones(len(mat)),abs(err),absd])
    with np.errstate(invalid='ignore'):
     rec['lo'],rec['hi']=interval(ae/t);rec['diff_lo'],rec['diff_hi']=interval(d/t)
   for axis in ['year','id','group']:
    u=defaultdict(list)
    for r,d in zip(mat,absd):u[r[axis]].append(d)
    parts=[(sum(absd)-sum(z))/(len(mat)-len(z))for z in u.values()if len(mat)>len(z)]
    rec[axis+'_min']=min(parts,default=None);rec[axis+'_max']=max(parts,default=None)
   out.append(rec)
 return out
def run():
 rows=read('ledger.csv')
 tables=defaultdict(list)
 for s in ['US','BR']:
  rs=[r for r in rows if r['sample']==s]
  w=Cross(rs) if s=='US'else None
  ms=[k for k in allnames if any(r[k]for r in rs)]
  # Keep both ordered sides for every new pair. Include controls on matched base.
  for m,k in product(ms,repeat=2):
   x=compare(rs,m,k,w)
   tables['pairs'].append(x)
   if k=='base':tables['summary'].append(x)
  for panel,keys in [('all',ms),('long',['v6','v7','early','stream','wrate','q3','peer','annual','base']if s=='US'else['base','q3','peer','annual','logit','tree','industry']),('main',['base','q3','nine','annual','peer','memory','safe','logit','tree']+(['v6','v7','early']if s=='US'else[]))]:
   full=[r for r in rs if all(r[k]for k in keys)]
   if full:
    for k in dict.fromkeys(keys+ours):tables['common'].append(dict(panel=panel,**compare(full,k,'base')))
   else:tables['common'].append(dict(sample=s,panel=panel,attempts=0,n=0))
  for axis in ['year','block','sector','group','id','strict','new','path','color','full_grid','previous_color','next_december']:
   for lev in sorted({r[axis]for r in rs if r['color']}):
    sub=[r for r in rs if r[axis]==lev]
    if not lev and axis in ['new','next_december','previous_color']:continue
    for k in (ms if axis in ['year','block','sector','new']else ours+['memory']):
     if axis!='id':tables['slices'].append(dict(axis=axis,level=lev,**compare(sub,k,'base')))
     if axis in ['year','id','group','sector'] and k in ours+['memory'] and k!='base'and 0<len(sub)<len(rs):
      rest=[r for r in rs if r[axis]!=lev]
      a=compare(rest,k,'base')
      if not a['n']:continue
      tables['omit'].append(dict(axis=axis,level=lev,**{x:a[x]for x in ['sample','method','n','delta','gained','lost','added','removed','severe_gained','severe_lost']}))
  for t in ['lower_op','lower_net','turn']+(['stress5','shortfall','cashflip','insolvent','trigger']if s=='US'else[]):
   for k in ms:tables['secondary'].append(compare(rs,k,'base',None,t))
  for metric in metrics:tables['growth'].extend(growth_eval(rs,w,metric))
  if s=='US':
   work=[r for r in rs if int(r['year'])<=2023]
   for target in ['op','fcf']:
    cols=[target+'_'+k for k in ['last','both','persistent','check']]+(['cross']if target=='op'else[])
    for k in cols+ms:
     if k in ['staged','release']:continue
     for j in cols:
      tables['quality'].append(compare(work,k,j,w,target+'_failure'))
  for field in ['after_q1','next_december']:
   for i,j in product('GYR','GYR?'):
    t=[r for r in rs if r['color']==i and (r[field]or'?')==j]
    if not t:continue
    z=[r for r in t if r['actual']];bad=[r for r in z if r['actual']=='1']
    tables['transition'].append(dict(sample=s,field=field,start=i,end=j,observed=len(t),n=len(z),decline=len(bad),no_decline=len(z)-len(bad),severe=sum(r['severe']=='1'for r in z),wait=mid(r['wait_days']for r in z)if field=='after_q1'else None,remaining=mid(int(r['lead'])-int(r['wait_days'])for r in bad if r['wait_days']and r['lead'])if field=='after_q1'else None))
  for k in ['base','memory','red','staged','release','pressure','exchange','split','joint','breadth','consensus']:
   for field in ['unknown','unclassified','no_base','all','issued','graded','no_grade']:
    rr=[r for r in rs if {'unknown':not r['actual'],'unclassified':not r[k],'no_base':not r['base'],'all':True,'issued':bool(r[k]),'graded':bool(r['actual']and r[k]),'no_grade':bool(not r['actual']and r[k])}[field]]
    tables['attrition'].append(dict(sample=s,method=k,field=field,total=len(rr),issuers=len({r['id']for r in rr}),warnings=sum(r[k]=='1'for r in rr),known=sum(bool(r['actual'])for r in rr),declines=sum(r['actual']=='1'for r in rr),severe=sum(r['severe']=='1'for r in rr)))
  for m,k in product(ms,repeat=2):
   if m>=k:continue
   a=[r for r in rs if r[m]and r[k]]
   if a and all(r[m]==r[k]for r in a):tables['duplicates'].append(dict(sample=s,left=m,right=k,paired=len(a),different_support=sum(bool(r[m])!=bool(r[k])for r in rs)))
 for name,tab in tables.items():save(name+'.csv',tab);print(name,len(tab))
if __name__=='__main__':run()
