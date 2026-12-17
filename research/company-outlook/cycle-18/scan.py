"""Concept discovery. Only names and counts in already released Q3 filings."""
import sys,re,csv,collections
sys.path.insert(0,'../cycle-16')
import archive as a
from concurrent.futures import ProcessPoolExecutor
def get(s):
    tags=a.raw(s)['facts'].get('us-gaap',{})
    return [t for t in tags if re.search('contract|excess|commitment|unbilled|allowance|deferredrevenue|warranty|unfulfilled|writing|writedown|unconditional|obligation|capitalizedcost|purchaseobligation|revenuefrom|uncertain|refund|royalty|customer|termination|backlog|unsatisfied|provision|relatedparty|costofgoods|salesreturn|firmorder|supplier',t,re.I) and any(v['accn'] in acc[s['cik']] for v in tags[t]['units'].get('USD',[]))]
if __name__=='__main__':
    acc=collections.defaultdict(set)
    for r in a.read('../cycle-17/inputs_facts.csv'):
        if r['period']=='Q3':acc[r['cik']].add(r['acc'])
    with ProcessPoolExecutor(4,mp_context=__import__('multiprocessing').get_context('fork')) as p:
        for k,n in collections.Counter(t for l in p.map(get,[s for s in a.read('sources.csv') if s['cik'] in acc and s['kind']=='facts']) for t in l).most_common():
            if n>2:print(n,k)
