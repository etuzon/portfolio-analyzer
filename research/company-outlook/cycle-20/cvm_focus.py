"""Obtain the inner company submission, verify CRC, extract embedded issuer notes only."""
from shared import *
import zlib,struct,base64,xml.etree.ElementTree as ET,subprocess
from concurrent.futures import ThreadPoolExecutor
root=Path('.work/cvm')
def parse(data):
 sig,version,flags,method,_,_,crc,size,n,j,extra=struct.unpack('<IHHHHHIIIHH',data[:30])
 assert sig==67324752 and method==8 and size>0 and flags==0
 fn=data[30:30+j].decode()
 pos=30+j+extra
 content=zlib.decompress(data[pos:pos+size],wbits=-15)
 assert len(content)==n and zlib.crc32(content)==crc
 if fn.endswith('.fca'):return parse(data[pos+size:])
 assert fn.endswith(('.itr','.dfp'))
 doc=zipfile.ZipFile(io.BytesIO(content))
 assert doc.testzip()==None
 return fn,doc,hashlib.sha256(content).hexdigest()
def load(d):
 p=root/(d+'.packet')
 if not p.exists():
  subprocess.run(['curl','-fsSL','--max-time','300',docurl(d),'-o',str(p)],capture_output=True)
 try:
  fn,z,h=parse(p.read_bytes())
 except Exception as e:
  return dict(doc=d,url=docurl(d),result='unresolved')
 for j,it in enumerate(ET.fromstring(z.read('AnexoDocumento.xml'))):
  for x in it:
   if len(x.text or '')>500:
    raw=base64.b64decode(x.text)
    if raw.startswith(b'%PDF'):
     name=str(root/(d+'-'+str(j)))
     Path(name+'.pdf').write_bytes(raw)
     subprocess.run(['pdftotext','-layout',name+'.pdf',name+'.txt'],capture_output=True)
 return dict(doc=d,url=docurl(d),result='complete_inner',filename=fn,inner_sha256=h,utc=datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat())
if __name__=='__main__':
 root.mkdir(exist_ok=True,parents=True)
 with ThreadPoolExecutor(3)as pool:
  rows=[]
  for item in pool.map(load,['102294','89586','93831','81563','102586','100096']):
   rows.append(item);save('cvm_focus.csv',rows)
