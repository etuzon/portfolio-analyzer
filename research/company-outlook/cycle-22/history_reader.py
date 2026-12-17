"""Read the published narratives in full, extract paragraph-level research index and rejection trail."""
import csv,hashlib,re
from pathlib import Path
from collections import Counter
units=[]
for p in ('readings','guides_before'):
 for r in csv.DictReader(open(p+'.csv')):
  path=Path(r['path'])
  s=path.read_text()
  assert len(s.split())==int(r['words']),str(path)
  section='';lines=s.splitlines();sent=''
  for j,line in enumerate(lines+['']):
   if line.startswith('#'):section=line.strip('# ')
   if line.strip():sent+=line+' ';continue
   if sent:
    txt=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',sent.strip())
    tags=[k for k,rx in {'clock':'date|cutoff|time|window|filing|clock','validation':'wilson|registration|confidence|paired|accuracy','mechanism':'debt|credit|customer|price|volume|demand|cash|funding|profit|margin','limit':'weak|rejected|reject|missing|unavailable|failed|incompatible|abstain|cannot|loss|unresolved|retire|missed|do not','money':'return|trade|investment|owner|minority|shareholder|dividend|cash|cost','audit':'checked|review|error|defect|correct|verify|independent|raw'}.items() if re.search(rx,txt,re.I)]
    units.append((p,str(path),j,section,','.join(tags),len(txt.split()),hashlib.sha256(sent.encode()).hexdigest(),txt[:150]))
    sent=''
with open('reading_index.csv','w')as f:
 w=csv.writer(f);w.writerow(['class','file','through','section','topic','words','sha256','excerpt']);w.writerows(units)
print(len(units),sum(i[5]for i in units),Counter(t for i in units for t in i[4].split(',')))
