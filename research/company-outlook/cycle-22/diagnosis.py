"""Exposed-outcome investigations. No post-outcome fields go into prediction code."""
from bridge import note
from methods import *
from statistics import median
def diagnose(rs,notes):
 allkeys={(r['sample'],*key(r)):r for r in rs}
 money={key(r):r for r in read('money/positions.csv')}
 bridge={key(r):r for r in read('finance/comparison_year.csv')}
 records=[];comparisons=[];tail=[];sensitivity=[]
 for r,l in zip(rs,read('pressure_location.csv')):
  c,y=key(r);s=r['sample'];k=(c,y)
  num=lambda f:number(r[f])
  def val(n):return n if n!=None else ''
  o,sales=num('raw_op'),num('raw_sales')
  cost=sales-o if o!=None and sales!=None else None
  gp,prev=num('raw_gross'),num('raw_prev_gross')
  need=delta=None
  if r['actual']:
   need=num('sales')*(num('prev_op')/num('prev_sales')-D('.005'))
   delta=num('op')-need
   assert (delta<0)==bool(int(r['actual']))
  one=dict(sample=s,id=c,year=y,name=r['name'],sector=r['sector'],date=r['decision'],pressure=r['pressure'],category=r['initial_flag'],product=r['product'],q3_file=r['q3_url'],decision_evidence=r['q3_date'],q3_op=o,q3_sales=sales,q3_gp=gp,gp_change=gp-prev if None not in [gp,prev] else None,price_hit=100*o/sales if sales and sales>0 and o!=None and o>0 else None,cost_hit=100*o/cost if cost and cost>0 and o>0 else None,already_loss=-o if o!=None and o<0 else None,first_update=r['next1_date'],first_update_url=r['next1_url'],first_observed_decline=r['first_date'],annual_date=r['published'],annual_url=r['outcome'],annual_change=r['delta'],required_profit=need,clearance=delta,mechanism='unresolved',duration='unknown',first_possible_confirmation='unverified',unit_contribution='unknown',guaranteed_profit='unknown',funding_date='unknown',repeat_length=r['run_length'],severe=r['severe'],disagreement=r['disagree'],economic_switch=r['economic_switch'])
  if s=='US':
   no=notes.get(k,{});pr=money.get(k,{});a=bridge.get(k,{})
   if r['initial_flag'] in ['fp','severe_miss']or r['disagree']=='1':assert no.get('en') and no.get('he'),k
   one.update({f:no.get(f) for f in ('en','he','lines','note_url','cfo','ppe','ar_use','inv_use','ap_source','fcf','cash','current_debt','line','rpo')})
   one['source_note']=no.get('note_url')or r['q3_url']
   one.update({f:pr.get(f)for f in ('ticker','entry','exit','hold','spy','late','coverage')})
   one.update({f:a.get(f)for f in ('target_less_trailing_pp','comparison_less_trailing_pp','deeper_than_trailing','base_fall','unavailable')})
   if no.get('en'):one['mechanism']='see issuer lead, cause unresolved unless independently supported'
  else:one.update(note(r,l))
  for f in ['base','exchange','memory','release','product_rule','earned','collected','next1_event','apparent','pressure_up','light','update_proxy','actual','op_failure','fcf_failure','lower_op','lower_net','stress5']:
   one[f]=r.get(f)
  if r['initial_flag']in ['fp','severe_miss']:
   for kind in ['sector','product']:
    peers=[a for a in rs if a['sample']==s and a['year']==r['year'] and r[kind]and a[kind]==r[kind] and a['pressure']==r['pressure']and a['actual'] and a['actual']!=r['actual']]
    pair=dict(sample=s,id=c,year=y,category=r['initial_flag'],method=kind,peers=' '.join(a['id']for a in peers),n=len(peers))
    for f in ('q3_sales','q3_pp','q3_margin','gross_pp','nine_pp','q1_pp','q2_pp','peer_pp'):
     obs=[number(a[f])for a in peers if a[f]]
     gap=num(f)-median(obs)if obs and num(f)!=None else None
     pair[f+'_gap']=gap;pair[f+'_n']=len(obs)
    comparisons.append(pair)
  following=allkeys.get((s,c,y+1))
  if following:one.update(subsequent_decision=following['decision'],different_target_event=following['actual'],different_target_severe=following['severe'],different_target_source=following['outcome'])
  records.append(one)
  if r['pressure']=='1' and o!=None and o>0 and sales and sales>0:
   for cp in (D('.1'),D('.25'),D('.5')):
    # Whole sales base. Only feasible if implied fixed costs nonnegative.
    fc=cp*sales-o
    sensitivity.append(dict(sample=s,id=c,year=y,illustration_c=cp,feasible=int(fc>=0),implied_fixed=fc if fc>=0 else None,volume_drop_pct=100*o/(sales*cp) if fc>=0 else None,break_even_sales=fc/cp if fc>=0 else None))
 for s in ['US','CN']:
  for tag in ['tn','fp','tp','fn','severe_miss']:
   a=[r for r in records if r['sample']==s and r['category']==tag]
   if not a:continue
   for f in ['different_target_event','different_target_severe','lower_op','lower_net','op_failure','fcf_failure','stress5','deeper_than_trailing','base_fall','apparent','pressure_up']:
    vals=[int(r[f])for r in a if r.get(f)not in ('',None)]
    tail.append(dict(market=s,category=tag,field=f,n=len(a),observed=len(vals),affected=sum(vals),unknown=len(a)-len(vals)))
 save('investigations.csv',records);save('opposites.csv',comparisons);save('consequences.csv',tail);save('sensitivity.csv',sensitivity)
if __name__=='__main__':diagnose(read(sys.argv[1]if len(sys.argv)>1 else 'ledger.csv'),{key(r):r for r in read('finance/context.csv')+read('finance/additional.csv')+read('finance/extra.csv')})
