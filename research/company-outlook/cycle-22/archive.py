"""Index every published research narrative and relevant maintained guide, without opening any retired data."""
from pathlib import Path
import hashlib,csv,re
root=Path('../../..')
names='accounts-manager principal-engineering-triad principal-financial-analyst principal-qa-engineer principal-dev-engineer principal-ux-engineer data-visualization-engineer company-outlook-model company-report-industry-outlook financial-score-validation financial-data-quality quantitative-research-and-model-validation buffett-davidi-analysis fixed-income-and-credit-analysis business-economics-and-competition macro-economic-analysis market-announcements-and-earnings equity-valuation-and-financial-modeling investment-portfolio-analysis'.split()
def record(files,output):
 with open(output+'.sha256','w')as out,open(output+'.csv','w')as index:
  w=csv.writer(index);w.writerow(['path','words','headings','links'])
  for p in sorted(files):
   b=p.read_bytes();s=b.decode()
   print(hashlib.sha256(b).hexdigest(),p,sep='  ',file=out)
   w.writerow([str(p),len(s.split()),' | '.join(re.findall(r'^#+ (.*)$',s,re.M)),s.count('](')])
record([p for i in (19,20,21)for p in Path('../cycle-'+str(i)).rglob('*.md') if '.work'not in p.parts]+[Path('../cycle-13/handoff.md'),Path('../cycle-12/history.md'),Path('../cycle-18/history.md')],'readings')
base=root/'.agents/skills'
record([base/n/'SKILL.md'for n in names]+list((base/'buffett-davidi-analysis/references').glob('*.md'))+[base/'company-report-industry-outlook/references/portfolio-analyzer-formula.md'],'guides_before')
