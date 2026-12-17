from pathlib import Path
from hashlib import sha256
import csv, datetime, subprocess, sys, time
from bs4 import BeautifulSoup
R=Path("raw")
R.mkdir(exist_ok=True)
sources=dict(line.split() for line in Path('sources.txt').read_text().splitlines() if line)
with open("retrieval.csv","a",encoding="utf-8") as out:
    w=csv.writer(out,lineterminator="\n")
    if not out.tell(): w.writerow(["id","url","UTC","status","length","type","sha256"])
    for key,url in sources.items():
        if sys.argv[1:] and key not in sys.argv[1:]: continue
        dst=R/key
        if dst.exists() and len(sys.argv)==1: continue
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        p=subprocess.run(["curl","--max-time","30","--connect-timeout","10","-sSL","-o",str(dst.with_suffix(".tmp")),"-w","%{http_code}",url],capture_output=True)
        j=dst.with_suffix(".tmp")
        data=j.read_bytes() if j.is_file() else b""
        kind='pdf' if data.startswith(b"%PDF") else 'html'
        code=p.stdout.decode()
        w.writerow([key,url,now,code,len(data),kind,sha256(data).hexdigest()]);out.flush()
        print(key,code,kind,len(data),flush=True)
        if code!='200': j.unlink(missing_ok=True);continue
        if dst.exists() and dst.read_bytes()!=data: raise ValueError(f"{key} changed")
        j.replace(dst)
        txt=R/f"{key}.txt"
        if kind=='pdf':
            subprocess.run(["pdftotext","-layout",str(dst),str(txt)],check=True)
        else:
            b=BeautifulSoup(data,"html.parser")
            for x in b.find_all("tr"): x.replace_with("\n"+" ".join(x.stripped_strings)+"\n")
            txt.write_text("\n".join(" ".join(v.split()) for v in b.stripped_strings))
        time.sleep(.3)
