"""Read-only checks for the Cycle 23 discovery bundle. No live journal or forecast access."""
from collections import Counter
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from zipfile import ZipFile

here = Path(__file__).resolve().parent


def table(name):
    with (here/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def digest(b):
    return sha256(b).hexdigest()


def verify(files, manifest):
    checked = set()
    for line in manifest.splitlines():
        fingerprint, key = line.split('  ')
        assert key not in checked and key in files and digest(files[key]) == fingerprint, key
        checked.add(key)
    assert checked == set(files)


def index(rows):
    by_key = {(r['id'], r['year']):r for r in rows}
    assert len(by_key) == len(rows)
    return by_key


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Use normal Python without -O.')
    available = {p.relative_to(here).as_posix():p.read_bytes() for p in here.rglob('*')
                 if p.is_file() and '__pycache__' not in p.parts and p!=here/'manifest.sha256'}
    verify(available, (here/'manifest.sha256').read_text())
    with ZipFile(here/'research.zip') as z:
        assert not z.testzip()
        assert len(z.namelist()) == len(set(z.namelist()))
        assert all(Path(f).name == f and z.read(f) == (here/'agent'/f).read_bytes() for f in z.namelist())
        archive = {n:z.read(n) for n in z.namelist() if n!='manifest.sha256'}
        verify(archive, z.read('manifest.sha256').decode())
    research, review, state, run = (json.loads(archive[k+'.json']) for k in ('research','qa','cycle','run'))
    assert run['cycle'] == state['cycle'] == 23 and state['scope']=='discovery'
    assert state['validation']['eligible']==0 and not state['validation']['arithmetic_pass'] and not state['promotion']
    assert review['verdict']==state['status']
    assert archive['next-prompt.md'].decode()==state['next_prompt']
    assert all(json.loads(archive[k+'.json'])==research[k] for k in ('evidence','comparisons','models'))
    assert len(research['evidence'])==42 and len(research['calculations'])==23
    assert len(set(e['url'].split('#')[0] for e in research['evidence']))==40
    assert {r['role'] for r in run['calls']}=={'research','qa'}
    for call in run['calls']:
        assert call['sha256']==digest(archive[call['role']+'.json'])
        assert call['effort']=='max' and call['model']=='gpt-6.3-astra'
    assert digest(archive['research.json'])=='4c5580317bcfbe3150bc924e6983b5ec58f82bbc9eec62ae0b55df11e890c904'
    t, a = index(table('timing.csv')), index(table('annotation.csv'))
    assert len(t)==665 and len(a)==618 and len(set(t).intersection(a))==547
    assert Counter(r['cell'] for r in t.values())==dict(TP=215,FP=332,FN=47,TN=71)
    assert sum(r['severe']=='1' for r in t.values())==53
    assert sum(r['severe']=='1' and r['pressure']=='1' for r in t.values())==51
    supported = {k:r for k,r in a.items() if r['boundary']}
    assert len(supported)==404 and all(r['label_base_drop']==t[k]['base_fall'] for k,r in supported.items())
    assert sum(r['base']=='0' for r in supported.values())==22
    assert sum(r['label_base_drop']==r['boundary'] for r in supported.values())==233
    assert sum(r['label_base_drop']==r['nine'] for r in supported.values())==295
    tags = [r for r in supported.values() if r['boundary']=='1']
    assert all(r['base']=='1' for r in tags)
    assert (len(tags),sum(int(r['actual']) for r in tags),sum(int(r['severe']) for r in tags))==(62,22,3)
    assert [len(table(f)) for f in ('panels.csv','annotation-summary.csv','overlap.csv','returns.csv',
                                     'annotation-returns.csv','matched.csv')]==[216,28,12,16,16,53]
    latest = [r for r in table('matched.csv') if r['method']=='23']
    assert {r['ref'] for r in latest}=={'pressure','base'}
    assert all(r['n']=='0' and '*' in r['method_en'] and r['accuracy']=='' for r in latest)
    funding = table('funding.csv')
    assert len(funding)==12
    for row in funding:
        reserve = float(row['gross_reserve'])
        assert reserve==758.5
        expected = 2000-reserve+float(row['release'])-float(row['annual_use'])+float(row['assumed_added_tax_cash'])
        assert isclose(expected,float(row['residual']),abs_tol=1e-8)
    for r in table('air-prices.csv'):
        if not r['adj_open']:
            assert not r['net_10bp_pct']
            continue
        assert r['expected_sessions']==r['found_sessions']=='265'
        for bp in [10,50]:
            c = bp/10000
            f = float(r['open'])*float(r['entry_adj_close'])/float(r['entry_close'])
            calc = 100*(float(r['exit_adj_close'])/f*(1-c)/(1+c)-1)
            assert isclose(calc,float(r[f'net_{bp}bp_pct']),abs_tol=1e-8)
    print('Verified',len(available),'files, original roles and hashes, verdict',review['verdict'],
          'and historical counts. No prospective credit.')
