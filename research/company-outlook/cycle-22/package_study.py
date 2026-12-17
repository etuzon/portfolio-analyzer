"""Assemble a local offline copy of the research, excluding working downloads and unrelated paths."""
from pathlib import Path
import hashlib,csv,zipfile,re
from verify import file_hash,check
S=Path('../../../.agents/skills')
def skills():
 added=[S/'business-economics-and-competition/references/cycle-22-economic-diagnosis.md',S/'buffett-davidi-analysis/references/shareholder-recovery.md',S/'quantitative-research-and-model-validation/references/cycle-22.md']
 orig={}
 for l in Path('guides_before.sha256').read_text().splitlines():
  h,f=l.split('  ');orig[Path(f)]=h
 changes=[]
 with open('skills_after.sha256','w')as dest:
  for p in sorted([*orig,*added]):
   new=file_hash(p);before=orig.get(p)
   print(new,str(p),sep='  ',file=dest)
   if before==new:continue
   data=p.read_bytes()
   n=0 if before==None else next(i for i in range(len(data)-1,0,-1)if data[i-1:i]==b'\n' and hashlib.sha256(data[:i]).hexdigest()==before)
   change=data[n:].decode()
   for link in re.findall(r'\]\(([^)]+)\)',change):
    if link.startswith('https://'):continue
    assert (p.parent/link.split('#')[0]).exists(),(p,link)
   changes.append([p,before,new,'append'if before else'new',n,len(data)-n,change])
 assert len(changes)==14
 with open('skills_changed.csv','w')as f:
  w=csv.writer(f);w.writerow(['path','before','after','operation','prior_bytes','added_bytes','added_text']);w.writerows(changes)
def package():
 check();skills()
 excluded={'cycle-22.zip','manifest.sha256'}
 def selected(p):
  return p.is_file() and not p.is_symlink() and not any(k in p.parts for k in ['.work','__pycache__','.pytest_cache'])and p.name not in excluded and p.suffix!='.pyc'
 files=sorted(p for p in Path('.').rglob('*')if selected(p))
 for p in files:
  if p.suffix=='.md':
   for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
    if link.startswith(('http:','https:','#')):continue
    assert (p.parent/link.split('#')[0].split('?')[0]).exists(),(p,link)
 with open('manifest.sha256','w')as f:
  for p in files:print(file_hash(p),p,sep='  ',file=f)
 with zipfile.ZipFile('cycle-22.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=8)as z:
  for p in files+[Path('manifest.sha256')]:z.write(p,'cycle-22/'+str(p))
 with zipfile.ZipFile('cycle-22.zip')as z:assert z.testzip()==None
 print(len(files),'files and manifest',file_hash('cycle-22.zip'))
if __name__=='__main__':package()
