"""Make and verify a portable copy of only this cycle's public research records."""
from pathlib import Path
from hashlib import sha256
import zipfile,os
here=Path(__file__).resolve().parent
os.chdir(here)
if not Path('qa/delivery.sha256').is_file():raise SystemExit('Missing completed independent review')
def inputs():
 for p in sorted(Path('.').rglob('*')):
  if not p.is_file() or '.work' in p.parts or '__pycache__' in p.parts:continue
  if p.name in ('contents.sha256','cycle-21.zip','archive.sha256'):continue
  if p.is_symlink()or p.suffix not in {'.py','.html','.json','.csv','.cjs','.md','.log','.js','.sh','.css','.utc','.txt','.sha256',''}:raise ValueError(p)
  yield p
for p in ['report/index.html','README.md','protocol.md','history.md','reproduction.md','qa/README.md','finance/README.md','investors/README.md']:
 assert Path(p).is_file()
files=list(inputs())
name=Path('cycle-21.zip')
digest=lambda p:sha256(p.read_bytes()).hexdigest()
m=Path('contents.sha256')
m.write_text(''.join(f'{digest(p)}  {p}\n'for p in files))
with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in [*files,m]:
  h=zipfile.ZipInfo('cycle-21/'+p.as_posix(),date_time=(2026,12,15,0,0,0))
  h.external_attr=0o100644<<16
  z.writestr(h,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(name) as z:
 assert z.testzip()==None and len(z.namelist())==len(files)+1
 for p in [*files,m]:assert z.read('cycle-21/'+p.as_posix())==p.read_bytes(),p
Path('archive.sha256').write_text(f'{digest(name)}  {name}\n')
print(len(files)+1,'files verified',name.stat().st_size,'bytes',digest(name))
