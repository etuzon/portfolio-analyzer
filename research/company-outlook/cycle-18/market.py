"""A selected economic counterexample, after the accounting comparison. Show missing cases."""
from extract import *
check('market.sha256')
sample=[r for r in read('switches.csv') if r['severe']=='1' or r['candidate']=='false alarm']
assert len(sample)==20 and sum(r['severe']=='1' for r in sample)==8
out=[]
for i,r in enumerate(sample):
    def add(share,base,end,locator):
        val=100*(D(end)/D(base)-1) if end else ''
        out.append(dict(attempt=i+1,issuer=r['name'],origin=r['year'],holding_year=int(r['year'])+1,severe=r['severe'],warning=r['stream'],grade=r['candidate'],
          change_pp=r['delta'],share=share,first_index=base,last_index=end,total_return_pct=val if i!=13 else '',price_change_pct=val if i==13 else '',location=locator,reported=r['published'],url=r['outcome']))
    records={
        0:('ATVI','263.83','189.96','Item 5 L918-929'),
        1:('PSN','111.91','153.81','Item 5 L1356-1362'),
        2:('FIS','121.45','77.18','Item 5 L911-924'),
        3:('ALSN','90.00','105.16','Item 5 L1086-1102'),
        4:('DISCA to WBD','','','Item 5 L948-965. Series ends in April and restarts at 100. No splice.'),
        5:('NC','','','No comparable indexed endpoints located'),
        7:('MLM','','','Item 5 L1419. Embedded figure inaccessible'),
        8:('WBD','38.26','45.92','Item 5 L962-974. Both endpoints after the merger'),
        9:('KODK','','','Item 5 L1399. Embedded figure inaccessible'),
        10:('LXU','','','No comparable indexed endpoints located'),
        11:('IPGP','74.90','50.18','Item 5 L897-901'),
        12:('GPN','71.49','63.65','Item 5 L919-934'),
        13:('AMCX class A','47.57','25.06','Item 5 L1164-1178. Class A price series. Check dividend history.'),
        14:('EVTC','','','Item 5 L1034. Embedded figure inaccessible'),
        15:('LXU','','','No comparable indexed endpoints located'),
        16:('MCO','168.73','183.48','Item 5 L1257-1268'),
        17:('G','109.30','120.86','Item 5 L1263-1290. Quarterly table'),
        18:('AMCX class A','','','Item 5 unavailable in reader'),
        19:('CCSI','','','Item 5 L939. Embedded figure inaccessible')}
    if i==6:
        add('PARAA class A','50','51','Item 5 L689-698. Whole dollars')
        add('PARA class B','43','39','Item 5 L689-699. Whole dollars')
    else:add(*records[i])
save('market.csv',out)
# Separate supplemental shareholder-report search. Never backfill the first document.
more=[]
for attempt,base,end,page,url in [
    (8,'203.17','301.94',85,'https://www.sec.gov/Archives/edgar/data/916076/000095017024044568/2023_mlm_annual_report.pdf'),
    (11,'288.09','234.84',91,'https://investors.lsbindustries.com/static-files/5bdac1ca-7ccc-41b2-b608-2de5c44e5193'),
    (16,'290.95','325.79',87,'https://www.sec.gov/Archives/edgar/data/60714/000119312526151350/d16965dars.pdf'),
    (19,'27.68','26.61',40,'https://investors.amcglobalmedia.com/static-files/a1a2ddc9-f5e6-43f8-8eac-bfe243a5d0c9')]:
    prior=next(r for r in out if r['attempt']==attempt)
    assert not prior['last_index']
    more.append({k:prior[k] for k in ['attempt','issuer','holding_year','share','grade']}|dict(first=base,last=end,change_pct=100*(D(end)/D(base)-1),
        basis='Class A indexed prices' if attempt==19 else 'annual report performance series',url=url+'#page='+str(page)))
save('market_supplement.csv',more)
print('Indexed holding years',len({r['attempt'] for r in out if r['last_index']}))
