"""Scale of selected later write-downs relative to the original sign and margin conditions.
Neither a change to the realized outcome nor a claim of normalized earnings.
"""
from panel import read,save,D
test=[
('36_late','Goodwill and other indefinite-lived assets','0','92.311'),
('37_late','Asset impairments','202','17709'),
('38_late','Long-lived assets only, excluding inventory','3.939','65.887'),
('39_late','Separate comparison only: VectivBio acquired research','0','1095.449'),
('40_late','Long-lived assets only, excluding business disposal','1.237','27.006'),
('41_late','QxH goodwill and tradenames','326','1480'),
('42_late','EVERFI impairment component of disposal only','0','390.204'),
('43_late','Same QxH amount in parent','326','1480'),
('44_late','Asset group held for sale','0','5.511'),
('45_late','Impairment and other charges combined','96.689','399.513'),
('35_outcome','Separate comparison only: unabsorbed costs, approx','12','111'),
('47_late','Goodwill and long-lived assets','0','727'),
('48_late','Distribution goodwill','0','785')]
def run():
    sources={r['identifier']:r for r in read('sources.csv')}
    cases={r['next_url']:r for r in read('later.csv') if r['serious']=='1' and r['warn']=='1'}
    out=[]
    for code,scope,adjust0,adjust1 in test:
        source=sources[code]
        r=cases[source['url']]
        assert r['id']==source['id'] and source['filed']==r['next_date'] and source['known']=='0'
        s0,o0,s,o=[D(r[t])/1000000 for t in ['next_previous_sales','next_previous_profit','next_sales','next_profit']]
        add0=o0+D(adjust0);add=o+D(adjust1)
        b=(add0/s0-D('.005'))*s
        d=100*(add/s-add0/s0)
        out.append(dict(issuer=r['issuer'],original_warning=r['year'],next_cut=r['next_cut'],later_filing=r['next_date'],later_url=source['url'],lines=source['lines'],scope=scope,impairment=int(not scope.startswith('Separate')),recast=r['recast'],prior_sales=s0,prior_oi=o0,later_sales=s,later_oi=o,prior_add=adjust0,later_add=adjust1,prior_oi_plus=add0,later_oi_plus=add,mechanical_margin_change_pp=round(d,6),gap=round(add-b,6),positive=int(add>0),clears=int(add>=b)))
    assert len(cases)==len(out)==13
    save('charges.csv',out)
    for r in out:print(r['issuer'],r['later_oi_plus'],r['mechanical_margin_change_pp'],r['gap'])
    for ex in ([],['QVC INC'],['QVC INC','QUEST RESOURCE HOLDING CORP']):
        a=[r for r in out if r['impairment'] and r['issuer'] not in ex]
        print(ex,len(a),sum(r['positive'] for r in a),sum(r['clears'] for r in a))
if __name__=='__main__':run()
