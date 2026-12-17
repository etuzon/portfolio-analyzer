"""Retry missing CVM source packets only, preserving failed receipt records."""
from filings import W, selections, verify, HERE, xml_payload, utc, digest
from concurrent.futures import ThreadPoolExecutor
from subprocess import Popen, PIPE
from struct import unpack_from
import sys

def recover(doc):
    path=W/(doc+'.packet')
    original=W/(doc+'.receipt')
    if path.exists() and path.read_bytes().startswith(b'PK') and xml_payload(path)[1]:
        return doc,'already complete'
    archive=W/'initial'
    archive.mkdir(exist_ok=True)
    if original.exists() and not (archive/original.name).exists():
        original.rename(archive/original.name)
    if path.exists() and not (archive/path.name).exists():
        path.rename(archive/path.name)
    url=selections()[doc][0]['url']
    cmd=['curl','--fail','--silent','--show-error','--location','--max-time','230',url]
    needed=None
    with Popen(cmd,stdout=PIPE,stderr=PIPE) as task:
        buf=bytearray()
        while True:
            block=task.stdout.read(65536)
            if not block:break
            buf.extend(block)
            if len(buf)>30 and not needed and buf[:2]==b'PK':
                fields=unpack_from('<IHHHHHIIIHH',buf)
                needed=30+sum(fields[i] for i in (7,9,10))
            if needed and len(buf)>=needed:
                task.terminate()
                break
        rc=task.wait()
    if buf:
        path.write_bytes(buf)
    ok=bool(needed and len(buf)>=needed and xml_payload(path)[1])
    reason='xml' if ok else 'failed'
    original.write_text(f'{utc()} {rc} {reason} {len(buf)} {url}\n')
    return doc,reason,len(buf),needed


if __name__=='__main__':
    verify(HERE/'sealed.sha256')
    with ThreadPoolExecutor(2) as pool:
        for r in pool.map(recover,sys.argv[1:]):
            print(r,flush=True)
