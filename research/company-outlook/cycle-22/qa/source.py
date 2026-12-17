"""Independent local verification of the first reports and signed statement amounts.

Run from Cycle 22 with python -B qa/source.py. No retrieval and no study imports.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter, defaultdict
import csv, json, re, sys, urllib.parse, datetime, itertools, unicodedata
from decimal import Decimal as D

raw = Path('.work/cn')
def read(filename):
    with open(filename,encoding='utf8',newline='') as f:
        yield from csv.DictReader(f)

def key(row):
    return row['code'],int(row['year']),row['period']

def write(filename, rows):
    rows = list(rows)
    with open('qa/'+filename+'.csv','w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def filehash(p):
    return sha256(Path(p).read_bytes()).hexdigest()

def digest(s):
    return sha256(s.encode()).hexdigest()

def identities():
    offers=defaultdict(list)
    period = {'一季度报告全文':'q1','年度报告全文':'fy','三季度报告全文':'q3','半年度报告全文':'h1'}
    revised = re.compile('修订|修正|更正|更改|摘要|补充|英文|更新|修改|调整|取消|勘误|撤回|作废|校正')
    scan, exclusions = Counter(), Counter()
    for section in ['roster','inputs','targets']:
        for x in read(section+'_sources.csv'):
            url=x['url']
            jf=raw/(digest(url)+'.json')
            assert filehash(jf)==x['sha256']
            if section=='targets': assert x['utc']>'2026-12-15T15:43:20.389090'
            fields=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            data=json.loads(jf.read_bytes())['data']
            assert len(data['list'])==int(x['n']) and data['total_hits']==int(x['population'])
            scan[section]+=len(data['list'])
            for record in data['list']:
                names = [col['column_name'] for col in record['columns'] if col['column_name'] in period]
                if not names or len(record['codes'])!=1: continue
                assert len(names)==1
                code=record['codes'][0]['stock_code']
                if re.fullmatch(r'60[01]\d{3}',code) is None:continue
                p=period[names[0]]
                filed=record['notice_date'][:10]
                fiscal=int(filed[:4])-(p=='fy')
                mmdd=filed[5:]
                if not {'fy':'01-01'<=mmdd<='06-30','q1':'04-01'<=mmdd<='06-30',
                        'h1':'07-01'<=mmdd<='12-12','q3':'10-01'<=mmdd<='12-12'}[p]:continue
                assertion = (record['title'],record['art_code'])
                title=record['title']
                if str(fiscal) not in title or revised.search(title):
                    exclusions[section]+=1
                    continue
                assert record['language']=='0',assertion
                offers[code,fiscal,p].append((filed,record['eiTime'],record['art_code'],title))
    print('Metadata inspected',scan,'rejected versions or dates',exclusions)
    families='酒|啤|饮料|茅台 钢|铝|铜|锌|钼|黄金 煤|矿业|石油 水泥|玻璃|建材 汽车|客车|轮胎|动力|重汽 化工|化学|化纤|橡胶|塑料 药|医药|制药 电子|科技|半导体|电路 百货|商城|商场|超市|商业 电力|发电|水电|能源'.split()
    candidates=defaultdict(list)
    for ((code,y,p),listings) in offers.items():
        if y not in (2015,2019) or p!='q3' or code=='600519':continue
        description=min(listings)[-1].split(str(y))[0]
        family=next((i for i,pattern in enumerate(families,1) if re.search(pattern,description)),None)
        if family:
            candidates[y,family].append((digest(f'22-{y}-{code}'),code))
    selected={(code,y): (i,rank) for (y,i),group in candidates.items() for rank,(_,code) in enumerate(sorted(group)[:10],1)}
    roster={(r['code'],int(r['year'])): (int(r['sector']),int(r['rank'])) for r in read('roster.csv')}
    assert roster==selected,(roster.keys()-selected.keys(), selected.keys()-roster.keys())
    print('Reconstructed',len(selected),'distinct issuers',len({k[0] for k in selected}))
    expected={(c,y+offset,p) for c,y in selected for offset,p in [(0,'q1'),(0,'h1'),(0,'q3'),(-1,'fy'),(1,'fy'),(2,'fy'),(1,'q1')]}
    docs=list(itertools.chain(read('inputs_index.csv'),read('targets_index.csv')))
    assert len(docs)==len({key(d) for d in docs})
    assert {key(d) for d in docs}==expected & offers.keys()
    print('First originals',len(docs),'absent',sorted(expected-offers.keys()))
    for row in docs:
        assert min(offers[key(row)])==tuple(row[k] for k in ('filed','time','art','title')),row
        assert row['url']==f"https://pdf.dfcfw.com/pdf/H2_{row['art']}_1.pdf"
        assert row['time'][:10] <= row['filed'][:4]+('-06-30' if row['period'] in {'fy','q1'} else '-12-12')
    return docs

if __name__=='__main__': identities()

def compact(line):
    return ''.join(unicodedata.normalize('NFKC',line).split())

def signed(line, n, factor):
    text = unicodedata.normalize('NFKC',line).replace('−','-')
    text=re.sub(r'\s+[1-9]\.\d\d(?=\s+\d{1,3},)',' ',text) if '营业外支' in text else text
    values = re.findall(r'(?<!\d)(?:\(\d{1,3}(?:,\d{3})+(?:\.\d+)?\)|(?:- ?)?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?:- ?)?\d+\.\d{2}|(?:- ?)?\d{5,})(?![.,]?\d)',text)
    if len(values)<n:return ()
    return tuple(D(compact(v).replace('(','-').rstrip(')').replace(',',''))*factor for v in values[-n:])

def amounts(lines, names, n, scale):
    find={k:None for k in names}
    for i,s in enumerate(lines):
        lhs=compact(s)
        for name,pattern in names.items():
            if find[name] or not re.match(pattern,lhs):continue
            # Row headings can wrap in narrow columns. Only examine adjacent continuations.
            for j in range(i,min(len(lines),i+3)):
                if j>i and re.search(r'^(?:[一二三四五六七八九十]、|加:|减:|其中:)',compact(lines[j])):break
                values=signed(lines[j],n,scale)
                if values:
                    find[name]=values
                    break
    return {k:v for k,v in find.items() if v}

def section(lines,cash=False):
    label='合并现金流量表' if cash else '合并利润表'
    i=next((i for i,L in enumerate(lines) if '合' in L and compact(L).startswith(label) and re.fullmatch(re.escape(label)+r'(?:\(未经审计\))?',compact(L)) and (('销售商品' if cash else '营业') in compact(''.join(lines[i:i+22])))),None)
    if i is None:return (None,None,None)
    j=next((j for j in range(i+1,min(len(lines),i+185)) if re.match('^(母公司|合并)(现金流量表|利润表|股东权益)',compact(lines[j]))),i+185)
    window=lines[i:j]
    header=compact(''.join(window[:17]))
    unit=re.search('单位:?(?:人民币)?([千万百]?)元',header)
    factor={'':1,'千':1000,'万':10000}.get(unit[1]) if unit and '人民币' in header else None
    return window,header,factor

def parse(r):
    path=raw/(r['art']+'.txt')
    name,y,p=key(r)
    d={k:r[k] for k in ('code','year','period','art','filed')}
    if not path.is_file():return dict(d,review='no text layer')
    text=path.read_text()
    lines=text.split('\n')
    checks=[]
    if name not in compact(text[:9000]):checks.append('code')
    pl,h,factor=section(lines)
    if pl is None or not factor:return dict(d,review='no consolidated statement or unit')
    d.update(scale=factor)
    if str(y) not in h: checks.append('year')
    if p=='q3' and not re.search(f'{y}年.*{y-1}年.*{y}年.*{y-1}年|本期.*上期.*年初.*(上年|同期)|年初.*上年.*本期.*上期|年初.*本期.*上期.*上年',h):checks.append('Q3 header')
    if p!='q3' and not re.search(f'本期.*上期|{y}年.*{y-1}年',h):checks.append('comparative header')
    field_headers={'sales':r'^(其中:?|一、)营业(?:收|[-0-9])','total':r'一、营业总','cost':r'^(其中:?|减:)营业成','op':'^[二三]、营业利','net':'^[四五]、净利','pretax':'^[三四]、利润总','tax':'^减:所得税费','other_income':'^加:营业外收','other_cost':'^减:营业外支'}
    control=amounts(pl,field_headers,4 if p=='q3' else 2,factor)
    for k,vals in control.items():
        for tag,x in zip(['','prev_','nine_','nine_prev_'],vals):
            d[tag+k]=x
    if 'sales' in control and 'total' in control and control['sales']!=control['total']:checks.append('mixed')
    for fields in [('op','other_income','other_cost','pretax'),('net','tax','pretax')]:
        if all(k in control for k in fields):
            diffs=[a+b-sum(rest) for a,b,*rest in zip(*(control[k] for k in fields))]
            if max(map(abs,diffs))>factor*D('.02'):checks.append('tie '+fields[0])
            else:d['tie_'+fields[0]]=1
    cf,ch,cf_scale=section(lines,True)
    if cf_scale:
        d.update(cash_scale=cf_scale)
        vals=amounts(cf,{'receipts':'销售商品[、,，]?提供劳','cfo':'经营活动产生的现金流量?','investment':'购建固定资产'},2,cf_scale)
        for k,(a,b) in vals.items():d[k],d['prev_'+k]=a,b
    d['review']='|'.join(checks)
    return d

def audit(kind,verify_bytes=False):
    receipts={r['art']:r for r in read(kind+'_pdf.csv')}
    parsed={}
    reports=list(read(kind+'_index.csv'))
    assert len(receipts)==len(reports)
    for row in reports:
        a=row['art']
        report=receipts[a]
        assert all(report[k]==row[k] for k in row)
        if report['sha256']:
            if kind=='targets':assert report['utc']>'2026-12-15T15:43:20.389090'
            if verify_bytes: assert filehash(raw/(a+'.pdf'))==report['sha256']
            assert filehash(raw/(a+'.txt'))==report['textsha']
        parsed[a]=parse(row)
    write(kind+'_read',parsed.values())
    return parsed

def contrast(ours, theirs):
    misses=Counter()
    defects=[]
    for d in theirs:
        q=ours[d['art']]
        if d['reason']: continue
        if q['review']:
            misses[q['review']]+=1
            if 'tie ' in q['review']:defects.append((d['art'],q['review']))
        for name in 'sales cost net op receipts cfo investment'.split():
            for prefix in ['','prev_','nine_','nine_prev_']:
                k=prefix+name
                if d.get(k):
                    if k not in q:
                        misses['absent '+k]+=1
                    elif D(d[k])!=D(q[k]):
                        misses['DIFF '+k]+=1
                        defects.append((d['art'],k,d[k],q[k]))
                    else:misses['match']+=1
    print('Independent reading',misses,'Conflicts',len(defects))
    for e in defects[:30]:print(*e)
    return defects

if __name__=='__main__':
    reports=audit('inputs','--full' in sys.argv)
    contrast(reports,itertools.chain(read('facts2015.csv'),read('facts2019.csv')))
    if Path('targets_pdf.csv').is_file():audit('targets','--full' in sys.argv)
