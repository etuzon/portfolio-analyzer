"""One reviewed set, excluding machine-specific caches and broader delivery manifests."""
from common import *
import sys
def bundle():
    files=[]
    for directory in [HERE,STUDY,STUDY/'report',STUDY/'investors',STUDY/'finance',STUDY/'corrections']:
        for path in directory.iterdir():
            if not path.is_file() or path.name.startswith('.'):
                continue
            if path==HERE/'delivery.sha256':continue
            if directory==STUDY and path.suffix not in ('.py','.csv','.md','.json','.txt','.utc'):
                continue
            if directory==STUDY and path.name in ('manifest.csv','inventory.csv'):continue
            files.append(str(path.relative_to(HERE)) if directory==HERE else '../'+str(path.relative_to(STUDY)))
    files.extend('../'+n for n in ('skills_after.sha256','readings.sha256','protocol.sha256','freeze.sha256','guides_before.sha256'))
    return sorted(files)
if __name__=='__main__':
    if sys.argv[1:]==['seal']:
        fp=digest(STUDY/'report/index.html')
        log=(HERE/'browser.log').read_text()
        assert log.count(fp)==3 and 'unexpected errors 0' in log.lower()
        assert 'Incomplete signs: 0' in log and 'accessibility violations 0 functional or browser errors 0' in log
        assert 'Executive tables 220' in (HERE/'checks.log').read_text()
        retain('delivery.sha256',''.join(digest(HERE/n)+'  '+n+'\n' for n in bundle()))
    print('Delivery hashes verified',len(verify(HERE/'delivery.sha256')))
