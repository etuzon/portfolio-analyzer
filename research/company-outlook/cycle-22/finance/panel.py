"""Cycle 22 explanatory analysis on exposed historical US decisions only."""
from decimal import Decimal as D
from pathlib import Path
import sys,csv,hashlib,json,gzip
from itertools import islice
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import importlib.util
H=Path(__file__).resolve().parent
def read(p,limit=None,sep=','):
    with (H/p).open(newline='',encoding='utf-8-sig') as f:
        return list(islice(csv.DictReader(f,delimiter=sep),limit))
def save(p,rows):
    with (H/p).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def key(r): return r.get('id',r.get('cik')),r['year']
def money(v):return None if v in ('','conflict',None) else D(v)
def rounded(v):return None if v is None else round(v,6)
def context(us):
    old={key(t):t for t in read('../../cycle-21/finance/context.csv')}
    panel={key(t):t for t in us if t['actual'] and (t['pressure']!=t['base'] or (t['pressure']=='0' and t['severe']=='1'))}
    q={key(r):r for r in read('../../cycle-19/inputs.csv')}
    assert len(old)==317 and len(panel)==33
    if '--archive' in sys.argv:
        spec=importlib.util.spec_from_file_location('finance21',H/'../../cycle-21/finance/panel.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sources={r['cik']:r for r in read('../../cycle-16/sources.csv') if r['kind']=='facts'}
        rows=[]
        for (c,y),r in panel.items():
            a=q[c,y]
            rows.extend(module.facts((sources[c],{a['acc']:r|{'acc':a['acc'],'accepted':a['accepted']}})))
        save('new_cash.csv',rows)
    data={key(t):t for t in read('new_cash.csv')}
    assert set(data)==set(panel)
    for (k,r),t in zip(panel.items(),read('readings.psv',sep='|'),strict=True):
        d=data[k];a=q[k]
        assert a['url']==r['q3_url']==d['q3_url'] and a['filed']==r['q3_date']==d['q3_date']<=r['decision']
        assert d['accepted']==a['accepted'] and d['accepted'][:10]<=r['decision']
        assert all(t[x] for x in ('en','he','lines'))
        for x,z in [('cash','funds'),('line','line'),('current_debt','debt'),('rpo','rpo'),('ar_use','drain'),('prior_ar_use','prev_drain')]:
            assert money(d[x])==money(a[z]),(k,x,z,d[x],a[z])
        if k in old:
            assert all(old[k][field]==d[field] for field in d)
        d.update({x:t[x] for x in ['en','he','lines']})
        d['reader_time']='2026-12-15 15:32 UTC'
    for k,r in (old|data).items():
        r['review']='22' if k in data else '21'
    cases=old|data
    output=[]
    for t in us:
        k=key(t)
        if k not in cases:continue
        reason='miss' if t['pressure']=='0' else 'false' if t['actual']=='0' else 'additional_detection'
        output.append(cases[k]|dict(reason=reason,decision=t['decision'],next1_date=t['next1_date'],next1_url=t['next1_url'],outcome=t['outcome'],published=t['published']))
    assert len(cases)==len(output)==345
    print('filed notes',len(cases),Counter(r['reason'] for r in output))
    save('context.csv',output)
def trailing(us):
    fy={key(t):t for t in read('../../cycle-19/ledger.csv') if t['horizon']=='current'}
    facts={(t['cik'],t['year'],t['period']):t for t in read('../../cycle-16/inputs.csv')}
    adds={(t['cik'],t['year'],t['period']):t for t in read('../../cycle-17/inputs_facts.csv')}
    printed={r['acc']:r for r in read('../../cycle-17/printed_sources.csv')}
    def get(c,y,period):
        k=(c,y,period)
        if k not in facts or k not in adds: return {}
        assert facts[k]["acc"]==adds[k]["acc"]
        f=facts[k]|adds[k]
        if f['acc'] in printed:
            for j in ('sales','prev_sales','ytd_sales','prev_ytd_sales'):
                v=printed[f['acc']].get(j+'_thousands')
                if v and money(f[j])!=None:f[j]=str(D(v)*1000)
        return f
    rows=[]
    for r in us:
        if not r['actual'] or not r['pressure']: continue
        c,y=key(r); yp=str(int(y)-1); t=fy[c,y]
        q=get(c,y,'Q3');p=get(c,yp,'Q3');f=get(c,yp,'FY')
        out={z:r[z] for z in 'id year name sector group decision q3_url annual_url pressure base actual severe published outcome sales op prev_sales prev_op lower_op lower_net stress5'.split()}
        out.update(old_q3_url=p.get('url',''),base_url=t['outcome'],base_date=t['published'])
        for j in ('sales','op'):
            for k,table,prefix in [('fy',f,''),('nine',q,'ytd_'),('nine_prior',q,'prev_ytd_'),('old_nine',p,'ytd_'),('base',t,'reported_'),('base_prior',t,'reported_prev_')]:
                out[k+'_'+j]=money(table.get(prefix+j))
        move=shift=whole=early=None
        if not q or not p or not f or not f.get('url') or not p.get('url'): reason='missing report'
        elif not all(s['filed'] and s['filed']<=r['decision'] and s['accepted'][:10] and s['accepted'][:10]<=r['decision'] for s in (q,p,f)):reason='date'
        elif r['q3_url']!=q['url'] or r['annual_url']!=f['url']:reason='identity'
        elif None in out.values():reason='missing value'
        elif len({q['ytd_tags'],q['prev_ytd_tags'],p['ytd_tags'],f['tags']})!=1:reason='different sales concepts'
        elif any(out['nine_prior_'+j]!=out['old_nine_'+j] for j in ('sales','op')):reason='September recast'
        elif any(out['fy_'+j]!=out['base_prior_'+j] for j in ('sales','op')):reason='prior annual recast'
        elif any(out['base_'+j]!=D(out['prev_'+j]) for j in ('sales','op')):reason='comparison recast'
        elif min(out['fy_sales']-out['nine_prior_sales'],out['nine_sales'],out['base_sales']-out['nine_sales'],out['old_nine_sales'])<=0:reason='nonpositive sales'
        else:
            reason=''
            trailing=(out['fy_op']+out['nine_op']-out['nine_prior_op'])/(out['fy_sales']+out['nine_sales']-out['nine_prior_sales'])
            fym=out['fy_op']/out['fy_sales']
            base=out['base_op']/out['base_sales'];target=D(r['op'])/D(r['sales'])
            move=(target-base)*100;shift=(base-trailing)*100;whole=(target-trailing)*100;early=(trailing-fym)*100
            assert abs(move+shift-whole)<D('1e-18') and (move<D('-.5'))==bool(int(r['actual']))
        out.update(unavailable=reason,trailing_less_old_annual_pp=rounded(early),comparison_less_trailing_pp=rounded(shift),actual_delta_pp=rounded(move),target_less_trailing_pp=rounded(whole),deeper_than_trailing=None if whole==None else int(whole<D('-.5')),base_fall=None if shift==None else int(shift<D('-.5')))
        rows.append(out)
    assert len(rows)==665
    save('comparison_year.csv',rows)
    print('availability',Counter(t['unavailable'] for t in rows))
    for label,fn in [('all',lambda t:1),('false',lambda t:t['pressure']=='1' and t['actual']=='0'),('caught',lambda t:t['pressure']==t['actual']=='1'),('missed',lambda t:t['pressure']=='0' and t['actual']=='1'),('severe misses',lambda t:t['pressure']=='0' and t['severe']=='1')]:
        a=[t for t in rows if fn(t)]
        b=[t for t in a if not t['unavailable']]
        print(label,len(a),'lower operating/net/OCF',[(k,sum(t[k]=='1' for t in a),sum(bool(t[k]) for t in a)) for k in ('lower_op','lower_net','stress5')],'strict sample',len(b),'base fell > .5 pp',sum(t['base_fall'] for t in b),'target vs trailing fall > .5 pp',sum(t['deeper_than_trailing'] for t in b),'both',sum(t['base_fall']*t['deeper_than_trailing'] for t in b))
        if label=='false':print('by year',Counter((t['year'],t['deeper_than_trailing']) for t in b))
if __name__=='__main__':
    us=read('../../cycle-21/ledger.csv',781)
    assert len(set(map(key,us)))==len(us)==781 and all(r['sample']=='US' for r in us)
    context(us);trailing(us)
