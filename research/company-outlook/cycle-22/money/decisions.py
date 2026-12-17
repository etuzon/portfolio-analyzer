"""One USD at a time. Exposed US examples only. No trading or private material."""
from market import *
import itertools, statistics as st, numpy as np
from collections import Counter
from bisect import bisect_right
from math import isclose
new='product_rule earned gp_down product_signal no_q2 priority collected receipts_down'.split()
methods='pressure base memory split breadth exchange red joint safe isolated durable repeat demand rescue logit tree industry v6 v7 early stream wrate q3 nine annual peer always never central market prior arload absorption overhead gross remaining debtgap creditgap consensus op_last op_check op_both op_persistent fcf_last fcf_check fcf_both fcf_persistent cross'.split()+new
def label(k):return k+'*' if k in new else k
def value(x):return float(x)if x!=''else None
def buy(r):return float(r['open'])*float(r['adj_close'])/float(r['close'])
def multiple(d,a,b):return float(d[b]['adj_close'])/buy(d[a])
def fee(bp):return (10000-bp)/(10000+bp)
def pct(x):return 100*(x-1)
def net(x,bp=10):return pct(x*fee(bp))
def avg(a):return st.mean(a)if a else None
def source(d):return {r['date']:r for r in d}
def assemble():
 quotes=read('prices.csv')
 q={t:source([r for r in quotes if r['ticker']==t])for t in {r['ticker']for r in quotes}}
 terms={r['ticker']:r for r in read('merger_terms.csv')}
 old={key(r):r for r in read('../../cycle-21/returns.csv')}
 sc=read('../us_calls.csv')
 with (C/'cycle-21/ledger.csv').open(newline='')as f:
  fin={key(r):r for r in itertools.islice(csv.DictReader(f),781)}
 assert len(sc)==len(fin)==781 and len(old)==749 and all(r['sample']=='US'for r in fin.values())
 spy=q['SPY'];other=source(read('passive_second.csv'))
 cal=sorted(spy);check=set();cases=[];recovery=[]
 for r in sc:
  k=key(r);f=fin[k];p=old.get(k)
  assert r['pressure']==f['pressure']
  a=cal[bisect_right(cal,r['decision'])]
  b=cal[bisect_right(cal,str(int(r['year'])+1)+'-12-31')-1]
  w=cal[bisect_right(cal,f['next1_date'])] if f['next1_event'] and f['next1_date']<b else ''
  if p:assert (a,w,b)==(p['entry'],p['wait'],p['exit']) and r['pressure']==p['pressure']
  row={k:r[k]for k in ['id','year','name','sector','group','decision','q3_url','light','color']+methods}
  row.update({k:f[k]for k in ['actual','severe','next1_date','next1_url','escalate','recover','staged','release','outcome']})
  p=p or {};t=p.get('ticker','')
  row.update(ticker=t,entry=a,wait=w,exit=b,original_reason=p.get('reason','no_identity_audit'),feed=p.get('feed',''),coverage='original'if p.get('net')else 'missing',evidence=p.get('source',''),claim=p.get('cover',''),overlap=int(bool(p.get('disagreement'))),matched_origin=p.get('strict'))
  for d in [a,w]:
   if not d:continue
   val=net(multiple(spy,d,b));v2=net(multiple(other,d,b))if d in other and b in other else None
   check.add((d,b,val,v2,None if v2==None else val-v2))
  g=1+float(p['gross'])/100 if p.get('gross')else None
  late=(1+float(p['later'])/100)/fee(10)if p.get('later')else None
  if g:
   assert isclose(net(g),float(p['net']),abs_tol=1e-9)
  elif t in q:
   # New evidence kept in a separate sensitivity. A full mixed claim uses a large-lot proportional approximation.
   m=terms.get(t)
   event=bool(m and a<m['date']<=b)
   d0=q[t];terminal=float(d0[b]['close'])if not event else float(m['cash'])
   if event and m['listing']:
    d1=q[m['listing']]
    terminal+=float(m['units'])*float(d1[m['date']]['close'])*float(d1[b]['adj_close'])/float(d1[m['date']]['adj_close'])
   last=max(d for d in d0 if a<=d<=b)
   if event:assert cal[cal.index(last)+1]==m['date'] and w<=last
   else:assert b==last
   gross_end=terminal*float(d0[last]['adj_close'])/float(d0[last]['close'])
   g=gross_end/buy(d0[a]);late=gross_end/buy(d0[w]) if w else None
   row.update(coverage='merger'if event else 'added',feed=d0[a]['source'],evidence=m['source']if event else read('sources.csv')[0]['url'])
   recovery.append(dict(ticker=t,year=k[1],entry=a,open=d0[a]['open'],last_observed=last,merger=m['date']if event else '',exit=b,terminal=terminal,share_factor=g*float(d0[a]['open'])/terminal,gross=pct(g),net=net(g),late=net(late)if late else None,source=row['evidence']))
  condition=r['pressure']=='1' and w
  row['pressure_escalation']=int(f['next1_event']=='1' and min(float(f['q1_next_sales']),float(f['q1_next_margin']))<0)if condition else None
  row['pressure_apparent']=int(float(f['q1_next_margin'])>0 and min(float(f['q1_next_pp']),float(f['q1_next_sales']))>=0)if condition else None
  for bp in [10,50]:
   s=''if bp==10 else '_50'
   row['spy'+s]=net(multiple(spy,a,b),bp)
   row['hold'+s]=net(g,bp)if g else None
   row['late'+s]=net(late,bp)if late else None
   row['sell'+s]=net(g/late,bp)if late else None
   row['switch'+s]=pct(g/late*fee(bp)**2*multiple(spy,w,b))if late else None
   row['late_spy'+s]=net(multiple(spy,w,b),bp)if w else None
  cases.append(row)
 save('positions.csv',cases);save('recovered.csv',recovery)
 save('passive.csv',[dict(zip(('entry','exit','spy','second','difference'),r))for r in sorted(check)])
 print(len(check),len([r for r in check if r[3]!=None]),max(abs(r[-1]or 0)for r in check),Counter(x['coverage']for x in cases))
 return cases
def boot(a):
 if not a:return {}
 groups,years=[sorted({r[k]for r in a})for k in ('group','year')]
 if min(len(groups),len(years))<2:return {}
 rng=np.random.default_rng(2212)
 def draw(n):return rng.multinomial(n,[1/n]*n,size=5000)
 w=draw(len(groups))[:,:,None]*draw(len(years))[:,None,:]
 obs=np.zeros((*w.shape[1:],4))
 for r in a:
  delta=int(r['pressure'])-int(r['method'])
  obs[groups.index(r['group']),years.index(r['year'])]+=[1,r['hold']*delta,(r['hold']-r['spy'])*delta,-r['hold']*int(r['method'])]
 z=w.reshape(len(w),-1)@obs.reshape(-1,4);z=z[z[:,0]>0]
 out={}
 for j,n in enumerate(['vs_pressure_cash','vs_pressure_equity','vs_hold_cash'],1):
  out[n+'_lo'],out[n+'_hi']=np.quantile(z[:,j]/z[:,0],[.025,.975])
 return out
def decision(rs,m,run):
 eligible=[r for r in rs if r[m] and r['pressure']]
 a=[r|{'method':r[m]}for r in eligible if r['hold']!=None]
 d=[r for r in a if r[m]=='1']
 u=sum(r[m]=='1'for r in eligible)-len(d)
 z=dict(panel=run,method=label(m),attempts=len(eligible),n=len(a),warnings=len(d),unknown_warnings=u,changed=sum(r[m]!=r['pressure']for r in a),avoided=sum(-min(r['hold'],0)for r in d)/100,forgone=sum(max(r['hold'],0)for r in d)/100)
 z['missing_be']=-sum(x['hold']for x in d)/u if u else None
 for s in ['','_50']:
  h='hold'+s;e='spy'+s
  for k,x in [('hold',lambda r:r[h]),('spy',lambda r:r[e]),('cash',lambda r:0 if r[m]=='1'else r[h]),('equity',lambda r:r[e]if r[m]=='1'else r[h]),('vs_pressure_cash',lambda r:(int(r['pressure'])-int(r[m]))*r[h]),('vs_pressure_equity',lambda r:(int(r['pressure'])-int(r[m]))*(r[h]-r[e]))]:
   z[k+s]=avg([x(r)for r in a])
 if run=='original':z.update(boot(a))
 return z
def group(title,rs,run):
 a=[r for r in rs if r['hold']!=None];b=[r for r in a if r['late']!=None]
 v=[r['hold']for r in a]
 z=dict(panel=run,group=title,attempts=len(rs),n=len(a),wins=sum(k>0 for k in v),losses=sum(k<0 for k in v),median=st.median(v)if v else None,hold=avg(v),spy=avg([r['spy']for r in a]),beat_spy=sum(r['hold']>r['spy']for r in a),avoided=sum(-min(k,0)for k in v)/100,missed=sum(max(k,0)for k in v)/100,paired=len(b))
 for k in ['hold','late','sell','switch','spy','late_spy','hold_50','late_50','sell_50','switch_50']:z['pair_'+k]=avg([r[k]for r in b])
 return z
def groups(r):
 a=['all']
 if r['pressure']=='1':
  a+=['pressure',{'':'ungraded','0':'false','1':'detected'}[r['actual']]]
  if r['base']=='0':a+=['pressure_add']
  if r['severe']=='1':a+=['serious_hit']
  if r['pressure_apparent']:a+=['apparent']
  if r['pressure_escalation']:a+=['escalation']
 elif r['pressure']=='0':
  a+=['quiet']
  if r['severe']=='1':a+=['serious_missed']
 elif not r['pressure']:a+=['unclassified']
 if r['color']:a+=['base_'+r['color']]
 for field in ['recover','escalate']:
  if r[field]=='1':a+=[field]
 if r['pressure']=='1' and r['earned']=='0':a+=['earned_removes*']
 if r['pressure']=='0' and r['earned']=='1':a+=['earned_adds*']
 return a
def sequential(rs,run):
 a=[r for r in rs if r['late']!=None]
 for rule,condition,result in [('sell_escalation','pressure_escalation','sell'),('rotate_escalation','pressure_escalation','switch'),('sell_yellow_escalation','escalate','sell'),('trial_buy_apparent','pressure_apparent','late'),('trial_buy_base_apparent','recover','late')]:
  def act(r):
   if r[condition] in (1,'1'):return r[result]
   if result!='late':return r['hold']
   return 0 if r['base' if condition=='recover'else 'pressure']=='1' else r['hold']
  yield dict(panel=run,rule=rule,n=len(a),changed=sum(r[condition]in(1,'1')for r in a),hold=avg([r['hold']for r in a]),spy=avg([r['spy']for r in a]),policy=avg([act(r)for r in a]),pressure_cash=avg([r['hold']if r['pressure']=='0'else 0 for r in a]))
def run():
 rows=assemble()
 panels={'extended':rows}
 panels={'original':[(r|dict(hold=None,late=None))if r['coverage']!='original' else r for r in rows],**panels}
 panels.update(overlap=[r for r in rows if r['coverage']=='original'and r['overlap']],strict=[r for r in rows if r['coverage']=='original'and r['matched_origin']=='1'])
 for yr in sorted({r['year']for r in rows}):
  panels['omit_'+yr]=[r for r in panels['original']if r['year']!=yr]
 contrast(panels['original'])
 save('methods.csv',[decision(rs,m,run)for run,rs in panels.items()for m in methods])
 save('subsets.csv',[group(k,[r for r in rs if k in groups(r)],run)for run,rs in panels.items()for k in sorted({g for r in rows for g in groups(r)})])
 save('timing.csv',[x for run,rs in panels.items()for x in sequential(rs,run)])
def contrast(rows):
 """Post-hoc target mismatch, diagnostic. Never characterize actual FY as a prediction."""
 a=[r for r in rows if r['actual']!=''and r['hold']!=None]
 assert all(r['pressure']!=''for r in a)
 out=[]
 for mode in ('all','year','group','id','sector'):
  for omit in ([''] if mode=='all'else sorted({r[mode]for r in a})):
   z=[r for r in a if mode=='all' or r[mode]!=omit]
   record=dict(by=mode,omit=omit,n=len(z),hold=avg([r['hold']for r in z]),spy=avg([r['spy']for r in z]))
   for m in ['actual','pressure','base','memory','earned','product_rule']:
    assert all(r[m]in ('0','1')for r in z)
    for act in ('cash','spy'):
     record[label(m)+'_'+act]=avg([r['hold']if r[m]=='0'else 0 if act=='cash'else r['spy']for r in z])
   record['foresight_spread']=record['actual_spy']-record['spy']
   out.append(record)
 save('hindsight.csv',out)
 # Price-target confusion, each policy tested versus cash and passive.
 table=[]
 for method in ['actual',*methods]:
  for alternative in ['cash','spy']:
   for cohort in ['all','warned','quiet']:
    z=[r for r in a if r[method] and (cohort=='all'or r[method]==('1'if cohort=='warned'else'0'))]
    if not z:continue
    delta=[r['hold']-(0 if alternative=='cash' else r['spy'])for r in z]
    table.append(dict(method=label(method),alternative=alternative,cohort=cohort,n=len(z),stock_better=sum(v>0 for v in delta),alternative_better=sum(v<0 for v in delta),average_stock_advantage=avg(delta),median_stock_advantage=st.median(delta),correct_accounting=sum(r[method]==r['actual']for r in z),correct_choice=sum((r[method]=='1')==(v<0) for r,v in zip(z,delta) if v!=0),ties=delta.count(0)))
 save('choices.csv',table)
if __name__=='__main__':run()
