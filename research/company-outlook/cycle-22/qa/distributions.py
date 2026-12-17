"""Audit gross distributions against original annual tables and raw Chinese market bars."""
from source import read,write,Path,D,filehash,Counter,json,re
from collections import defaultdict
M=Path('money/shanghai/.work')

def bars(c,y):
    p=M/f'{c}-{y}-raw.json'
    if not p.exists():return []
    return [r for r in json.loads(p.read_bytes())['data']['sh'+c].get('day',[]) if r[0]>f'{y}-12-12']

def annual_report(c,y,report):
    lines=Path('.work/cn/'+report+'.txt').read_text().split('\n')
    head=next((i for i,l in enumerate(lines) if '近三年' in l and '股利' in l),None)
    index=next((i for i in range(head,head+35) if re.match(r'^\s*'+y+r' ?年',lines[i])),None) if head else None
    # Hand readings of blank transfer columns, compact templates and non-standard notes.
    # Fields here are the cash and ordinary bonus shares per ten for origin Y.
    # 600686's FY15 table includes 0.50 detached on 30/10/2015, before purchase.
    special={
      '2015':{'600285':(1892,'0',0),'600307':(916,'0',0),'600403':(941,'0',0),
              '600557':(2042,'0.80',2),'600422':(1897,'4.1',10),'600488':(1319,'0.25',0),
              '600686':(1237,'1.60',0),'600562':(999,'2.18',8),'600609':(983,'0',0),
              '600585':(6358,'4.30',0),'600802':(962,'0',0),
              '601933':(1621,'1.5',10),'601633':(1957,'1.9',0)},
      '2019':{'600280':(1248,'0',0),'600585':(677,'20',0),'600714':(906,'0',0),
              '601666':(1179,'3.02',0),'601857':(9749,'0.6601',0)}}
    if c in special[y]:
        i,cash,stock=special[y][c]
        return i, ' '.join(lines[i-1].split()), D(cash), D(stock)
    if index:
        text=lines[index].strip()
        values=[D(v.replace(',','')) for v in re.findall(r'-?\d[\d,]*(?:\.\d+)?',text)[1:]]
        amount=values[1] if len(values)>=6 else values[0] if len(values)==4 else D(0) if len(values)==1 else None
        shares=values[0]+values[2] if len(values)>=6 else 0 if len(values) in [1,4] else None
        return index+1, ' '.join(text.split())[0:100], amount,shares
    return None,None,None,None

def parts(terms):
    content=terms['FHcontent']
    cash=sum(D(z) for z in re.findall('派([.0-9]+)元',content))
    assert cash==D(terms.get('fh_sh') or '0'),terms
    stock=sum(D(z) for z in re.findall('[转送]([.0-9]+)股',content))
    remainder=re.sub('^10|派[.0-9]+元|[转送][.0-9]+股','',content)
    return cash,stock,remainder

def scans():
    out=[]
    for r in read('qa/targets_read.csv'):
        if r['period']!='fy' or r['year'] not in ('2016','2020'):continue
        y=str(int(r['year'])-1)
        c=r['code']
        p=bars(c,y)
        entry=bars('510300',y)
        full=[b[0] for b in p]==[b[0] for b in entry]
        actions=[a for b in p for a in b[6:] if a]
        x=s=0
        for a in actions:
            if a.get('nd')==y and 'FHcontent' in a:
                cash,shares,z=parts(a)
                x+=cash
                s+=shares
        n,t,h,j=annual_report(c,y,r['art'])
        match=h==x and j==s and all(a.get('FHcontent') for a in actions)
        item=dict(code=c,year=y,sessions=len(p),all_sessions=int(full),annual=r['art'],line=n,reported=h,bonus=j,cash=x,stock=s,origin_table_match=int(match),actions=' '.join(a.get('cqr','')+' '+a.get('FHcontent','other') for a in actions))
        out.append(item)
        if not match and p:print(c,y,'eligible bars',int(full),n,t,'|',item['actions'])
    print(Counter((d['all_sessions'],d['origin_table_match']) for d in out))
    write('distribution_check',out)
    assert all(d['origin_table_match'] for d in out if d['all_sessions'])
    return out
if __name__=='__main__':scans()
