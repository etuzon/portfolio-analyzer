"""Join only after in-study lock. Keep Q1 comparisons distinct from December."""
from predict import *
def reports():
 check('freeze.sha256')
 qa={(r['id'],r['year'],r['period']):r for r in read('qa/targets.csv')}
 quarter={key(dict(r,id=r['cik'])):r for r in read('../cycle-19/ledger.csv')if r['horizon']=='q1'}
 import itertools
 with open('../cycle-20/ledger.csv',newline='')as fh:
  us={key(r):r for r in itertools.islice(csv.DictReader(fh),781)}
 assert len(us)==781 and all(r['sample']=='US'for r in us.values())
 before={key(r):r for r in read('predictions.csv')}
 out=[]
 for r in before.values():
  c,y=key(r)
  if r['sample']=='US':
   s=us[c,y]
   assert all(r[k]==s[k] for k in s if k in r),(c,y)
   r.update(s)
   q=quarter[c,y]
   assert q['actual']==r['next1_event'] and q['outcome']==r['next1_url']
   g={k[9:]:number(v)for k,v in q.items()if k.startswith('reported_')}
   r['previous_color']=before.get((c,y-1),{}).get('color')
   r['next_december']=before.get((c,y+1),{}).get('color')
  else:
   z=qa[c,'2023','fy'];f=form(z)
   a=outcome(f)
   b=form(qa[c,'2022','fy'])
   r['strict']=int(signature(b)[:2]==signature(f)[2:]) if None not in signature(b)[:2]+signature(f)[2:]else None
   r.update(a,published=z['filed'],outcome=z['url'],missing=z['problem'],lead=dday(z['filed'],r['decision']) if a['actual']!=None else None)
   r.update({'out_'+k:growth(f,k) for k in metrics})
   for k in ('op','net'):
    r['lower_'+k]=int(f[k]<f['prev_'+k])if None not in (f[k],f['prev_'+k])else None
   r['turn']=int(f['op']<0) if f['op']!=None and (f['prev_op']or 0)>0 else None
   r.update({k:f[k]for k in ('sales','prev_sales','op','prev_op','net','prev_net')})
   q=qa[c,'2023','q1'];g=form(q);ev=outcome(g)['actual']
   r.update(next1_date=q['filed'],next1_url=q['url'],next1_event=ev,first_date=q['filed']if ev==1 else None,first_days=dday(q['filed'],r['decision'])if ev==1 else None,full_grid=0)
  ev=binary(r['next1_event'])
  yes=ev!=None
  d=growth(g,'margin')if yes else None
  assert flag(d)==ev
  sales=growth(g,'sales')if yes else None
  margin=100*g['op']/g['sales'] if yes else None
  state,up,down=follow(r['color'],ev,sales,margin,d)
  r.update(q1_next_pp=d,q1_next_margin=margin,q1_next_sales=sales,after_q1=state,escalate=up,recover=down,
   wait_days=dday(r['next1_date'],r['decision'])if yes else None)
  r.update({'next_'+k:g[k]for k in ('op','prev_op','sales','prev_sales')})
  if r['color']:
   r.update(staged=int(r['color']=='R'or up==1),release=int(r['base']=='1' and down!=1))
  r.update(status=('unclassified'if not r['color']else'unknown'if r['actual']in (None,'')else ('miss_severe'if binary(r['severe'])and r['base']=='0'else['tn','fp','fn','tp'][2*binary(r['actual'])+binary(r['base'])])))
  out.append(r)
 return out
if __name__=='__main__':
 rows=reports()
 save('ledger.csv',rows)
 print(Counter((r['sample'],r['status'])for r in rows))
