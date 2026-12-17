"""Rebuild in an isolated local directory. No external I/O or changes to any earlier study."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
def run(directory,*args):
    p=subprocess.run(args,cwd=directory,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1'),
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if p.returncode:raise RuntimeError(str(args)+'\n'+p.stdout[-2000:])
    print('PASS',*(a for a in args if a!=sys.executable),flush=True)
def py(where,script,*args):
    run(where,sys.executable,'-B',script+'.py',*args)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    assert __debug__ and HERE.name=='cycle-19'
    with tempfile.TemporaryDirectory(prefix='.verify-',dir=HERE) as root:
        base=Path(root);dst=base/HERE.name
        for i in [16,17,18]:
            k='cycle-'+str(i)
            (base/k).symlink_to(HERE.parent/k,target_is_directory=True)
        shutil.copytree(HERE,dst,ignore=shutil.ignore_patterns('.*','__pycache__','*.zip','evidence.sqlite3'))
        def locks():
            for d,fs in [('',('roster','protocol','freeze')),('finance',('design','freeze')),('qa/challenge',('design','frozen','observations'))]:
                for f in fs:run(dst/d,'sha256sum','--quiet','--check',f+'.sha256')
        locks()
        for s in ['baseline','extend','issue','inspect_notes','attach','score','market','chronology','severe_timing','cases','factors','sensitivities','memory_check','special','stations','decomposition']:
            py(dst,s)
        for s in ['predict','check','audit']:py(dst/'finance',s)
        py(dst/'investors','economics')
        qa=dst/'qa';au=qa/'challenge'
        py(au,'forecast','replay.csv')
        assert (au/'replay.csv').read_bytes()==(au/'predictions.csv').read_bytes()
        (au/'replay.csv').unlink()
        for s in ['grade','robustness']:py(au,s)
        locks()
        py(dst,'report/build')
        py(dst,'database')
        for s in ['reference','us','rates','financial','investment','supplemental','embed','db_audit']:
            py(qa,s)
        files=[p for p in dst.rglob('*') if p.is_file() and p.suffix in ['.csv','.json','.psv','.sqlite3','.html']]
        differences=[str(p.relative_to(dst)) for p in files if not (HERE/p.relative_to(dst)).is_file() or digest(p)!=digest(HERE/p.relative_to(dst))]
        assert not differences,differences
        print('Matched',len(files),'artifacts including HTML and SQLite')
    print('Local replay passed')
if __name__=='__main__':check()
