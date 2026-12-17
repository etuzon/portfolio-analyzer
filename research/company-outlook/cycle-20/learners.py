"""Fixed historical fits. No sample tuning. All parameters saved."""
from shared import *
import numpy as np
variables='q3_margin q3_pp nine_pp q3_sales'.split()
def vector(r):
 x=[number(r[k]) for k in variables]
 return None if None in x else [float(z) for z in x]
def tree(x,y,depth=0):
 n=len(y);p=y.mean()
 best=(0,None)
 if n>=40 and 0<p<1 and depth<2:
  for j in range(x.shape[1]):
   ix=np.argsort(x[:,j]);v=x[ix,j];s=y[ix].cumsum()
   for k in range(20,n-19):
    if v[k]==v[k-1]:continue
    gain=(k/n)*(1-k/n)*(s[k-1]/k-(s[-1]-s[k-1])/(n-k))**2
    if gain>best[0]+1e-14:best=(gain,(j,(v[k]+v[k-1])/2))
 b=dict(rows=n,events=int(y.sum()),vote=int(p>=.5))
 if best[1] is not None:
  j,z=best[1];a=x[:,j]<=z
  b.update(column=j,threshold=z,left=tree(x[a],y[a],depth+1),right=tree(x[~a],y[~a],depth+1))
 return b
def fit(rows):
 examples=[(r,vector(r)) for r in rows if r['actual']!=None and vector(r)!=None]
 x=np.array([e for r,e in examples]);y=np.array([r['actual'] for r,e in examples])
 info=dict(issuers=len({r['id']for r,e in examples}),rows=len(y),declines=int(y.sum()))
 if info['issuers']<30 or len(set(y))!=2:return info
 a=np.arcsinh(x);mu=a.mean(0);sd=a.std(0)
 if min(sd)<=0:return info
 X=np.column_stack([np.ones(len(y)),(a-mu)/sd]);b=np.zeros(X.shape[1]);reg=np.diag([0.]+[1.]*x.shape[1])
 for _ in range(100):
  p=1/(1+np.exp(-X@b))
  db=np.linalg.solve((X.T*(p*(1-p)))@X+reg,X.T@(y-p)-reg@b)
  b+=db
  if max(abs(db))<1e-10:break
 assert max(abs(db))<1e-10
 return info|dict(center=mu.tolist(),scale=sd.tolist(),coef=b.tolist(),tree=tree(x,y))
def models(train):
 return {str(f)+k:fit([r for r in train if f!=r['fold']and(k=='all'or r['block']==k)]) for f in (-1,0,1,2)for k in ('all','M','I','C')}
def apply(r,m):
 x=vector(r)
 out={'logit':None,'industry':None,'tree':None}
 for name,k in [('logit','all'),('industry',r['block'])]:
  d=m[str(r['fold'])+k]
  if not x or 'coef'not in d:continue
  v=(np.arcsinh(x)-d['center'])/d['scale']
  out[name]=int(d['coef'][0]+v@d['coef'][1:]>=0)
  if name=='logit':
   t=d['tree']
   while 'column'in t:t=t['left']if x[t['column']]<=t['threshold']else t['right']
   out['tree']=t['vote']
 return out
