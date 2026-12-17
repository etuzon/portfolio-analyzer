"""Direct filings for serious reversals. No overwrite of numerical locks."""
from common import HERE, STUDY, verify, rows, utc, digest, retain, render, numeric
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import run
from hashlib import sha256
from struct import unpack_from
from zipfile import ZipFile
from io import BytesIO
import zlib
import xml.etree.ElementTree as ET
import re,sys

W=HERE/'.work'/'filings'
W.mkdir(exist_ok=True)
SELECT={'08.065.557/0001-12','67.010.660/0001-24','17.159.005/0001-64'}


def selections():
    docs={}
    for file in [STUDY/'br_new_input.csv',HERE/'targets.csv']:
        for r in rows(file):
            if r['id'] in SELECT and (r['year']=='2023' or r['period'] in ('q3','nine') or r['doc']=='123988'):
                docs.setdefault(r['doc'],[]).append(r)
    return docs


def fetch(item):
    doc,cases=item
    url=cases[0]['url']
    assert url=='https://www.rad.cvm.gov.br/ENETCONSULTA/frmDownloadDocumento.aspx?CodigoInstituicao=1&NumeroSequencialDocumento='+doc
    path=W/(doc+'.packet')
    if path.exists():
        return doc, 'recorded'
    part=W/(doc+'.partial')
    cmd=['curl','--fail','--silent','--location','--max-time','115','--speed-time','25','--speed-limit','50',
         '--output',str(part),'--write-out','%{http_code}',url]
    result=run(cmd,capture_output=True,text=True)
    got=part.stat().st_size if part.exists() else 0
    if got:
        part.replace(path)
    note=f'{utc()} {result.returncode} {result.stdout} {got} {url}'
    (W/(doc+'.receipt')).write_text(note+'\n')
    return doc,note


if __name__=='__main__' and sys.argv[1:]==['fetch']:
    verify(HERE/'sealed.sha256')
    with ThreadPoolExecutor(3) as pool:
        for d,l in pool.map(fetch,selections().items()):
            print(d,l,flush=True)


def xml_payload(path):
    packet=path.read_bytes()
    magic,_,flags,codec,_,_,crc,size,length,j,e=unpack_from('<IHHHHHIIIHH',packet)
    assert magic==0x04034b50 and flags==0 and codec==8 and size>0
    name=packet[30:30+j].decode()
    assert name.endswith('.xml') and ('ITR' in name or 'DFP' in name)
    first=30+j+e
    if len(packet)<first+size:
        return name,None
    payload=zlib.decompress(packet[first:first+size],-15)
    assert len(payload)==length and (zlib.crc32(payload)&0xffffffff)==crc
    return name,payload


def inspect():
    receipt,fields=[],[]
    from brazil import ACCOUNTS
    for doc,group in selections().items():
        path=W/(doc+'.packet')
        log=W/(doc+'.receipt')
        if not log.exists():
            print(doc,'in progress')
            continue
        t,rc,http,download,url=log.read_text().split()
        name,payload=xml_payload(path) if path.exists() and path.read_bytes().startswith(b'PK') else ('',None)
        receipt.append(dict(doc=doc,url=url,utc=t,http=http,exit=rc,bytes=download,sha256=digest(path) if path.exists() else '',
                           xml=name,checksum=sha256(payload).hexdigest() if payload else '',status='verified_xml' if payload else 'unavailable'))
        if not payload:
            print(doc,'unavailable',http,rc)
            continue
        root=ET.fromstring(payload)
        h=root.find('DadosEmpresa')
        v=root.findtext('Documento/VersaoDocumento')
        assert v=='1'
        for r in group:
            assert h.findtext('CodigoCvm')==r['code']
            assert h.findtext('CnpjEmpresa')==re.sub('[^0-9]','',r['id'])
            yr=int(r['year'])
            period=r['period']
            annual=period=='fy'
            data=root.find('DadosDFP' if annual else 'DadosITR')
            assert (data.findtext('Moeda'),data.findtext('EscalaMoeda'))==('1','2')
            ref={'fy':'31/12/','q1':'31/03/','q3':'30/09/','nine':'30/09/'}[period]+str(yr)
            assert data.findtext('DataReferencia')==ref
            if annual:
                assert data.findtext('DtInicioUltimoExercicioSocial')==f'01/01/{yr}'
                assert data.findtext('DtFimUltimoExercicioSocial')==ref
                assert data.findtext('DtInicioPenultimoExercicioSocial')==f'01/01/{yr-1}'
                assert data.findtext('DtFimPenultimoExercicioSocial')==f'31/12/{yr-1}'
                cols=['UltimoExercicio','PenultimoExercicio']
            else:
                assert data.findtext('DtInicioTrimestreAtual')==('01/01/' if period=='q1' else '01/07/')+str(yr)
                assert data.findtext('DtFimTrimestreAtual')==ref
                assert data.findtext('DtInicioExercicioSocialCurso')==f'01/01/{yr}'
                cols=['TrimestreAtual','TrimestreAnterior'] if period=='q3' else ['AcumuladoExercicioAtual','AcumuladoExercicioAnterior']
            statement=data.find('Formulario/DfConsolidadas/DemonstracaoResultado')
            assert statement is not None
            line={x.findtext('CodigoConta'):x for x in statement.findall('Conta')}
            for k,(metric,desc) in ACCOUNTS.items():
                x=line[k]
                assert x.findtext('DescricaoConta')==desc and x.findtext('ContaFixa').lower()=='true'
                for suffix,pfx in zip(cols,('','prev_')):
                    token=x.findtext(suffix)
                    assert re.fullmatch(r'-?[0-9]{1,3}(?:\.[0-9]{3})*',token),token
                    dollars=int(token.replace('.',''))
                    value=r[pfx+metric]
                    if value:
                        assert numeric(value)==dollars,(doc,period,k,suffix,value,dollars)
                    fields.append(dict(id=r['id'],doc=doc,year=yr,period=period,code=k,column=suffix,metric=pfx+metric,
                                       brl_thousands=dollars,in_frozen_archive=int(bool(value))))
        print(doc,'verified',name)
    if len(receipt)==len(selections()):
        retain('direct.csv',render(receipt))
        retain('direct_fields.csv',render(fields))
        print('Verified fields',len(fields),'matched nonempty archive cells',sum(r['in_frozen_archive'] for r in fields))


if __name__=='__main__' and sys.argv[1:]==['check']:
    verify(HERE/'sealed.sha256')
    inspect()
