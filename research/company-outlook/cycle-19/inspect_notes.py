from baseline import *
from decimal import Decimal as D
def inspect():
    book={r['url']:r for r in read('predictions.csv') if r['horizon']=='future' and r['wrate']}
    inputs={r['url']:r for r in read('inputs.csv')}
    notes=[]
    for i,(s,l) in enumerate(zip(read('receipts.csv'),Path('note_readings.txt').read_text().splitlines(),strict=True)):
        r=book[s['url']];v=inputs[r['url']]
        locator,f,g,unit,kind,remark=l.split(' ',5)
        scale={'M':1000000,'K':1000,'U':1}[unit]
        assert D(f)*scale==D(v['baddebt']) and D(g)*scale==D(v['prev_baddebt'])
        rates=[10000*D(v[pre+'baddebt'])/D(v[pre+'ytd_sales']) for pre in ('','prev_')]
        notes.append(dict(id=i,name=r['name'],cik=r['cik'],year=r['year'],filed=r['filed'],accepted=r['accepted'],url=r['url'],
            location='Receivables or credit allowance, 9M',reader_line=locator,current=f,prior=g,usd_scale=scale,scope=kind,remark=remark,
            sales=v['ytd_sales'],prev_sales=v['prev_ytd_sales'],bps=rates[0],prior_bps=rates[1],wrate=r['wrate'],dollars=r['baddebt'],
            q3=r['q3own'],v6=r['v6'],netwrite=r['netwrite']))
    assert len(notes)==len(book)==46
    save('notes.csv',notes)
if __name__=='__main__':inspect()
