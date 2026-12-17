"""Verify numeric statements in the published guide on their stated supports."""
from economic_audit import read,group
from common import *
from collections import defaultdict
import re

def tables():
    s=(STUDY/'README.md').read_text()
    summary=group('summary',lambda r:(r['sample'],r['method']))
    names='Combined|Earlier reminder|Diverging peers|Unanimous peers|Pressure reminder|Divergence + pressure|Quality + growth veto|Initial red|Red or Q1 escalation|Clear after Q1 recovery'.split('|')
    methods=dict(zip(names,'base memory split breadth pressure exchange joint red staged release'.split()))
    fields='correct tp fp fn hit_severe accuracy balanced recall precision fpr all_reviews'.split()
    hist=group('economic_counts',lambda r:(r['measure'],r['status']))
    clues={'Q3 sales growth':'q3_sales','Q3 margin change':'q3_pp','Nine-month margin change':'nine_pp','Peer sales growth':'peer_sales','Nine-month cash after equipment / sales':'after_margin'}
    n,v=0,0
    for l in s.splitlines():
        if not l.startswith('| '):continue
        cols=[c.strip() for c in l[1:-1].split('|')]
        if cols[0] in ('BR','US'):
            r=summary[cols[0],methods[cols[1]]]
            for f,value in zip(fields,cols[2:],strict=True):
                assert abs(numeric(r[f])-numeric(value))<=Fraction(1,20),(cols[:2],f,value,r[f])
                n+=1
        elif cols[0] in clues:
            r=hist[clues[cols[0]],'fp']
            for f,value in zip('higher lower tied matched median_gap'.split(),cols[1:],strict=True):
                assert abs(numeric(r[f])-numeric(value.replace('−','-')))<=Fraction(1,200),(cols[:2],f)
                v+=1
    assert (n,v)==(220,25)
    print('Executive tables',n,'performance cells and',v,'diagnostic cells')
    def test(r,t):
        for field,exp in t.items():
            assert abs(numeric(r[field])-numeric(str(exp)))<=Fraction(1,200),(field,exp,r[field])
    test(summary['US','base'],dict(lead=441,first_n=196,first_days=148,timed_complete=121,n=665,issued=749,attempts=781))
    test(summary['BR','base'],dict(n=95,issued=127,attempts=292))
    test(summary['US','split'],dict(delta=.15,delta_lo=-1.84,delta_hi=2.31,adj_lo=-2.62,adj_hi=3.13,worst=-.40,best=.67,unknown_switches=4))
    test(summary['BR','split'],dict(worst=-.79,best=2.36,unknown_switches=2))
    test(summary['US','wrate'],dict(n=45,added=3,removed=12,gained=5,lost=5))
    test(summary['US','market'],dict(tp=179,severe_lost=8))
    test(summary['BR','market'],dict(tp=36,hit_severe=5,fp=41))
    test(summary['US','tree'],dict(miss_severe=31,severe=53))
    flags=group('pairs',lambda r:(r['sample'],r['method'],r['ref']))
    test(flags['US','pressure','memory'],dict(removed=31,lost=15,severe_lost=0))
    test(flags['US','logit','industry'],dict(n=665,correct=334,ref_correct=331,hit_severe=28,ref_hit_severe=24))
    test(flags['BR','logit','industry'],dict(n=112,correct=68,ref_correct=67,hit_severe=6,ref_hit_severe=6))
    leave=[r for r in read('omission_ranges') if r['method']=='split']
    assert len(leave)==7 and all(r['n']==r['losses'] for r in leave)
    assert all(numeric(r['low'])<0<numeric(r['high']) for r in leave if r['sample']=='US')
    years={(r['method'],r['level']):r for r in read('slices') if r['axis']=='year' and r['sample']=='US'}
    assert all(int(years['split',str(y)]['tp'])<int(years['split',str(y)]['ref_tp']) for y in range(2020,2025))
    test(years['wrate','2021'],dict(tp=0,ref_tp=2))
    test(years['wrate','2022'],dict(tp=2,ref_tp=3))
    errors=list(read('errors'))
    assert sum(bool(r['price_cut']) and bool(r['cost_shock']) for r in errors)==239
    assert sum(bool(r['volume_proxy']) for r in errors)==114
    large=[r for r in errors if r['volume_proxy'] and numeric(r['volume_proxy'])>100]
    assert len(large)==1 and 'NACCO' in large[0]['name'] and large[0]['year']=='2021'
    assert sum(r['status']=='fp' and bool(r['opposites']) for r in errors)==212
    for color,n,events,severe in [('G',149,58,5),('Y',352,146,35),('R',164,58,13)]:
        a=[r for r in read('ledger') if r['sample']=='US' and r['color']==color and r['actual']]
        assert (len(a),sum(int(r['actual']) for r in a),sum(int(r['severe']) for r in a))==(n,events,severe)
    quality=group('quality',lambda r:(r['method'],r['ref']))
    test(quality['op_check','op_last'],dict(n=506,correct=392,ref_correct=387,accuracy=77.47,wilson=73.63,delta_lo=-5.04,delta_hi=6.53))
    test(quality['op_check','op_persistent'],dict(n=471,tp=68,ref_tp=85))
    test(quality['fcf_check','fcf_last'],dict(n=435,correct=319,ref_correct=327))
    test(quality['cross','op_last'],dict(n=433,correct=287,ref_correct=332))
    growth=defaultdict(dict)
    for g in read('growth'):
        if g['panel']=='financial':growth[g['sample'],g['metric']][g['method']]=g
    assert sum(min(a,key=lambda x:numeric(a[x]['mae']))=='flat' for a in growth.values())==9
    test(growth['US','sales']['q3'],dict(mae=31.91,direction=67.45))
    test(growth['US','sales']['shared'],dict(n=682,mae=19.327))
    test(growth['BR','sales']['shared'],dict(n=73,mae=28.761))
    prices={(r['group'],r['mode']):r for r in read('payoffs') if not r['omit']}
    test(prices['fp','all'],dict(n=263,net=17.57,median=9.88,missed=70.54,saved=24.33,wins=147,losses=116))
    test(prices['tp','all'],dict(n=166,net=-12.96))
    test(prices['loss','all'],dict(n=42,wins=4))
    test(prices['alerts','all'],dict(n=446,attempts=584,net=4.93,median=-3.33))
    test(prices['up','all'],dict(wait_n=65,paired_entry=-4.77,later=6.01))
    test(prices['down','all'],dict(wait_n=158,paired_entry=16.89,later=7.25))
    test(prices['split_drop','all'],dict(n=29,net=-7.52))
    test(prices['split_drop','overlap'],dict(n=11,net=1.71))
    print('Guide comparisons, bounds, sector and year omissions, costs and unknowns verified')
def links():
    from urllib.parse import urlparse,unquote
    docs=[STUDY/'README.md',STUDY/'finance/README.md',STUDY/'investors/README.md',HERE/'README.md']
    for x in ['history.md','reproduction.md']:
        if (STUDY/x).is_file():docs.append(STUDY/x)
    checked=0
    for f in docs:
        for dst in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if urlparse(dst).scheme or dst.startswith('#'):continue
            file=f.parent/unquote(urlparse(dst).path)
            assert file.is_file() or (file/'README.md').is_file(),(f,dst)
            checked+=1
    print(len(docs),'guides checked for',checked,'relative paths')
if __name__=='__main__':tables();links()
