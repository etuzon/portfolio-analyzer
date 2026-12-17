"""Read the intact XML in the first member, even when the outer envelope is incomplete."""
from predict import *
import struct,zlib,base64,subprocess,xml.etree.ElementTree as E
def packet(p):
 b=p.read_bytes()
 if b[:4]!=b'PK\x03\x04':return
 _,_,flags,method,_,_,crc,size,n,j,ex=struct.unpack('<IHHHHHIIIHH',b[:30])
 start=30+j+ex
 if flags or method!=8 or len(b)<start+size:return
 name=b[30:30+j].decode()
 if not name.endswith('v1.xml'):return
 data=zlib.decompress(b[start:start+size],-15)
 assert zlib.crc32(data)==crc and len(data)==n
 xml=E.fromstring(data)
 for i,x in enumerate(z for z in xml.iter()if z.text and z.text.startswith('JVBERi0')):
  dest=Path('.work/cvm')/(p.stem+'_'+str(i))
  raw=base64.b64decode(x.text)
  if not dest.with_suffix('.txt').is_file():subprocess.run(['pdftotext','-layout','-',str(dest.with_suffix('.txt'))],input=raw,check=True,stderr=subprocess.DEVNULL)
  yield dict(id=p.stem,source=docurl(p.stem),filename=name,attachment=i,xml_sha256=hashlib.sha256(data).hexdigest(),pdf_sha256=hashlib.sha256(raw).hexdigest(),read=datetime.datetime.now(datetime.UTC).isoformat())
if __name__=='__main__':
 rows={}
 for p in sorted(Path('.work/cvm').glob('*.packet'))+sorted(Path('qa/.work/filings').glob('*')):
  if p.stem not in '121390 134617 126165 121564 134933 126382 135247 121702 121640 134477 121844 134382 122152 135169 121493 134464'.split():continue
  for r in packet(p) or []:rows[r['id'],r['attachment']]=r
 save('originals.csv',rows.values())
