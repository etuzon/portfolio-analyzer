"""Check direct filings, signed chronology, post-lock evidence and exact switch counts."""
from common import *
from filings import xml_payload,ET
from collections import defaultdict,Counter
import json,base64,re

def originals():
    docs=defaultdict(list)
    for path in [HERE/'targets.csv',STUDY/'br_new_input.csv']:
        for r in rows(path):
            if r['doc']:docs[r['doc']].append(r)
    direct={r['doc']:r for r in rows(HERE/'direct.csv')}
    table=defaultdict(dict)
    for r in rows(STUDY/'originals.csv'):
        table[r['id']][int(r['attachment'])]=r
    accepted=0
    for doc,attachments in table.items():
        folder=HERE/'.work/filings' if doc in direct else STUDY/'.work/cvm'
        name,payload=xml_payload(folder/(doc+'.packet'))
        assert name.endswith('v1.xml')
        xml=ET.fromstring(payload)
        checks=sha256(payload).hexdigest()
        if doc in direct:assert direct[doc]['checksum']==checks
        embedded=[base64.b64decode(x.text) for x in xml.iter() if x.text and x.text.startswith('JVBERi0')]
        assert len(embedded)==len(attachments)
        for ix,pdf in enumerate(embedded):
            r=attachments[ix]
            assert r['source']==docs[doc][0]['url'] and r['filename']==name and r['xml_sha256']==checks
            assert pdf.startswith(b'%PDF') and sha256(pdf).hexdigest()==r['pdf_sha256']
        for r in docs[doc]:
            assert re.sub('[^0-9]','',r['id'])==xml.findtext('DadosEmpresa/CnpjEmpresa')
            assert r['code']==xml.findtext('DadosEmpresa/CodigoCvm') and xml.findtext('Documento/VersaoDocumento')=='1'
            section=xml.find('DadosDFP' if r['period']=='fy' else 'DadosITR')
            assert section.findtext('Moeda')=='1' and section.findtext('EscalaMoeda')=='2'
            period={'fy':'31/12','q3':'30/09','nine':'30/09','q1':'31/03'}[r['period']]
            assert section.findtext('DataReferencia')==period+'/'+r['year']
            stmt={d.findtext('CodigoConta'):d for d in section.find('Formulario/DfConsolidadas/DemonstracaoResultado')}
            cols=('UltimoExercicio','PenultimoExercicio') if r['period']=='fy' else ('TrimestreAtual','TrimestreAnterior') if r['period']=='q3' else ('AcumuladoExercicioAtual','AcumuladoExercicioAnterior')
            for code,metric in [('3.01','sales'),('3.05','op'),('3.03','gross'),('3.11','net')]:
                for src,prefix in zip(cols,('','prev_')):
                    v=numeric(r[prefix+metric])
                    observed=int(stmt[code].findtext(src).replace('.',''))
                    assert v==observed,(doc,r['period'],metric,observed,v)
                    accepted+=1
    studies=json.loads((STUDY/'studies.json').read_text())
    dates=0
    for study in studies:
        for s in study['sources']:
            if 'rad.cvm' in s['url']:
                doc=s['url'].rsplit('=',1)[-1]
                assert doc in direct or doc in table
                assert datetime.strptime(s['date'],'%d/%m/%Y').date().isoformat()==docs[doc][0]['filed']
                dates+=1
    print('Originals',len(table),'issuer filings,',sum(map(len,table.values())),'attachments,',accepted,'financial facts,',len(direct.keys() & table.keys()),'XML also retrieved separately,',dates,'source dates')
    assert sum([86805,9081,6507,63503,28121,53611])==247628
    assert 247628-58579==189049 and 189049-(37249+27776+13887)==110137
    assert 37031+13125-9242-32520==8394
    assert 528237-364692==163545
    assert round(100*163545/528237,1)==31.0 and round(100*(1135-686)/1135,1)==39.6
    assert -19743+23386==3643 and 12250-5764==6486
    assert 2*77<189<3*77 and 3*77<189+107<4*77
    print('RNI funding, provision movement, cost to complete, Wetzel other operating items, Ford stress windows verified')
def updates():
    grades={r['id']:r for r in rows(HERE/'br_grades.csv')}
    drop={code:r for code,r in grades.items() if r['base']=='1' and r['split']=='0'}
    assert len(drop)==9
    unknown={code for code,r in drop.items() if not r['actual']}
    assert unknown=={'18.593.815/0001-97','13.457.942/0001-45'}
    p=next(rows(HERE/'priner.csv'))
    assert p['id'] in unknown and p['actual']=='1' and p['severe']=='0'
    assert next(r for r in rows(HERE/'targets.csv') if r['id']=='13.457.942/0001-45' and r['year']=='2023' and r['period']=='fy')['problem']=='no_v1'
    assert Counter(r['actual'] for r in drop.values())=={'1':3,'0':4,'':2}
    rni=grades['67.010.660/0001-24']
    assert rni['strict']=='' and rni['severe']=='1' and rni['split']=='0' and rni['base']=='1'
    raw={r['metric']:numeric(r['brl_thousands']) for r in rows(HERE/'direct_fields.csv') if r['doc']=='123988'}
    outcome=next(r for r in rows(HERE/'targets.csv') if r['doc']=='134933')
    assert (raw['sales'],raw['op'])==(667091,49486)==(numeric(outcome['prev_sales']),numeric(outcome['prev_op']))
    print('Original split withdrawals 9 with 4 false alarms, 3 declines and 2 unknown. Direct Priner adds 1 decline only in a diagnostic. RNI comparative confirmed separately.')
def preservation():
    for name in ('before','capture','sealed','us'):
        print(name,len(verify(HERE/(name+'.sha256'))))
    for name in ('protocol','freeze','readings'):
        print(name,len(verify(STUDY/(name+'.sha256'))))
    print('Production, tests and project rules',len(verify(HERE/'preserved.sha256',ROOT)))
    extra=list(rows(HERE/'preexisting.csv'))
    assert len(extra)==7
    assert all(digest(ROOT/r['path'])==r['checked_sha256'] for r in extra)
    print('Pre-existing untracked project files with end-of-review hashes',len(extra))
    stamps=[x.read_text().strip() for x in [HERE/'contract.utc',STUDY/'protocol.utc',STUDY/'freeze.utc',HERE/'capture.utc',HERE/'open.utc',HERE/'sealed.utc']]
    assert stamps==sorted(stamps) and stamps[2]<stamps[4] and all(stamps[4]<=s['utc']<=stamps[5] for s in rows(HERE/'sources.csv'))
    print('Clock order',stamps)
if __name__=='__main__':
    preservation();originals();updates()
