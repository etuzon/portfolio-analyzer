"""Join historical calls only after the independent reviewer opens the new block."""
from methods import *
from extraction import statement
def china(r,docs):
 c,y=key(r);res={}
 g=docs.get((c,y+1,'fy'),{});h=docs.get((c,y+2,'fy'),{});q=docs.get((c,y+1,'q1'),{})
 f=form(g);v=form(q)
 res.update(outcome(f));res.update({k:f[k]for k in ['sales','prev_sales','op','prev_op','net','prev_net']})
 res.update({'out_'+k:growth(f,k)for k in metrics})
 res.update(published=g.get('filed'),outcome=g.get('url'),missing=g.get('reason','no_report'),lead=dday(g['filed'],r['decision'])if res['actual']!=None else None,second_date=h.get('filed'),second_url=h.get('url'),second_op=number(h.get('op')),second_prev_op=number(h.get('prev_op')),second_prev_sales=number(h.get('prev_sales')),second_missing=h.get('reason','no_report'))
 res['op_failure']=decline([res['op'],res['second_op']])
 res['second_stable']=int(res['op']==res['second_prev_op']and res['sales']==res['second_prev_sales'])if None not in [res['op'],res['second_prev_op'],res['sales'],res['second_prev_sales']]else None
 for k in ['op','net']:
  res['lower_'+k]=int(f[k]<f['prev_'+k])if None not in [f[k],f['prev_'+k]]else None
 res['turn']=int(f['op']<0)if (f['prev_op']or 0)>0 and f['op']!=None else None
 ev=outcome(v)['actual'];sold=growth(v,'sales')if ev!=None else None;delta=growth(v,'margin');margin=100*v['op']/v['sales']if ev!=None else None
 state,up,down=follow(r['color'],ev,sold,margin,delta)
 wait=dday(q['filed'],r['decision'])if ev!=None else None
 res.update(next1_date=q.get('filed'),next1_url=q.get('url'),next1_event=ev,first_date=q.get('filed')if ev==1 else None,first_days=wait if ev==1 else None,full_grid=0,q1_next_pp=delta,q1_next_margin=margin,q1_next_sales=sold,after_q1=state,escalate=up,recover=down,wait_days=wait)
 if r['color']:res.update(staged=int(r['color']=='R'or up==1),release=int(r['base']=='1' and down!=1))
 return res
def common(rs):
 book={key(r):r for r in rs}
 for r in rs:
  c,y=key(r);ev=binary(r.get('next1_event'));sold=number(r.get('q1_next_sales'));margin=number(r.get('q1_next_margin'));delta=number(r.get('q1_next_pp'))
  state,up,down=follow(r['light'],ev,sold,margin,delta)
  # A profitable period is an apparent recovery only. Preserve follow-up alerts.
  r.update(update_proxy=state,pressure_up=up,apparent=down,confirmed=None,red_evidence={'1':'proxy_only','0':'not_triggered','':'unknown'}[r['priority']])
  if r['light']:
   r.update(follow_alarm=int(r['light']=='R'or up==1),pressure_release=int(r['pressure']=='1'and down!=1))
  r['next_light']=book.get((c,y+1),{}).get('light')
  n=0;z=y
  while book.get((c,z),{}).get('pressure')=='1':n+=1;z-=1
  r['run_length']=n if r['light'] else None
  r['repeat_eligible']=int(bool(book.get((c,y-1),{}).get('light')))if r['light']else None
  r['initial_flag']='unclassified' if not r['light']else 'ungraded'if r.get('actual')in ('',None)else 'severe_miss'if int(r['severe']) and r['pressure']=='0'else ['tn','fp','fn','tp'][2*int(r['actual'])+int(r['pressure'])]
  r['disagree']=int(len({str(r[k])for k in ('base','pressure','memory','exchange','release')if r.get(k)not in ('',None)})>1)
  r['economic_switch']=int(any(r[k] and r[k]!=r['pressure']for k in ['product_rule','earned','collected']))
 return rs
def us_join():
 us=first_us('ledger')
 for x,r in zip(read('us_calls.csv'),us,strict=True):
  assert all(x[k]==r[k]for k in x if k in r),key(r)
  r.update(x)
 return common(us)
if __name__=='__main__':
 guard('freeze.sha256')
 us=us_join()
 if len(sys.argv)>1 and sys.argv[1]=='us':
  save('.work/us.csv',us);exit()
 a=read('targets_pdf.csv')
 extracted=[statement(r)for r in a]
 save('raw_reported.csv',extracted)
 # Independent sign review, separate from frozen prediction / input reader.
 from decimal import Decimal as D
 row,=[j for j in extracted if j['art']=='AN202104291488651450']
 assert row['op']==D('-480440689.39') and row['net']==D('-577926059.96')
 assert -row['op']+D('191006874.07')-D('8679830.12')==D('662767733.34')==-row['net']+D('84841673.38')
 later,=[j for j in extracted if j['art']=='AN202204281562166174']
 for k in ('op','net'):
  assert later['prev_'+k]==-row[k]
  row[k]=-row[k]
 save('reported.csv',extracted)
 b={(r['code'],int(r['year']),r['period']):r for r in extracted}
 assert len(b)==len(a)
 scope={(z['code'],int(z['origin'])) for z in read('scope.csv') if z['scope']=='exclude_annual'}
 raw=[];cn=[]
 for r in read('predictions.csv')[781:]:
  assert r['sample']=='CN'
  if key(r) in scope:
   raw.append(r|china(r,b))
   ix={(r['id'],int(r['year'])+j,'fy') for j in [1,2]}
   revised={k:(v|dict(reason='identity',sales=None,prev_sales=None,op=None,prev_op=None,net=None,prev_net=None)if k in ix else v)for k,v in b.items()}
   cn.append(r|china(r,revised))
  else:cn.append(r|china(r,b))
 save('rejected_identity.csv',raw)
 save('ledger.csv',us+common(cn))
 print(Counter((r['sample'],r['initial_flag'])for r in us+cn))
