"""Look for replacements, restructurings and restatements in all Chinese annual reports."""
from source import *
def cases():
    patt=re.compile('反向收购|反向购买|重大资产置换|完成.{0,8}(重大资产重组|业务剥离)|主营业务(?:由|变更|发生重大变化)|置出资产|借壳上市|同一控制下.*追溯调整|已.*资产重组|实施完毕.{0,10}重组|彻底转型')
    decline=re.compile('^.{0,6}反向购买$|不适用|不构成|没有|未发生|未完成|未变更|终止|反向购买的依据')
    for d in read('targets_index.csv'):
        f=raw/(d['art']+'.txt')
        if d['period']!='fy' or not f.is_file():continue
        text=f.read_text().split('\n')
        hits=[i+1 for i,l in enumerate(text) if patt.search(compact(l)) and not decline.search(compact(l))]
        if hits:
            yield dict(code=d['code'],fy=d['year'],original=d['url'],lines=' '.join(map(str,hits)),identity='replace' if d['code'] in {'600090','600882'} and d['year'] in ('2016','2017') else 'retained')
if __name__=='__main__':write('scope_check',cases())
