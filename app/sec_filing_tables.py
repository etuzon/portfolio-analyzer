"""Bounded, request-bound SEC native report fragments for literal context only."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from .risk_input_sources import _day, sec_filing_url_identity


def filing_summary_url(primary_url):
    if not sec_filing_url_identity(primary_url):
        return None
    return primary_url.rsplit('/',1)[0]+'/FilingSummary.xml'


def is_filing_summary(url):
    return bool(sec_filing_url_identity(url) and url.rsplit('/',1)[-1] == 'FilingSummary.xml')


def filing_summary_document(url, text):
    """Keep actual XML as evidence; expose only same-accession native links."""
    if not is_filing_summary(url) or '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise ValueError('invalid_sec_filing_summary')
    root=ET.fromstring(text)
    if root.tag.rsplit('}',1)[-1] != 'FilingSummary':
        raise ValueError('invalid_sec_filing_summary')
    reports=[]
    for report in root.iter():
        if report.tag.rsplit('}',1)[-1] != 'Report':
            continue
        values={child.tag.rsplit('}',1)[-1]:(child.text or '').strip() for child in report}
        filename=values.get('HtmlFileName','')
        if not re.fullmatch(r'R[1-9][0-9]{0,4}\.html?',filename,re.I):
            continue
        target=url.rsplit('/',1)[0]+'/'+filename
        title=values.get('ShortName') or values.get('LongName') or filename
        reports.append({'url':target,'title':title[:300],
            'instance_document':report.get('instance')})
    # The full original XML remains retained. Relevant actual catalog labels
    # lead the bounded link list, avoiding enormous investment schedules.
    def rank(row):
        label=row['title'].casefold()
        return (12 if re.search(r'geograph|foreign currenc|currency risk',label) else
            10 if 'composition' in label and 'investment' in label else
            8 if 'investment' in label and '(tables)' in label else
            6 if 'collateral' in label or 'loan' in label else
            3 if 'investment' in label else 0)
    reports.sort(key=lambda row:-rank(row))
    links=[{'url':row['url'],'title':row['title']} for row in reports]
    return {'url':url,'text':text,'links':links,'sec_reports':reports,'structured_data':[],
        'title':'SEC filing report catalog','reader':'direct','reader_engine':'direct',
        'source_scope':'sec_filing_summary'}


def _primary(candidate, primary_url):
    issuer=candidate.get('researched_issuer_id')
    identity=sec_filing_url_identity(primary_url)
    if not issuer or not identity or identity[0] != issuer:
        return None
    return next((lead for row in candidate.get('source_evidence',[]) if row.get('field')=='filing_sources'
        for lead in row.get('value',[]) if lead.get('url')==primary_url
        and lead.get('form') in {'10-K','10-K/A','20-F','20-F/A','40-F','10-Q','10-Q/A'}
        and _day(lead.get('as_of')) and _day(lead.get('published_at'))
        and lead.get('issuer_id',issuer)==issuer),None)


def bind_table_fragment(candidate, report_url, parents):
    """Parents are retained actual documents, never proposed lineage strings."""
    identity=sec_filing_url_identity(report_url)
    if not identity or not re.fullmatch(r'R[1-9][0-9]{0,4}\.html?',urlsplit(report_url).path.rsplit('/',1)[-1],re.I):
        return None
    for parent in parents:
        if (parent.get('source_scope')!='sec_filing_summary' or not is_filing_summary(parent.get('url'))
                or sec_filing_url_identity(parent['url']) != identity
                or not isinstance(parent.get('document_id'),str) or not parent['document_id']
                or not re.fullmatch(r'[0-9a-f]{64}',str(parent.get('document_sha256') or ''))):
            continue
        raw=parent.get('text')
        if (not isinstance(raw,str)
                or hashlib.sha256(raw.encode()).hexdigest()!=parent['document_sha256']):
            continue
        try:
            catalog=filing_summary_document(parent['url'],raw)
        except (ValueError,ET.ParseError):
            continue
        # A single accession may contain multiple registrants' statements.
        # The actual Report@instance must identify the verified primary, and
        # duplicate/ambiguous report entries cannot donate its report period.
        matched=[row for row in catalog['sec_reports'] if row['url']==report_url]
        if len(matched)!=1:
            continue
        linked=matched[0]
        for row in candidate.get('source_evidence',[]):
            if row.get('field')!='filing_sources':
                continue
            for lead in row.get('value',[]):
                primary=_primary(candidate,lead.get('url'))
                if (not primary or filing_summary_url(primary['url'])!=parent['url']
                        or linked['instance_document']!=urlsplit(primary['url']).path.rsplit('/',1)[-1]):
                    continue
                return {'issuer_id':identity[0],'primary_url':primary['url'],
                    'summary_url':parent['url'],'summary_document_id':parent['document_id'],
                    'summary_document_sha256':parent['document_sha256'],
                    'report_url':report_url,'report_name':linked['title'],
                    'instance_document':linked['instance_document'],
                    'report_period_end':primary['as_of'],'published_at':primary['published_at']}
    return None


def selected_table_binding(source, candidate):
    """Recheck immutable session-supplied provenance at final publication."""
    if source.get('source_scope')!='selected_table_context':
        return None
    binding=source.get('sec_table_binding')
    if not isinstance(binding,dict) or set(binding)!={'issuer_id','primary_url','summary_url',
            'summary_document_id','summary_document_sha256','report_url','report_name',
            'instance_document','report_period_end','published_at'}:
        return None
    primary=_primary(candidate,binding.get('primary_url'))
    if (not primary or binding['issuer_id']!=candidate.get('researched_issuer_id')
            or binding['report_url']!=source.get('url')
            or sec_filing_url_identity(binding['report_url'])!=sec_filing_url_identity(primary['url'])
            or not re.fullmatch(r'R[1-9][0-9]{0,4}\.html?',urlsplit(binding['report_url']).path.rsplit('/',1)[-1],re.I)
            or filing_summary_url(primary['url'])!=binding['summary_url']
            or binding['instance_document']!=urlsplit(primary['url']).path.rsplit('/',1)[-1]
            or not isinstance(binding['summary_document_id'],str) or not binding['summary_document_id']
            or not re.fullmatch(r'[0-9a-f]{64}',str(binding['summary_document_sha256']))
            or binding['report_period_end']!=primary['as_of']
            or binding['published_at']!=primary['published_at']):
        return None
    return deepcopy(binding)
