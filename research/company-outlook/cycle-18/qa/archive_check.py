"""Optional check against exactly the exposed SEC archive sources. No application import."""
from audit import *
import gzip, json
from concurrent.futures import ProcessPoolExecutor
root=OLD.parents[2]/'.runtime'
point=dict(total='ContractWithCustomerLiability',current='ContractWithCustomerLiabilityCurrent',
           noncurrent='ContractWithCustomerLiabilityNoncurrent',asset='ContractWithCustomerAssetNet',
           assetcur='ContractWithCustomerAssetNetCurrent',unbilled='UnbilledReceivablesCurrent',
           rpo='RevenueRemainingPerformanceObligation',cost='CapitalizedContractCostNet',
           obligation='PurchaseObligationDueInNextTwelveMonths')
flow=dict(convert='ContractWithCustomerLiabilityRevenueRecognized',catchup='ContractWithCustomerPerformanceObligationSatisfiedInPreviousPeriod',
          passed='ContractWithCustomerAssetReclassifiedToReceivable',baddebt='AllowanceForDoubtfulAccountsReceivableWriteOffs',
          stockloss='InventoryWriteDown',warranty='ProductWarrantyAccrualWarrantiesIssued',loss='ProvisionForLossOnContracts')
revenue=['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax']
both=dict(op='OperatingIncomeLoss',gross='GrossProfit',cogs='CostOfGoodsAndServicesSold',expense='CostsAndExpenses')
other=dict(eps='EarningsPerShareDiluted',cfo='NetCashProvidedByUsedInOperatingActivities',net='NetIncomeLoss',ppe='PaymentsToAcquirePropertyPlantAndEquipment')
wanted=set(point.values())|set(flow.values())|set(revenue)|set(both.values())|set(other.values())

def company(job):
    c,documents,sources=job
    active={r['acc'] for r in documents}
    first=defaultdict(list)
    cells=defaultdict(lambda:defaultdict(set))
    for source in sources:
        path=root/source["path"]
        assert path.resolve().is_relative_to(root.resolve()) and path.suffix=='.gz'
        assert source["url"].startswith(('https://data.sec.gov/api/xbrl/companyfacts/','https://data.sec.gov/submissions/'))
        raw=gzip.decompress(path.read_bytes())
        assert sha256(raw).hexdigest()==source['sha256']
        d=json.loads(raw,parse_float=D)
        if 'cik' in d:assert int(d['cik'])==int(c)
        if source['kind']=='facts':
            for tag,record in d['facts'].get('us-gaap',{}).items():
                if tag not in wanted:continue
                for v in record['units'].get('USD/shares' if tag==other['eps'] else 'USD',[]):
                    if v['accn'] in active:
                        index=(v['accn'],v['filed'],v['form'],v.get('fp'),v['end'],v.get('start'))
                        cells[index][tag].add(v['val'])
        else:
            history=d['filings']['recent'] if 'filings' in d else d
            for t in zip(*(history[k] for k in 'form reportDate filingDate acceptanceDateTime accessionNumber primaryDocument'.split()),strict=True):
                if t[0] in ('10-Q','10-K'):first[t[:2]].append(t[2:])
    for row in documents:
        form,end=row['form'],row['end']
        potential=[v for v in first[form,end] if end<v[0]<=row['cut']]
        assert min(potential)[:3]==(row['filed'],row['accepted'],row['acc'])
        assert row['url'].endswith('/'+min(potential)[3])
        for j,p in [(0,''),(1,'prev_')]:
            y=str(int(row["year"])-j)
            key=(row['acc'],row['filed'],form,row['period'],y+end[4:])
            annual=y+'-01-01'
            regular=y+'-07-01' if row['period']=='Q3' else annual
            def get(t,*tags):
                values=set().union(*(cells[key+(t,)][tag] for tag in tags))
                if not values:return ''
                if len(values)>1:return 'conflict'
                return values.pop()
            for t,table in [(None,point),(annual,flow),(regular,other)]:
                for name,tag in table.items():
                    if name in row:check(row,**{p+name:get(t,tag)})
            for item in ['eps','net']:
                check(row,**{p+'ytd_'+item:get(annual,other[item])})
            for prefix,t in [(p,regular),(p+'ytd_',annual)]:
                for name,tag in both.items():check(row,**{prefix+name:get(t,tag)})
                check(row,**{prefix+'sales':get(t,*revenue),
                          prefix+'tags':' '.join(sorted(s for s in revenue[:3] if cells[key+(t,)][s]))})
    return len(documents),len(sources)

if __name__=='__main__':
    sources=defaultdict(list)
    eligible=defaultdict(list)
    for phase in ('inputs','later'):
        identifiers=index(load(phase+'_facts',PREV),'cik acc')
        current=index([r for r in load(phase,OLD) if (r['cik'],r['acc']) in identifiers],'cik acc')
        for r in load(phase):
            assert (r['cik'],r['acc']) in identifiers
            key=r['cik'],r['acc']
            for prefix in ('','prev_'):
                r[prefix+'ytd_net']=current[key][prefix+'ytd_net']
                for suffix in ('eps','ytd_eps'):r[prefix+suffix]=identifiers[key][prefix+suffix]
            eligible[r['cik']].append(r)
    for ref in load('sources',OLD):
        if ref['cik'] in eligible:sources[ref['cik']].append(ref)
    with ProcessPoolExecutor(3) as executor:
        summary=list(executor.map(company,[(c,rows,sources[c]) for c,rows in eligible.items()],chunksize=4))
    print('Checked public SEC issuer snapshots',len(summary),'documents',sum(a for a,b in summary),'archives',sum(b for a,b in summary))
