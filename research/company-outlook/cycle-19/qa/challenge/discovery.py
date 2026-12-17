"""Optional refresh of public ASX metadata. Never overwrites the study files."""
import csv, hashlib, html, re, subprocess, sys, datetime as dt
from pathlib import Path

def fetch(url, path):
    if path.exists(): return path.read_bytes()
    data=subprocess.check_output(['curl','-fLsS','--max-time','22','--retry','1',url])
    assert len(data)>500
    path.write_bytes(data)
    with (path.parent/'retrieved.csv').open('a') as out:
        csv.writer(out).writerow((dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),path.name,url,hashlib.sha256(data).hexdigest(),len(data)))
    return data

def search(code,year,folder):
    url=f'https://www.asx.com.au/asx/v2/statistics/announcements.do?by=asxCode&asxCode={code}&timeframe=Y&year={year}'
    src=fetch(url,folder/f'{code}{year}.htm').decode('latin1')
    for entry in re.findall('(?is)<tr[^>]*>(.*?)</tr>',src):
        raw=' '.join(html.unescape(re.sub(r'<[^>]*>', ' ',entry)).split())
        if not re.search('annual report|annual financial|full year stat|financial report|annual result|annual accounts|annual general|annual review|annual financial statement|statutory accounts|annual rpt',raw,re.I):continue
        k=re.search(r'idsId=(\d+)',entry)
        if not k:continue
        print(code,year,k.group(1),raw[:110],flush=True)

def read(code,ids,folder):
    url='https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId='+ids
    src=fetch(url,folder/f'{ids}.htm').decode('latin1')
    k=re.search(r'("https://(?:announcements|www)\.asx\.com\.au/asxpdf/[^"]+\.pdf")',src)
    if not k: raise ValueError('unknown metadata')
    url=k.group(1)[1:-1]
    print(code,ids,url,flush=True)
    read_pdf(url,code,folder)
def read_pdf(url,code,folder):
    path=folder/(code+'.pdf')
    data=fetch(url,path)
    assert data.startswith(b'%PDF-')
    subprocess.run(['pdftotext','-layout',str(path),str(path.with_suffix('.txt'))],check=True)

if __name__=='__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(exist_ok=True)
    if sys.argv[2]=='search':
        for code in [x['id'] for x in csv.DictReader(open('roster.csv'))] if sys.argv[3]=='roster' else sys.argv[3].split(','):
            for year in sys.argv[4:]:
                try:search(code,year,dest)
                except Exception as e:print('miss',code,year,e,flush=True)
    else:
        for key in sys.argv[2:]:
            code,id=key.split('=',1)
            try:
                if id.startswith('https://'):read_pdf(id,code,dest)
                else:read(code,id,dest)
            except Exception as e:print('miss',code,id,e,flush=True)
