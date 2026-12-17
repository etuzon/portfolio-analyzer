"""Read-only replay of Cycle 17 calculations in a temporary directory."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from extra import D, ROOT, verify
from predict import basic, drop, estimate, optional


def contracts():
    # Exact integer truth for a deterministic threshold grid including losses and ties.
    tests = 0
    for prior in range(-450, 451, 3):
        for diff in (-100, -6, -5, -4, 0, 4, 5, 6):
            x = dict(problem='',tags='sales',prev_tags='sales',op=str(prior+diff),
                     prev_op=str(prior),sales='1000',prev_sales='1000')
            assert drop(basic(x,'','opmargin')) == int(diff < -5)
            tests += 1
    assert drop(D('-0.5000000001'))==0 and drop(D('-0.5000000002'))==1
    for key, val in [('sales','0'),('prev_sales','-1'),('prev_tags','other'),
                     ('op','conflict'),('op','NaN'),('op',''),('problem','late')]:
        assert optional(lambda: basic(x | {key:val},'','opmargin'))==''
    def filing(oi,sales,prior,base,prefix=''):
        r=dict(problem='')
        for p,v,s in [('',oi,sales),('prev_',prior,base)]:
            r.update({p+prefix+k:str(x) for k,x in [('op',v),('sales',s),('tags','s')]})
        return r
    a=filing(10,100,10,100)
    b=filing(10,100,9,100)
    q=filing(7,75,8,75,'ytd_')
    old=filing(8,75,8,75,'ytd_')
    def f(q=q,old=old,a=a,b=b):
        return estimate('future','opmargin',q,old,a,b)
    assert f()==-1
    assert optional(lambda:f(q=q|{'prev_ytd_op':'9'}))==''
    assert optional(lambda:f(a=a|{'prev_op':'9'}))==''
    assert optional(lambda:f(a=a|{'sales':'75'}))==''
    assert optional(lambda:estimate('current','eps',q,old,a,b))==''
    print(tests, 'threshold cases and domain, recast, residual and EPS checks passed',flush=True)


def run(archives):
    for x in ['protocol','predictions','diagnostics','guide','transfer','business','dependencies']:
        verify(x+'.sha256')
    contracts()
    with tempfile.TemporaryDirectory(prefix='outlook-17-') as d:
        env=dict(os.environ, OUT17=d, PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1')
        folder=Path(d)
        def call(*args):
            subprocess.run([sys.executable,'-B',*args],cwd=ROOT,env=env,check=True)
        def match(path):
            if (folder/path).read_bytes()!=(ROOT/path).read_bytes():
                raise ValueError('Replay differs for '+path)
        def obtain(phase):
            if archives:
                call('extra.py',phase)
            for suffix in ['facts','events']:
                file=f'{phase}_{suffix}.csv'
                if not archives:
                    shutil.copyfile(ROOT/file,folder/file)
                match(file)
        obtain('inputs')
        call('predict.py')
        match('predictions.csv')
        obtain('later')
        for script in ['study','challenges','guidance','transfer','business','controls','scope']:
            call(script+'.py')
        reference={p.name for p in ROOT.glob('*.csv')}-{'backlog_notes.csv','guide_transfer.csv','guidance.csv','printed.csv'}
        assert reference=={p.name for p in folder.glob('*.csv')}
        for file in sorted(reference):
            match(file)
        print(len(reference),'CSVs identical, including',4 if archives else 0,'re-extracted CSVs')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives',action='store_true',help='Also re-extract exposed facts and events from archived SEC submissions and Companyfacts.')
    run(parser.parse_args().archives)
