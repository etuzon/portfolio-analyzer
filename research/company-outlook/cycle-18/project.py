"""Explicitly post hoc MYR single-firm comparison. USD millions, previous September original."""
from study import *
x=[r for r in read('ledger.csv') if r['horizon']=='future' and r['sector'].startswith('16')]
a=[]
for j,(r,t) in enumerate(zip([r for r in x if r['name'].startswith('MYR ')],read('project_inputs.csv'),strict=True)):
    assert r['year']==t['year']
    if j:assert D(t['prior_september'])==D(a[-1]['claims'])
    f=dict(q_rev=int(D(t['op_revision_q3'])<0),m_rev=int(D(t['op_revision_9m'])<0),claims_rise=int(D(t['claims'])>D(t['prior_september'])))
    a.append(t|{k:r[k] for k in ['filed','url','prev_url','published','outcome','actual','delta','severe','cluster','cik','lead',*controls]}|f)
save('project.csv',a)
save('project_metrics.csv',[measure(read('project.csv'),m,'q3own') for m in [*f,*controls]])
