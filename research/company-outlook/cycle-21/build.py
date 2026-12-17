"""Build the portable bilingual report using local, already graded extracts."""
from predict import *
import re
def compact(rows,cols=''):
 keys=cols.split()or list(dict.fromkeys(k for r in rows for k in r))
 return [keys]+[[r.get(k,'') for k in keys]for r in rows]
def ids(d):return {(r['sample'],*key(r)):r for r in d}
pulse=ids(read('exposure.csv'));files={key(r):r for r in read('errors.csv')};ret={key(r):r for r in read('returns.csv')}
rows=read('ledger.csv')
for r in rows:
 k=key(r);r.update(pulse.get((r['sample'],*k),{}))
 if r['sample']=='US':
  r.update(files.get(k,{}))
  r.update({'p_'+k:v for k,v in ret.get(k,{}).items()})
for r in rows:
 assert not r.get('q3_url') or r['q3_url'].startswith('https://')
cols='sample id year name decision sector new color base annual v6 peer q3 peer_n peer_pp peer_sales peer_date peer_ids peer_changes actual severe status delta published outcome missing next1_url next1_date next2_url next2_date next3_url next3_date next1_event next2_event next3_event q1_next_pp q1_next_sales q1_next_margin wait_days after_q1 next_december escalate recover pressure memory split breadth exchange joint staged release op prev_op sales prev_sales raw_op raw_sales raw_gross raw_prev_op raw_prev_sales raw_prev_gross gross_pp lead first_days first_date early_day early_clue price_cut cost_shock volume_proxy break_even deficit en he lines opposites cash current_debt line rpo cfo ppe fcf ar_use ap_source inv_use fcf_ex_three prior_cfo prior_ppe prior_fcf prior_fcf_ex_three p_net p_gross p_stress p_later p_ticker p_cover p_source p_entry p_wait p_exit p_reason op_check fcf_check op_failure fcf_failure second_date second_url'
cols+=' '+' '.join(k+'_'+e for k in ['q1','q2','q3','nine','annual'] for e in ['date','url','pp','margin','sales'])
cols+=' '+' '.join(p+k+s for k in ['sales','margin','netmargin','profit','net']for p,s in [('out_',''),('c_','_shared')])
d={'ledger':compact(rows,cols),'sectors':compact(read('../cycle-20/sectors.csv'),'key en he')}
d['peers']={r['peer']+'_'+r['origin']:[r['filed'],r['url']]for r in read('../cycle-19/sector_inputs.csv')}
for f in ('economic_counts','economic_pairs','quality','pairs','growth','payoffs','transition','slices'):
 rs=read(f+'.csv');c=''
 if f=='economic_pairs':c='id year measure original other_median gap other_count'
 if f=='slices':
  rs=[r for r in rs if r['axis']in ['sector','year','block','new','strict']and r['method']in ['base','split','pressure','exchange','breadth','memory','red','joint','release']]
  c='axis level sample method n tp fp fn accuracy severe hit_severe severe_lost ref_tp ref_fp'
 if f=='pairs':c='sample method ref attempts issued paired unresolved n correct tp fp fn tn accuracy balanced recall precision fpr wilson severe hit_severe miss_severe severe_recall gained lost added removed severe_gained severe_lost ref_correct ref_tp ref_fp ref_hit_severe delta unknown_switches lead first_days first_n delta_lo delta_hi reviews all_reviews adj_lo adj_hi'
 d[f]=compact(rs,c)
d['cases']=[]
for kind,f in zip(['global','us','owners'],['studies.json','finance/cases.json','investors/cards.json']):
 for c in json.loads(Path(f).read_text()):
  assert c['en']and c['he']and all(x['url'].startswith('https://')and x['en']and x['he']for x in c['sources'])
  d['cases'].append(c|dict(kind=kind))
assert len(rows)==1073 and len(files)==317
base=Path('report')
s=(base/'page.html').read_text().replace('/*CSS*/',(base/'style.css').read_text()).replace('/*JS*/',(base/'app.js').read_text())
s=s.replace('/*DATA*/',json.dumps(d,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c'))
(base/'index.html').write_text(s)
print(len(s),len(d['cases']))
