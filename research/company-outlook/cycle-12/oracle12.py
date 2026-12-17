"""Exact controls. Peers have 0% growth, 5% net margin, independent USD statements."""
import itertools
from checkpoint12 import D,write
EVENTS=['clean','scope','preferred','missing','reclass','sign','scale','unit','period','segment','issuer','duplicate','event','unrelated','affiliates','contradiction','zero_prior','fx','capex','liquidity']
def rows():
    for i,(regime,prior,g,m,fault) in enumerate(itertools.product(['normal','adverse','extreme'],[10000,1000000,1000000000],[ -99,-10,-1,0,1,10,500],[ -2000,0,45,50,55,100,2000],EVENTS)):
        # m measured in tenths of a percentage point, g in whole percent.
        s=prior*(100+g)//100
        net=s*m//1000
        ocf=net+{'normal':s//20,'adverse':-s//5,'extreme':-s*2}[regime]
        capex=s//20
        if fault=='capex':capex=-capex
        due={'normal':0,'adverse':s,'extreme':s*10}[regime]
        group=net+s//10 if fault in ['scope','preferred'] else net
        minority=s//10 if fault=='scope' else 0
        pref=s//10 if fault=='preferred' else 0
        prev=0 if fault=='zero_prior' else prior
        def call(n):
            if (s-prev)*100>prev and n*1000>55*s:return 'positive'
            if (s-prev)*100 < -prev and n*1000<45*s:return 'negative'
            return 'neutral'
        status={
            'clean':'limited','scope':'limited','preferred':'limited','event':'event','unrelated':'peers','affiliates':'peers','contradiction':'reduced','capex':'accounting','liquidity':'insufficient',
            'missing':'insufficient','zero_prior':'insufficient','fx':'accounting'}.get(fault,'accounting')
        sign=call(net) if status in ('limited','reduced') else ''
        yield dict(case=i+1,regime=regime,fault=fault,sales=s,prior=prev,parent=net,group=group,nci=minority,preferred=pref,ocf=ocf,capex=capex,
            cash=s//10,due='' if fault=='liquidity' else due,expected_status=status,
            expected=sign,alternative=call(group) if sign else '',expected_cash_gap='' if fault=='liquidity' else int(due>s//10),
            expected_fcf=ocf-capex if capex>=0 else '',thin=int(0<prev<1000000 or s<1000000))
if __name__=='__main__':write(D/'controls.csv',list(rows()))
