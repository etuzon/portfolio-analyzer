"""Request-scoped public research tools, with no model or storage access.

The caller owns the REST/model budgets. This controller owns the shared eight
web-operation budget; a rendered-reader request is one application HTTP request,
not a claim about the reader provider's internal asset requests.
"""
from __future__ import annotations

from datetime import datetime, timezone
from copy import deepcopy
from dataclasses import dataclass, field
import hashlib
from html.parser import HTMLParser
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import xml.etree.ElementTree as ET
from threading import RLock
from typing import Any, Callable
from urllib.parse import urljoin, urlsplit, urlunsplit
from uuid import uuid4

import httpx

from .price_agent import _PageText
from .security_search import search_web, selected_search_provider
from .us_market_providers import RequestBudget


SOURCE_WINDOW_CHARACTERS = 40_000
SOURCE_DOCUMENT_BYTES = 1_000_000
SESSION_DOCUMENT_BYTES = 2_000_000


class ResearchFailure(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


@dataclass
class WebRequestBudget:
    """AI request budget; independent from ordinary provider refresh limits."""
    limit: int = 8
    timeout_seconds: float = 240
    used: int = 0
    _started: float | None = field(default=None, repr=False)
    _lock: Any = field(default_factory=RLock, repr=False, compare=False)

    def __post_init__(self):
        self.limit = min(8, max(1, int(self.limit)))
        self.timeout_seconds = min(240, max(1, float(self.timeout_seconds)))

    @property
    def remaining(self):
        with self._lock:
            return max(0, self.limit - self.used)

    @property
    def remaining_seconds(self):
        # Discovery metadata and planner latency before the first web action
        # must not expire a network allowance that has not been used yet.
        return self.timeout_seconds if self._started is None else max(0, self._started + self.timeout_seconds - time.monotonic())

    def consume(self, *, network=True):
        with self._lock:
            if not self.remaining:
                raise ResearchFailure("request_limit", "The research web request limit was reached.")
            if network:
                if self._started is None:
                    self._started = time.monotonic()
                if not self.remaining_seconds:
                    raise ResearchFailure("timeout", "The public-network time limit was reached. You may still inspect already retained source windows within the remaining operation limit.")
            self.used += 1


def public_source_url(value: Any, *, resolve: bool = True, resolver: Callable | None = None) -> str:
    """Check every destination, including reader-reported final URLs."""
    if not isinstance(value, str) or not 1 <= len(value) <= 2000 or any(ord(c) < 32 for c in value):
        raise ResearchFailure("invalid_source", "The source URL is invalid.")
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        if (parsed.scheme != "https" or not host or parsed.username or parsed.password
                or parsed.port not in {None, 443} or "\\" in value
                or host == "localhost" or host.endswith((".localhost", ".local", ".internal"))):
            raise ValueError()
        try:
            if not ipaddress.ip_address(host).is_global:
                raise ValueError()
        except ValueError:
            # A numeric private address must not fall through as a hostname.
            if re.fullmatch(r"[0-9.]+", host) or ":" in host:
                raise ValueError()
        if resolve:
            records = (resolver or socket.getaddrinfo)(host, 443, type=socket.SOCK_STREAM)
            addresses = [record[4][0] for record in records]
            if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
                raise ValueError()
        return urlunsplit(("https", parsed.netloc, parsed.path or "/", parsed.query, ""))
    except (ValueError, OSError, TypeError, IndexError):
        raise ResearchFailure("invalid_source", "Only public HTTPS source URLs are allowed.") from None


class _Document(_PageText):
    def __init__(self):
        super().__init__()
        self.links: list[dict[str, str]] = []
        self.structured_data: list[Any] = []
        self._script: list[str] | None = None
        self._script_size = 0
        self._anchor: dict[str, str] | None = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a" and isinstance(values.get("href"), str):
            self._anchor = {"url": values["href"], "title": ""}
        if tag == "script" and (values.get("type") == "application/ld+json" or values.get("id") == "__NEXT_DATA__"):
            self._script, self._script_size = [], 0
        super().handle_starttag(tag, attrs)

    def handle_data(self, data):
        if self._anchor is not None and not self.hidden:
            self._anchor["title"] = (self._anchor["title"] + data)[:300]
        if self._script is not None and self._script_size <= 16_000:
            self._script.append(data)
            self._script_size += len(data)
        super().handle_data(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._anchor is not None:
            if len(self.links) < 100:
                self.links.append(self._anchor)
            self._anchor = None
        if tag == "script" and self._script is not None:
            if self._script_size <= 16_000 and len(self.structured_data) < 10:
                try:
                    self.structured_data.append(json.loads("".join(self._script)))
                except ValueError:
                    pass
            self._script = None
        super().handle_endtag(tag)


def _direct_document(url: str, *, compatible: bool = False, xml_allowed: bool = False) -> dict[str, Any]:
    # Pin checked DNS just as the existing public evidence fetcher does.
    from .price_agent import _public_address
    parsed, address = _public_address(url)
    connection = http.client.HTTPSConnection(parsed.hostname, 443, timeout=20, context=ssl.create_default_context())
    connection._create_connection = lambda *_args, **_kwargs: socket.create_connection((address, 443), timeout=20)
    try:
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        # SEC rejects the generic price reader's identification on its XML
        # catalog. Use the same public identification as SEC issuer discovery,
        # before the single counted request; do not retry a rejected request.
        headers = {
            "User-Agent": "accounts-manager/1.0 contact@example.local" if xml_allowed else "AccountsManagerPriceResearch/1.0",
            "Accept": "application/xml,text/xml,text/plain" if xml_allowed else "text/html,text/plain,application/json",
        }
        if compatible:
            headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
                            "Accept-Language": "en-US,en;q=0.9"})
        connection.request("GET", target, headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise ResearchFailure("source_read_failed", "The source is unavailable or redirects; select another discovered source.")
        content_type = response.getheader("Content-Type", "").lower()
        allowed=("text/html", "text/plain", "application/json") + (("application/xml", "text/xml") if xml_allowed else ())
        if not any(kind in content_type for kind in allowed):
            raise ResearchFailure("source_read_failed", "The source is not a supported text page.")
        limit = 2_000_000 if compatible else 1_000_000
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ResearchFailure("source_read_failed", "The source exceeds the evidence size limit.")
        text = raw.decode("utf-8", errors="replace")
        document = {"url": url, "text": text, "links": [], "structured_data": []}
        if "html" in content_type:
            parser = _Document()
            parser.feed(text)
            text = "\n".join(part.strip() for part in parser.parts if part.strip() and part.strip() != "|") if compatible else " ".join(parser.parts)
            document.update(text=text, links=parser.links, structured_data=parser.structured_data)
        elif "application/json" in content_type and len(text) <= 16_000:
            try:
                document["structured_data"] = [json.loads(text)]
            except ValueError:
                pass
        return document
    finally:
        connection.close()


def fetch_research_document(url: str, settings: dict[str, Any]) -> dict[str, Any]:
    """One direct or key-free rendered-reader request, never a fallback loop."""
    # ResearchSession performs the DNS check before this adapter. Repeat syntax
    # checks here so even a direct adapter caller cannot pass a local URL.
    url = public_source_url(url, resolve=False)
    reader = str(settings.get("reader") or "auto").lower()
    parsed = urlsplit(url)
    from .sec_filing_tables import is_filing_summary, filing_summary_document
    if is_filing_summary(url):
        if reader not in {"auto", "direct", "compatible"}:
            raise ResearchFailure("invalid_request", "Use auto or direct for the SEC report catalog.")
        # Preserve transport errors. ResearchFailure is a ValueError too, and
        # must not be mislabeled as malformed XML when the SEC rejects a read.
        document = _direct_document(url, xml_allowed=True)
        try:
            return filing_summary_document(url, document["text"])
        except (ValueError, ET.ParseError):
            raise ResearchFailure("source_read_failed", "The SEC report catalog is invalid.") from None
    # Select one compatible transport before the read; never hide retries or
    # fallback requests inside one budget operation. This is HTTP, not JS.
    if reader == "compatible" or reader == "auto" and parsed.hostname in {"www.google.com", "google.com"} and re.fullmatch(r"/finance/(?:beta/)?quote/[^/]+", parsed.path):
        return {**_direct_document(url, compatible=True), "reader": "compatible"}
    if reader == "direct":
        return {**_direct_document(url), "reader": "direct"}
    if reader not in {"auto", "jina", "narrative"}:
        raise ResearchFailure("reader_not_configured", "Choose auto, jina, direct, compatible or narrative for the source reader.")
    headers = {"Accept": "application/json", "X-Respond-With": "markdown", "X-With-Links-Summary": "true",
               "X-Retain-Images": "none", "X-With-Generated-Alt": "false", "X-Timeout": "20",
               "X-No-Cache": "true", "DNT": "1"}
    # These public reports are static documents. Browser execution can time
    # out on filings or follow tracking scripts. Moody's public US action page
    # also reports a redirect status under rendering despite static HTTP200.
    # Select one static read before spending the operation.
    # Select the documented static engine before the single reader request;
    # this is not a retry or another uncounted fetch.
    sec_filing = parsed.hostname in {"www.sec.gov", "sec.gov"} and re.fullmatch(
        r"/Archives/edgar/data/[0-9]+/[0-9]+/[A-Za-z0-9_.-]+\.html?", parsed.path, re.I)
    if reader == "narrative" and not sec_filing:
        raise ResearchFailure("invalid_request", "The narrative reader supports SEC HTML filings only.")
    static_engine = reader == "narrative" or reader == "auto" and (
        parsed.hostname in {"www.ubs.com", "ubs.com"} and "/investor-relations/" in parsed.path
            and not parsed.path.lower().endswith(".pdf")
        or sec_filing
        or parsed.hostname in {"www.moodys.com", "moodys.com"}
            and parsed.path == "/web/en/us/about-us/usrating.html")
    if static_engine:
        headers["X-Engine"] = "direct"
    if sec_filing:
        # Hidden inline-XBRL context can precede the entire visible filing and
        # consume the existing 40k evidence window before its cover page.
        headers["X-Remove-Selector"] = 'ix\\:header, ix\\:hidden, [hidden], [style*="display:none"], [style*="display: none"]'
    if reader == "narrative":
        # A separate, explicit budgeted read of prose can recover descriptive
        # company facts from oversized filings. Omitted tables may contain
        # qualifications, so this projection can never establish allocations
        # or other numerical model inputs. Keep the existing byte ceilings.
        headers["X-Remove-Selector"] = "table, " + headers["X-Remove-Selector"]
        headers.pop("X-With-Links-Summary", None)
    # Only the public URL is sent. No application identity, credentials, cookies,
    # arbitrary headers, instructions, custom script or model feature is exposed.
    with httpx.Client(timeout=25, follow_redirects=False, trust_env=False) as client:
        with client.stream("GET", "https://r.jina.ai/" + url, headers=headers) as response:
            if response.status_code != 200 or "application/json" not in response.headers.get("content-type", "").lower():
                raise ResearchFailure("source_read_failed", "The rendered source reader is unavailable or blocked.")
            raw = bytearray()
            for chunk in response.iter_bytes():
                raw.extend(chunk)
                if len(raw) > 1_000_000:
                    raise ResearchFailure("source_size_limit", "The rendered response exceeds the size limit. For a SEC HTML filing, try reader=narrative for descriptive facts only, or choose another primary document.")
    payload = json.loads(raw)
    data = payload.get("data") if isinstance(payload, dict) and payload.get("code") == 200 else None
    if not isinstance(data, dict) or not isinstance(data.get("url"), str) or not isinstance(data.get("content"), str):
        raise ResearchFailure("source_read_failed", "The rendered source reader returned an invalid document.")
    if data.get("httpStatus", 200) != 200 or public_source_url(data["url"], resolve=False) != url:
        raise ResearchFailure("source_read_failed", "The rendered source reader returned a different or unavailable source.")
    return {"url": data.get("finalUrl") or data["url"], "text": data["content"], "title": data.get("title", ""),
            "links": data.get("links") or {}, "structured_data": [], "reader": "jina",
            "reader_engine": "direct" if static_engine else "rendered",
            **({"source_scope": "narrative_without_tables"} if reader == "narrative" else {})}


def search_query_matches_identity(query: str, candidate: dict[str, Any]) -> bool:
    """Bind discovery to complete registered words, allowing punctuation only."""
    if not isinstance(query, str) or not isinstance(candidate, dict):
        return False
    identifiers = [str(candidate.get(field) or "").strip() for field in ("symbol", "secondary_symbol", "name", "researched_issuer_name")]
    query_words = " " + " ".join(re.findall(r"[^\W_]+", query.casefold())) + " "
    for value in identifiers:
        words = " ".join(re.findall(r"[^\W_]+", value.casefold()))
        if words and " " + words + " " in query_words:
            return True
    from .security_identifiers import valid_cusip
    # Offering tables may print the exact six-character issuer and three-
    # character issue/check parts separately; disjoint or partial IDs fail.
    return any(valid_cusip(value.upper()) and re.search(
        r"(?<!\w)[\"']?" + re.escape(value[:6]) + r"[\"']?\s+[\"']?" + re.escape(value[6:]) + r"[\"']?(?!\w)", query, re.I)
        for value in identifiers)


class ResearchSession:
    def __init__(self, settings: dict[str, Any], budget: RequestBudget, *, search: Callable | None = None,
                 fetch: Callable | None = None, resolver: Callable | None = None):
        self.settings, self.budget = dict(settings), budget
        self._search, self._fetch, self._resolver = search or search_web, fetch or fetch_research_document, resolver
        self._sources: dict[str, dict[str, Any]] = {}
        self._evidence: dict[str, list[dict[str, Any]]] = {}
        self._documents: dict[str, dict[str, Any]] = {}
        self._latest_documents: dict[tuple[str, str], str] = {}
        self._document_bodies: dict[str, str] = {}
        self._document_bytes = 0
        self.diagnostics = {"search_requests": 0, "source_requests": 0, "read_failures": 0}

    @staticmethod
    def _key(candidate):
        key = candidate.get("security_key") if isinstance(candidate, dict) else None
        if not isinstance(key, str) or not key:
            raise ResearchFailure("invalid_request", "The research security is unavailable.")
        return key

    def _add(self, key, url, title=""):
        url = public_source_url(url, resolve=False)
        for source_id, source in self._sources.items():
            if source["key"] == key and source["url"] == url:
                return source_id
        if len(self._sources) >= 500:
            raise ResearchFailure("source_limit", "The discovered-source limit was reached.")
        source_id = "source-" + uuid4().hex
        self._sources[source_id] = {"key": key, "url": url, "title": str(title)[:300]}
        return source_id

    def _source(self, candidate, source_id):
        key = self._key(candidate)
        source = self._sources.get(source_id) if isinstance(source_id, str) else None
        if not source or source["key"] != key:
            raise ResearchFailure("invalid_source", "Select a source discovered for this security in this request.")
        return key, source

    def discover(self, candidate: dict[str, Any]) -> list[dict[str, str]]:
        """Known provider namespace hints are discovery, never verified facts."""
        key = self._key(candidate)
        market = re.sub(r"\s+", "", str(candidate.get("stock_market") or "").upper())
        symbol = str(candidate.get("symbol") or "").strip()
        asset = str(candidate.get("asset_class") or "").upper()
        if market == "PRIVATE":
            return []
        if asset == "BOND" or str(candidate.get("asset_sub_class") or "").upper() == "BOND":
            from .security_identifiers import valid_cusip, valid_isin
            cusips = set()
            for field in ("symbol", "secondary_symbol", "cusip", "isin"):
                identifier = str(candidate.get(field) or "").strip().upper()
                if valid_cusip(identifier):
                    cusips.add(identifier)
                elif identifier.startswith("US") and valid_isin(identifier) and valid_cusip(identifier[2:11]):
                    cusips.add(identifier[2:11])
            # Maintained issuer-document catalog, analogous to the official
            # TASE namespace below. This offering circular lists many stripped
            # components; prefix membership never asserts exact coverage.
            if len(cusips) != 1:
                return []
            cusip = next(iter(cusips))
            hints = []
            if cusip.startswith("88059E"):
                url = "https://s205.q4cdn.com/318912997/files/doc_downloads/irw/tva_bonds/2000-g.pdf"
                title = "TVA 2000 Series G issuer offering document; component identifiers"
                source_id = self._add(key, url, title)
                hints.append({"source_id": source_id, "url": url, "title": title, "discovery_only": True})
            # Public publishes bond pages in an exact-CUSIP namespace. A hint
            # says nothing about this page's existence or evidence quality;
            # only an actual read and exact primary header can supply a name.
            location = re.sub(r"[\W_]+", "", str(candidate.get("location") or "").casefold())
            us_scope = (location in {"us", "usa", "unitedstates", "unitedstatesofamerica"}
                        or market in {"BOND", "MANUAL", "US", "USA", "NYSE", "NASDAQ", "FINRA", "TREASURY"}
                        and str(candidate.get("currency") or "").upper() == "USD")
            if us_scope and cusip.isalnum():
                url = "https://public.com/stocks/" + cusip.lower() + "-bond"
                title = "Public exact-CUSIP bond page; unverified discovery lead"
                source_id = self._add(key, url, title)
                hints.append({"source_id": source_id, "url": url, "title": title, "discovery_only": True})
            return hints
        if market not in {"TASE", "TLV", "TELAVIV"} or asset not in {"EQUITY", "STOCK", "SHARE", "RSU"} or not re.fullmatch(r"[0-9]{5,8}", symbol) or int(symbol) <= 0:
            return []
        url = "https://market.tase.co.il/he/market_data/security/" + str(int(symbol)) + "/major_data"
        source_id = self._add(key, url, "Official TASE security page")
        hints = [{"source_id": source_id, "url": url, "title": "Official TASE security page", "discovery_only": True}]
        # Field-specific alternatives are leads only. They still spend a read
        # and pass the same exact-identity validation as any discovered source.
        for needed, url, title in (
            (candidate.get("needs_industry"), "https://www.globes.co.il/portal/instrument.aspx?quote=TASE:" + str(int(symbol)), "Globes primary security industry"),
            (candidate.get("needs_name"), "https://finance.themarker.com/stock/" + str(int(symbol)), "TheMarker primary security name"),
        ):
            if needed and "profile" in candidate.get("missing_fields", []):
                hints.insert(0, {"source_id": self._add(key, url, title), "url": url, "title": title, "discovery_only": True})
        ticker = str(candidate.get("secondary_symbol") or "").strip().upper()
        if ("profile" in candidate.get("missing_fields", []) and (candidate.get("needs_name") or candidate.get("needs_industry"))
                and re.fullmatch(r"[A-Z][A-Z0-9.-]{0,29}", ticker)):
            url = "https://www.google.com/finance/beta/quote/" + ticker + ":TLV?hl=en"
            title = "Google Finance exact mapped ticker; name and industry"
            hints.insert(0, {"source_id": self._add(key, url, title), "url": url, "title": title, "discovery_only": True})
        return hints

    def search(self, candidate: dict[str, Any], query: str = "", *, provider: str = "auto", native_search=None) -> dict[str, Any]:
        key = self._key(candidate)
        identity = [str(candidate.get(field) or "").strip() for field in ("symbol", "secondary_symbol", "name", "stock_market")]
        query = query or " ".join(value for value in identity if value) + " price date currency company industry"
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
            raise ResearchFailure("invalid_request", "A research query must contain 1 to 500 characters.")
        # Discovery can tolerate punctuation in a complete registered name or
        # ticker. Keep every word and word boundary: a suffix, subsidiary or
        # embedded ticker substring is not the same discovery identity. Source
        # facts still undergo their independent exact-entity validation.
        if not search_query_matches_identity(query, candidate):
            raise ResearchFailure("invalid_request", "Keep the security identifier or name in the search query.")
        if provider not in {"auto", "brave", "duckduckgo", "yahoo", "ai"} or provider=="ai" and not callable(native_search):
            raise ResearchFailure("invalid_request", "Choose an allowed search provider.")
        settings = self.settings if provider == "auto" else {**self.settings, "search_provider": provider}
        self.last_search_provider = "ai" if provider=="ai" else selected_search_provider(settings)
        self.budget.consume()
        self.diagnostics["search_requests"] += 1
        native={}
        if provider=="ai":
            native=native_search(query,timeout=self.budget.remaining_seconds)
            if not isinstance(native,dict) or native.get("search_executed") is not True:
                raise ResearchFailure("ai_search_unavailable","The AI search did not execute.")
            rows=native.get("sources")
        else:
            rows = self._search(query, settings)
        if not isinstance(rows, list):
            raise ResearchFailure("search_failed", "The search provider returned invalid results.")
        sources = []
        for row in rows[:10]:
            if not isinstance(row, dict):
                continue
            try:
                source_id = self._add(key, row.get("url"), row.get("title", ""))
            except ResearchFailure:
                continue
            source = self._sources[source_id]
            sources.append({"source_id": source_id, "url": source["url"], "title": source["title"]})
        return {"sources": sources, "discovery_only": True,
                "search_result_count": native.get("search_result_count",len(rows)),
                "search_provider": self.last_search_provider,"diagnostics": dict(self.diagnostics),
                **{key:native[key] for key in ("search_executed","search_query_hash","searched_at","native_model_requests","native_web_requests") if key in native}}

    @staticmethod
    def _section_arguments(query, offset):
        if query is not None and (not isinstance(query, str) or not 1 <= len(query.strip()) <= 200):
            raise ResearchFailure("invalid_request", "A document query must contain 1 to 200 characters.")
        if offset is not None and (type(offset) is not int or not 0 <= offset <= SOURCE_DOCUMENT_BYTES):
            raise ResearchFailure("invalid_request", "Choose a document offset between zero and 1000000.")

    def _retain_document(self, cache_key, document):
        # Older windows remain valid against their exact immutable source even
        # after an explicit refresh. Refuse new data instead of evicting the
        # validation context needed by already returned facts.
        digest = document["document_sha256"]
        extra = 0 if digest in self._document_bodies else document["retained_bytes"]
        if len(self._documents) >= 8 or self._document_bytes + extra > SESSION_DOCUMENT_BYTES:
            raise ResearchFailure("source_limit", "The retained-document limit for this request was reached.")
        if extra:
            self._document_bodies[digest] = document["text"]
            self._document_bytes += extra
        else:
            document["text"] = self._document_bodies[digest]
        document_id = "document-" + uuid4().hex
        document["document_id"] = document_id
        self._documents[document_id] = document
        self._latest_documents[cache_key] = document_id

    @staticmethod
    def _document_window(document, query=None, offset=None):
        text = document["text"]
        start, match_start, match_end = offset or 0, None, None
        if start >= len(text) and start != 0:
            raise ResearchFailure("source_section_not_found", "That offset is outside the retained public document.")
        if query is not None:
            match = re.search(re.escape(query.strip()), text[start:], re.I)
            if not match:
                raise ResearchFailure("source_section_not_found", "The query was not found in the retained public document.")
            match_start, match_end = start + match.start(), start + match.end()
            # Preserve one contiguous passage, with preceding source context.
            # Never stitch an identity/header onto a different section's facts.
            start = max(0, match_start - 2000)
            line = text.rfind("\n", 0, start)
            if line >= max(0, start - 1000):
                start = line + 1
        end = min(len(text), start + SOURCE_WINDOW_CHARACTERS)
        return text[start:end], {"start": start, "end": end,
            "total_characters": document["total_characters"], "retained_characters": len(text),
            "next_offset": end if end < len(text) else None,
            "match_start": match_start, "match_end": match_end, "query": query,
            "truncated": start > 0 or end < len(text)}

    def read(self, candidate: dict[str, Any], source_id: str, *, reader: str | None = None,
             query: str | None = None, offset: int | None = None) -> dict[str, Any]:
        if reader is not None and reader not in {"auto", "jina", "direct", "compatible", "narrative"}:
            raise ResearchFailure("invalid_request", "Choose an allowed page reader.")
        self._section_arguments(query, offset)
        key, source = self._source(candidate, source_id)
        cache_key = (source_id, str(reader or self.settings.get("reader") or "auto"))
        document = self._documents.get(self._latest_documents.get(cache_key)) if query is not None or offset is not None else None
        if isinstance(self.budget, WebRequestBudget):
            self.budget.consume(network=document is None)
        else:
            self.budget.consume()
        self.diagnostics["source_requests"] += 1
        try:
            # Plain reads preserve the existing explicit-refresh behavior.
            # Section reads reuse only this request's fetched public snapshot.
            if document is not None:
                return self._evidence_window(key, source_id, document, query=query, offset=offset, cached=True)
            url = public_source_url(source["url"], resolver=self._resolver)
            document = self._fetch(url, self.settings if reader is None else {**self.settings, "reader": reader})
            if not isinstance(document, dict) or not isinstance(document.get("text"), str) or not document["text"].strip():
                raise ResearchFailure("source_read_failed", "The source contains no readable evidence.")
            if re.search(r"\b(?:ERR_BLOCKED_BY_CLIENT|ERR_BLOCKED_BY_RESPONSE)\b", document["text"]):
                raise ResearchFailure("source_read_failed", "The source reader returned a blocked page.")
            actual = public_source_url(document.get("url") or url, resolver=self._resolver)
            links = []
            raw_links = document.get("links") or []
            if isinstance(raw_links, dict):
                raw_links = [{"title": title, "url": target} for title, target in raw_links.items()]
            if not isinstance(raw_links, list):
                raise ResearchFailure("source_read_failed", "The source returned invalid links.")
            for row in raw_links[:100]:
                if isinstance(row, str):
                    row = {"url": row, "title": ""}
                if not isinstance(row, dict) or not isinstance(row.get("url"), str):
                    continue
                try:
                    target = urljoin(actual, row["url"])
                    linked_source = self._add(key, target, row.get("title", ""))
                except (ResearchFailure, ValueError):
                    continue
                link_id = "link-" + uuid4().hex
                source.setdefault("links", {})[link_id] = linked_source
                # Server-owned lineage from an actually fetched document. A
                # model cannot manufacture a parent URL or an exhibit binding.
                parent = {"url": actual, "source_id": source_id}
                parents = self._sources[linked_source].setdefault("parents", [])
                if parent not in parents:
                    parents.append(parent)
                links.append({"link_id": link_id, "url": self._sources[linked_source]["url"], "title": str(row.get("title") or "")[:300]})
            structured = document.get("structured_data") or []
            if not isinstance(structured, list) or len(json.dumps(structured)) > 16_000:
                structured = []
            normalized = "\n".join(" ".join(line.split()) for line in document["text"].splitlines())
            body = normalized.encode("utf-8")
            if len(body) > SOURCE_DOCUMENT_BYTES:
                raise ResearchFailure("source_limit", "The public document exceeds the retained-source size limit.")
            retrieved_at = document.get("retrieved_at") or datetime.now(timezone.utc).isoformat()
            try:
                stamp = datetime.fromisoformat(str(retrieved_at).replace("Z", "+00:00"))
                if stamp.tzinfo is None or stamp > datetime.now(timezone.utc):
                    raise ValueError()
            except (ValueError, TypeError):
                raise ResearchFailure("source_read_failed", "The public document has an invalid retrieval timestamp.") from None
            fetched = {"url": actual, "requested_url": url, "source_id": source_id,
                        "text": normalized, "total_characters": len(normalized),
                        "retained_bytes": len(body),
                        "document_sha256": hashlib.sha256(body).hexdigest(),
                        "title": str(document.get("title") or source["title"])[:300],
                        "retrieved_at": retrieved_at, "links": links, "structured_data": structured,
                        "locale": str(document.get("locale") or self.settings.get("locale") or "")[:20],
                        "reader": str(document.get("reader") or reader or self.settings.get("reader") or "auto")[:20]}
            if document.get("reader_engine"):
                fetched["reader_engine"] = str(document["reader_engine"])[:20]
            if document.get("source_scope") in {"narrative_without_tables", "sec_filing_summary"}:
                fetched["source_scope"] = document["source_scope"]
            if source.get("parents"):
                fetched["source_parents"] = deepcopy(source["parents"])
            from .sec_filing_tables import bind_table_fragment
            parents=[self._documents[parent["document_id"]] for parent in source.get("parents",[])
                if isinstance(parent.get("document_id"),str) and parent["document_id"] in self._documents]
            if binding:=bind_table_fragment(candidate,actual,parents):
                fetched.update(source_scope="selected_table_context",sec_table_binding=binding,
                    observation_date=binding["report_period_end"],published_at=binding["published_at"])
            if document.get("reference_cache_status") in {"fresh", "cached", "refresh_failed_using_saved"}:
                fetched["reference_cache_status"] = document["reference_cache_status"]
            self._retain_document(cache_key, fetched)
            if fetched.get("source_scope")=="sec_filing_summary":
                for link in links:
                    child=self._sources[source["links"][link["link_id"]]]
                    for parent in child.get("parents",[]):
                        if parent.get("source_id")==source_id and parent.get("url")==actual:
                            parent.update(document_id=fetched["document_id"],document_sha256=fetched["document_sha256"])
            return self._evidence_window(key, source_id, fetched, query=query, offset=offset, cached=False)
        except (ValueError, OSError, httpx.HTTPError, http.client.HTTPException) as exc:
            self.diagnostics["read_failures"] += 1
            if isinstance(exc, ResearchFailure):
                raise
            raise ResearchFailure("source_read_failed", "The public source could not be read.") from None

    def _evidence_window(self, key, source_id, document, *, query=None, offset=None, cached=False):
        text, window = self._document_window(document, query=query, offset=offset)
        evidence = {name: deepcopy(value) for name, value in document.items()
                    if name not in {"text", "total_characters", "retained_bytes"}}
        evidence.update(source_id=source_id, text=text, document_window=window,
            document_context={"opening_text": document["text"][:2000], "title": document["title"]},
            cached_document=cached, evidence_id=f'{document["document_id"]}:{window["start"]}:{window["end"]}')
        self._evidence.setdefault(key, []).append(evidence)
        return evidence

    def validation_source(self, candidate, source_id, document_id):
        """Application-only full context for this exact request-bound window.

        This is not a model tool and performs no network or storage operation.
        Full-source qualifications must remain visible to financial validators.
        """
        self._source(candidate, source_id)
        document = self._documents.get(document_id) if isinstance(document_id, str) else None
        if not document or document["source_id"] != source_id:
            raise ResearchFailure("invalid_source", "The source window has no matching retained document.")
        return {name: deepcopy(value) for name, value in document.items()
                if name not in {"total_characters", "retained_bytes"}}

    def follow(self, candidate: dict[str, Any], source_id: str, link_id: str, *, reader: str | None = None,
               query: str | None = None, offset: int | None = None) -> dict[str, Any]:
        _, source = self._source(candidate, source_id)
        linked_source = source.get("links", {}).get(link_id) if isinstance(link_id, str) else None
        if not linked_source:
            raise ResearchFailure("invalid_source", "Select a link returned by the source in this request.")
        return self.read(candidate, linked_source, reader=reader, query=query, offset=offset)

    def evidence(self, candidate: dict[str, Any]) -> list[dict[str, Any]]:
        return list(self._evidence.get(self._key(candidate), []))
