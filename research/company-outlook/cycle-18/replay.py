"""Check locks then replay into an isolated sibling of the research folder."""
from pathlib import Path
import argparse, csv, hashlib, os, subprocess, sys, tempfile, shutil
here=Path(__file__).resolve().parent
assert __debug__
def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',action='store_true',help='also re-extract the exposed public SEC snapshots')
    args=parser.parse_args()
    env=os.environ|{'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'1'}
    for k in ('OUT17','REPLAY16'):env.pop(k,None)
    def check(file):
        for line in file.read_text().splitlines():
            h,f=line.split('  ',1)
            assert hashlib.sha256((file.parent/f).read_bytes()).hexdigest()==h,f
    for f in ('protocol.sha256','freeze.sha256','builders.sha256','market.sha256','finance/method.sha256','qa/before.sha256'):
        check(here/f)
    with tempfile.TemporaryDirectory(dir=here.parent,prefix='.cycle18-replay-') as directory:
        work=Path(directory)
        shutil.copytree(here,work,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.zip'))
        def step(name,*args,folder=''):
            print('Checking',name,*args,flush=True)
            subprocess.run([sys.executable,'-B',name,*args],cwd=work/folder,env=env,check=True)
        step('audit_history.py')
        step('review_history.py')
        if args.archive:step('extract.py','inputs')
        step('calls.py')
        check(work/'freeze.sha256')
        if args.archive:step('extract.py','later')
        for name in ['study','quality_checks','sensitivity','builders','project','diagnostics','market']:step(name+'.py')
        for name in ['resets','bridges','cancellations','audit']:step(name+'.py',folder='finance')
        for name in ['grade','growth_check','exceptions']:step(name+'.py',folder='qa')
        for name in ['stories','present','database','report/export','report/check_export']:step(name+'.py')
        if args.archive:step('archive_check.py',folder='qa')
        for name in ['audit','aggregate','independent','interpretation','market_check','release_check','report_audit']:
            step(name+'.py',folder='qa')
        # SQLite storage layouts can vary. release_check compares its tables, cells and views.
        paths=list(here.glob('**/*.csv'))+[here/f for f in ['stories.json','factors.json','report/data.js','report/complete.html']]
        for f in paths:
            assert (work/f.relative_to(here)).read_bytes()==f.read_bytes(),f
        print('All replay steps passed, identical files checked:',len(paths))
if __name__=='__main__':run()
