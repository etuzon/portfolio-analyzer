"""Additional six distinct bases following the first 8,820-case count assertion."""
from checkpoint12 import D,write,read
import oracle12
import itertools
def ext():
    # Do not reissue the original grid or alter its expected values.
    for i,(regime,prior,g,m,fault) in enumerate(itertools.product(['normal','adverse','extreme'],[100,250000,999900,1000100,25000000,10000000000000],[-99,-10,-1,0,1,10,500],[-2000,0,45,50,55,100,2000],oracle12.EVENTS),8821):
        s=prior*(100+g)//100
        net=s*m//1000
        ocf=net+{'normal':s//20,'adverse':-s//5,'extreme':-s*2}[regime]
        capex=-max(1,s//20) if fault=='capex' else s//20
        due={'normal':0,'adverse':s,'extreme':s*10}[regime]
        minority=s//10 if fault=='scope' else 0
        pref=s//10 if fault=='preferred' else 0
        group=net+minority+pref
        prev=0 if fault=='zero_prior' else prior
        def call(n):
            if 100*s>101*prev and 200*n>11*s:return 'positive'
            if 100*s<99*prev and 200*n<9*s:return 'negative'
            return 'neutral'
        status={'clean':'limited','scope':'limited','preferred':'limited','event':'event','unrelated':'peers','affiliates':'peers','contradiction':'reduced','liquidity':'insufficient','missing':'insufficient','zero_prior':'insufficient'}.get(fault,'accounting')
        allowed=status in ('limited','reduced')
        yield dict(case=i,regime=regime,fault=fault,sales=s,prior=prev,parent=net,group=group,nci=minority,preferred=pref,ocf=ocf,capex=capex,
            cash=s//10,due='' if fault=='liquidity' else due,expected_status=status,expected=call(net) if allowed else '',alternative=call(group) if allowed else '',
            expected_cash_gap='' if fault=='liquidity' else int(due>s//10),expected_fcf=ocf-capex if capex>=0 else '',thin=int(0<prev<1000000 or s<1000000))
if __name__=='__main__':write(D/'extra_controls.csv',list(ext()))
