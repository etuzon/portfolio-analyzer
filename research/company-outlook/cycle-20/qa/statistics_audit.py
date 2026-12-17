"""Independently reconstruct all published classification, timing and uncertainty measures."""
from collections import Counter
from itertools import product
from math import sqrt
from statistics import NormalDist, median
import numpy as np
from lineage import rows, check, checks

METRICS = ('sales','profit','net','margin','netmargin')
HYPOTHESES = set('safe durable isolated demand'.split())
METHODS = set('base safe isolated durable repeat demand memory rescue logit tree industry early q3 nine annual peer always never central market prior'.split())
US_ONLY = set('wrate v6 v7 stream arload absorption overhead gross remaining debtgap creditgap'.split())

def percent(a,b):
    if b: return 100*a/b

def lower(a,b):
    if b:
        z = NormalDist().inv_cdf(0.975)
        return 100*(2*a+z*z-z*sqrt(z*z+4*a*(b-a)/b))/(2*(b+z*z))

def bounds(data,adjusted=False):
    finite = data[np.isfinite(data)]
    if not len(finite):return (None,None)
    q = .625 if adjusted else 2.5
    return np.percentile(finite, [q,100-q])

def mechanisms(r):
    scopes = {k for k in ['complete','strict','full_grid'] if r[k]=='1'}
    if r['peer']:scopes.add('support')
    if r['prior']=='0' and r['peer']=='1': scopes.add('peer_only')
    if r['base']=='0' and r['memory']=='1': scopes.add('early_only')
    if '?' not in r['path'] and r['path'].endswith('0') and '1' in r['path']: scopes.add('interrupted')
    if r['q3_margin'] and float(r['q3_margin'])>0: scopes.add('q3positive')
    if r['proof']=='1': scopes.add('recovered')
    if r['q2_pp'] and r['q3_pp'] and float(r['q3_pp'])<float(r['q2_pp']):scopes.add('margin_below_peak')
    return scopes

class Reference:
    def __init__(self,sample,data):
        self.sample = sample
        self.data = data
        self.all = frozenset(range(len(data)))
        self.methods = METHODS | US_ONLY if sample=='US' else METHODS
        self.available = {}
        self.high = {}
        targets = ['actual','severe','op_failure','fcf_failure','lower_op','lower_net','turn','stress5','cashflip',
                   'shortfall','insolvent','trigger','op_last','fcf_last','op_both','fcf_both','op_persistent',
                   'fcf_persistent','full_grid']
        for k in list(self.methods)+targets:
            self.available[k] = frozenset(i for i,d in enumerate(data) if d[k] in ('0','1'))
            self.high[k] = frozenset(i for i,d in enumerate(data) if d[k]=='1')
        self.cut = frozenset(i for i,r in enumerate(data) if r['year']<('2024' if sample=='US' else '2020'))
        self.scopes = [mechanisms(r) for r in data]
        shared = {'base','q3','nine','annual','peer'}
        self.controls = {'legacy':shared|({'v6','v7','early','stream'} if sample=='US' else {'early'}),
                         'broad':shared|({'v6','v7','early'} if sample=='US' else set()),
                         'every':shared|({'v6','v7','early','stream','wrate'} if sample=='US' else {'industry','logit','tree','early'})}
        # Keep one weight per economic observation. These are paired draws on the full original frame.
        rng = np.random.default_rng(2012)
        self.weights = np.ones((len(data),5000))
        for dim in ['group','year']:
            ids,idx = np.unique([r[dim] for r in data],return_inverse=True)
            n = len(ids)
            trials = rng.multinomial(n,np.full(n,1/n),5000)
            self.weights *= trials[:,idx].T
        self.first = {i for i,r in enumerate(data) if r['first_days']}
        self.cells = {}
        self.draws = {}
    def subset(self,table,r):
        if table == 'quality': return self.cut
        if table == 'year': axis,value='year',r['year']
        elif table == 'slices':axis,value=r['axis'],r['level']
        elif table == 'omissions':axis,value=r['drop'],r['level']
        elif table == 'common':
            keys = self.controls[r['panel']]|{r['candidate']}
            assert r['method'] in keys
            return frozenset.intersection(*(self.available[k] for k in keys))
        elif table == 'mechanisms':
            return frozenset(i for i,s in enumerate(self.scopes) if r['scope'] in s)
        else:return self.all
        if (axis,value) not in self.cells:
            self.cells[axis,value] = frozenset(i for i,d in enumerate(self.data) if d[axis]==value)
        retain = self.cells[axis,value]
        return self.all-retain if table=='omissions' else retain
    def sums(self,indices):
        if indices not in self.draws:
            if len(self.draws)>7500: self.draws.clear()
            self.draws[indices] = self.weights[list(indices)].sum(axis=0)
        return self.draws[indices]
    def score(self,table,row):
        universe = self.subset(table,row)
        f = row['target']
        primary = f=='actual'
        def name(k):
            return f.split('_')[0]+'_'+k if k in ('last','both','persistent') else k
        m,b = name(row['method']),name(row['ref'])
        key = (table,self.sample,m,b,f,row.get('level'),row.get('scope'),row.get('panel'))
        own = universe & self.available[m]
        shared = own & self.available[b]
        known = shared & self.available[f]
        missing = shared-known
        n = len(known)
        alarms = self.high[m]&known
        prior = self.high[b]&known
        confirmed = self.high[f]&known
        healthy = known-confirmed
        correct = known-(alarms^confirmed)
        old = known-(prior^confirmed)
        severe = self.high['severe']&known
        tp,fp,fn,tn = map(len,[confirmed&alarms,alarms- confirmed,confirmed-alarms,healthy-alarms])
        gain = len(correct)-len(old)
        positives = len(confirmed)
        negatives = len(healthy)
        lost = prior-alarms
        added = alarms-prior
        delta_caught = tp-len(prior&confirmed)
        delta_false = fp-len(prior-confirmed)
        unresolved = len(missing & (self.high[m]^self.high[b]))
        hit = confirmed & alarms
        fields = dict(attempts=len(universe),issued=len(own),paired=len(shared),unresolved=len(missing),n=n,
                      tp=tp,fp=fp,fn=fn,tn=tn,correct=len(correct),precision=percent(tp,tp+fp),
                      recall=percent(tp,positives),fpr=percent(fp,negatives),accuracy=percent(len(correct),n),
                      balanced=50*(tp/positives+tn/negatives) if positives and negatives else None,
                      wilson=lower(len(correct),n),ref_correct=len(old),ref_tp=len(prior&confirmed),
                      ref_fp=len(prior-confirmed),gained=len(added&confirmed),lost=len(lost&confirmed),
                      added=len(added&healthy),removed=len(lost&healthy),delta=percent(gain,n),
                      unknown_switches=unresolved,best=percent(gain+unresolved,len(shared)),
                      worst=percent(gain-unresolved,len(shared)),
                      break_even=(delta_false/delta_caught if delta_false*delta_caught>0 else None))
        for label,dim in [('issuers','id'),('groups','group'),('years','year')]:
            fields[label]=len({self.data[i][dim] for i in known})
        time_hits = hit & self.first
        severe_fields = dict(severe=len(severe),hit_severe=len(alarms&severe),miss_severe=len(severe-alarms),
                             severe_recall=percent(len(severe&alarms),len(severe)),ref_hit_severe=len(prior&severe),
                             severe_gained=len(added&severe),severe_lost=len(lost&severe),
                             lead=median(int(self.data[i]['lead']) for i in hit) if hit and primary else None,
                             first_days=median(int(self.data[i]['first_days']) for i in time_hits) if time_hits else None,
                             first_n=len(time_hits),timed_complete=len(hit & self.high['full_grid']),
                             unknown_severe_at_risk=len(missing & (self.high[b]-self.high[m])))
        fields.update({k:v if primary else None for k,v in severe_fields.items()})
        if table in ('summary','quality','pairs'):
            available = min(fields['groups'],fields['years'])>=2
            with np.errstate(divide='ignore',invalid='ignore'):
                options = {}
                if available:
                    total = self.sums(known)
                    options[''] = 100*self.sums(correct)/total
                    options['delta_'] = 100*(self.sums(correct)-self.sums(old))/total
                    options['recall_delta_'] = 100*(self.sums(alarms&confirmed)-self.sums(prior&confirmed))/self.sums(confirmed)
                    options['fpr_delta_'] = 100*(self.sums(alarms&healthy)-self.sums(prior&healthy))/self.sums(healthy)
                    if primary:
                        options['severe_'] = 100*self.sums(severe&alarms)/self.sums(severe)
                        options['severe_delta_'] = 100*(self.sums(severe&alarms)-self.sums(severe&prior))/self.sums(severe)
                    if b=='base' and m in HYPOTHESES:options['family_']=options['delta_']
            for prefix in ['','delta_','recall_delta_','fpr_delta_','severe_','severe_delta_','family_']:
                if prefix+'lo' in row:
                    fields[prefix+'lo'],fields[prefix+'hi'] = bounds(options[prefix],prefix=='family_') if prefix in options else (None,None)
        for field,value in fields.items():check(row,field,value,key)
    def growth(self,row):
        k = row['metric']
        methods = ['median','annual','nine','q3','flat']
        selected = [i for i,r in enumerate(self.data) if r['out_'+k] and all(r[f'c_{k}_{m}'] for m in methods)]
        field = f"c_{k}_{row['method']}"
        x = np.array([float(self.data[i][field]) for i in selected])
        y = np.array([float(self.data[i]['out_'+k]) for i in selected])
        ae = np.abs(x-y)
        w = self.weights[selected]
        with np.errstate(invalid='ignore'):
            lo,hi = bounds(ae@w/w.sum(axis=0))
            dl,dh = bounds((ae-np.abs(y))@w/w.sum(axis=0))
        expected = dict(issued=sum(bool(r[field]) for r in self.data),attempts=len(self.data),n=len(y),
                        mae=np.mean(ae),medae=median(ae),bias=np.mean(x-y),direction=percent(sum(np.sign(x)==np.sign(y)),len(y)),
                        lo=lo,hi=hi,vs_flat=np.mean(ae-np.abs(y)),diff_lo=dl,diff_hi=dh)
        for f,v in expected.items():check(row,f,v,(self.sample,k,field))

def test():
    ledger=rows('ledger.csv')
    tables = ['summary','pairs','quality','growth','year','slices','omissions','common','secondary','mechanisms']
    n=0
    for sample in ('US','BR'):
        pop = [r for r in ledger if r['sample']==sample]
        model = Reference(sample,pop)
        for section in tables:
            data=[r for r in rows(section+'.csv') if r['sample']==sample]
            identity = ('method','ref','target','panel','candidate','year','axis','scope','level','drop','metric')
            assert len({tuple(r.get(k) for k in identity) for r in data})==len(data), (sample,section)
            if section=='summary': assert {r['method'] for r in data}==model.methods
            if section=='pairs':
                assert {(r['method'],r['ref']) for r in data}==set(product(model.methods,repeat=2))
            if section=='growth':
                assert {(r['metric'],r['method']) for r in data}==set(product(METRICS,('median','annual','q3','flat','nine')))
            if section in ('year','mechanisms','secondary'):
                for a in set(r['method'] for r in data): assert a in model.methods
            for r in data:
                if section=='growth': model.growth(r)
                else:model.score(section,r)
            n+=len(data)
            print(sample,section,len(data))
    print('Checked result rows',n,'cell checks',sum(checks.values()))

if __name__=='__main__':test()
