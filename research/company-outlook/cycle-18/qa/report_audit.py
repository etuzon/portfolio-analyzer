"""Compare the visible report snapshot against independently verified CSV rows."""
from audit import *
import json,re
from urllib.parse import unquote, urlparse

def reading(s):
    return datetime.strptime(s,'%d/%m/%Y').date().isoformat()
def boolean(s):
    return None if not s else bool(int(s))
def localize(a):
    assert isinstance(a,dict) and set(a)=={'he','en'} and all(a.values())
    assert re.search('[א-ת]',a['he']) and not re.search('[א-ת]',a['en']),a
def known(k):
    return dict(q3='q3own',nine='nineown',trailing='early',flat='never',m9='nineown',old_fy='annual').get(k,k)

def report(full):
    src=(BASE/'report/data.js').read_text().strip()
    assert src.startswith('window.STUDY=') and src.endswith(';')
    d=json.loads(src[len('window.STUDY='):-1])
    assert d['date']=='2026-12-15'
    allcases=defaultdict(list)
    for c in d['cases']:
        allcases[c['group']].append(c)
        y=date.fromisoformat(c['date'])
        assert y.day==12 and y.month==12
        if c['actual'] is not None:
            assert type(c['actual'])==bool and c['actual']==(c['delta']<-.5)
            assert c['severe'] in (False,True)
            assert c['events'] and c['lead']==(date.fromisoformat(c['events'][-1]['date'])-y).days>0
        else:assert c['delta']==c.get('lead')==None
        assert c['events']==sorted(c['events'],key=lambda r:r['date'])
        for e in c['events']:
            assert e['url'].startswith('https://')
            localize(e['text'])
    ledger=load('ledger')
    dates={r['url']:r['filed'] for r in load('inputs')+load('later')}
    notes=index(load('notes'),'url')
    matched=index(load('matched'),'horizon panel method')
    explicit=index(load('note_metrics'),'scope method')
    grades=index(load('graded',HERE),'id')
    roster=index(load('sample',HERE),'id')
    projects=index(load('project'),'year')
    israel=index(load('finance/warnings'),'issuer year')
    resets=index(load('finance/resets'),'issuer year method')
    sources=index(load('finance/sources'),'id')
    for i,g in enumerate(d['groups']):
        localize(g['title'])
        localize(g['note'])
        methods=[r['id'] for r in g['rows']]
        h=g['horizon']
        assert len(set(methods))==len(methods)
        for r in g['rows']:
            localize(r['name'])
            k=r['id']
            observed=Counter((c['actual'],c['calls'][k]) for c in allcases[i] if c['actual'] is not None and c['calls'][k] is not None)
            check(r,tp=observed[True,True],tn=observed[False,False],fp=observed[False,True],fn=observed[True,False],
                issued=sum(c['calls'][k]!=None for c in allcases[i]),
                severe=sum(c['severe']==True and c['calls'][k]==False for c in allcases[i]))
            if i<25:
                m='base' if i==2 else methods[0]
                b=explicit['explicit',k] if i==1 else matched[h,m,k]
                for name in ['lo','hi']:assert (b[name]=='' and name not in r) or abs(r[name]-float(b[name]))<1e-7
        if i<25:
            base=[r for r in ledger if r['horizon']==h]
            assert g['total']==len(base)
            valid=index([r for r in base if all(r[m] for m in methods) and (i!=1 or notes[r['url'],]['scope'] in ('opening','limited'))],'name year')
            assert len(allcases[i])==len(valid)
            for c in allcases[i]:
                p=valid.pop((c['name'],c['date'][:4]))
                assert c['industry']=='SIC '+p['sector']
                assert c['calls']=={m:boolean(p[m]) for m in methods}
                assert c['actual']==boolean(p['actual']) and c['severe']==boolean(p['severe'])
                if p['actual']:check(c,delta=p['delta'],lead=p['lead'])
                expected={(p[k],dates[p[k]]) for k in ('url','prev_url','base_url','outcome') if p[k] in dates}
                assert {(e['url'],e['date']) for e in c['events']}==expected
                if p['actual']:assert c['events'][-1]['url']==p['outcome']
            assert not valid
        if i>24:
            assert g['total']==len(allcases[i])
            for c in allcases[i]:
                yr=c['date'][:4]
                if methods[0]=='reported':
                    p=next(grades[k] for k,r in roster.items() if r['issuer']==c['name'])
                    assert c['actual']==boolean(p['event']) and c['severe']==boolean(p['crossing']) and c['date']==reading(p['cutoff'])
                    if p['event']:check(c,delta=p['reported_pp'],lead=p['days'])
                    assert c['calls']=={known(k):boolean(p[k]) for k in p if known(k) in methods}
                elif methods[0]=='price':
                    key=c['name'],yr
                    p=israel[key]
                    actual=resets[key+('price',)]
                    assert c['actual']==boolean(actual['decline']) and c['severe']==boolean(actual['profit_to_loss'])
                    check(c,delta=actual['actual_margin'],lead=actual['days_from_cut'])
                    assert c['calls']=={known(k):boolean(p[k]) for k in p if known(k) in methods}
                    assert [e['url'] for e in c['events']]==[sources[k,]['url'] for k in (p['annualID'],p['q'],actual['outcome'])]
                else:
                    assert methods[0]=='q_rev'
                    p=projects[yr,]
                    assert c['calls']=={k:boolean(p[k]) for k in methods}
                    assert c['actual']==boolean(p['actual']) and c['severe']==boolean(p['severe'])
                    check(c,delta=p['delta'],lead=p['lead'])
                    assert {e['url'] for e in c['events']} >= {p['url'],p['outcome']}
    links=set()
    for obj in d['summary']:localize(obj)
    for obj in d['factors']:
        for field in ['name','category','why','when','false']:localize(obj[field])
        if 'group' in obj:
            assert obj['method'] in [r['id'] for r in d['groups'][obj['group']]['rows']]
    for obj in d['stories']:
        date.fromisoformat(obj['date'])
        for k in ['signal','then','action']:localize({lang:obj[lang][k] for lang in ('en','he')})
        assert obj.get('links'),obj['name']
        links.update(link[-1] for link in obj['links'])
    for section in ('methods','quality','growth','recommendations'):
        for b in d[section]:
            localize(b['title'])
            for r in b.get('rows',[]):assert len(r)==len(b['columns'])
            links.update(link[-1] for link in b.get('links',[]))
    links.update(link[-1] for link in d['files'])
    missing=[x for x in links if not x.startswith('https://') and not (BASE/'report'/unquote(urlparse(x).path)).exists()]
    if full:
        assert not missing,missing
        assert all(d[k] for k in d),[k for k in d if not d[k]]
    print('Report records, groups, cases, factors, stories, other unique links, local files pending',len(d['groups']),len(d['cases']),len(d['factors']),len(d['stories']),len(links),missing)
if __name__=='__main__':report('--draft' not in sys.argv)
