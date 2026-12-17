"""Read the final standalone file directly, compare displayed inputs with reviewed artifacts."""
from common import *
from collections import Counter
from urllib.parse import urlparse
import json

folder=STUDY/'report'
def key(r):
    return r['id'],r['year']
def read(n):
    return rows(STUDY/(n+'.csv'))
def run(strict=True):
    content=(folder/'index.html').read_text()
    assert content.count('<script>')==1 and content.count('</script>')==1
    if strict:
        assert (folder/'app.js').read_text() in content and (folder/'style.css').read_text() in content
    start=content.index('const data=')+len('const data=')
    data,end=json.JSONDecoder().raw_decode(content[start:])
    assert content[start+end]==';'
    checks=Counter()
    def verify_table(name,expected,needed):
        keys,*body=data[name]
        assert len(set(keys))==len(keys) and set(needed.split())<=set(keys)
        for row,truth in zip(body,expected,strict=True):
            assert len(row)==len(keys)
            for field,got in zip(keys,row):
                assert truth.get(field,'')==got,(name,field,got,truth.get(field))
                checks[name]+=1
        print(name,len(body),'rows',len(keys),'fields')
    for name,needed in [('economic_counts','measure status total matched higher lower tied median_gap'),
                        ('economic_pairs','id year measure original other_median gap other_count'),('pairs','sample method ref n correct tp fp tn fn severe hit_severe severe_lost severe_gained accuracy'),
                        ('quality','sample method ref target correct fp fn n'),('growth','sample panel metric method n mae direction'),
                        ('payoffs','group mode omit n net stress paired_entry later'),('transition','sample field start end n severe'),
                        ('../cycle-20/sectors','key en he')]:
        verify_table(name.split('/')[-1],read(name),needed)
    sliced=[r for r in read('slices') if r['axis'] in ('year','sector','block','new','strict') and r['method'] in ('base','split','pressure','exchange','breadth','memory','red','joint','release')]
    verify_table('slices',sliced,'axis level sample method n hit_severe severe_lost ref_tp ref_fp')
    peers={r['peer']+'_'+r['origin']:[r['filed'],r['url']] for r in read('../cycle-19/sector_inputs')}
    assert data['peers']==peers
    context={key(r):r for r in read('finance/context')}
    amount={key(r):r for r in read('returns')}
    exposure={key(r):r for r in read('exposure')}
    ledger=[]
    for r in read('ledger'):
        t=key(r)
        if t in exposure:r.update(exposure[t])
        if t in context:r.update(context[t])
        if t in amount:r.update({'p_'+k:v for k,v in amount[t].items()})
        ledger.append(r)
    rivals={}
    for r in read('rivals'):
        rivals.setdefault(key(r),[]).append(r['other'])
    for r in ledger:
        r['opposites']=' '.join(rivals.get(key(r),[]))
    verify_table('ledger',ledger,'sample id name decision year base color actual severe status delta published q3_url outcome en he p_net p_later p_reason')
    assert len(ledger)==1073 and len(context)==317
    missing={r['sector'] for r in ledger}-{r['key'] for r in read('../cycle-20/sectors')}
    assert all(x.isdigit() and len(x)==4 for x in missing)
    assert all((r['sector'] in missing)==(r['sample']=='US') for r in ledger)
    cases=[]
    for source,kind in [('studies.json','global'),('finance/cases.json','us'),('investors/cards.json','owners')]:
        for c in json.loads((STUDY/source).read_text()):
            cases.append(dict(c,kind=kind))
            assert c['en'] and c['he'] and c['sources']
            assert all(x['en'] and x['he'] and urlparse(x['url']).scheme=='https' and urlparse(x['url']).netloc for x in c['sources'])
    assert data['cases']==cases
    print('Checked',sum(checks.values()),'embedded cells,',len(peers),'peer filings and',len(cases),'bilingual case texts with',sum(len(c['sources']) for c in cases),'references')
if __name__=='__main__':run()
