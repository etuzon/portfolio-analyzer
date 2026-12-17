"""Adversarial panel and source checks. Writes QA records only."""
from audit import *
import statistics
def material(name,rows):
    issued=[r for r in rows if r['actual']]
    assert issued
    out=dict(removed=name,issued=len(rows),graded=len(issued),unresolved_changes=sum(r['q3own']!=r['stream'] and not bool(r['actual']) for r in rows))
    def stats(r,k):
        return dict(correct=int(r[k]==r['actual']),caught=int(r[k]==r['actual']=='1'),
            severe_caught=int(r['severe']==r[k]=='1'),false_alarm=int(r['actual']=='0' and r[k]=='1'))
    for k in ['stream','q3own']:
        c=Counter()
        for r in issued:c.update(stats(r,k))
        out.update({k+'_'+a:b for a,b in c.items()})
    out['net']=out['stream_correct']-out['q3own_correct']
    out['paired_delta_pp']=round(100*out['net']/len(issued),6)
    return out

def main():
    x=[r for r in load('ledger') if r['horizon']=='future' and all(r[k] for k in 'stream q3own early nineown annual v6 v7 frequency'.split())]
    sensitivity=[material('none',x)]
    for axis in ['year','cluster','cik']:
        variants=[]
        for v in sorted({r[axis] for r in x if r['actual']}):
            variants.append(material(axis+' '+v,[r for r in x if r[axis]!=v]))
        sensitivity.extend(variants)
        print('PAIRED NET WITHOUT ONE',axis,len(variants),min(r['net'] for r in variants),max(r['net'] for r in variants))
    check(sensitivity[0],stream_correct=41,q3own_correct=38,net=3,stream_severe_caught=3,q3own_severe_caught=7,unresolved_changes=0)
    assert not any(s['unresolved_changes'] for s in sensitivity)
    with (HERE/'omissions.csv').open('w') as fh:
        w=csv.DictWriter(fh,fieldnames=sensitivity[0],lineterminator='\n')
        w.writeheader()
        w.writerows(sensitivity)
    inputs={v['url']:v for v in load('inputs')}
    outputs={v['url']:v for v in load('later')}
    sources={v['url']:v for v in load('finance/sources')}
    fixed={v['url']:v for k in ['builders_inputs','builders_outcomes','finance/cancels','project'] for v in load(k)}
    def amounts(row,cols):
        return [D(row[k]) for k in cols.split()]
    originals=load('originals',HERE)
    assert len(index(originals,'url'))==60
    for row in originals:
        tag=row['evidence']
        url=row['url']
        v=[D(i) for i in row['values'].split()]
        y=row['period']
        if tag=='Israel':
            assert y==sources[url]['id']
            r=index(load('finance/'+('quarters' if y[-1]=='Q' else 'annual')),'id')[y,]
            if y=='ICL2024Q':r=index(load('finance/annual'),'id')['ICL2024F',]
            calc=amounts(r,dict(ZIM2022Q='unitsQ units9 priceQ price9 revenueQ revenue9 opQ op9',
                  ICL2022Q='unitsQ units9 priceQ price9 potash_external9 revenueQ revenue9 opQ op9',
                  ZIM2023F='revenue revenuePrior op opPrior cfo', ICL2023F='revenue revenuePrior op opPrior cfo',
                  ICL2024Q='cfoPrior',ICL2024F='op opPrior cfo cfoPrior')[y])
        elif tag=='MYR':
            if y=='2019':
                first=load('project')[0]
                assert first['prev_url']==url
                calc=amounts(first,'prior_september')
            else:calc=amounts(fixed[url],'claims op_revision_q3 op_revision_9m')
        elif tag=='Builders':
            r=fixed[url]
            if 'gross_q3_pct' in r:calc=amounts(r,'gross_q3_pct prev_gross_q3_pct')
            elif 'fy' in r:calc=amounts(r,'sales prev_sales cost prev_cost units prev_units')
            else:calc=amounts(r,'sales prev_sales orders prev_orders backlog prev_backlog dollars prev_dollars')
        elif tag=='FY originals':
            r=outputs[url]
            assert r['period']=='FY' and y==r['year']
            calc=amounts(r,'sales prev_sales op prev_op')
            scale=v.pop()
            calc=[n/scale for n in calc]
        else:
            assert tag=='Q3 notes'
            r=inputs[url]
            assert y==r['year']
            calc=amounts(r,'convert prev_convert')
            assert row['scope'].split()[0]==index(load('notes'),'url')[url,]['scope']
        assert v==calc,(v,calc,url)
    print(len(originals),'distinct public original anchors compared')
if __name__=='__main__':main()
