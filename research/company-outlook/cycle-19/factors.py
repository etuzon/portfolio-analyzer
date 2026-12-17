from issue import *
import json
data={}
for line in Path('factor_text.txt').read_text().splitlines():
    k,*t=line.split('|');assert len(t)==6
    data[k]={lang:dict(zip(['name','why','false'],t[i:i+3])) for i,lang in [(0,'en'),(3,'he')]}
assert set(data)==set(factors+['sectorcall'])
Path('factors.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
