"""Audit written counts, links, custody and objective against the delivered study files."""
import os,sys,re,subprocess
from decimal import Decimal as D
from statistics import median
from baseline import *

HERE=Path(__file__).resolve().parent
def tables(doc):
    for line in Path(doc).read_text().splitlines():
        if line.startswith('|'):
            yield [v.strip().replace('−','-') for v in line.split('|')[1:-1]]
def verify():
    os.chdir(HERE)
    assert __debug__
    for p in (Path('README.md'),Path('methods.md'),Path('investigations.md'),Path('history.md'),Path('reproduction.md'),Path('qa/README.md'),Path('qa/challenge/README.md'),Path('finance/review.md'),Path('finance/israel.md'),Path('investors/README.md'),Path('report/README.md')):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if ':' in link or link.startswith('#'):continue
            v=link.split('#')[0].split('?')[0]
            if v:assert (p.parent/v).is_file(),(p,link)
    q={r['method']:r for r in read('pairs.csv') if r['horizon']=='future' and r['reference']=='q3own'}
    n=0
    for row in tables('methods.md'):
        k=row[0]
        if k not in q:continue
        r=q[k]
        assert list(map(int,row[2:5]))==[int(r['n']),int(r['gained'])-int(r['lost']),int(r['added'])-int(r['removed'])],k
        n+=1
    assert n==25
    extra={r['factor']:r for r in read('memory.csv') if r['mode']=='silent' and r['reference']=='either'}
    seq='wrate crate wrtyrate arload absorption salesdown sectorcall origQ1 priorQ3 v7 early stream nineown annual'.split()
    i=0
    for row in tables('README.md'):
        if len(row)==7 and row[1].isdigit() and 'vs' not in row[3]:
            r=extra[seq[i]];i+=1
            assert list(map(int,row[1:5]))==[int(r[f]) for f in ['n','tp','severe_gained','fp']],row
            assert abs(float(row[5])-(int(r['tp'])+int(r['fp']))/int(r['tp']))<=.0051
            assert abs(float(row[6])-int(r['fp'])/int(r['tp']))<=.0051
    assert i==len(seq)
    # Matched replacements and exact changes in each direction.
    names=iter(['wrate','crate','wrtyrate','v6','v7','early','stream'])
    for row in tables('README.md'):
        if len(row)!=7 or ' vs ' not in row[3] or not row[1].isdigit():continue
        s=q[next(names)]
        assert [int(t) for col in row[1:] for t in col.replace(' vs ',' / ').split(' / ')]==[
            int(s[k]) for k in 'issued n correct ref_correct gained lost added removed severe_gained severe_lost'.split()],row
    assert next(names,None) is None
    # Rounded issuer organic rates transcribed from the four MD&A links in methods.md.
    growth={v['year']:v for v in read('growth.csv') if v['metric']=='sales' and v['cik']=='0001175454' and v['horizon']=='future'}
    for y,organic,annual,organic_error,reported_error in [('2023',10,8,2,'2.95'),('2024',6,10,-4,'-7.93')]:
        assert organic-annual==organic_error
        assert round(D(growth[y]['q3'])-D(growth[y]['out']),2)==D(reported_error)
    sw=read('revisit.csv');assert len(sw)==69
    assert all(not r['check'].startswith('Concordant') for r in sw if r['actual']=='1' or r['stream']=='1' or r['q3own']!=r['stream'] or r['v6']!=r['stream'])
    notes=read('credit_cases.csv')
    assert len({key(r) for r in notes})==46 and all(r['comment'] for r in notes)
    assert len(read('loss_cases.csv'))==53
    severe=read('causes.csv')
    assert len(severe)==13 and all(r['exhibit'] and r['release'] for r in severe)
    assert [median(int(r[k]) for r in severe) for k in ['days','decision_days','annual_days']]==[272,232,488]
    assert sum(r['earlier']=='True' for r in severe)==9
    assert sum(r['positive_ex']=='1' for r in read('loss_cases.csv'))==6
    assert sum(r['event_ex']=='1' for r in read('loss_cases.csv'))==6
    orig=[r for r in read('../cycle-18/readings.csv') if r['document'] in ('../README.md','../cycle-'+r['cycle']+'/README.md')]
    assert len(orig)==17 and all(sha(r['document'])==r['sha256'] for r in orig)
    assert all(sha(v)==h for h,v in (l.split('  ') for l in Path('freeze.sha256').read_text().splitlines()))
    for l in Path('before.sha256').read_text().splitlines():
        h,v=l.split('  ')
        assert sha(HERE.parents[2]/v)==h,v
    linked=HERE.parents[2]/'.agents/skills'
    for name in 'buffett-davidi-analysis business-economics-and-competition company-report-industry-outlook equity-valuation-and-financial-modeling financial-data-quality fixed-income-and-credit-analysis principal-financial-analyst quantitative-research-and-model-validation company-outlook-model market-announcements-and-earnings'.split():
        p=linked/name/'SKILL.md'
        links=re.findall(r'\]\(([^)]*references/collections.md)\)',p.read_text())
        assert len(links)==1 and (p.parent/links[0]).is_file(),name
    subprocess.run([sys.executable,'-B','qa/db_audit.py'],check=True)
    print('Delivery checks passed. Links, factor tables, all case counts, earlier summaries, freeze and worktree guards match.')
if __name__=='__main__': verify()
