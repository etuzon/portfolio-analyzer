"""Paired historical comparisons, plus uncertainty over whole groups and years."""
from issue import *
import numpy as np
def pct(a,b):return 100*a/b if b else None
def wil(a,b):
 if b:
  p=a/b;z=1.959963984540054
  return 100*(p+z*z/(2*b)-z*(p*(1-p)/b+z*z/(4*b*b))**.5)/(1+z*z/b)
def mid(x):
 a=[float(e) for e in x if e!=''and e!=None]
 return median(a)if a else None
def count(r,k,v='1'):return sum(i[k]==v for i in r)
def interval(v,alpha=.05):
 a=v[np.isfinite(v)]
 return np.quantile(a,[alpha/2,1-alpha/2]).tolist() if len(a)else(None,None)
class Weights:
 def __init__(self,rows):
  rng=np.random.default_rng(2012)
  self.ids=[]
  for k in ['group','year']:
   t=sorted({i[k]for i in rows}); self.ids.append(t)
  a,b=self.ids
  def draw(n):return rng.multinomial(n,[1/n]*n,size=5000)
  self.w=(draw(len(a))[:,:,None]*draw(len(b))[:,None,:]).reshape(5000,-1).astype(float)
  self.ix={(j,k):i*len(b)+l for i,j in enumerate(a)for l,k in enumerate(b)}
 def rep(self,t,x):
  use=[self.ix[i['group'],i['year']]for i in t]
  cols,inv=np.unique(use,return_inverse=True)
  tab=np.zeros((len(cols),len(x)))
  np.add.at(tab,inv,np.array(x,dtype=float).T)
  with np.errstate(divide='ignore',invalid='ignore'):
   return (self.w[:,cols]@tab).T
def mat(rows,m,f='actual'):
 return [i for i in rows if i[m]!='' and i[f]!='']
def measure(rows,m,k,w=None,tgt='actual'):
 matched=[r for r in rows if r[m]!='' and r[k]!='']
 sample=rows[0]['sample']
 a=[r for r in matched if r[tgt]!='']
 n=len(a);sev=tgt=='actual'
 unr=len(matched)-n
 unknown=sum(r[m]!=r[k] and not r[tgt]for r in matched)
 groups=len({r['group']for r in a});years=len({r['year']for r in a})
 label=np.array([int(r[tgt])for r in a],int)
 s=np.array([int(r['severe'])if sev else 0 for r in a],int)
 b=np.array([int(r[m])for r in a],int);ref=np.array([int(r[k])for r in a],int)
 event=int(label.sum());ne=n-event
 tp=int(b@label);fp=int(b.sum())-tp;tn=ne-fp
 hit=tp+tn;rh=int((label==ref).sum())
 base=int(ref@label);false=int(ref.sum())-base
 inc=(b>ref).astype(int);dec=(b<ref).astype(int)
 rise=int(inc@label);lost=int(dec@label)
 fpr=pct(fp,ne);tpr=pct(tp,event)
 f_diff=fp-false;t_diff=tp-base
 timing=[r for r in a if r[tgt]==r[m]=='1']
 out=dict(sample=sample,method=m,ref=k,target=tgt,attempts=len(rows),issued=sum(r[m]!=''for r in rows),paired=len(matched),unresolved=unr,n=n,
  issuers=len({r['id']for r in a}),groups=groups,years=years,correct=hit,tp=tp,fp=fp,fn=event-tp,tn=tn,
  accuracy=pct(hit,n),balanced=(tpr+100-fpr)/2 if ne and event else None,recall=tpr,precision=pct(tp,tp+fp),fpr=fpr,wilson=wil(hit,n),
  severe=s.sum()if sev else None,hit_severe=b@s if sev else None,miss_severe=(1-b)@s if sev else None,severe_recall=pct(b@s,s.sum())if sev else None,
  gained=rise,lost=lost,added=int(inc.sum())-rise,removed=int(dec.sum())-lost,severe_gained=inc@s if sev else None,severe_lost=dec@s if sev else None,
  ref_correct=rh,ref_tp=base,ref_fp=false,ref_hit_severe=ref@s if sev else None,delta=pct(hit-rh,n),unknown_switches=unknown,
  worst=pct(hit-rh-unknown,n+unr),best=pct(hit-rh+unknown,n+unr),break_even=f_diff/t_diff if f_diff*t_diff>0 else None,
  lead=mid(r['lead']for r in timing)if sev else None,first_days=mid(r['first_days']for r in timing)if sev else None,first_n=sum(bool(r['first_days'])for r in timing)if sev else None,
  timed_complete=sum(r['full_grid']=='1'for r in timing)if sev else None,
  unknown_severe_at_risk=sum(r[m]=='0'and r[k]=='1' and not r[tgt]for r in matched)if sev else None)
 if w and min(groups,years)>1:
  n0,correct,dd,ev,dTP,dFP,vs,sh,dh=w.rep(a,[np.ones(n),b==label,(b==label)*1.-(ref==label),label,(b-ref)*label,(b-ref)*(1-label),s,b*s,(b-ref)*s])
  with np.errstate(divide='ignore',invalid='ignore'):
   for name,v in zip(['','delta_','recall_delta_','fpr_delta_','severe_','severe_delta_'],[correct/n0,dd/n0,dTP/ev,dFP/(n0-ev),sh/vs,dh/vs]):
    if name.startswith('severe')and not sev:continue
    out[name+'lo'],out[name+'hi']=interval(v*100)
   if k=='base'and m in ('safe','durable','isolated','demand'):out['family_lo'],out['family_hi']=interval(dd/n0*100,.05/4)
 return out
def growth_panel(rows,w):
 out=[]
 for metric in metrics:
  keys=['median','q3','nine','annual','flat']
  a=[r for r in rows if r['out_'+metric] and all(r['c_'+metric+'_'+k]for k in keys)]
  obs=np.array([float(x['out_'+metric]) for x in a])
  ref=abs(obs)
  for k in keys:
   v='c_'+metric+'_'+k
   x=np.array([float(r[v]) for r in a]);err=x-obs
   t,total,extra=w.rep(a,[np.ones(len(a)),abs(err),abs(err)-ref])
   with np.errstate(invalid='ignore'):
    lo,hi=interval(total/t);l,h=interval(extra/t)
   out.append(dict(sample=rows[0]['sample'],metric=metric,method=k,attempts=len(rows),issued=sum(bool(r[v])for r in rows),n=len(a),mae=abs(err).mean(),medae=np.median(abs(err)),bias=err.mean(),direction=100*np.mean(np.sign(x)==np.sign(obs)),lo=lo,hi=hi,vs_flat=abs(err).mean()-ref.mean(),diff_lo=l,diff_hi=h))
 return out
def run():
 pairs=[];summary=[];quality=[];growth_rows=[];byyear=[];omissions=[];slices=[];common=[];secondary=[];mechanisms=[]
 data=read('ledger.csv')
 for sample in ['US','BR']:
  rows=[r for r in data if r['sample']==sample]
  w=Weights(rows);mods=[k for k in methods if any(r[k]for r in rows)]
  for m in mods:
   for k in mods:
    result=measure(rows,m,k,w)
    pairs.append(result)
    if m==k:summary.append(result)
  for metric in ['op','fcf']if sample=='US'else ['op']:
   target=metric+'_failure'
   work=[r.copy() for r in rows if int(r['year'])<=(2023 if sample=='US'else 2019)]
   for r in work:
    for name in ('last','both','persistent'):r[name]=r[metric+'_'+name]
   for m in ['persistent','last','both']+mods:
    quality.append(measure(work,m,'last',w,target))
   for k in ['both']+mods:quality.append(measure(work,'persistent',k,w,target))
  growth_rows.extend(growth_panel(rows,w))
  for name,keys in [('legacy',['base','q3','nine','annual','peer','v6','v7','early','stream'] if sample=='US' else ['base','q3','nine','annual','peer','early']),('broad',['base','v6','v7','q3','nine','annual','peer','early']if sample=='US'else ['base','q3','nine','annual','peer']),('every',['base','v6','v7','early','stream','wrate','q3','nine','annual','peer']if sample=='US'else['base','industry','logit','tree','early','q3','nine','annual','peer'])]:
   for m in mods:
    t=[x for x in rows if all(x[k]for k in [m,*keys])]
    for k in dict.fromkeys([m,*keys]):
     if t:common.append(dict(panel=name,candidate=m,**measure(t,k,'base')))
  for axis in ['year','group','sector','block','path','strict','complete','full_grid']:
   for level in sorted(set(r[axis]for r in rows)):
    part=[r for r in rows if r[axis]==level]
    for m in mods if axis in ('year','sector','block')else ['base','safe','rescue','logit','tree','industry','demand','q3']:
     entry=measure(part,m,'base')
     if axis=='year':byyear.append(dict(year=level,**entry))
     else:slices.append(dict(axis=axis,level=level,**entry))
    if axis in ['year','group']:
     rest=[r for r in rows if r[axis]!=level]
     for m in ['safe','rescue','demand','durable','memory','industry','tree','logit','isolated','repeat','central']:
      omissions.append(dict(drop=axis,level=level,**measure(rest,m,'base')))
  for target in ['lower_op','lower_net','turn']+(['stress5','cashflip','shortfall','trigger','insolvent']if sample=='US'else []):
   for m in mods:secondary.append(measure(rows,m,'base',None,target))
  for field in ['complete','strict','full_grid','support','early_only','peer_only','interrupted','q3positive','recovered','margin_below_peak']:
   tests={'complete':lambda x:x['complete']=='1','strict':lambda x:x['strict']=='1','full_grid':lambda x:x['full_grid']=='1','support':lambda x:x['peer']!='','peer_only':lambda x:x['peer']=='1' and x['prior']=='0','early_only':lambda x:x['base']=='0' and x['memory']=='1','interrupted':lambda x:x['path'] in ('010','100','110'),'q3positive':lambda x:x['q3_margin']and float(x['q3_margin'])>0,'recovered':lambda x:x['proof']=='1','margin_below_peak':lambda x:x['q3_pp']and x['q2_pp'] and float(x['q3_pp'])<float(x['q2_pp'])}
   t=[r for r in rows if tests[field](r)]
   for m in mods:mechanisms.append(dict(scope=field,**measure(t,m,'base')))
 for f,tab in [('pairs',pairs),('summary',summary),('quality',quality),('growth',growth_rows),('year',byyear),('omissions',omissions),('slices',slices),('common',common),('secondary',secondary),('mechanisms',mechanisms)]:
  save(f+'.csv',tab)
if __name__=='__main__':run()
