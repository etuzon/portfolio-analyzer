"""Check exact prior skill prefixes, edition scope and case links after delivery."""
from common import *
import re

def audit():
    baseline={name:h for h,name in (s.split('  ') for s in (STUDY/'guides_before.sha256').read_text().splitlines())}
    post=verify(STUDY/'skills_after.sha256')
    indexes={p for p in post if p.endswith('/SKILL.md')}
    assert len(indexes)==12
    assert {p for p,h in baseline.items() if digest(STUDY/p)!=h}==indexes
    guide='../../../.agents/skills/buffett-davidi-analysis/references/triage.md'
    assert set(post)==indexes|{guide}
    changed={}
    for p in indexes:
        raw=(STUDY/p).read_bytes()
        at=raw.rfind(b'\n## ')
        assert at!=-1 and sha256(raw[:at]).hexdigest()==baseline[p],p
        changed[p]=raw[at:].decode('utf-8')
        assert 'triage.md' in changed[p]
    changed[guide]=(STUDY/guide).read_text()
    links=[]
    for p,text in changed.items():
        for link in re.findall(r'\]\(([^)]+)\)',text):
            if '://' in link:
                assert link.startswith('https://')
            else:
                assert ((STUDY/p).parent/link).is_file(),link
            links.append(link)
    cases=[r for r in rows(STUDY/'finance/checks.csv') if r['expense']]
    assert (len(cases),sum(numeric(r['adjusted'])>0 for r in cases),sum(numeric(r['adjusted_delta_pp'])>=-Fraction(1,2) for r in cases))==(5,4,1)
    summary={r['method']:r for r in rows(STUDY/'summary.csv') if r['sample']=='US'}
    assert summary['split']['lost']=='13' and summary['split']['removed']=='14'
    assert summary['red']['hit_severe']=='13' and summary['red']['severe']=='53'
    assert round(100*163545/528237,2)==30.96 and round(100*449/1135,2)==39.56
    print('Unaltered original skill prefixes',len(indexes),'additional historical guide',guide,'verified destinations and HTTPS schemes',len(links))
if __name__=='__main__':audit()
