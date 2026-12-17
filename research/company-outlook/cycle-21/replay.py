"""Offline, disposable replay. Does not overwrite evidence, call the network or run any production code."""
from pathlib import Path
import os,sys,shutil,tempfile,subprocess,hashlib,datetime
HERE=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(manifest):
 for line in (HERE/manifest).read_text().splitlines():
  d,n=line.split('  ',1)
  if digest(HERE/n)!=d:raise ValueError(n)
def run():
 print('Started',datetime.datetime.now(datetime.UTC).isoformat())
 for name in ['readings','protocol','freeze']:verify(name+'.sha256')
 raw='--raw' in sys.argv
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',PYTHONPATH=str(HERE.parent/'cycle-20/.work/lib'))
 (HERE/'.work').mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(dir=HERE/'.work')as work:
  path=Path(work)/'research/company-outlook/cycle-21'
  path.mkdir(parents=True)
  for y in [12,13,16,17,18,19,20]:
   f='cycle-'+str(y)
   (path.parent/f).symlink_to(HERE.parent/f,target_is_directory=True)
  omit=shutil.ignore_patterns('.work','__pycache__','*.zip')
  for p in HERE.iterdir():
   if p.is_file()and p.suffix not in ('.zip','.log'):shutil.copy2(p,path/p.name)
  for n in ('report','investors','finance'):shutil.copytree(HERE/n,path/n,ignore=omit)
  (path/'qa').mkdir()
  shutil.copy2(HERE/'qa/targets.csv',path/'qa/targets.csv')
  (path/'.work').mkdir()
  if raw:
   for x in [t.split()[0]for t in (HERE/'input_sources.txt').read_text().splitlines()]+['markets']:
    (path/'.work'/x).symlink_to(HERE/'.work'/x)
  files=[]
  def step(name,outputs,*args):
   program=path/(name+'.py')
   out=[program.parent/f for f in outputs.split()]
   for p in out:p.unlink(missing_ok=True)
   proc=subprocess.run([sys.executable,'-B',program.name,*args],cwd=program.parent,env=env,text=True,stdout=subprocess.PIPE)
   if proc.returncode:print(proc.stdout);proc.check_returncode()
   for p in out:
    n=p.relative_to(path)
    if digest(p)!=digest(HERE/n):raise ValueError('Replay differs in '+str(n))
    files.append(n)
   print('Identical',name,len(out),flush=True)
  if raw:step('inputs','screen.csv roster.csv br_new_input.csv')
  step('predict','predictions.csv')
  step('observe','ledger.csv')
  step('evaluate','summary.csv pairs.csv common.csv slices.csv growth.csv quality.csv duplicates.csv attrition.csv transition.csv omit.csv secondary.csv')
  step('finance/panel','context.csv','--merge')
  step('finance/review','checks.csv scenarios.json')
  step('investors/economics','operations.csv cash.csv returns.csv bridges.csv')
  if raw:step('prices','quotes.csv factors.csv sessions.csv')
  step('invest','returns.csv payoffs.csv')
  step('diagnose','errors.csv exposure.csv rivals.csv evidence.csv')
  step('mechanisms','economic_counts.csv economic_pairs.csv omission_ranges.csv')
  step('casework','studies.json')
  step('build','report/index.html')
  print('Byte-identical artifacts',len(files))
  print('Finished',datetime.datetime.now(datetime.UTC).isoformat())
if __name__=='__main__':run()
