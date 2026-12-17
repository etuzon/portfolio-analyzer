"""One monetary scale per company. No grade from incomplete amounts."""
import csv, re
from decimal import Decimal as D
from pathlib import Path
from datetime import date
from calendar import monthrange

def read(filename):
    with Path(filename).open() as f:
        return list(csv.DictReader(f,delimiter='|' if filename.endswith('psv') else ','))
def write(filename,items):
    with Path(filename).open('w') as f:
        out=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(items)

def money(s):
    if s in ('',None): return None
    assert re.fullmatch(r'-?\d+(?:\.\d+)?(?:[+-]\d+(?:\.\d+)?)*',s),s
    return sum(map(D,re.findall(r'[+-]?\d+(?:\.\d+)?',s)))
def change(s):
    v,m,w,n=map(money,(s['operating'],s['sales'],s['prior_operating'],s['prior_sales']))
    assert m>0 and n>0
    return 100*(v/m-w/n)
def declines(delta):
    return int(delta < D('-0.5000000001'))
def bridge(s):
    return int('+' in s['operating'] or '+' in s['prior_operating'])
def period_end(code,year):
    m=12 if code in ('AAX','BLY') else 5 if code=='ALS' else 6
    return date(year,m,monthrange(year,m)[1])
def source(code):
    return ('USD' if code in ('BLY','BXB') else 'AUD',1000000 if code=='BXB' else 1000)
def cutoff(end):
    y,m=end.year+int(end.month>6),(end.month+5)%12+1
    return date(y,m,monthrange(y,m)[1])
def documented(recs,filename):
    """Build public-source inventory from retrieval log and announcement listing."""
    from datetime import datetime
    import discovery
    all_files={row[1]:row for row in csv.reader(open('.cache/retrieved.csv'))}
    result=[]
    for s in recs:
        key=s['key']
        when,_,url,sha,size=all_files[key+'.pdf']
        announced=datetime.strptime(url.split('/')[4],'%Y%m%d').date()
        time=listing=''
        id=s.get('asx_id')
        if id:
            path=f'{key[:3]}{announced.year}.htm'
            listing=all_files[path][2]
            src=Path('.cache/'+path).read_text(encoding='latin1')
            tr,=[e for e in re.findall('(?is)<tr[^>]*>(.*?)</tr>',src) if 'idsId='+id in e]
            stamp=re.search(r'([0-9]{2}/[0-9]{2}/[0-9]{4}).*?([0-9]{1,2}:[0-9]{2} [ap]m)',tr,re.S)
            assert datetime.strptime(stamp[1],'%d/%m/%Y').date()==announced
            time=stamp[2]
            assert url in Path('.cache/'+id+'.htm').read_text(encoding='latin1')
        result.append(dict(key=key,asx_id=id,announced=announced,sydney_time=time,accepted='',listing=listing,url=url,pdf_pages=s['pages'],retrieved_utc=when,bytes=size,sha256=sha))
    write(filename,result)
