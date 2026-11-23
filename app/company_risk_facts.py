"""Literal, descriptive company evidence kept outside numerical risk inputs.

These facts describe the denominator and scope that a company actually reports.
Revenue currencies, functional currencies and operating locations never supply
equity economic currency weights or numerical geographic allocations here.
The caller has already bound the exact issuer and immutable source document.
"""
from __future__ import annotations

from datetime import date
import hashlib
import json
import math
import re


_CURRENCY_WORDS = {
    "USD": r"(?:U\.S\.?|US|United States)\s+dollars?|USD",
    "EUR": r"Euros?|EUR",
    "ILS": r"(?:New\s+)?Israeli\s+(?:Shekels?|Sheqels?)|ILS",
    "GBP": r"(?:British\s+)?pounds?\s+sterling|GBP",
    "CHF": r"Swiss\s+francs?|CHF", "CAD": r"Canadian\s+dollars?|CAD",
    "AUD": r"Australian\s+dollars?|AUD", "JPY": r"Japanese\s+yen|JPY",
    "CNY": r"Chinese\s+(?:yuan|renminbi)|CNY", "SGD": r"Singapore\s+dollars?|SGD",
    "NOK": r"Norwegian\s+krone|NOK", "SEK": r"Swedish\s+krona|SEK",
    "DKK": r"Danish\s+krone|DKK", "NZD": r"New\s+Zealand\s+dollars?|NZD",
    "HKD": r"Hong\s+Kong\s+dollars?|HKD",
}
_UNSUPPORTED = re.compile(r"\b(?:not|no longer|never|except|excluding|if|hypothetical|illustrative|formerly|previously|historically|"
    r"expect(?:s|ed)?|forecast|would|could|may|might|previous|withdrawn|retracted|superseded)\b", re.I)
_THIRD_PARTY = re.compile(r"\b(?:said|stated|explained|according to)\b", re.I)
_DATE = r"(?:\d{4}-\d{2}-\d{2}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})"


def _currencies(text):
    found = []
    for code, pattern in _CURRENCY_WORDS.items():
        for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.I):
            found.append((match.start(), match.end(), code))
    return sorted(found)


def _currency(text, paragraph):
    found = _currencies(text)
    if found:
        return found[0][2], False
    # The bare word 'dollar' is not an ISO currency. A local explicit source
    # alias may resolve it; the complete paragraph then stays in the quote.
    if (re.search(r"\bdollars?\b", text, re.I)
            and re.search(r"(?:U\.S\.?|United States)\s+dollars?\s*(?:,\s*or\s+dollars?|\([“\"']?dollars?\b)", paragraph, re.I)):
        return "USD", True
    return None, False


def _qualifier(text):
    for expression, value in ((r"\ball\b", "all"), (r"\bmajority\b", "majority"),
            (r"\bprimarily\b|\bmost\b|\bmainly\b", "primarily"),
            (r"\bapproximately\b|\babout\b", "approximately"),
            (r"\bsubstantial\b|\bsignificant\b", "substantial")):
        if re.search(expression, text, re.I):
            return value
    return "unspecified"


def _single_currency_assertion(text, paragraph):
    """Retain one literal accounting currency without discarding a scope tail."""
    code, context = _currency(text, paragraph)
    if not code:
        return None
    found = _currencies(text)
    if len({entry[2] for entry in found}) > 1:
        return None
    bare = re.search(r"\bdollars?\b", text, re.I) if not found else None
    end = found[0][1] if found else bare.end() if bare else 0
    tail = text[end:].strip().rstrip(".")
    if tail and not re.match(r"because\b", tail, re.I):
        return None
    return code, context, _qualifier(text[:found[0][0]] if found else text)


def _scope(scope_text):
    if re.search(r"\b(?:certain|some|German|non-German|subsidiar\w*)\b", scope_text, re.I):
        return "specified_entities"
    if re.search(r"\b(?:segment|division)\b", scope_text, re.I):
        return "specified_segment"
    if re.search(r"\b(?:vessels?|properties|collateral|investments?|assets?)\b", scope_text, re.I):
        return "specified_assets"
    if re.search(r"\bconsolidated\b", scope_text, re.I):
        return "issuer_consolidated"
    return "issuer"


def issuer_owned_ranges(text, legal, *, registrant_sections=True):
    """Track literal line ownership without treating mentions as registrants."""
    from .risk_input_sources import _filing_entity
    own = _filing_entity(legal)
    current = True
    heading = re.compile(r"(?:[\w&'’.,/-]+\s+){1,12}(?:Company|Corporation|Corp\.?|Inc\.?|Limited|Ltd\.?|LLC|L\.?P\.?|Trust|Group|plc)\.?", re.I)
    structural = re.compile(r"(?:ITEM\s+\d+[A-Z]?\s*\.?\s*.+|NOTES?\s+TO\s+(?:THE\s+)?(?:CONSOLIDATED\s+)?FINANCIAL\s+STATEMENTS)", re.I)
    activity = re.compile(r"^(?:Acquisitions?|Sales?|Dispositions?|Investments?|Mergers?|Purchases?)\s+(?:of|in|with)\b", re.I)
    generic = re.compile(r"^(?:(?:Our|The) (?:Company|Group)|Identity of (?:Person|Individual) or Group|(?:Regulation|Taxation|Failure to Qualify) as (?:an?|the) .+Company|c/o\s+.+)$", re.I)
    transaction = re.compile(r"^(?:(?:On|In|During)\s+[^\n]{0,80}?\s+)?(?:the Company|we)\s+(?:acquired|invested|entered into|formed|purchased|established)\b", re.I)
    blocks = list(re.finditer(r"\S(?:.*?\S)?[ \t]*(?=\n\s*\n|\Z)", text, re.S))
    owned_start, owned_end = None, None
    for index, block in enumerate(blocks):
        lines = block[0].splitlines(keepends=True)
        # Multi-row abbreviation definitions name many organizations without
        # opening any of their financial statements. Never restore scope here.
        definition = re.compile(r"^[A-Z][A-Z0-9&]{1,12}\s+.*[a-z]")
        report_heading = re.compile(r"^(?:(?:CONSOLIDATED\s+)?(?:FINANCIAL STATEMENTS|STATEMENTS? OF|BALANCE SHEETS?)\b|\(?Exact name of (?:the )?registrant\b)", re.I)
        glossary_context = text[max(0, block.start()-8000):block.start()]
        glossary = (bool(re.search(r'\b(?:Defined Terms|Glossary|Abbreviations)\b', glossary_context, re.I))
            and sum(bool(definition.match(line.strip())) for line in lines) >= 3
            and not any(report_heading.match(line.strip().strip('#*_ ')) for line in lines))
        following = blocks[index+1][0] if index+1 < len(blocks) else ''
        venture = (re.search(r'\b(?:was formed as|is) a joint venture\b', following[:1000], re.I)
            and (re.search(r'\b(?:among the Company|between us)\b', following[:1000], re.I)
                or re.search(r'\bWe,[\s\S]{0,900}\bco-manage\b', following[:1100], re.I)))
        offset = block.start()
        for line in lines:
            label = line.strip().strip("#*_ ").rstrip(".")
            normalized = _filing_entity(label)
            if normalized in {own, own + " and subsidiaries"}:
                current = True
            elif glossary and definition.match(label):
                pass  # Only a definition row, never another line in its block.
            elif re.match(r"^To (?:the )?(?:Stockholders|Shareholders|Board of Directors)\b", label, re.I):
                current = bool(own and normalized.endswith(' of ' + own))
            elif generic.fullmatch(label) or activity.match(label):
                pass
            elif re.search(r'\b(?:is|are|be|been|being|remain|remains|was|were)\s+limited$', label, re.I):
                pass  # An ordinary risk heading's predicate is not a legal name.
            elif registrant_sections and (structural.fullmatch(label) or re.match(r"[A-Z]\.\s*(?:History and Development|Business Overview)\b", label)):
                pass  # A generic structural heading cannot restore ownership.
            elif heading.fullmatch(label):
                # Within the owned report, a named investment followed by the
                # registrant's acquisition/JV transaction is a business section.
                # It cannot restore ownership after a foreign report boundary.
                if not (current and len(lines) == 1 and (transaction.match(following) or venture)):
                    current = False
            end = offset + len(line)
            if current:
                if owned_start is None:
                    owned_start = offset
                owned_end = end
            elif owned_start is not None:
                yield owned_start, owned_end
                owned_start, owned_end = None, None
            offset = end
    if owned_start is not None:
        yield owned_start, owned_end


def _paragraphs(text, legal, *, registrant_sections, with_offsets=False):
    ranges = list(issuer_owned_ranges(text, legal, registrant_sections=registrant_sections))
    for block in re.finditer(r"\S(?:.*?\S)?[ \t]*(?=\n\s*\n|\Z)", text, re.S):
        for begin, finish in ranges:
            start, end = max(block.start(), begin), min(block.end(), finish)
            if start >= end:
                continue
            normalized = ' '.join(text[start:end].split())
            if normalized:
                yield (start, end, normalized) if with_offsets else normalized


def _fact_date(quote, source, kind):
    from .risk_input_sources import _dated_value, _day
    explicit = {_dated_value(match[1]) for match in re.finditer(r"\b(?:As (?:of|at)|(?:year|quarter|period) ended)\s+(" + _DATE + r")", quote, re.I)} - {None}
    if len(explicit) > 1 or any(_day(value) is None for value in explicit):
        return None
    if explicit:
        return next(iter(explicit))
    # Current accounting-policy facts have an applicable bound financial
    # reporting period. General risk/business prose is retained as undated,
    # with report_period_end separately, rather than silently refreshed.
    if kind in {"functional_currency", "reporting_currency"}:
        normalized = " ".join(str(source.get("text") or "").split())
        position = normalized.find(" ".join(quote.split()))
        preceding = normalized[max(0, position-12000):position] if position >= 0 else ""
        if re.search(r"\bNotes? to (?:the )?(?:Consolidated )?Financial Statements\b", preceding, re.I):
            return _day(source.get("observation_date"))
    return None


def company_fact_comparison_key(fact):
    """Comparable semantic scope/period shared by extraction and storage."""
    value = fact.get("value") or {}
    scope = value.get("scope")
    if scope in {"issuer", "issuer_consolidated"}:
        # Standalone and consolidated presentation can legitimately differ.
        scope_key = scope
    else:
        # Keep specifically different entities, segments and assets separate.
        # Remove harmless quantifier spelling, never parent/subsidiary tokens.
        scope_text = re.sub(r"\b(?:all|of|the|approximately|about)\b", " ", str(value.get("scope_text") or "").casefold())
        scope_key = (scope, " ".join(scope_text.split()))
    period = fact.get("as_of") or fact.get("report_period_end")
    if not period:
        period = ("undated_document", fact.get("source_url"), fact.get("published_at"))
    return fact.get("issuer_id"), fact.get("fact_type"), scope_key, period


def company_fact_comparable_value(fact):
    """Ignore display wording when comparing two equivalent scoped facts."""
    value = {key: item for key, item in (fact.get("value") or {}).items() if key not in {"scope", "scope_text", "qualifier", "coverage"}}
    if isinstance(value.get("currencies"), list):
        value["currencies"] = sorted(value["currencies"], key=lambda row: (row.get("code", ""), row.get("relationship", "")))
    for key in ("country_codes", "excluded_currency_codes", "regions"):
        if isinstance(value.get(key), list):
            value[key] = sorted(value[key])
    return value


def company_fact_is_expense_refinement(previous, current):
    """Recognize one lossless parser repair of the same immutable assertion.

    This is deliberately narrower than a later observation superseding an
    earlier one. The quote, dates and all already known values must agree;
    only a previously omitted, unquantified currency qualifier may be restored.
    """
    if (current.get("fact_type") != "expense_currency"
            or current.get("fact_status") not in {"verified_fact", "conflicting"}
            or previous.get("fact_status") not in {"verified_fact", "conflicting"}):
        return False
    immutable = ("issuer_id", "fact_type", "source_url", "as_of", "report_period_end",
        "published_at", "source_kind", "source_scope", "units", "basis",
        "verification_status", "model_eligibility")
    if any(previous.get(key) != current.get(key) for key in immutable):
        return False
    quote = " ".join(str(current.get("evidence_quote") or "").split())
    if not quote or quote != " ".join(str(previous.get("evidence_quote") or "").split()):
        return False
    before, after = dict(previous.get("value") or {}), dict(current.get("value") or {})
    currencies = after.pop("currencies", None)
    if (before.pop("currencies", None) != [] or not isinstance(currencies, list)
            or len(currencies) != 1 or not isinstance(currencies[0], dict)
            or currencies[0].get("code") not in _CURRENCY_WORDS):
        return False
    code = currencies[0]["code"]
    if (currencies[0] != {"code": code, "fraction": None,
            "relationship": "incurred_in", "qualifier": "primarily"}
            or code in (after.get("excluded_currency_codes") or [])):
        return False
    for value in (before, after):
        value["scope_text"] = " ".join(str(value.get("scope_text") or "").split())
    return before == after


def extract_company_facts(source, candidate, *, legal, issuer_id, registrant_sections=False, operating_quotes=None):
    """Return quote-bound records for a small set of reported company facts.

    No storage, model, network or user-authored values participate. The caller
    must ensure each returned quote was visible in the section the AI read.
    """
    from .risk_input_sources import _day, _dated_value, _operating_country_quotes, _retracted_context, _filing_entity
    if source.get("published_at") and not _day(source["published_at"]):
        return []
    text = str(source.get("text") or "")
    facts = []
    source_scope = source.get("source_scope") or "full_document"
    aliases = set()
    for paragraph in re.split(r"\n\s*\n", text):
        if _filing_entity(legal) not in _filing_entity(paragraph):
            continue
        for alias in ("Company", "Partnership"):
            if re.search(r"[“\"'](?:the\s+)?" + alias + r"[”\"']", paragraph, re.I):
                aliases.add(alias.casefold())

    def add(kind, value, quote, *, units="identity_or_classification", observed=None):
        if not quote or len(quote) > 12000:
            return
        # A future-dated assertion cannot become a verified undated fact when
        # date parsing fails the cutoff check. Keep publication/observation
        # failure separate from legitimately undated current business prose.
        local_dates = [_dated_value(match[0]) for match in re.finditer(_DATE, quote)]
        if any(value and _day(value) is None for value in local_dates) or _retracted_context(text, quote):
            return
        normalized_text, normalized_quote = " ".join(text.split()), " ".join(quote.split())
        start = normalized_text.find(normalized_quote)
        following = normalized_text[start+len(normalized_quote):].lstrip()[:350] if start >= 0 else ""
        if re.match(r"(?:This|That|The (?:above|preceding) statement)\s+(?:is|was)\s+(?:no longer true|not true|false|incorrect)\b", following, re.I):
            return
        if kind == "revenue_currency" and value.get("qualifier") == "all" and re.match(r"Not all\b[^.!?]{0,100}\brevenues?\b", following, re.I):
            return
        fact = {"fact_type": kind, "value": value, "issuer_id": issuer_id,
            "source_id": source.get("source_id"), "source_url": source["url"],
            "source_kind": source.get("source_kind", "regulatory"), "evidence_quote": quote,
            "retrieved_at": source.get("retrieved_at"), "verification_status": "verified",
            "as_of": observed if observed is not None else _fact_date(quote, source, kind),
            "published_at": source.get("published_at") or None, "report_period_end": _day(source.get("observation_date")),
            "basis": "reported_" + kind, "units": units, "source_scope": source_scope,
            "model_eligibility": "descriptive_only", "fact_status": "verified_fact"}
        identity = {key: fact[key] for key in ("issuer_id", "fact_type", "value", "as_of", "source_url", "evidence_quote", "source_scope")}
        fact["record_id"] = "company-fact-" + hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24]
        facts.append(fact)

    def currency_value(scope_text, currencies, *, denominator=None, qualifier="unspecified", coverage="unquantified"):
        return {"scope": _scope(scope_text), "scope_text": scope_text, "qualifier": qualifier,
            "currencies": currencies, "denominator": denominator, "coverage": coverage}

    for paragraph in _paragraphs(text, legal, registrant_sections=registrant_sections):
        if not paragraph or len(paragraph) > 20000:
            continue
        sentences = re.split(r"(?<=[.!?])\s+(?![Dd]ollars?\b)(?=[A-Z])", paragraph)
        for sentence in sentences:
            if _UNSUPPORTED.search(sentence) or _THIRD_PARTY.search(sentence):
                continue
            # The subject must be the bound issuer or its specifically named
            # entities. Arbitrary currency words in notes/customer examples do
            # not establish a company accounting currency.
            functional = re.search(r"\b(?:Our functional currency|(?:the )?functional currency of (?P<subject>the (?:Company|Partnership)(?: and certain subsidiaries)?|our [\w '-]+))\s+is\s+(?:the\s+)?(?P<currency>.+)", sentence, re.I)
            if functional:
                subject = functional["subject"] or ""
                if subject and not any(re.match(r"the " + alias + r"\b", subject, re.I) for alias in aliases):
                    functional = None
            if functional:
                single = _single_currency_assertion(functional["currency"], paragraph)
                if single:
                    code, context, qualifier = single
                    scope_text = functional["subject"] or "Our functional currency"
                    add("functional_currency", currency_value(scope_text,
                        [{"code": code, "fraction": None, "relationship": "functional"}],
                        qualifier=qualifier),
                        paragraph if context else sentence)
            reporting = re.search(r"\b(?P<subject>Our reporting currency|Our presentation currency|Our (?:consolidated )?financial statements|The Company['’]s (?:consolidated )?financial statements)\s+(?:is|are (?:presented|denominated))\s+(?:in\s+)?(?:the\s+)?(?P<currency>.+)", sentence, re.I)
            if reporting:
                single = _single_currency_assertion(reporting["currency"], paragraph)
                if single:
                    code, context, qualifier = single
                    add("reporting_currency", currency_value(reporting["subject"],
                        [{"code": code, "fraction": None, "relationship": "presentation"}], qualifier=qualifier), paragraph if context else sentence)
            all_revenue = re.match(r"We (?:currently\s+)?generate (?P<scope>all (?:of )?our revenues?) in (?P<currency>[^,;]+)", sentence, re.I)
            if all_revenue:
                code, context = _currency(all_revenue["currency"], paragraph)
                if code:
                    add("revenue_currency", currency_value(all_revenue["scope"],
                        [{"code": code, "fraction": 1, "relationship": "denominated_in"}],
                        denominator="reported_revenue", qualifier="all", coverage="complete_reported_denominator"),
                        paragraph if context else sentence, units="fraction_of_reported_revenue")
            # A list of percentages belongs to ONE explicitly named flow
            # denominator. Do not mix cash, expenses, revenue or partial sums.
            for noun, kind, denominator in (("revenues?", "revenue_currency", "reported_revenue"),
                    ("expenses?", "expense_currency", "reported_expenses")):
                initial = re.match(r"(?:Although\s+)?(?:Approximately\s+|About\s+)?[0-9]+(?:\.[0-9]+)?% of (?P<scope>our " + noun
                    + r") (?:are|were) (?:denominated|incurred) in\s+", sentence, re.I)
                if not initial or re.search(r"\b(?:cash|reserves|investments)\b", sentence, re.I):
                    continue
                percentages = list(re.finditer(r"(?<![0-9.])([0-9]+(?:\.[0-9]+)?)%", sentence))
                amounts, needs_context = [], False
                for index, match in enumerate(percentages):
                    clause = sentence[match.end():percentages[index+1].start() if index+1 < len(percentages) else len(sentence)]
                    if re.search(r"\b(?:revenue|expense)\w*\b", clause, re.I) and not re.search(noun, clause, re.I):
                        amounts = []
                        break
                    code, context = _currency(clause, paragraph)
                    fraction = float(match[1])/100
                    if not code or not 0 <= fraction <= 1:
                        amounts = []
                        break
                    relationship = "denominated_in" if kind == "revenue_currency" else (
                        "incurred_in_or_linked_to" if re.search(r"\bor linked to\b", clause, re.I) else "incurred_in")
                    amounts.append({"code": code, "fraction": fraction, "relationship": relationship})
                    needs_context |= context
                if (not amounts or len({value["code"] for value in amounts}) != len(amounts)
                        or math.fsum(value["fraction"] for value in amounts) > 1+1e-8):
                    continue
                qualifier = _qualifier(sentence)
                complete = qualifier != "approximately" and math.isclose(math.fsum(value["fraction"] for value in amounts), 1, abs_tol=1e-8)
                add(kind, currency_value(initial["scope"], amounts, denominator=denominator, qualifier=qualifier,
                    coverage="complete_reported_denominator" if complete else "partial"), paragraph if needs_context else sentence,
                    units="fraction_of_" + denominator)
            # Unknown non-USD expense currencies remain unknown. In particular
            # a later EUR loan/construction obligation is not an EUR expense.
            expenses = re.search(r"(?P<scope>a (?:substantial|significant) portion of our [^.;]{1,100}?expenses(?: and(?: [A-Za-z]+){0,3} overheads)?)(?:,\s*primarily [^,.;]{1,80},)? are(?: incurred)? in currencies other than (?P<excluded>"
                + "|".join(_CURRENCY_WORDS.values()) + r")(?!\w)", sentence, re.I)
            if expenses and _currency(expenses["excluded"], paragraph)[0]:
                value = currency_value(expenses["scope"], [], denominator="reported_expenses", qualifier="substantial")
                value["excluded_currency_codes"] = [_currency(expenses["excluded"], paragraph)[0]]
                # Only a currency qualification attached to this expense
                # clause supplies a named currency. A crew-wage apposition or
                # a later EUR loan cannot establish it. Preserve both scopes:
                # a substantial expense portion, mainly (not entirely) EUR.
                parenthetical = re.match(r"\s*\(\s*(?:mainly|primarily)\s+(?:in\s+)?(?P<currency>"
                    + "|".join(_CURRENCY_WORDS.values()) + r")\s*\)", sentence[expenses.end():], re.I)
                if parenthetical:
                    code = _currency(parenthetical["currency"], paragraph)[0]
                    if code and code not in value["excluded_currency_codes"]:
                        value["currencies"] = [{"code": code, "fraction": None,
                            "relationship": "incurred_in", "qualifier": "primarily"}]
                add("expense_currency", value, sentence)
            worldwide = re.match(r"(?:We are an international (?:owner and )?operator\b[^.;]+\bproviding worldwide\b|"
                r"We charter (?:our )?[^.;]{0,150}\b(?:vessels?|containerships)\b[^.;]{0,150}\bproviding worldwide\b|"
                r"(?:We provide|The Company provides) worldwide\b|We (?:operate|conduct (?:our )?operations) (?:worldwide|globally)\b)", sentence, re.I)
            if worldwide and (not sentence.lower().startswith("the company") or "company" in aliases):
                add("operating_geography", {"scope": "issuer", "scope_text": sentence, "extent": "worldwide",
                    "country_codes": [], "regions": ["worldwide"], "qualifier": _qualifier(sentence), "allocation": None}, sentence)
    # Reuse the existing whole-business scope guard for a descriptive domestic
    # geography fact. Even on a narrative fallback this does not promote any
    # model field. The temporary date only enables scope parsing of undated
    # present-tense prose; the fact retains null unless its date is supported.
    observed = _day(source.get("observation_date"))
    if operating_quotes is None:
        operating_quotes = _operating_country_quotes(text, legal, observed or date.today().isoformat(), registrant_sections=registrant_sections)
    for quote, code in operating_quotes:
        region = re.search(r"\bcontinental\s+U\.S\.?|\bcontiguous\s+U\.S\.?", quote, re.I)
        add("operating_geography", {"scope": _scope(quote), "scope_text": quote,
            "extent": "single_country", "country_codes": [code], "regions": [region[0]] if region else [],
            "qualifier": "all", "allocation": None}, quote, observed=observed)
    unique = {fact["record_id"]: fact for fact in facts}
    groups = {}
    for fact in unique.values():
        groups.setdefault(company_fact_comparison_key(fact), []).append(fact)
    for group in groups.values():
        if len({json.dumps(company_fact_comparable_value(fact), sort_keys=True) for fact in group}) > 1:
            for fact in group:
                fact["fact_status"] = "conflicting"
    return list(unique.values())
