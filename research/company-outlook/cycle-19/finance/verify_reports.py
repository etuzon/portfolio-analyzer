"""Optional download verification. Uses the PDF sheet number in the evidence, counted from 1."""
import hashlib,html,re,csv
from predict import read,save,root
work=root/'.reading'
corrected=[('s23','s23cor',[226,228,231,243,255,262,294,295,296,301,302,319,320,339,340,341,362,363,382,386,404]),
 ('s24','s24b',[210,213,214,235,287,291,296,297,310,312,313,369,375])]
def pages(k):
    return [re.sub(r'\s+', '',t) for t in (work/(k+'.txt')).read_text().split('\f')]
def check():
    rows=read('fetches.csv')
    used=[r['id'] for r in rows if r['url'].endswith(('.pdf','.pdfcs.com','.htm'))]
    assert len(set(used))==len(used)
    for r in rows:
        k=r['id']
        if k not in used:continue
        blob=(work/k).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==r['sha256'],k
    stable=[]
    for orig,amended,checks in corrected:
        a,b=pages(orig),pages(amended)
        for p in checks:
            assert a[p-1]==b[p-1],(orig,p)
            stable.append(dict(original=orig,corrected=amended,pdf_page=p,normalized_text_sha256=hashlib.sha256(a[p-1].encode()).hexdigest()))
    save('duplicate_pages.csv',stable)
    agenda=[]
    for r in rows:
        if not r['url'].endswith('.htm'):continue
        s=(work/r['id']).read_bytes().decode('cp1255',errors='ignore')
        t=' '.join(html.unescape(re.sub('<[^>]+>', ' ',re.sub(r'(?is)<(style|script).*?</\1>','',s))).split())
        doc=re.search('אסמכתא: (\\d{4}-01-\\d{6})',t)
        assert doc and doc[1]
        ts=re.search(r'שודר במגנא: (\d\d/\d\d/\d{4}).*?שעת שידור: (\d\d:\d\d)',t)
        assert ts and ts[1]
        sched=re.search(r'לפרסום ב- (\d\d/\d\d/\d{4} \d\d:\d\d)',t)
        prev=re.search(r'שמספר אסמכתא שלו: (\d{4}-01-\d{6})',t)
        agenda.append(dict(id=r['id'],ref=doc[1],transmitted_IL=ts[1]+' '+ts[2],publication_scheduled_IL=sched[1] if sched else '',corrects=prev[1] if prev else '',url=r['url']))
    save('transmissions.csv',agenda)
    print('Verified',len(used),'source hashes and',len(stable),'original vs corrected PDF pages')
if __name__=='__main__':check()
