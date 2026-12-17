from issue import *
def run():
 for name in ['protocol','history','first','freeze','observed']:check(name+'.sha256')
 br={(*key(r),r['period']):r for r in read('br_target.csv')}
 us={(r['cik'],int(r['year']),r['horizon']):r for r in read('../cycle-19/ledger.csv')}
 underlying={(r['cik'],int(r['year']),r['url']):r for r in read('../cycle-18/later.csv') if r['period']=='FY' and r['url']}
 dates={(r['cik'],int(r['year'])):r for r in read('../cycle-19/timeline.csv')}
 june={(r['cik'],int(r['year'])):r for r in read('us_june_target.csv')}
 rows=[]
 for r in read('predictions.csv'):
  c,y=key(r);is_us=r['sample']=='US'
  qdata=[]
  if is_us:
   s=us[c,y,'future']
   assert s['cluster']==r['group']
   g={k[9:]:number(v)for k,v in s.items()if k.startswith('reported_')}
   fields=underlying.get((c,y+1,s['outcome']),{})
   same_tag=set(fields.get('tags','').split())&set(fields.get('prev_tags','').split())
   if not same_tag or not g['sales'] or not g['prev_sales'] or min(g['sales'],g['prev_sales'])<=0:
    g['sales']=g['prev_sales']=None
   assert (g['sales'] is not None)==(s['missing'] in ('','op_missing')),(c,y,s['missing'])

   pub,url,why=s['published'],s['outcome'],s['missing']
   a=outcome(g)
   assert a['actual']==binary(s['actual']) and a['severe']==binary(s['severe'])
   for k in 'strict stress5 shortfall trigger insolvent turn cashflip lower_op lower_net'.split():r[k]=s[k]
   z=us.get((c,y,'long'),{})
   r.update(op_failure=z.get('op_failure'),fcf_failure=z.get('fcf_failure'),second_url=z.get('outcome'),second_date=z.get('published'))
   t=dates[c,y]
   j=june[c,y+1];x=us_form(j)
   if c in ('0000099250','0000110019'):x['sales']=x['prev_sales']=None
   qdata=[(t['nextQ1_date'],t['nextQ1_source'],binary(t['nextQ1'])),(j['filed'],j['url'],flag(growth(x,'margin'))),(t['laterQ3_date'],t['laterQ3_source'],binary(t['laterQ3']))]
  else:
   d=br[c,y+1,'fy'];g=form(d);a=outcome(g)
   pub,url,why=d['filed'],d['url'],d['problem']
   b=form(br[c,y,'fy'])
   r['strict']=int(signature(b)[:2]==signature(g)[2:])if None not in signature(b)[:2]+signature(g)[2:] else None
   for k in ('op','net'):
    r['lower_'+k]=int(g[k]<g['prev_'+k])if None not in (g[k],g['prev_'+k])else None
   r['turn']=int(g['op']<0) if g['op']!=None and (g['prev_op']or 0)>0 else None
   z=br.get((c,y+2,'fy'),{}) if y<=2019 else {}
   r.update(op_failure=decline([g['op'],number(z.get('op'))]),fcf_failure=None,second_url=z.get('url'),second_date=z.get('filed'))
   for p in ('q1','q2','q3'):
    j=br[c,y+1,p]
    qdata.append((j['filed'],j['url'],outcome(form(j))['actual']))
  for j,(day,link,bad)in enumerate(qdata,1):
   r.update({f'next{j}_date':day,f'next{j}_url':link,f'next{j}_event':bad})
  earliest=min((d for d,u,v in qdata if v==1),default='')
  r.update(a,published=pub,outcome=url,missing=why,lead=dday(pub,r['decision']) if a['actual']!=None else None,first_days=dday(earliest,r['decision']),first_date=earliest,full_grid=int(all(v!=None for d,u,v in qdata)))
  r.update({k:g[k]for k in ('sales','prev_sales','op','prev_op','net','prev_net')})
  r.update({'out_'+k:growth(g,k)for k in metrics})
  rows.append(r)
 assert len(rows)==1966 and len({(r['sample'],*key(r)) for r in rows})==1966
 save('ledger.csv',rows)
 save('withdrawals.csv',[r for r in rows if r['base']!=r['safe']])
if __name__=='__main__':run()
