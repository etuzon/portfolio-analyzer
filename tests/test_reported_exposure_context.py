"""Literal quotation provenance never supplies numerical financial inputs."""
from copy import deepcopy

import pytest

from app.reported_exposure_context import context_section_hints, exposure_context_record
from app.risk_input_sources import extract_risk_records


def fixture(body):
    url = 'https://www.sec.gov/Archives/edgar/data/1234567/000123456726000001/annual.htm'
    candidate = {'security_key': 'QACO|YAHOO|USD', 'symbol': 'QACO', 'name': 'QA Holdings Limited',
        'asset_class': 'EQUITY', 'researched_issuer_id': 'sec:1234567',
        'researched_issuer_name': 'QA Holdings Limited',
        'source_evidence': [{'field': 'filing_sources', 'value': [{'url': url,
            'as_of': '2025-12-31', 'published_at': '2026-03-30'}]}]}
    source = {'url': url, 'source_id': 'source-qa', 'document_id': 'document-qa',
        'document_sha256': 'a'*64, 'retrieved_at': '2026-11-21T12:00:00Z',
        'published_at': '2026-03-30', 'observation_date': '2025-12-31',
        'text': 'QA Holdings Limited\n(Exact name of registrant as specified in its charter)\n\n' + body}
    window = {**source, 'evidence_id': 'window-qa', 'document_window': {'start': 0, 'end': len(source['text'])}}
    proposal = {'security_key': candidate['security_key'], 'source_id': source['source_id'],
        'topic': 'business_geography', 'evidence_quote': body}
    return source, window, candidate, proposal


def context(args):
    source, window, candidate, proposal = args
    return exposure_context_record(source, window, candidate, proposal,
        source_records=extract_risk_records(source, candidate))


BUSINESS = ('The Bank conducts commercial and retail banking mainly in the northeastern region of Ohio '
    'and the western region of Pennsylvania. Its operations include lending to commercial and retail customers.')


def test_literal_context_retains_server_provenance_and_qualifiers_without_model_parameters():
    args = fixture(BUSINESS)
    record = context(args)
    assert record['field'] == 'company_facts'
    fact = record['value'][0]
    assert fact['evidence_quote'] == BUSINESS
    assert fact['verification_status'] == 'provenance_verified'
    assert fact['verification_scope'] == 'quotation_only'
    assert fact['fact_status'] == 'source_excerpt'
    assert fact['model_eligibility'] == 'descriptive_only'
    assert fact['as_of'] is None and fact['report_period_end'] == '2025-12-31'
    assert fact['document_sha256'] == 'a'*64
    assert fact['returned_window']['evidence_id'] == 'window-qa'
    assert fact['value'] == {'topic': 'business_geography', 'scope': 'source_excerpt'}


@pytest.mark.parametrize('field,value', [('document_id',None),('document_id',''),
    ('document_sha256',None),('document_sha256',''),('document_sha256','not-a-snapshot-hash')])
def test_malformed_immutable_identity_is_rejected_without_exception(field,value):
    args = fixture(BUSINESS)
    args[0][field] = args[1][field] = value
    assert context(args) is None


@pytest.mark.parametrize('mutation', ['wrong_key','wrong_source','wrong_document','wrong_hash','paraphrase','unreturned','future_period','wrong_period','metadata','cover','other_registrant'])
def test_context_rejects_wrong_binding_unseen_or_unqualified_passages(mutation):
    source, window, candidate, proposal = fixture(BUSINESS)
    if mutation == 'wrong_key': proposal['security_key'] = 'OTHER|YAHOO|USD'
    elif mutation == 'wrong_source': proposal['source_id'] = 'source-other'
    elif mutation == 'wrong_document': window['document_id'] = 'document-other'
    elif mutation == 'wrong_hash': window['document_sha256'] = 'b'*64
    elif mutation == 'paraphrase': proposal['evidence_quote'] = BUSINESS.replace('mainly', 'entirely')
    elif mutation == 'unreturned': window['text'] = source['text'][:80]
    elif mutation == 'future_period': source['observation_date'] = '2099-12-31'
    elif mutation == 'wrong_period': source['observation_date'] = '2024-12-31'
    elif mutation == 'metadata': proposal['as_of'] = '2026-11-21'
    elif mutation == 'cover':
        cover = 'UNITED STATES SECURITIES AND EXCHANGE COMMISSION. Principal executive offices and registered address. ' * 2
        source['text'] += '\n\n' + cover
        window['text'] = source['text']
        window['document_window']['end'] = len(source['text'])
        proposal['evidence_quote'] = cover
    else:
        source['text'] = source['text'].replace('\n\n' + BUSINESS, '\n\nOther Registrant Corporation\n\n' + BUSINESS)
        window['text'] = source['text']
        window['document_window']['end'] = len(source['text'])
    assert context((source,window,candidate,proposal)) is None


def test_table_canonicalization_includes_adjoining_denominator_caveat_and_footnote():
    intro = ('The following table shows portfolio geography at fair value and cost as a percentage of total investments. '
        'Geographic composition is based on investee headquarters, which may not reflect their primary business.')
    table = 'Fair Value Cost\nDecember 31, 2025 2024\nUnited States 98.8% 98.9%\nCanada 1.2% 1.1%\nTotal100%100%'
    foot = '(1) Calculated based on the number of loans; these are not balance weights.'
    args = fixture(intro+'\n\n'+table+'\n\n'+foot)
    args[3].update(topic='investment_geography', evidence_quote=intro+'\n\n'+table)
    fact = context(args)['value'][0]
    assert fact['evidence_quote'] == intro+'\n\n'+table+'\n\n'+foot
    missing_foot = list(deepcopy(args))
    missing_foot[1]['text'] = missing_foot[1]['text'].split('\n\n'+foot)[0]
    assert context(missing_foot) is None


def test_currency_subsidiary_exception_stays_in_same_returned_context():
    first = ('The functional currency of substantially all of the Company consolidated subsidiaries is the U.S. dollar. '
        'Foreign currency income and expenses are translated for reporting purposes.')
    exception = 'One of the Company subsidiaries uses the Euro as its functional currency for its operations in Europe.'
    args = fixture(first+'\n\n'+exception)
    args[3].update(topic='currency_exposure', evidence_quote=first)
    assert context(args)['value'][0]['evidence_quote'] == first+'\n\n'+exception


def test_context_ownership_preserves_own_auditor_addressee_and_acquisition_notes():
    first = ('The functional currency of substantially all of the Company consolidated subsidiaries is the U.S. dollar. '
        'Foreign currency income and expenses are translated for reporting purposes.')
    exception = 'The Company has a subsidiary whose functional currency is the Euro for its operations in Europe.'
    prefix = ('To the Stockholders and the Board of Directors of QA Holdings Limited\n\n'
        'Acquisition of Example Management, L.P.\n\n')
    args = fixture(prefix+first+'\n\n'+exception)
    args[3].update(topic='currency_exposure',evidence_quote=first)
    assert context(args)['value'][0]['evidence_quote'] == first+'\n\n'+exception
    args = fixture(prefix.replace('of QA Holdings Limited','of Other Registrant Corporation')+first+'\n\n'+exception)
    args[3].update(topic='currency_exposure',evidence_quote=first)
    assert context(args) is None


def test_context_ownership_covers_bullet_paragraph_boundaries_without_unowned_text():
    passage = ('Our investment guidelines permit non-U.S. assets, subject to the same guidelines as investments in U.S. assets.\n\n'
        '•\n\nCurrency exchange matters can affect foreign investments;\n\n'
        '•\n\nForeign financial markets may be less developed.\n\n'
        'As of December 31, 2025, none of our borrowers or collateral was located outside the United States.')
    args = fixture(passage)
    args[3]['topic']='investment_geography'
    assert context(args)['value'][0]['evidence_quote'] == passage
    foreign = passage.replace('•\n\nForeign financial', 'Other Registrant Corporation\n\nForeign financial')
    args = fixture(foreign)
    args[3]['topic']='investment_geography'
    assert context(args) is None


@pytest.mark.parametrize('heading', [
    'NOTES TO CONSOLIDATED FINANCIAL STATEMENTS',
    'Notes to the Financial Statements',
    'ITEM 1. Business',
    'ITEM 7. Management Discussion and Analysis',
])
def test_generic_heading_preserves_foreign_owner_until_explicit_issuer_reentry(heading):
    prefix = 'Other Registrant Corporation\n\n' + heading + '\n\n'
    args = fixture(prefix + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None
    args = fixture(prefix + 'QA Holdings Limited\n\n' + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args)['value'][0]['evidence_quote'] == BUSINESS


def test_context_owner_changes_at_line_boundary_without_blank_separator():
    args = fixture('Other Registrant Corporation\n' + BUSINESS + '\nQA Holdings Limited')
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None
    args = fixture(BUSINESS + '\nOther Registrant Corporation')
    args[3]['evidence_quote'] = BUSINESS
    assert context(args)['value'][0]['evidence_quote'] == BUSINESS


@pytest.mark.parametrize('heading', ['Other Registrant Corporation', 'OTHER REGISTRANT CORPORATION'])
def test_glossary_rows_cannot_hide_foreign_registrant_in_same_block(heading):
    prefix = (heading + '\nCONSOLIDATED Financial Statements\n'
        'FISCAL Year Ended December 31, 2025\nUSD U.S. dollars\n\n')
    args = fixture(prefix + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None


def test_actual_foreign_registrant_cover_takes_precedence_over_glossary_shape():
    prefix = ('Glossary\n\nACME Holdings Limited\n'
        '(Exact name of registrant as specified in its charter)\n'
        'ABC Alpha Company\nXYZ Other Company\n\n'
        'NOTES TO CONSOLIDATED FINANCIAL STATEMENTS\n\n')
    args = fixture(prefix + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None
    args = fixture(prefix + 'QA Holdings Limited\n\n' + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args)['value'][0]['evidence_quote'] == BUSINESS
    # Even without a financial-statement caption, definition rows cannot
    # erase a distinct non-definition legal heading in their block.
    args = fixture('Other Registrant Corporation\n'
        'FDIC Federal Deposit Insurance Corporation\nNSBF Newtek Small Business Finance, LLC\n'
        'NIA Newtek Insurance Agency, LLC\n\n' + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None


@pytest.mark.parametrize('label,following', [
    ('Our Company', 'Our business includes banking and lending services.'),
    ('Available information about privately held companies is limited', 'We invest primarily in privately-held companies.'),
    ('Identity of Person or Group', 'Shareholders and ownership percentages'),
    ('Regulation as a Business Development Company', 'We comply with the Investment Company Act.'),
    ('Taxation as a Regulated Investment Company', 'We qualify for tax treatment.'),
    ('Failure to Qualify as a Regulated Investment Company', 'If we were unable to qualify, our tax treatment would change.'),
    ('c/o QA Holdings Limited', 'Contact address'),
    ('Defined Terms\n\nFDIC Federal Deposit Insurance Corporation\nNSBF Newtek Small Business Finance, LLC\nNIA Newtek Insurance Agency, LLC', 'Glossary definitions continued'),
    ('Example Holdings, LLC', 'On November 3, 2020, the Company acquired 87.5% of its equity securities.'),
    ('Example Lending Program LLC', 'On October 12, 2022, the Company entered into a joint venture agreement.'),
    ('Example Credit SLF LLC', 'On May 6, 2024, Credit SLF was formed as a joint venture. We, another investor, and a pension fund co-manage Credit SLF.'),
    ('Example Leasing LLC', 'On June 30, 2025, Leasing LLC was formed as a joint venture between us and other investors.'),
])
def test_contact_glossary_structural_and_investment_labels_preserve_existing_scope(label, following):
    args = fixture(label + '\n\n' + following + '\n\n' + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args)['value'][0]['evidence_quote'] == BUSINESS
    # Those labels describe content; none can restore an explicitly foreign
    # report to the selected issuer's ownership.
    args = fixture('Other Registrant Corporation\n\n' + label + '\n\n' + following + '\n\n' + BUSINESS)
    args[3]['evidence_quote'] = BUSINESS
    assert context(args) is None


def test_repeated_quote_is_bound_to_returned_occurrence_and_its_issuer_section():
    args = fixture(BUSINESS+'\n\n'+('x'*9000)+'\n\n'+BUSINESS)
    source,window,candidate,proposal = args
    proposal['evidence_quote'] = BUSINESS
    start = source['text'].rfind(BUSINESS)
    window.update(text=source['text'][start:],document_window={'start':start,'end':len(source['text'])})
    assert context(args)['value'][0]['source_span']['start'] == start
    source['text'] = source['text'][:start]+'Other Registrant Corporation\n\n'+BUSINESS
    start = source['text'].rfind(BUSINESS)
    window.update(text=source['text'][start:],document_window={'start':start,'end':len(source['text'])})
    assert context(args) is None


def test_generic_dollar_macro_commentary_and_interest_rate_hedges_are_not_fx_exposure():
    macro = ('Global companies and governments may reduce the use of the U.S. dollar in world trade and financial transactions. '
        'Slow economic growth in the regions we serve could impact our ability to originate loans and the value of collateral.')
    args = fixture(macro)
    args[3]['topic'] = 'currency_exposure'
    assert context(args) is None
    rates = ('The Company uses interest-rate swap derivatives for certain commercial loan customers and municipal securities. '
        'These derivatives hedge changes in domestic interest rates affecting lending assets and liabilities.')
    args = fixture(rates)
    args[3]['topic'] = 'currency_exposure'
    assert context(args) is None
    args = fixture(rates.replace('These derivatives hedge', 'These assets and liabilities are measured in U.S. dollars. These derivatives hedge'))
    args[3]['topic'] = 'currency_exposure'
    assert context(args) is None


def test_hints_are_offsets_without_claims_and_require_later_window_read():
    hints = context_section_hints(BUSINESS+'\n\n'+('x'*2500)+'\n\nOur functional currency is the U.S. dollar. Most of our investment assets and liabilities are denominated in U.S. dollars and foreign currency hedges reduce risks.')
    assert hints
    assert all(set(hint) == {'offset','topic','fields'} for hint in hints)
    assert 'currency_exposure' in {hint['topic'] for hint in hints}
    assert any(hint['topic'].endswith('_geography') for hint in hints)


def test_hint_budget_preserves_late_allocation_limit_and_currency_topic():
    early = '\n\n'.join(BUSINESS+' '+str(index)+' '+('a '*2000) for index in range(10))
    currency = 'The majority of our investment assets and liabilities are denominated in U.S. dollars, our functional currency; foreign currency hedges reduce risks.'
    limit = 'Given international shipping operations across trade routes, revenue from transporting cargo cannot be meaningfully attributed to specific geographic areas.'
    text = early+'\n\n'+currency+'\n\n'+('x'*3000)+'\n\n'+limit
    hints = context_section_hints(text)
    assert len(hints) <= 8
    assert any(hint['topic'] == 'currency_exposure' for hint in hints)
    assert any(abs(hint['offset']-(text.index(limit)-500)) < 10 for hint in hints)


def test_hints_prefer_observed_portfolio_and_direct_denomination_to_strategy_and_macro():
    strategy = ('Our investment strategy targets middle-market companies primarily located in the United States. '
        'Our guidelines may permit foreign portfolio investments in other countries.')
    macro = ('Brexit and the global economy may cause foreign exchange volatility and could affect our investment assets '
        'and liabilities in foreign countries and the value of foreign currency markets.')
    geography = ('Geographic concentration of collateral: the following table presents loans held for investment by '
        'state as of December 31, 2025. Percentages are based on the face amount of those loans, not all company assets.')
    currency = ('Most of the investments we expect to make will be U.S. dollar-denominated, although we may make '
        'investments denominated in foreign currencies and may hedge foreign currency exposure.')
    text = strategy+'\n\n'+macro+'\n\n'+('x'*60000)+'\n\n'+geography+'\n\n'+('x'*3000)+'\n\n'+currency
    hints = context_section_hints(text,limit=2)
    assert len(hints) == 2
    assert {hint['topic'] for hint in hints} >= {'currency_exposure'}
    assert any(hint['offset'] == text.index(geography)-500 for hint in hints)
    assert any(hint['offset'] == text.index(currency)-500 for hint in hints)


def test_tax_denominator_is_not_currency_denomination_or_a_currency_hint():
    tax = ('Income from certain hedging transactions is excluded from both the numerator and denominator '
        'of the real estate investment income tests. These tests apply to our investment assets and income.')
    from app.reported_exposure_context import meaningful_context
    assert not meaningful_context(tax, 'currency_exposure')
    assert not any(hint['topic'] == 'currency_exposure' for hint in context_section_hints(tax))


def test_publication_retains_distinct_context_and_retry_without_changing_risk_inputs(tmp_path):
    from app.local_portfolio import LocalPortfolioStore
    from app.stress_risk_inputs import StressRiskInputs
    from app.risk_input_retrieval import missing_fields
    source,window,item,proposal = fixture(BUSINESS)
    item.update(stock_market='YAHOO',currency='USD')
    store = LocalPortfolioStore(tmp_path/'isolated.sqlite')
    inputs = StressRiskInputs(store=lambda:store,inventory=lambda:[item],credit=lambda _: {},
        sovereign=lambda _: {},countries=lambda _: {})
    before = inputs.read(item)
    record = context((source,window,item,proposal))
    other_args = fixture('Our investment assets are denominated mainly in U.S. dollars, but some investments and currency hedges use Euros. Foreign currency gains and losses affect our operations.')
    other_args[3]['topic']='currency_exposure'
    other = context(other_args)
    assert other
    for selected in [record,other,record]:
        inputs.publish_evidence(item,[selected])
    after = inputs.read(item)
    assert len(after['company_facts']) == 2
    assert {fact['fact_status'] for fact in after['company_facts']} == {'source_excerpt'}
    for key in ['parameters','currency_exposures','country_exposures','country','issuer_id','gaps']:
        assert before[key] == after[key]
    assert missing_fields(before,item) == missing_fields(after,item)
