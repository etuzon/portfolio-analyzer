"""Literal primary-source exposure passages, never numerical model inputs."""
from __future__ import annotations

import hashlib
import json
import re

from .risk_input_sources import US_STATE_NAMES
from .sovereign_ratings import COUNTRIES

TOPICS = {"business_geography", "revenue_geography", "investment_geography",
    "asset_geography", "currency_exposure"}
_BUSINESS = re.compile(r"\b(?:operat\w*|business|revenues?|investments?|portfolio|loans?|collateral|assets?|properties|markets?|banking|customers?|subsidiar\w*|sourcing|shipping|expenses?|liabilities|hedg\w*)\b", re.I)
_PLACE = re.compile(r"\b(?:geograph\w*|region\w*|countr\w*|metropolitan|states?|provinces?|counties|United States|U\.S\.?|Canada|foreign|global|worldwide|international|(?:located|based|covering|throughout|mainly|primarily)\s+(?:in|the|northern|southern|eastern|western))\b", re.I)
_DENOMINATION = r"denominat(?:ed|es|e|ing|ions?)"
_CURRENCY = re.compile(r"\b(?:currenc\w*|" + _DENOMINATION + r"|dollars?|euros?|USD|EUR|GBP|JPY|NOK|NIS|shekels?|foreign exchange)\b", re.I)
_CONTEXT = re.compile(r"\b(?:following table|geograph\w*|headquarters|fair value|percentage|based on|number of loans|not necessarily|may not|however|except|excluding|these properties|these loans)\b", re.I)
_FOOTNOTE = re.compile(r"^\s*(?:\([0-9a-z]+\)|\[[0-9a-z]+\]|[*†‡])", re.I)
_COVER = re.compile(r"\b(?:principal executive offices|registered (?:office|address)|cover.page|trading symbol|securities registered pursuant|exact name of registrant)\b", re.I)
_CURRENCY_SCOPE = re.compile(r"\b(?:functional currency|reporting currency|" + _DENOMINATION + r"|foreign exchange|currency risk|cross.currency|currency swap|"
    r"(?:revenues?|sales|expenses?|assets?|liabilities|borrowings?|investments?|debt)[^.!?]{0,220}(?:currenc\w*|dollars?|euros?|USD|EUR|GBP|JPY|NOK)|"
    r"(?:currenc\w*|dollars?|euros?|USD|EUR|GBP|JPY|NOK)[^.!?]{0,120}(?:revenues?|sales|expenses?|assets?|liabilities|borrowings?|investments?|debt)|"
    r"hedg\w*[^.!?]{0,120}(?:currenc\w*|exchange)|(?:currenc\w*|exchange)[^.!?]{0,120}hedg\w*)\b", re.I)
_FX_SIGNAL = re.compile(r"\b(?:foreign.currenc\w*|foreign exchange|currency risk|functional currency|reporting currency|cross.currency|currency swap|currency hedg\w*|hedg\w*[^.!?]{0,120}currenc\w*)\b", re.I)
_CURRENCY_AMOUNT_ROW = re.compile(r"(?im)^[^\n\d]{0,80}\b(USD|EUR|GBP|JPY|CHF|CAD|AUD|NZD|NOK|SEK|DKK|CNY|HKD|SGD|ILS|NIS|RON|EUROS?)\b[^\n\d]{0,20}[(−-]?\d[\d,.]*")
_NAMED_PLACE = re.compile(r"\b(?:" + "|".join(re.escape(name) for name in
    sorted({*US_STATE_NAMES, *(row['name'] for row in COUNTRIES)}, key=len, reverse=True)) + r")\b", re.I)


def _blocks(text):
    return list(re.finditer(r"\S(?:.*?\S)?[ \t]*(?=\n\s*\n|\Z)", text, re.S))


def meaningful_context(text, topic):
    """Relevance only; this does not interpret or verify financial assertions."""
    if topic not in TOPICS or len(text.strip()) < 100 or _COVER.search(text) or not _BUSINESS.search(text):
        return False
    if topic == "currency_exposure":
        if re.search(r"\binterest.rate|interest rate\b", text, re.I) and not _FX_SIGNAL.search(text):
            return False  # USD measurement of rate derivatives is not FX evidence.
        return bool(_CURRENCY.search(text) and _CURRENCY_SCOPE.search(text))
    if not _PLACE.search(text) and not _NAMED_PLACE.search(text):
        return False
    required = {"revenue_geography": r"\brevenues?|sales\b",
        "investment_geography": r"\binvestments?|portfolio\b",
        "asset_geography": r"\bassets?|collateral|properties|loans?\b"}.get(topic)
    return not required or bool(re.search(required, text, re.I))


def _context_owned_ranges(text, legal):
    """Own-report scope for literal context, separate from normalized facts."""
    from .company_risk_facts import issuer_owned_ranges
    yield from issuer_owned_ranges(text, legal)


def _owned_passage(text, start, end, legal):
    """Allow paragraph/list boundaries, never an unowned nonempty fragment."""
    cursor = start
    for begin, finish in _context_owned_ranges(text, legal):
        if finish <= cursor or begin >= end:
            continue
        if begin > cursor and text[cursor:min(begin, end)].strip():
            return False
        cursor = max(cursor, finish)
        if cursor >= end:
            return True
    return not text[cursor:end].strip()


def _ranked_context_candidates(text):
    candidates = []
    for block in _blocks(text):
        quote = block[0]
        if not 100 <= len(quote) <= 8000:
            continue
        for topic in sorted(TOPICS):
            if meaningful_context(quote, topic):
                score = (5 if re.search(r"geograph\w*|functional currency|currency risk|foreign exchange|portfolio composition", quote, re.I) else 0)
                score += 2 if topic != "business_geography" else 0
                score += 6 if block.start() < 50000 else 0  # Annual business overview before narrower notes.
                if topic == "currency_exposure":
                    # Prefer the issuer's accounting/denomination disclosure
                    # to general macro-volatility prose, including when it is
                    # explicitly a prospective investment policy.
                    direct = re.search(r"\b(?:functional|reporting|presentation)\s+currenc\w*|\b" + _DENOMINATION + r"\b", quote, re.I)
                    score += 12 if direct else 0
                    currencies = { {"NIS": "ILS", "EURO": "EUR", "EUROS": "EUR"}.get(code.upper(), code.upper())
                                  for code in _CURRENCY_AMOUNT_ROW.findall(quote)}
                    monetary = re.search(r"\bmonetary\s+(?:assets?|liabilities)|\bbalance[ -]sheet\s+exposure", quote, re.I)
                    units = re.search(r"\b(?:thousands?|millions?|billions?)\b", quote, re.I)
                    if monetary and units and len(currencies) >= 2:
                        # An observed currency balance table is more useful
                        # than another accounting-policy paragraph. This is
                        # a navigation hint only, never a verified allocation.
                        score += 32
                    if not direct and re.search(r"\b(?:Brexit|macroeconomic|global economy|world trade)\b", quote, re.I):
                        score -= 8
                else:
                    observed = re.search(r"geograph\w*[^.!?]{0,180}(?:composition|concentration|distribution|collateral|loans?|fair value)|(?:composition|concentration|distribution|collateral)[^.!?]{0,180}geograph\w*", quote, re.I)
                    # Observed portfolio/collateral composition is a different
                    # fact from permission to make investments in a region.
                    score += 14 if observed else 0
                    if observed and re.search(r"\b(?:following tables?|tables? (?:below|presents?|provides?|shows?|summari[sz]es?))\b", quote, re.I):
                        score += 20  # Prefer the actual composition table to a cross-reference or risk discussion.
                    if not observed and re.search(r"\b(?:strategy|guidelines|seek|target|intend|expect|may invest)\b", quote, re.I):
                        score -= 8
                if topic != "currency_exposure" and re.search(
                        r"(?:cannot|impracticable|not meaningful)[^.!?]{0,150}(?:geograph\w*|attribut)|geograph\w*[^.!?]{0,150}(?:cannot|impracticable|not meaningful)", quote, re.I):
                    score += 12  # An explicit allocation limitation is useful evidence.
                score -= 3 if re.search(r"risk factors|principal executive offices|forward.looking statements", quote, re.I) else 0
                candidates.append((score, block.start(), topic))
    return sorted(candidates, key=lambda row: (-row[0], row[2] != "currency_exposure", row[1]))


def context_section_hints(text, *, limit=8):
    """Offsets only: a planner must actually read the contiguous section."""
    hints, seen = [], set()
    ranked = _ranked_context_candidates(text)
    lanes = [[row for row in ranked if row[2] == "currency_exposure"],
        [row for row in ranked if row[2] != "currency_exposure"]]
    while any(lanes) and len(hints) < limit:
        for lane in lanes:
            while lane:
                _, offset, topic = lane.pop(0)
                if any(abs(offset-prior) < 1800 for prior in seen):
                    continue
                seen.add(offset)
                hints.append({"offset": max(0, offset-500), "topic": topic,
                    "fields": ["reported_exposure_context"]})
                break
            if len(hints) == limit:
                break
    return hints


def recover_exposure_context_records(source, window, candidate, *, source_records, limit=6):
    """Retain only complete, already-returned passages after a typed interruption.

    Hints rank passages within this window. They never authorize reading another
    section, publishing a numerical input, or bypassing the quotation validator.
    """
    text = str(window.get("text") or "")
    blocks = _blocks(text)
    records, seen = [], set()
    for hint in context_section_hints(text, limit=limit):
        for block in blocks:
            if max(0, block.start()-500) != hint["offset"]:
                continue
            proposal = {"security_key": candidate.get("security_key"), "source_id": source.get("source_id"),
                        "topic": hint["topic"], "evidence_quote": block[0]}
            record = exposure_context_record(source, window, candidate, proposal, source_records=source_records)
            if record and record["record_id"] not in seen:
                records.append(record)
                seen.add(record["record_id"])
            if len(records) >= limit:
                return records
    return records


def prioritize_recovered_context_records(records, *, limit=6):
    """Apply the passage cap after comparing all already-read windows."""
    unique = {record["record_id"]: record for record in records}

    def rank(record):
        fact = record["value"][0]
        topic = fact["value"]["topic"]
        scores = [score for score, _, found_topic in _ranked_context_candidates(fact["evidence_quote"]) if found_topic == topic]
        return (-max(scores, default=-1), topic != "currency_exposure", record["record_id"])

    ranked = sorted(unique.values(), key=rank)
    lanes = [[record for record in ranked if record["value"][0]["value"]["topic"] == "currency_exposure"],
             [record for record in ranked if record["value"][0]["value"]["topic"] != "currency_exposure"]]
    selected = []
    while any(lanes) and len(selected) < limit:
        for lane in lanes:
            if lane and len(selected) < limit:
                selected.append(lane.pop(0))
    return selected


def exposure_context_record(source, window, candidate, proposal, *, source_records):
    """Copy complete source context from an actually returned immutable window.

    Topic is organizational metadata only. Financial meaning, denominators,
    strategy and qualifications remain the literal source's wording.
    """
    from .risk_input_sources import _day, _record, sec_filing_url_identity

    if (not isinstance(proposal, dict)
            or not isinstance(source.get("document_id"), str) or not source["document_id"]
            or not isinstance(source.get("document_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", source["document_sha256"])
            or set(proposal) != {"security_key", "source_id", "topic", "evidence_quote"}
            or proposal.get("security_key") != candidate.get("security_key")
            or proposal.get("source_id") != source.get("source_id")
            or source.get("document_id") != window.get("document_id")
            or source.get("document_sha256") != window.get("document_sha256")):
        return None
    topic, quote = proposal.get("topic"), proposal.get("evidence_quote")
    if topic not in TOPICS or not isinstance(quote, str) or not 100 <= len(quote) <= 8000:
        return None
    issuer_id = candidate.get("researched_issuer_id")
    table_binding = None
    if source.get("source_scope") == "selected_table_context":
        from .sec_filing_tables import selected_table_binding
        table_binding = selected_table_binding(source, candidate)
        if not table_binding or table_binding != window.get("sec_table_binding"):
            return None
        if (table_binding.get("issuer_id") != issuer_id
                or table_binding.get("report_period_end") != source.get("observation_date")
                or table_binding.get("published_at") != source.get("published_at")):
            return None
    else:
        issuers = {row["value"] for row in source_records if row.get("field") == "issuer_id"}
        if not issuer_id or issuers != {issuer_id}:
            return None
    filing = sec_filing_url_identity(source.get("url"))
    # This lane initially supports independently bound SEC primary filings.
    # Other source types retain their existing normalized evidence validators.
    if not filing or filing[0] != issuer_id:
        return None
    binding = next((lead for record in candidate.get("source_evidence", [])
        if record.get("field") == "filing_sources" for lead in record.get("value", [])
        if lead.get("url") == (table_binding["primary_url"] if table_binding else source.get("url"))), None)
    if not binding or any(binding.get(key) and binding[key] != source.get(source_key)
            for key, source_key in (("as_of", "observation_date"), ("published_at", "published_at"))):
        return None
    if any(source.get(key) and not _day(source[key]) for key in ("published_at", "observation_date")):
        return None
    raw = str(source.get("text") or "")
    returned = str(window.get("text") or "")
    window_meta = window.get("document_window") or {}
    window_start, window_end = window_meta.get("start"), window_meta.get("end")
    if (type(window_start) is not int or type(window_end) is not int
            or not 0 <= window_start < window_end <= len(raw)
            or raw[window_start:window_end] != returned):
        return None
    pattern = r"\s+".join(re.escape(word) for word in quote.split())
    selected = re.search(pattern, returned)
    if not selected:
        return None
    blocks = _blocks(raw)
    chosen = [index for index, block in enumerate(blocks)
        if block.start() < window_start+selected.end() and block.end() > window_start+selected.start()]
    if not chosen:
        return None
    first, last = min(chosen), max(chosen)
    # Paragraph boundaries preserve qualifications omitted by a model. Table
    # explanations and adjoining footnotes carry denominators and caveats.
    table = len(re.findall(r"(?m)^.*\d.*$", raw[blocks[first].start():blocks[last].end()])) >= 3
    if table:
        while first > 0 and _CONTEXT.search(blocks[first-1][0]) and last-first < 5:
            first -= 1
        while last+1 < len(blocks) and (_FOOTNOTE.search(blocks[last+1][0]) or _CONTEXT.search(blocks[last+1][0])) and last-first < 7:
            last += 1
    elif first > 0 and re.match(r"(?:These|Those|Such|This|They|Their)\b", blocks[first][0], re.I):
        first -= 1
    if last+1 < len(blocks) and re.match(r"(?:However|Except|Excluding|This (?:statement|information)|The (?:above|preceding))\b", blocks[last+1][0], re.I):
        last += 1
    elif (last+1 < len(blocks) and topic == "currency_exposure"
            and re.match(r"(?:One|Certain|Some|The (?:Company|Partnership) has (?:a|one|certain) subsidiar\w*)\b", blocks[last+1][0], re.I)
            and _CURRENCY.search(blocks[last+1][0])):
        last += 1
    start, end = blocks[first].start(), blocks[last].end()
    if not table_binding:
        legal = candidate.get('researched_issuer_name') or candidate.get('name') or ''
        selected_start, selected_end = window_start+selected.start(), window_start+selected.end()
        owner = next(((begin, finish) for begin, finish in _context_owned_ranges(raw, legal)
            if begin <= selected_start and finish >= selected_end), None)
        if owner is None:
            return None
        # Legal headings need not have blank lines. Do not borrow a later
        # issuer's owner for an earlier line, or attach another issuer's text
        # while expanding an otherwise complete prose paragraph.
        if table and (start < owner[0] or end > owner[1]):
            return None
        start, end = max(start, owner[0]), min(end, owner[1])
        while start < end and raw[start].isspace():
            start += 1
        while end > start and raw[end-1].isspace():
            end -= 1
    passage = raw[start:end]
    if not 100 <= len(passage) <= 12000 or " ".join(passage.split()) not in " ".join(returned.split()):
        return None
    if not meaningful_context(passage, topic):
        return None
    # A different registrant heading inside a combined document cannot lend
    # that registrant's descriptions to the bound issuer.
    if not table_binding and not _owned_passage(raw, start, end,
            candidate.get("researched_issuer_name") or candidate.get("name") or ""):
        return None
    fact = {"fact_type": "reported_exposure_context", "value": {"topic": topic, "scope": "source_excerpt"},
        "issuer_id": issuer_id, "source_id": source["source_id"], "source_url": source["url"],
        "source_kind": source.get("source_kind", "regulatory"), "evidence_quote": passage,
        "retrieved_at": source["retrieved_at"], "as_of": None,
        "published_at": source.get("published_at"), "report_period_end": source.get("observation_date"),
        "source_scope": source.get("source_scope", "full_document"),
        "document_id": source["document_id"], "document_sha256": source["document_sha256"],
        "returned_window": {"evidence_id": window.get("evidence_id"),
            "start": window_meta.get("start"), "end": window_meta.get("end"),
            "sha256": hashlib.sha256(returned.encode()).hexdigest()},
        "source_span": {"start": start, "end": end},
        "model_eligibility": "descriptive_only", "verification_status": "provenance_verified",
        "verification_scope": "quotation_only", "fact_status": "source_excerpt",
        "basis": "literal_reported_exposure_context", "units": "source_text"}
    if table_binding:
        fact["sec_table_binding"] = dict(table_binding)
    identity = {key: fact[key] for key in ("issuer_id", "source_url", "evidence_quote", "report_period_end", "published_at", "source_scope")}
    fact["record_id"] = "exposure-context-" + hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24]
    return _record("company_facts", [fact], {**source, "evidence_quote": passage}, basis="literal_reported_exposure_context")
