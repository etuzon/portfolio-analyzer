"""Independent Item 5 endpoint transcription from already-exposed outcome 10-Ks."""
from audit import *
# Keys are holding year and listed share. The AMC table describes a price series.
TAPE = {
    (2021,'ATVI'):('263.83','189.96'),(2022,'PSN'):('111.91','153.81'),
    (2022,'FIS'):('121.45','77.18'),(2022,'ALSN'):('90','105.16'),
    (2023,'PARAA'):('50','51'),(2023,'PARA'):('43','39'),(2023,'WBD'):('38.26','45.92'),
    (2024,'IPGP'):('74.90','50.18'),(2024,'GPN'):('71.49','63.65'),(2024,'AMCX'):('47.57','25.06'),
    (2025,'MCO'):('168.73','183.48'),(2025,'G'):('109.30','120.86')
}
def main():
    locked(['market.sha256'])
    eligible=index([r for r in load('switches') if r['severe']=='1' or r['stream']=='1' and r['actual']=='0'],'year name')
    rows=load('market')
    actual=defaultdict(list)
    reached=set()
    changes={}
    for row in rows:
        year=int(row['origin'])+1
        key=(str(year-1),row['issuer'])
        r=eligible[key]
        actual[key].append(row)
        check(row,holding_year=year,severe=r['severe'],warning=r['stream'],grade=r['candidate'],change_pp=r['delta'],
              reported=r['published'],url=r['outcome'])
        assert row['reported']>str(year)+'-12-31'
        label=year,row['share'].split()[0]
        if label in TAPE:
            a,b=map(D,TAPE[label])
            check(row,first_index=a,last_index=b)
            pct=100*(b-a)/a
            if label[1]=='AMCX':check(row,total_return_pct=None,price_change_pct=pct)
            else:check(row,total_return_pct=pct,price_change_pct=None)
            changes[label]=pct
            reached.add(key)
        else:
            assert not any(row[k] for k in ('first_index','last_index','total_return_pct'))
    assert set(eligible)==set(actual) and len(actual)==20
    assert set(changes)==set(TAPE)
    assert len(reached)==11 and len(rows)==21
    assert changes[2023,'PARAA']==D(2) and changes[2023,'PARA']<0
    assert changes[2021,'ATVI']<0<changes[2022,'PSN'] and changes[2024,'IPGP']<0
    follow=index(load('market_supplement'),'attempt')
    for i,a,b,p in [(8,20317,30194,85),(11,28809,23484,91),(16,29095,32579,87),(19,2768,2661,40)]:
        r=follow.pop((str(i),))
        src=next(row for row in rows if row['attempt']==str(i))
        assert src['last_index']=='' and r['url'].endswith('#page='+str(p))
        check(r,**{k:src[k] for k in ('issuer','holding_year','share','grade')},first=a/100,last=b/100,change_pct=100*(b-a)/a)
        if i==19:assert 'prices' in r['basis']
    assert not follow
    print('Checked four issuer supplements')
    print('Selected decisions',len(actual),'with endpoint pairs',len(reached),'holding series',len(changes))
    print('Paramount A and B',*(round(changes[2023,j],3) for j in ('PARAA','PARA')))
if __name__=='__main__':main()
