"""Scope review requested by QA. Apply the printed correction to every dependent growth field."""
from calls import *
sys.path.append(str(ROOT.parent/'cycle-17'))
from predict import basic,estimate,minus,pair,diff,drop

class Printed:
    def __init__(self):
        totals={key(r):r for r in read('../cycle-17/printed_sources.csv')}
        self.issuers={k[0] for k in totals}
        self.book={}
        self.log=[]
        for side in ['inputs','later']:
            extra={(*key(r),r['acc']):r for r in read('../cycle-17/'+side+'_facts.csv') if r['cik'] in self.issuers}
            for a in read('../cycle-16/'+side+'.csv'):
                k=key(a)
                if k[0] not in self.issuers or (*k,a['acc']) not in extra:continue
                r=a|extra[*k,a['acc']]
                if k in totals:
                    p=totals[k]
                    assert p['acc']==a['acc'] and p['url']==a['url']
                    for pre in ['','prev_','ytd_','prev_ytd_']:
                        # Annual/first quarter YTD equal the single statement period.
                        t=p[pre+'sales_thousands'] or p[pre.replace('ytd_','')+'sales_thousands']
                        field=pre+'sales'
                        if r[field] not in ['','conflict']:r[field]=str(int(t)*1000)
                else:
                    for pre in ['','prev_','ytd_','prev_ytd_']:
                        assert r[pre+'sales'] in ['','conflict'] or r[pre+'tags']=='Revenues'
                assert not a['problem'] and (k not in self.book or self.book[k]==r)
                self.book[k]=r
    def apply(self,r):
        c,y,h=r['cik'],int(r['year']),r['horizon']
        assert c in self.issuers
        q,p,a,b=[self.book.get((c,t,z)) for t,z in [('Q3',y),('Q3',y-1),('FY',y-1),('FY',y-2)]]
        n=self.book.get((c,'Q1' if h=='q1' else 'FY',y+{'q1':1,'current':0,'future':1,'long':2}[h]))
        def revise(column,result):
            if D(str(result))!=D(r[column]):
                self.log.append(dict(cik=c,year=y,horizon=h,column=column,old=r[column],applied=result,source=q['url'],outcome=r['outcome']))
            r[column]=str(result)
        # Preserve the original missingness and the rules for compatible concepts.
        for k in ['sales','opmargin','netmargin']:
            for suffix,t in [('out',n),('q3',q),('annual',a),('trend',None)]:
                col=k+'_'+suffix
                if not r[col]:continue
                revise(col,estimate(h,k,q,p,a,b) if suffix=='trend' else basic(t,'',k))
        if r['actual']!='':assert abs(D(r['opmargin_out'])-D(r['delta']))<D('1e-12')
        if r['q4']:
            assert h=='current'
            assert pair(n,'prev_','op')==pair(a,'','op')
            assert pair(q,'prev_ytd_','op')==pair(p,'ytd_','op')
            revise('q4',drop(diff('opmargin',minus(pair(n,'','op'),pair(q,'ytd_','op')),minus(pair(a,'','op'),pair(p,'ytd_','op')))))
