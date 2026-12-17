"""Attribution worksheets. Dollar gaps depend on actual annual sales, never forecast inputs."""
from score import *
def txt(f):
    return {int(i):s for i,s in [v.split(' ',1) for v in Path(f+'.txt').read_text().splitlines()]}
def build():
    a=[r for r in read('ledger.csv') if r['horizon']=='future']
    led={key(r):r for r in a}
    timing=take('timeline.csv',key);price=take('returns.csv',lambda r:r['id'])
    lead=take('causes.csv',key);prior=take('revisit.csv',key)
    historic=take('../cycle-18/notes.csv',key)
    look=txt('loss_review')
    old=[]
    for k in raw:
        g=match(a,[k,'early','q3own','nineown','annual','v6','v7','frequency','always','never','actual'])
        ref=next(r for r in read('../cycle-18/ranking.csv') if r['method']==k)
        for f in [k,focus[raw.index(k)]]:
            d=measure(g,f)
            if f==k:assert all(str(d[z])==ref[z] for z in 'n tp fp fn tn gained lost added removed correct'.split())
            old.append(dict(base=k,**d))
    save('old_support.csv',old)
    for r in prior.values():
        t=historic[key(r)]
        assert t['url']==r['url'] and t['convert']==r['recognized']
        r.update(scope=t['scope'],line=t['reading_line'],fy_total=t['fy_total'],old_total=t['old_total'],repeat=t['repeat'])
    save('contract_scope.csv',prior.values())
    def shared(r):
        t=timing[key(r)]
        gap=''
        if r['actual']:
            s,o,p,b=[D(r['reported_'+k]) for k in ['sales','op','prev_sales','prev_op']]
            gap=(b/p-D('.005'))*s-o
            assert (gap>0)==(r['actual']=='1')
        return {k:t[k] for k in 'decision next_weekday first_grid first_grid_basis first_grid_days first_later first_later_basis first_target first_target_basis'.split()}|dict(gap_usd=gap)
    notes=txt('collection_review');rows=[]
    for z in read('collections.csv'):
        i=z['id'];w=price.get(i,{});r=led[key(z)]
        desc=notes[int(i)]
        rows.append(z|shared(r)|dict(comment=desc,earliest_entry=w.get('entry',''),net_pct=w.get('net_pct',''),
            prior_quarters='finance/timing.csv' if any(q['source']==r['url'] for q in read('finance/us_checks.csv')) else 'timeline.csv'))
    save('credit_cases.csv',rows)
    charges={5:('licences and goodwill','52.874470'),20:('goodwill','35.9'),22:('acquired research','1095.449'),27:('goodwill','1352.4'),38:('held for sale','5.511'),48:('Haverhill I','90.1'),50:('contingent consideration','398.6')}
    out=[]
    for i,r in enumerate([r for r in a if r['severe']=='1']):
        k=key(r);t=lead.get(k);u=prior.get(k);v=shared(r);loc=''
        if t:comment=t['signal']+' '+t['result']+' '+t['test']
        elif u:comment=u['check']
        else:loc,comment=look[i].split(' ',1)
        if t:assert t['name']==r['name']
        q=dict(id=i,**{f:r[f] for f in 'name sector cik year cluster filed accepted url v6 v7 q3own nineown annual early stream wrate wrtyrate crate arload absorption salesdown sectorcall delta published outcome_accepted outcome reported_prev_sales reported_sales reported_prev_op reported_op reported_cfo reported_prev_cfo'.split()},**v,
            detail=comment,reader_line=loc,detail_source='https://investors.albemarle.com/news-and-events/news/news-details/2025/Albemarle-Reports-Fourth-Quarter-and-Full-Year-2024-Results/default.aspx' if i==28 else r['outcome'],
            charge='',usd_m='',profit_ex_usd='',event_ex='',positive_ex='',days_to_release=t['days'] if t else '')
        if i in charges:
            assert t
            label,m=charges[i];d=D(m)*1000000
            o=D(r['reported_op'])+d
            q.update(charge=label,usd_m=m,profit_ex_usd=o,event_ex=int(v['gap_usd']>d),positive_ex=int(o>0))
        out.append(q)
    assert len(out)==53 and len(rows)==46
    save('loss_cases.csv',out)
if __name__=='__main__':build()
