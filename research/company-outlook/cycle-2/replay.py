"""Reproduce cycle 2 locally. No network calls or user application data."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def verify():
    for line in (HERE / 'checksums.sha256').read_text().splitlines():
        expected, path = line.split('  ')
        if sha256((HERE / path).read_bytes()).hexdigest() != expected:
            raise ValueError(f'changed cycle 2 file: {path}')


def execute(script, *args):
    print('Checking', script, *args, flush=True)
    run([sys.executable, str(HERE / script), *args], cwd=ROOT, check=True)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--source-check', action='store_true', help='also verify the local public source archives')
    opts = parser.parse_args()
    verify()
    for group in ('early', 'final'):
        if opts.source_check:
            execute('evidence.py', group, 'baseline')
        execute('forecast.py', group)
        if opts.source_check:
            execute('evidence.py', group, 'actual')
        execute('evaluate.py', group)
        execute('metrics.py', group)
    if opts.source_check:
        execute('evidence.py', 'forward', 'baseline')
    execute('forward.py')
    execute('interest.py')
    execute('diagnostics.py')
    execute('paired.py')
    execute('simulate.py', 'freeze')
    execute('simulate.py', 'check')
    execute('check_followup.py')
    execute('finance_check.py')
    execute('events/pilot.py')
    if opts.source_check:
        execute('audit_filings.py')
        execute('events/check_flags.py')
        execute('followup.py')
        execute('qa_check.py')
    verify()
    print('All checked cycle 2 outputs matched.')
