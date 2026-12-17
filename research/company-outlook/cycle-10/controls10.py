"""Independent exact-arithmetic oracle. Seven three-level factors, all amounts in USD."""
from itertools import product
from fractions import Fraction
from pathlib import Path
import csv, io, sys

HERE=Path(__file__).resolve().parent
def exact(x,y):
    if x>1 and y>Fraction(1,2):return 'positive'
    if x< -1 and y< -Fraction(1,2):return 'negative'
    return 'neutral'

def oracle():
    # Both peers have unchanged sales and net margin 5%, operating 10%, CFO 6%,
    # interest 2% of sales and 150% current ratio. Zero gap in industry demand.
    for i,(a,b,c,d,e,f,h) in enumerate(product((-1,0,1),repeat=7),1):
        s2=1000000+80000*a
        s3=1000000+20000*b
        m2=5+4*c
        m3=5+d
        profit=3000000*(m3+1)//100
        op=3000000*(10+e)//100
        g=2*b
        g2=8*a
        m=m3-5
        D=exact(g,m)
        nine=exact(0,m+1)
        def veto(x):
            if (D=='positive' and x<0) or (D=='negative' and x>0):return 'neutral'
            return D
        yield dict(id=i,s2=s2,s3=s3,net2=s2*m2//100,net3=s3*m3//100,op2=s2//10,op3=s3*(10+4*e)//100,
            sales9=3000000,net9=profit,op9=op,cfo9=profit+30000*(1+f),interest=60000,assets=150000+h*25000,liabilities=100000,deal=180000 if h==1 else 0,
            third=D,nine=nine,accel=exact(g+Fraction(g-g2,2),m),net=exact(g,m+Fraction(m-4*c,2)),
            operating=exact(g,m+2*e),cash=veto(f),debt=veto(e),stability=veto(h),industry=D,
            scope='' if h==1 else D,abstain=D if D==nine else '')

def create():
    rows=list(oracle())
    b=io.StringIO()
    w=csv.DictWriter(b,list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    dst=HERE/'simulations.csv'
    if not dst.exists():dst.write_text(b.getvalue())
    assert b.getvalue()==dst.read_text()
    assert len({tuple(r.values())[1:15] for r in rows})==2187

if __name__=='__main__':create()
