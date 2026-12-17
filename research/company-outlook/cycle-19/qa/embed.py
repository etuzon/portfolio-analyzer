"""Cross-check the offline HTML against the exposed graded output without importing its builder."""
import re,json
from us import *
html=(P/'report/index.html').read_text()
doc=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',html,re.S)[1])
data={name:[dict(zip(vals[0],row,strict=True)) for row in vals[1:]] for name,vals in doc['tables'].items()}
core={key(r):r for r in data['core']}
assert len(core)==len(data['core'])==850
assert [core[key(x)]|x for x in data['ledger']]==rows('ledger')
for k,records in data.items():
    if k in ('ledger','core'):continue
    path=k.replace('au_','qa/challenge/').replace('il_','finance/')
    if k=='us_checks':path='finance/us_checks'
    ref=rows(path)
    if k=='memory':ref=[x for x in ref if x['mode']=='silent' and x['reference']=='either']
    if k=='revisit':
        assert len(records)==69 and all(re.search('[א-ת]',r['check_he']) for r in records)
        for r in records:del r['check_he']
    assert all(z.items()<=w.items() for z,w in zip(records,ref,strict=True)),k
for k,source in [('investors','investors/cases'),('israel','finance/cases'),('severe','severe')]:
    assert doc['stories'][k]==json.loads((P/f'{source}.json').read_text())
assert doc['factors']==json.loads((P/'factors.json').read_text())
assert (P/'report/report.js').read_text() in html and (P/'report/style.css').read_text() in html
for t in ('en','he'):
    assert all(z[t].get('name') for z in doc['factors'].values())
    for case in sum(doc['stories'].values(),[]):
        assert all(case[t].get(k) for k in ('signal','then','action'))
        assert case['links'] and all(l[1].startswith('https://') for l in case['links'])
print('Verified embedded tables',len(data),'language fields on',sum(map(len,doc['stories'].values())),'cases')
print('Report SHA256',hashlib.sha256(html.encode()).hexdigest())
