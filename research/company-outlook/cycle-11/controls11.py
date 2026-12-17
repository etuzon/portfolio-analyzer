"""Exact integer oracle, before any forecast code. Each peer is flat with 5% net margin."""
import csv,itertools
from fractions import Fraction as F
def rows():
    for i,(s0,g,m,nci,event,leverage) in enumerate(itertools.product([100,10**9,10**13],[-99,-2,-1,0,1,2,10000],[-500,4,4.5,5,5.5,6,150],[-25,0,25,None],[0,5,6],[0,99]),1):
        s1=s0*(100+g)//100
        income=F(m)*s1/100
        group=income+F(nci*s1,100) if nci!=None else None
        def call(x):
            if (s1-s0)*100>s0 and x*200>11*s1:return 'positive'
            if (s1-s0)*100< -s0 and x*200<9*s1:return 'negative'
            return 'neutral'
        yield dict(id=i,prior=s0,current=s1,owner=float(income),consolidated=float(group) if group!=None else '',transaction=event*s1/100,debt=leverage*s1,base=call(income),partial=call(group if group!=None else income),strict=call(group) if group!=None else '',review=int(event>5),debt_points=1 if leverage==0 else 0)
if __name__=='__main__':
    q=list(rows())
    with open('controls.csv','w') as f:
        w=csv.DictWriter(f,q[0]);w.writeheader();w.writerows(q)
    print(len(q))
