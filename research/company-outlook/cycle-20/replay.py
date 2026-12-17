"""Offline verification in a temporary copy, never overwrite a locked input or result.

Use --raw only where the original public caches are available. Nothing is downloaded.
Without sibling studies, grade the supplied ledger and reproduce the interactive report.
"""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert __debug__ and sys.argv[1:]in ([],['--raw'])
 raw='--raw'in sys.argv
 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
 prior=all((HERE.parent/f'cycle-{y}').is_dir() for y in range(16,20))
 if raw:assert prior and (HERE/'.work/stock.zip').is_file()
 with tempfile.TemporaryDirectory(prefix='.verify-',dir=HERE)as tmp:
  here=Path(tmp)/'cycle-20';here.mkdir()
  for p in HERE.iterdir():
   if p.is_file()and p.suffix in ('.py','.csv','.json','.md','.txt','.sha256','.utc'):shutil.copy2(p,here/p.name)
  (here/'corrections').mkdir()
  for k in ['finance','investors','report']:
   shutil.copytree(HERE/k,here/k,ignore=shutil.ignore_patterns('.*','__pycache__','index.html'))
  def run(cmd,folder=here):
   print('Checking',cmd,flush=True)
   p=subprocess.run([sys.executable,'-B',*cmd.split()],cwd=folder,env=env,stdout=subprocess.PIPE,text=True)
   if p.returncode:print(p.stdout[-1000:]);p.check_returncode()
  def match(f):
   for line in (here/f).read_text().splitlines():
    h,n=line.split('  ',1)
    assert h==digest(here/n),n
  for name in ('protocol','first','freeze','observed','finance/protocol','finance/freeze','investors/selected','investors/action'):
   if '/'in name:
    for line in (here/(name+'.sha256')).read_text().splitlines():
     h,n=line.split('  ',1);assert h==digest(here/Path(name).parent/n),n
   else:match(name+'.sha256')
  if prior:
   for y in range(16,20):(here.parent/f'cycle-{y}').symlink_to(HERE.parent/f'cycle-{y}',target_is_directory=True)
   match('history.sha256');match('extra_sources.sha256')
   if raw:
    (here/'.work').symlink_to(HERE/'.work',target_is_directory=True)
    env['PYTHONPATH']=str(HERE/'.work/lib')
    for s in ['roster.py','br.py train','us.py input','br.py first']:run(s)
   run('issue.py first');match('first.sha256')
   if raw:run('br.py second')
   run('issue.py second');match('freeze.sha256')
   if raw:
    for s in ['br_observe.py','us.py target','regulator_check.py','extract_prices.py','extract_ctxs.py','extract_lthm.py']:run(s)
    match('observed.sha256')
   run('attach.py')
  else:print('No historical siblings. Start from supplied ledger.')
  for s in ['grade.py','market.py','diagnostics.py','make_stories.py']:run(s)
  for s in ['predict.py','check.py','bridges.py','audit.py','make_cards.py']:run(s,here/'finance')
  run('economics.py',here/'investors')
  run('precision.py')
  run('report/build.py')
  files=[p for p in here.rglob('*')if p.is_file()]
  diffs=[str(p.relative_to(here))for p in files if not (HERE/p.relative_to(here)).is_file()or digest(HERE/p.relative_to(here))!=digest(p)]
  if diffs:raise RuntimeError(diffs)
  print('All',len(files),'copied and regenerated files agree. Historical siblings',prior,'Raw source checks',raw)
if __name__=='__main__':main()
