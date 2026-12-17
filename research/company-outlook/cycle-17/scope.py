"""Source sensitivity only. No change to existing calls, thresholds or eligibility."""
from challenges import numeric
from study import (ALL, CORE, D, H, OUT, OLD, basic, compare, detail, drop, estimate, optional,
                   read, save, sales, num)


def scope_book(phase):
    # Verify that no value is contaminated by a shared SEC accession.
    raw = read(OUT/(phase+'_facts.csv'))
    extras = {(r['cik'],r['period'],r['year'],r['acc']):r for r in raw}
    assert len(extras)==len(raw)
    b = detail(phase)
    for r in read(OLD/(phase+'.csv')):
        key = r['cik'],r['period'],r['year'],r['acc']
        original = b[r['cik'],r['period'],int(r['year'])]
        joined = r | extras.get(key,{})
        assert not any(joined[k]!=original[k] for k in joined if k!='cik')
        b[r['cik'],r['period'],int(r['year'])]=joined
    return b


def run():
    facts = read('printed.csv')
    affected = {r['cik'] for r in facts}
    b, l = scope_book('inputs'), scope_book('later')
    sources={}
    for r in facts:
        key = r['cik'],r['period'],int(r['year'])
        for book in (b,l):
            if key not in book:
                continue
            t = book[key]
            assert t['filed']<=t['cut'] and t['url'] and not t['problem']
            s = r | {k:t[k] for k in ('filed','acc','url','sales','prev_sales','ytd_sales','prev_ytd_sales')}
            assert key not in sources or sources[key]==s
            sources[key]=s
            for p in ['','prev_','ytd_','prev_ytd_']:
                v = r[p+'sales_thousands']
                if v:
                    t[p+'sales']=str(int(v)*1000)
        assert key in sources
    save('printed_sources.csv',sources.values())
    rows=numeric()
    clusters={r['cluster'] for r in rows if r['cik'] in affected}
    assert len(clusters)==1
    changes=[]
    for r in rows:
        c,y,h=r['cik'],int(r['year']),r['horizon']
        if c not in affected:
            continue
        q,old,a,prev=b[c,'Q3',y],b[c,'Q3',y-1],b[c,'FY',y-1],b[c,'FY',y-2]
        p,d,_=H[h]
        now=l[c,p,y+d]
        entry={k:r[k] for k in ('horizon','cik','name','year','url','base_url','outcome')}
        # Preserve original support. No new predictions on previously conflicted or unmatched facts.
        for k,t,prefix in [('q3own',q,''),('nineown',q,'ytd_'),('annual',a,''),('actual',now,''),('early',None,'')]:
            entry[k+'_tagged']=r[k]
            pp=''
            if r[k]!='':
                pp=estimate(h,'opmargin',q,old,a,prev) if k=='early' else basic(t,prefix,'opmargin')
                r[k]=drop(pp)
            entry[k+'_printed']=r[k]
            entry[k+'_printed_pp']=pp
        if r['actual']!='':
            r['severe']=int(r['actual'] and num(now,'prev_op')>0>num(now,'op'))
            entry['margin']=100*num(now,'op')/sales(now)
            entry['prior_margin']=100*num(now,'prev_op')/sales(now,'prev_')
        else:
            entry['margin']=entry['prior_margin']=''
        changes.append(entry)
    save('printed_check.csv', changes)
    metrics=[]
    for h in H:
        same=[r for r in rows if r['horizon']==h and all(r[m]!='' for m in CORE)]
        held=[r for r in rows if r['horizon']==h and r['cluster'] not in clusters]
        for mode,sub,methods in [
            ('printed',same,['q3own','nineown','annual','early','never']),
            ('omit_linked',[r for r in same if r['cluster'] not in clusters], CORE),
            ('omit_linked_paired',held,ALL)]:
            for m in methods:
                metrics.append(dict(sample=mode,**compare(sub,m,ci=mode!='omit_linked_paired')))
    save('scope_metrics.csv',metrics)


if __name__=='__main__':
    run()
