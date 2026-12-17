"""After-lock check of the only ungraded Brazilian split switch with a regulator v1 document ID."""
from common import HERE, STUDY, rows, verify, event, numeric, render, retain, digest
from filings import W,xml_payload,ET,sha256,re
import retry
import sys

DOC='134752'
ROW=next(r for r in rows(HERE/'targets.csv') if r['doc']==DOC)
assert ROW['problem']=='revised' and ROW['year']=='2023' and ROW['period']=='fy'


def run():
    verify(HERE/'sealed.sha256')
    if sys.argv[1:]==['fetch']:
        retry.selections=lambda: {DOC:[ROW]}
        print(retry.recover(DOC))
    stamp,rc,status,size,url=(W/(DOC+'.receipt')).read_text().split()
    f=W/(DOC+'.packet')
    filename,payload=xml_payload(f)
    tree=ET.fromstring(payload)
    assert tree.findtext('DadosEmpresa/CodigoCvm')==ROW['code']
    assert tree.findtext('DadosEmpresa/CnpjEmpresa')==re.sub('[^0-9]','',ROW['id'])
    assert tree.findtext('Documento/VersaoDocumento')=='1'
    current=tree.find('DadosDFP')
    assert current.findtext('DataReferencia')=='31/12/2023'
    assert current.findtext('DtInicioUltimoExercicioSocial')=='01/01/2023'
    assert current.findtext('DtInicioPenultimoExercicioSocial')=='01/01/2022'
    assert current.findtext('DtFimPenultimoExercicioSocial')=='31/12/2022'
    assert current.findtext('Moeda')=='1' and current.findtext('EscalaMoeda')=='2'
    facts={}
    for row in current.find('Formulario/DfConsolidadas/DemonstracaoResultado'):
        k=row.findtext('CodigoConta')
        if k not in ('3.01','3.05'):continue
        name='op' if k=='3.05' else 'sales'
        for t,p in [('UltimoExercicio',''),('PenultimoExercicio','prev_')]:
            facts[p+name]=int(row.findtext(t).replace('.',''))
    actual,severe,points=event(**facts)
    assert len(facts)==4
    r=dict(doc=DOC,url=url,filename=filename,sha256_xml=sha256(payload).hexdigest(),sha256_packet=digest(f),
           utc=stamp,id=ROW['id'],filed=ROW['filed'],**facts,actual=actual,severe=severe,delta=points)
    print(r)
    retain('priner.csv',render([r]))

if __name__=='__main__':
    run()
