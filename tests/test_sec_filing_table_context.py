"""SEC native fragments retain request-bound quotation provenance only."""
from copy import deepcopy

import pytest
import http.client

from app.sec_filing_tables import (bind_table_fragment, filing_summary_document,
    filing_summary_url, selected_table_binding)
from app.security_research_tools import ResearchSession, ResearchFailure, WebRequestBudget
from app.risk_input_sources import extract_risk_records, extract_proposed_risk_records

BASE='https://www.sec.gov/Archives/edgar/data/1234567/000123456726000001/'
PRIMARY=BASE+'annual.htm'
SUMMARY=BASE+'FilingSummary.xml'
REPORT=BASE+'R48.htm'
XML='''<?xml version="1.0"?><FilingSummary><MyReports>
<Report instance="annual.htm"><ShortName>Investments - Geographic Composition (Details)</ShortName><HtmlFileName>R48.htm</HtmlFileName></Report>
<Report><ShortName>Ignored external source</ShortName><HtmlFileName>../R49.htm</HtmlFileName></Report>
<Report><ShortName>Ignored absolute source</ShortName><HtmlFileName>https://example.com/R50.htm</HtmlFileName></Report>
</MyReports></FilingSummary>'''
TABLE=('Investments - Schedule of Geographic Composition Based on Fair Value\n'
    '| Investment Owned, At Fair Value | Dec. 31, 2025 | Dec. 31, 2024 |\n'
    '| Geographic Concentration Risk | 100.00% | 100.00% |\n'
    '| Midwest | 20.60% | 19.70% |\n| Northeast | 21.20% | 18.60% |\n'
    '| South | 36.80% | 34.10% |\n| West | 14.80% | 20.00% |\n'
    '| International | 6.60% | 7.60% |')


def candidate():
    return {'security_key':'QACO|YAHOO|USD','symbol':'QACO','asset_class':'EQUITY',
        'name':'QA Holdings Limited','researched_issuer_name':'QA Holdings Limited',
        'researched_issuer_id':'sec:1234567','_request_id':'qa',
        'source_evidence':[{'field':'filing_sources','value':[{'url':PRIMARY,'form':'10-K',
            'issuer_id':'sec:1234567','as_of':'2025-12-31','published_at':'2026-03-30'}]}]}


def session(table=TABLE):
    def fetch(url,settings):
        if url==SUMMARY:return filing_summary_document(url,XML)
        assert url==REPORT
        return {'url':url,'text':table,'links':[],'reader':'jina'}
    return ResearchSession({},WebRequestBudget(limit=8),fetch=fetch,
        resolver=lambda *_args,**_kwargs:[(None,None,None,None,('93.184.216.34',443))])


def test_catalog_keeps_actual_xml_and_cannot_escape_accession():
    doc=filing_summary_document(SUMMARY,XML)
    assert doc['text']==XML and doc['source_scope']=='sec_filing_summary'
    assert doc['links']==[{'url':REPORT,'title':'Investments - Geographic Composition (Details)'}]
    assert filing_summary_url(PRIMARY)==SUMMARY
    with pytest.raises(ValueError):
        filing_summary_document(SUMMARY,'<!DOCTYPE x><FilingSummary/>')


@pytest.mark.parametrize('status,body,expected', [
    (200, XML, None),
    (403, 'Access denied', 'unavailable or redirects'),
    (200, '<html>Access denied</html>', 'catalog is invalid'),
    (200, '<FilingSummary><broken>', 'catalog is invalid'),
])
def test_real_catalog_transport_is_one_bounded_xml_request(monkeypatch, status, body, expected):
    from app import price_agent
    from app.security_research_tools import fetch_research_document
    from urllib.parse import urlsplit
    calls, closed = [], []

    class Response:
        def getheader(self, name, default=''):
            return 'text/xml' if name == 'Content-Type' else default

        def read(self, limit):
            assert limit == 1_000_001
            return body.encode()

    response = Response()
    response.status = status

    class Connection:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, method, target, headers):
            calls.append((method, target, headers))

        def getresponse(self):
            return response

        def close(self):
            closed.append(True)

    monkeypatch.setattr(price_agent, '_public_address', lambda url: (urlsplit(url), '93.184.216.34'))
    monkeypatch.setattr(http.client, 'HTTPSConnection', Connection)
    if expected:
        with pytest.raises(ResearchFailure, match=expected):
            fetch_research_document(SUMMARY, {})
    else:
        doc = fetch_research_document(SUMMARY, {})
        assert doc['text'] == XML
        assert doc['links'][0]['url'] == REPORT
    assert len(calls) == len(closed) == 1
    method, target, headers = calls[0]
    assert method == 'GET' and target == SUMMARY.removeprefix('https://www.sec.gov')
    assert headers['User-Agent'] == 'accounts-manager/1.0 contact@example.local'
    assert headers['Accept'] == 'application/xml,text/xml,text/plain'
    assert not {'Authorization', 'Cookie'} & headers.keys()


def test_actual_catalog_follow_binds_fragment_without_synthetic_cover_or_extra_fetches():
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid);report=s.follow(item,sid,catalog['links'][0]['link_id'])
    source=s.validation_source(item,report['source_id'],report['document_id'])
    assert s.budget.used==2
    assert report['text']==TABLE and 'QA Holdings' not in report['text']
    assert report['source_scope']=='selected_table_context'
    binding=selected_table_binding(source,item)
    assert binding and binding['primary_url']==PRIMARY and binding['report_url']==REPORT
    assert binding['summary_document_id']==catalog['document_id']
    assert binding['summary_document_sha256']==catalog['document_sha256']
    assert source['published_at']=='2026-03-30' and source['observation_date']=='2025-12-31'
    other=session()
    with pytest.raises(ResearchFailure,match='source'):
        other.read(item,report['source_id'])


@pytest.mark.parametrize('mutation',['unknown_link','wrong_issuer','wrong_accession','wrong_date','wrong_hash','unfetched_parent'])
def test_fragment_requires_actual_same_accession_catalog_and_verified_metadata(mutation):
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid)
    parent=s.validation_source(item,sid,catalog['document_id'])
    target=REPORT
    if mutation=='unknown_link':target=BASE+'R49.htm'
    elif mutation=='wrong_issuer':target=REPORT.replace('/1234567/','/7654321/')
    elif mutation=='wrong_accession':target=REPORT.replace('000123456726000001','000123456726000002')
    elif mutation=='wrong_date':item['source_evidence'][0]['value'][0]['as_of']='2099-12-31'
    elif mutation=='wrong_hash':parent['document_sha256']='not-a-hash'
    else:parent.pop('document_id')
    assert bind_table_fragment(item,target,[parent]) is None


def test_selected_projection_cannot_produce_any_normalized_risk_claim_or_rating():
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid);report=s.follow(item,sid,catalog['links'][0]['link_id'])
    source=s.validation_source(item,report['source_id'],report['document_id'])
    assert extract_risk_records(source,item)==[]
    proposal={'security_key':item['security_key'],'source_id':source['source_id'],
        'field':'country_exposures','value':{'US':.934,'OTHER':.066},'as_of':'2025-12-31',
        'units':'fraction','evidence_quote':TABLE}
    assert extract_proposed_risk_records(source,item,proposal)==[]
    from app.risk_input_retrieval import RiskEvidenceResearch
    service=RiskEvidenceResearch(None,lambda:{})
    service._sessions['qa']=s
    _,records,ratings=service._parsed_source(report,item,'qa')
    assert records==ratings==[]


def test_large_single_paragraph_table_preserves_all_headers_rows_and_qualifications():
    from app.reported_exposure_context import exposure_context_record
    # Synthetic native report: the literal identifying selection is short,
    # while the complete returned paragraph exceeds the proposal's 8k limit.
    table = (TABLE + '\n' + '| Synthetic industry detail | 1.00% | 2.00% |\n' * 190
        + 'Geography is measured by investment fair value, not net currency exposure.')
    assert 8000 < len(table) < 12000
    s=session(table);item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid);report=s.follow(item,sid,catalog['links'][0]['link_id'])
    source=s.validation_source(item,report['source_id'],report['document_id'])
    proposal={'security_key':item['security_key'],'source_id':source['source_id'],
        'topic':'investment_geography','evidence_quote':table[:250]}
    record=exposure_context_record(source,report,item,proposal,source_records=[])
    fact=record['value'][0]
    assert fact['evidence_quote']==table
    assert fact['source_span']=={'start':0,'end':len(table)}
    assert fact['source_scope']=='selected_table_context'
    assert fact['model_eligibility']=='descriptive_only'
    assert extract_risk_records(source,item)==[]


def test_fragment_binding_cannot_be_relabelled_with_model_dates_or_primary():
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid);report=s.follow(item,sid,catalog['links'][0]['link_id'])
    source=s.validation_source(item,report['source_id'],report['document_id'])
    for change in [{'published_at':'2026-11-21'},{'primary_url':PRIMARY.replace('annual','other')},
            {'report_period_end':'2024-12-31'},{'report_url':BASE+'R49.htm'},
            {'instance_document':'other-annual.htm'}]:
        invalid=deepcopy(source);invalid['sec_table_binding'].update(change)
        assert selected_table_binding(invalid,item) is None


@pytest.mark.parametrize('instance', ['other-registrant.htm', '', None, '../annual.htm',
    'https://example.com/annual.htm', 'annual.htm?other', 'annual.htm#other'])
def test_catalog_requires_exact_primary_instance_in_actual_xml(instance):
    import hashlib
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid)
    parent=s.validation_source(item,sid,catalog['document_id'])
    replacement='' if instance is None else ' instance="'+instance+'"'
    parent['text']=parent['text'].replace(' instance="annual.htm"',replacement)
    parent['document_sha256']=hashlib.sha256(parent['text'].encode()).hexdigest()
    assert bind_table_fragment(item,REPORT,[parent]) is None


def test_duplicate_catalog_report_and_changed_snapshot_cannot_bind_primary():
    import hashlib
    s=session();item=candidate();sid=s._add(item['security_key'],SUMMARY,'SEC native catalog')
    catalog=s.read(item,sid)
    parent=s.validation_source(item,sid,catalog['document_id'])
    original=deepcopy(parent)
    parent['text']=parent['text'].replace('</MyReports>',
        '<Report instance="other.htm"><ShortName>Other registrant geography</ShortName>'
        '<HtmlFileName>R48.htm</HtmlFileName></Report></MyReports>')
    parent['document_sha256']=hashlib.sha256(parent['text'].encode()).hexdigest()
    assert bind_table_fragment(item,REPORT,[parent]) is None
    original['text']=original['text'].replace('annual.htm','other.htm')
    assert bind_table_fragment(item,REPORT,[original]) is None
