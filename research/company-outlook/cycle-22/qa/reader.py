"""Compare all pair cells and company status badges against the independently checked records."""
from source import read, filehash, Counter, Path, re, json
from urllib.parse import urlparse,unquote
from math import isfinite
from datetime import date

def check():
    study=Path('report/data.js').read_text()
    obj=json.loads(study.removeprefix('window.STUDY=').strip().removesuffix(';'))
    local=Path('report/standalone.html').read_text()
    assert re.sub('</script',r'<\\/script',study,flags=re.I) in local
    for f in ['report/app.js','report/style.css']:assert Path(f).read_text() in local
    assert set(obj['methods'])<=obj['names'].keys() and len(obj['methods'])==len(set(obj['methods']))==51
    for k,name in obj['names'].items():
        assert len(name)==2 and all(('*' in s)==s.startswith('22 · ') for s in name),(k,name)
    for model in obj['models']:
        assert all(model['new']==s.startswith('22 · ') for s in model['name'])
        assert model['serious']<=model['totalSerious']<=model['tp']+model['fn']
    pairs={(r['sample'],r['ref'],r['method']):r for r in read('pairs.csv')}
    seen=set()
    assert len(pairs)==5202
    for market in ('US','CN'):
        for ref in obj['methods']:
            rows=obj['pairs'][market][ref]
            assert len(rows)==51 and set(x[0] for x in rows)==set(obj['methods'])
            for row in rows:
                k=(market,ref,row[0])
                seen.add(k)
                r=pairs[k]
                vals=[]
                for col in 'n accuracy refacc delta fp gained lost added removed severe_lost hit_severe delta_lo delta_hi unresolved all_reviews attempts lead first_days issued balanced precision recall specificity fpr fn severe wilson'.split():
                    if col=='refacc':v=100*int(r['ref_correct'])/int(r['n']) if int(r['n']) else None
                    else:
                        raw=r.get('reassessment_'+col) if row[0] in ('release','pressure_release') and col in ('lead','first_days') else r[col]
                        v=float(raw) if raw else None
                    if r["n"]=="0" and col not in ("n","unresolved","all_reviews","attempts","issued"):v=None
                    vals.append(v)
                for i,(a,b) in enumerate(zip(vals,row[1:]),1):
                    assert (a==b==None) or (a!=None and b!=None and isfinite(b) and abs(a-b)<0.00500001),(k,i,a,b)
    assert seen==pairs.keys()
    print('All matched cells',len(seen)*27,'of',len(seen),'comparisons and',len(obj['models']),'model chart rows')
    cases=obj['cases']
    rows=list(read('ledger.csv'))
    assert len(rows)==len(cases)==963
    totals=Counter()
    def keyed(f):return {(d['id'],d['year']):d for d in read(f)}
    cn=keyed('money/shanghai/windows.csv')
    q1=keyed('money/shanghai/delayed.csv')
    us=keyed('money/positions.csv')
    inspected=Counter()
    def fmt(x,places=2,scale=1):return f'{float(x)/scale:,.{places}f}' if x else '—'
    def stamp(iso):return date.fromisoformat(iso).strftime('%d/%m/%Y')
    def rate(x):return fmt(x)+'%' if x else '—'
    assert len(obj['sections'])==16
    groups={s['id']:s for s in obj['sections']}
    assert len(groups['capitalcn']['cards'])==3 and len(groups['china']['cards'])>=10 and len(groups['sectors']['cards'])==12
    for c,r in zip(cases,rows):
        assert r['id'] in c['name'] and c['market']==r['sample'] and c['date']==date.fromisoformat(r['decision']).strftime('%d/%m/%Y'),(c['name'],r['id'])
        flags={'false':r['initial_flag']=='fp','miss':r['initial_flag']=='severe_miss','disagree':r['disagree']=='1','switch':r['economic_switch']=='1','apparent':r['apparent']=='1','repeated':int(r['run_length'] or 0)>1}
        assert set(c['flags'])=={k for k,v in flags.items() if v},(c['name'],c['flags'],flags)
        totals.update((r['sample'],k) for k in c['flags'])
        assert c['en'] and c['he'] and not re.search('[א-ת]',''.join(c['en'])) and re.search('[א-ת]',''.join(c['he'])),c['name']
        assert not re.search(r'\d{4}-\d\d-\d\d|\b(?:NaN|undefined|null)\b',' '.join(c['en']+c['he'])),c['name']
        key=r['id'],r['year']
        pieces=[' / '.join(fmt(r[p+'_pp']) for p in ('q1','q2','q3','nine'))]
        if r['actual']:
            pieces+=[stamp(r['published']),fmt(r['delta'])]
            for field in ('op','sales'):pieces.append(fmt(r['prev_'+field],3,10**6)+' → '+fmt(r[field],3,10**6))
        if r['sample']=='US':
            h=us[key]
            initial,fund,late=h['hold'],h['spy'],h['late']
        else:
            h=cn[key]
            initial,fund,late=h['net'] if r['pressure'] else '',h['passive'],q1.get(key,{}).get('stock')
        if initial:
            pieces.extend([stamp(h['entry'])+' – '+stamp(h['exit']),rate(initial)+' / '+rate(fund),rate(late)])
            inspected[r['sample']]+=1
        elif r['sample']=='CN':
            assert 'No eligible initial investment comparison' in c['en'][1] and 'אין השוואת השקעה התחלתית כשירה' in c['he'][1]
        for part in pieces:
            assert part in c['en'][1] and part in c['he'][1],(key,part)
        for field in ['q3_url','outcome','next1_url']:
            if r[field]:assert r[field] in [link for _,link in c['links']],(r['name'],field)
    print('File flags',totals,'company investment comparisons checked in both languages',inspected)
    links=set()
    for section in obj['sections']:
        for card in section.get('cards',[]):
            for t,u in card.get('links',[]):
                if u.startswith(('http://','https://','#')):continue
                p=Path('report')/unquote(urlparse(u).path)
                if not p.exists():print('Pending local link',p)
                else:links.add(str(p))
    print('Local article links available',len(links))
    for f in ['report/data.js','report/standalone.html']:print(filehash(f),f)
if __name__=='__main__':check()
