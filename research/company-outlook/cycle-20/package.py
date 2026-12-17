"""Build the portable study only, without prior histories, raw caches or outside files."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import tempfile,sys,subprocess
root=Path(__file__).resolve().parent
def digest(p):return sha256(p.read_bytes()).hexdigest()
def package():
 files=[]
 for prefix in ('','report','finance','investors','qa','corrections'):
  for p in sorted((root/prefix).iterdir()):
   if p.name in ('delivery.sha256','cycle-20.zip','package.sha256') and p.parent==root:continue
   if p.is_dir():continue
   assert not p.is_symlink() and p.resolve().is_relative_to(root)
   assert p.suffix in {'.md','.py','.log','.csv','.txt','.sha256','.json','.utc','.cjs','.js','.html','.css'} or p.name=='.gitignore',p
   files.append(p)
 out=root/'delivery.sha256'
 out.write_text(''.join(digest(p)+'  '+p.relative_to(root).as_posix()+'\n'for p in files))
 files.append(out)
 with tempfile.TemporaryDirectory(prefix='.verify-',dir=root) as tmp:
  archive=Path(tmp)/'cycle-20.zip'
  with ZipFile(archive,'w')as z:
   for p in files:
    zi=ZipInfo('cycle-20/'+p.relative_to(root).as_posix(),date_time=(2026,12,15,0,0,0))
    zi.external_attr=0o100644<<16
    z.writestr(zi,p.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
  with ZipFile(archive)as z:
   assert z.testzip() is None
   z.extractall(tmp)
  copy=Path(tmp)/'cycle-20'
  subprocess.run(['sha256sum','--quiet','-c','delivery.sha256'],cwd=copy,check=True)
  subprocess.run([sys.executable,'-B','replay.py'],cwd=copy,check=True)
  archive.replace(root/'cycle-20.zip')
 (root/'package.sha256').write_text(digest(root/'cycle-20.zip')+'  cycle-20.zip\n')
 print(len(files),'portable files.',(root/'cycle-20.zip').stat().st_size,'bytes, verified offline.')
if __name__=='__main__':package()
