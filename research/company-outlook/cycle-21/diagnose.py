"""Post-grade, within-file diagnosis. Neither matching nor any realized result is a predictor."""
from predict import *
import math
def stats(r):
 def n(k):return number(r[k])
 S,O,G=map(n,['raw_sales','raw_op','raw_gross'])
 lev=dict(price_cut=None,cost_shock=None,volume_proxy=None,break_even=None,deficit=None)
 if None not in (S,O)and S>0:
  lev['deficit']=max(0,-O)
  if O>0:
   lev['price_cut']=O*100/S
   if S>O:lev['cost_shock']=O*100/(S-O)
   if G!=None and G>0 and S>=G:
    lev['volume_proxy']=O*100/G
    if O<=G:lev['break_even']=S*(G-O)/G
 cause=''.join(str(k)if r[k]=='1'else ''for k in (('v6'if r['sample']=='US'else'annual'),'q3','peer'))
 clues=[(r[k+'_date'],k)for k in ['annual','q1','q2','q3','nine']if flag(n(k+'_pp'))==1 and r[k+'_date']]
 d,k=min(clues,default=('',''))
 nxt=min((r[f'next{i}_date']for i in (1,2,3)if r[f'next{i}_event']=='1'),default='')
 assert nxt==r['first_date']
 pp=number(r['peer_pp'])
 z=dict(triggers=cause,early_day=d,early_clue=k,days_before=dday(r['decision'],d),dispersion=n('peer_max')-n('peer_min')if pp!=None else None,
  split_sign=int(n('peer_max')>D('.5000000001')and flag(n('peer_min'))==1)if pp!=None else None,first_target=nxt)
 if n('sales')and n('prev_sales')and n('prev_op')!=None and n('op')!=None:
  goal=n('prev_op')/n('prev_sales')-D('.005')
  gap=n('sales')*goal-n('op')
  z.update(boundary=goal*100,threshold_gap=gap,price_to_restore=gap/(1-goal)if gap>0 and goal<1 else None)
 return z|lev
def run():
 ledger=read('ledger.csv');data=[r for r in ledger if r['color']]
 ctx={key(r):r for r in read('finance/context.csv')};pr={key(r):r for r in read('returns.csv')}
 cases=[];short=[];pairs=[]
 for r in data:
  core={k:r[k]for k in 'sample id name year status sector group color'.split()}|stats(r)
  short.append(core)
  if r['sample']!='US'or r['status']not in ['fp','miss_severe']:continue
  v=ctx[key(r)];assert v['q3_url']==r['q3_url'] and v['q3_date']==r['q3_date']
  # Distinct same code, year and baseline state, opposite outcome. Identification only.
  cand=[z for z in data if z['sample']=='US'and z['id']!=r['id']and r['year']==z['year']and r['base']==z['base']and z['sector']==r['sector']and z['actual']and z['actual']!=r['actual']]
  for t in cand:pairs.append(dict(id=r['id'],year=r['year'],sector=r['sector'],base=r['base'],focal=r['name'],opposite=t['name'],other=t['id'],same_color=int(t['color']==r['color']),same_peers=int(t['peer_ids']==r['peer_ids']),focal_change=r['q3_pp'],opposite_change=t['q3_pp'],focal_sales=r['q3_sales'],opposite_sales=t['q3_sales'],focal_annual=r['delta'],opposite_annual=t['delta'],focal_filing=r['q3_url'],other_filing=t['q3_url']))
  t=pr[key(r)]
  cases.append(r|core|v|dict(opposites=' '.join(z['id']for z in cand),ticker=t['ticker'],return_net=t['net'],return_later=t['later'],basis=t['reason'],price_source=t['source']))
 assert len(ctx)==len(cases)==317
 save('errors.csv',cases);save('rivals.csv',pairs);save('exposure.csv',short)
 cross=[]
 for s in ['US','BR']:
  rows=[r|stats(r)for r in data if r['sample']==s and r['base']=='1']
  for f in 'color triggers path gross arload absorption debtgap creditgap remaining wrate split_sign'.split():
   for v in sorted({str(r[f])if r[f]!=None else '' for r in rows}):
    a=[r for r in rows if (str(r[f])if r[f]!=None else '')==v]
    if not a:continue
    b=[r for r in a if r['actual']]
    cross.append(dict(sample=s,field=f,value=v,n=len(a),graded=len(b),events=sum(r['actual']=='1' for r in b),alarms=sum(r['actual']=='0'for r in b),severe=sum(r['severe']=='1'for r in b)))
 save('evidence.csv',cross)
 print(len(cases),len(pairs),sum(bool(r['opposites'])for r in cases),sum(r['volume_proxy']!=None for r in cases))
if __name__=='__main__':run()
