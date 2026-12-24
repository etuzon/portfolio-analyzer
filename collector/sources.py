"""Blinded acquisition only. The caller seals *every* fetch before parsing.

Consume these generators incrementally. A partial scan yields recoverable material
and then raises SourceError. Never advance a coverage checkpoint on that error.
Time filtering has a lower bound only, so late evidence stays distinguishable.
No network client, credentials, application dependencies or financial decisions.
"""
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as XML
from zoneinfo import ZoneInfo

Fetch = Callable[[str], bytes]
DATA = "https://data.sec.gov"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data"
ATOM = "{http://www.w3.org/2005/Atom}"
FORMS = re.compile(r"(?:(?:NT )?(?:10-[KQ]T?|20-F|40-F)|[68]-K|15(?:-\w+)?|25(?:-NSE)?)(?:/A)?")
ACCESSION = re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")


class SourceError(ValueError):
    """Incomplete or untrusted source. Never embed external content in errors."""


# Only handle malformed source material and transport failures here. In
# particular, errors sealing bytes in the caller must abort the operation.
_INVALID = (ValueError, LookupError, TypeError, OverflowError, XML.ParseError,
            AttributeError, RecursionError)


def _url(order, url):
    if not isinstance(url, str) or not url.isascii() or re.search(r"[\x00-\x20\x7f\\#]", url):
        raise SourceError("unsafe link")
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc != parts.hostname
            or parts.hostname not in order["hosts"] or not parts.hostname):
        raise SourceError("unapproved origin")
    return url


def _instant(value, *, rss=False):
    if not isinstance(value, str):
        return None
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                        r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-5][0-9])", value):
            stamp = datetime.fromisoformat(value)
        elif rss:
            stamp = parsedate_to_datetime(value)
        else:
            return None
        if stamp.tzinfo is not None:
            return stamp.astimezone(UTC)
    except _INVALID:
        pass
    return None


def _utc(stamp):
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise SourceError("ambiguous JSON")
    return result


def _json(raw):
    result = json.loads(raw, object_pairs_hook=_object)
    if not isinstance(result, dict):
        raise SourceError("invalid object")
    return result


def _same_cik(value, cik):
    if not re.fullmatch("[0-9]{1,10}", str(value)) or str(value).zfill(10) != cik:
        raise SourceError("issuer mismatch")


def _filename(name):
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", name):
        raise SourceError("invalid filing filename")
    return name


def _base(cik, accession):
    if not ACCESSION.fullmatch(accession):
        raise SourceError("invalid accession")
    return f"{ARCHIVE}/{int(cik)}/{accession.replace('-', '')}/"


def _field(rows, key, i):
    values = rows.get(key)
    if isinstance(values, list) and i < len(values) and isinstance(values[i], str):
        return values[i] or None
    return None


def period_issue(event, observed=None):
    """Only periodic filings must describe an already ended reporting period."""
    form = (event.get("form") or "").removesuffix("/A")
    if form not in ("10-K", "10-Q", "10-KT", "10-QT", "40-F", "20-F"):
        return None
    period = event.get("period")
    if not period:
        return "period_missing"
    try:
        if date.fromisoformat(period).isoformat() != period:
            return "period_invalid"
    except (TypeError, ValueError):
        return "period_invalid"
    # Discovery normalizes accepted and observed to UTC and filed to ISO date.
    # Do not infer a fiscal calendar, or reject a filing for an earlier year.
    for stamp in (event["filed"], event["accepted"], observed):
        if stamp and period > stamp[:10]:
            return "period_after_source"
    return None


def _sec(order, fetch, start):
    cik = order["cik"]
    if not re.fullmatch("[0-9]{10}", cik) or not int(cik):
        raise SourceError("invalid CIK")
    root = f"{DATA}/submissions/"
    main = _json(fetch(_url(order, root + f"CIK{cik}.json")))
    _same_cik(main["cik"], cik)
    entries = main["filings"]
    # No exclusion by page dates, which can be incomplete or later corrected.
    pages = [(None, None)]
    files = entries.get("files")
    failed = not isinstance(files, list)
    for entry in files if isinstance(files, list) else ():
        try:
            name = entry["name"]
            if not re.fullmatch(rf"CIK{cik}-submissions-[0-9]+\.json", name):
                raise SourceError("invalid history name")
            pages.append((name, entry.get("filingCount")))
        except _INVALID:
            failed = True

    seen = {}
    for name, count in pages:
        try:
            rows = _json(fetch(_url(order, root + name))) if name else entries["recent"]
            if "cik" in rows:
                _same_cik(rows["cik"], cik)
            accessions = rows["accessionNumber"]
            if not isinstance(accessions, list):
                raise SourceError("invalid submissions")
            if count is not None and count != len(accessions):
                failed = True
            if any(not isinstance(rows.get(key), list) or len(rows[key]) != len(accessions)
                   for key in ("form", "filingDate", "primaryDocument", "acceptanceDateTime", "reportDate")):
                failed = True
        except (*_INVALID, OSError):
            failed = True
            continue
        for i, accession in enumerate(accessions):
            try:
                form = _field(rows, "form", i)
                if not form or form.strip() != form or form.upper() != form:
                    # The accession can still lead to the original submission.
                    # Preserve it without guessing a form or clearing the bundle.
                    failed = True
                elif not FORMS.fullmatch(form):
                    continue
                accepted = _instant(_field(rows, "acceptanceDateTime", i))
                try:
                    filing_day = _field(rows, "filingDate", i)
                    filed = date.fromisoformat(filing_day)
                    if filed.isoformat() != filing_day:
                        raise SourceError("ambiguous date")
                except _INVALID:
                    filed = None
                if accepted and filed and accepted < start and filed < start.date():
                    continue
                base = _base(cik, accession)
                try:
                    url = base + _filename(_field(rows, "primaryDocument", i))
                except _INVALID:
                    # Still acquire the complete submission and every attachment.
                    url = base + accession + ".txt"
                    failed = True
                if accepted is None or filed is None:
                    failed = True
                period = _field(rows, "reportDate", i)
                event = dict(identity=accession, cik=cik, form=form, url=url, published=None,
                             filed=filed.isoformat() if filed else None, accepted=_utc(accepted),
                             eastern=accepted.astimezone(ZoneInfo("America/New_York")).date().isoformat()
                             if accepted else None,
                             period=period, items=_field(rows, "items", i))
                try:
                    if period_issue(event) or (period and date.fromisoformat(period).isoformat() != period):
                        failed = True
                except ValueError:
                    failed = True
                if accession in seen:
                    if seen[accession] == event:
                        continue
                    failed = True
                seen[accession] = event
                yield event
            except _INVALID:
                failed = True
    if failed:
        raise SourceError("incomplete submissions history")


class _NoDtd(XML.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise SourceError("DTD forbidden")


def _issuer(order, fetch, start):
    page = _url(order, order["feed"])
    visited = set()
    seen = {}
    failed = False
    while page:
        if page in visited or len(visited) >= 100:
            raise SourceError("issuer pagination incomplete")
        visited.add(page)
        root = XML.fromstring(fetch(page), parser=XML.XMLParser(target=_NoDtd()))
        atom = root.tag == ATOM + "feed"
        if atom:
            channel, items = root, root.findall(ATOM + "entry")
        elif root.tag == "rss" and len(root.findall("channel")) == 1:
            channel = root.find("channel")
            items = channel.findall("item")
        else:
            raise SourceError("unsupported feed")
        if any("{http://www.w3.org/XML/1998/namespace}base" in node.attrib for node in root.iter()):
            raise SourceError("unsupported feed base")
        if any(node.tag.rsplit("}", 1)[-1] in ("entry", "item") and
               node.tag != (ATOM + "entry" if atom else "item") for node in channel):
            failed = True
        for item in items:
            try:
                dates = item.findall(ATOM + "published" if atom else "pubDate")
                published = _instant(dates[0].text, rss=not atom) if len(dates) == 1 else None
                if published and published < start:
                    continue
                if published is None:
                    # An updated time cannot substitute for first publication.
                    failed = True
                if atom:
                    links = item.findall(ATOM + "link")
                    targets = [x.get("href") for x in links if x.get("rel", "alternate") == "alternate"]
                    # An external Atom content resource may be the only original.
                    # An alternate can be a summary or a landing page.
                    targets.extend(x.get("src") for x in item.findall(ATOM + "content") if "src" in x.attrib)
                    extras = [x.get("href") for x in links if x.get("rel") == "enclosure"]
                else:
                    targets = [x.text for x in item.findall("link")]
                    extras = [x.get("url") for x in item.findall("enclosure")]
                urls = []
                for href in targets + extras:
                    try:
                        if not href or not href.strip() or re.search(r"[\r\n\t]", href):
                            raise SourceError("invalid link")
                        urls.append(_url(order, urljoin(page, href.strip())))
                    except _INVALID:
                        failed = True
                if not targets or not urls:
                    failed = True
                if not urls:
                    continue
                identity = (item.findtext(ATOM + "id" if atom else "guid") or "").strip() or urls[0]
                event = dict(identity=identity, form="announcement", url=urls[0], enclosures=urls[1:],
                             published=_utc(published), accepted=None, filed=None)
                if identity in seen:
                    if seen[identity] == event:
                        continue
                    failed = True
                seen[identity] = event
                yield event
            except _INVALID:
                failed = True
        next_links = [x.get("href") for x in channel.findall(ATOM + "link")
                      if x.get("rel") in ("next", "prev-archive")]
        if len(next_links) > 1 or (next_links and not next_links[0]):
            raise SourceError("ambiguous pagination")
        page = _url(order, urljoin(page, next_links[0])) if next_links else None
    if failed:
        raise SourceError("incomplete announcement feed")


def discover(order: dict, fetch: Fetch) -> Iterator[dict]:
    start = _instant(order["start"])
    if not start:
        raise SourceError("invalid start")
    try:
        if order["source"] == "sec":
            yield from _sec(order, fetch, start)
        elif order["source"] == "issuer":
            yield from _issuer(order, fetch, start)
        else:
            raise SourceError("unknown source")
    except (*_INVALID, OSError):
        raise SourceError("source scan incomplete") from None


def _blocked(raw):
    """Catch common HTTP 200 tombstones. An absence of these markers is not proof."""
    sample = raw[:32768].lower()
    if len(raw) == len(sample) and re.search(rb"<html\b", sample):
        # A script loader with no release text can return a successful status.
        body = re.sub(rb"<(head|script|style)\b[^>]*>.*?</\1\s*>", b" ", sample, flags=re.S)
        if not re.sub(rb"<[^<>]*>", b" ", body).strip():
            return True
    visible = b" ".join(re.sub(rb"<[^<>]{0,1024}>", b" ", sample).split())[:600]
    return bool(re.search(
        rb"\b(access (?:is )?denied|request (?:blocked|rate threshold exceeded)|"
        rb"undeclared automated tool|forbidden|(?:page|document|file|release) not found|"
        rb"404 not found|410 gone|service unavailable|too many requests|"
        rb"(?:enable|turn on) javascript|javascript (?:is )?(?:required|disabled)|"
        rb"verify (?:that )?you are (?:a )?human|"
        rb"(?:page|document|file|release|content) (?:has been removed|is no longer available))\b",
        visible))


def _text_hash(payload):
    # Normalize transfer whitespace for comparison only. The journal preserves
    # both raw replies, including line endings and transport wrappers.
    return sha256(payload.strip().replace(b"\r\n", b"\n").replace(b"\r", b"\n")).digest()


def _embedded_text(body, event, names):
    expected = {}
    blocks = re.split(rb"(?im)^<DOCUMENT>[ \t]*\r?$", body)[1:]
    if len(blocks) != len(names):
        raise SourceError("ambiguous submission blocks")
    for block, name in zip(blocks, names):
        metadata, opened, content = block.partition(b"<TEXT>")
        payload, closed, tail = content.rpartition(b"</TEXT>")
        if (not opened or not closed or not payload.strip()
                or tail.strip() != b"</DOCUMENT>"
                or re.findall(rb"(?im)^<FILENAME>([^\r\n]+)", metadata) != [name.encode()]):
            raise SourceError("invalid submission payload")
        if name == event["url"].rsplit("/", 1)[1]:
            if (re.findall(rb"(?im)^<TYPE>([^\r\n]+)", metadata) != [event["form"].encode()]
                    or re.findall(rb"(?im)^<SEQUENCE>([^\r\n]+)", metadata) != [b"1"]):
                raise SourceError("primary filing identity mismatch")
        # Binary attachments are encoded in the submission. Comparing those
        # bytes directly to the served file would raise a false discrepancy.
        if not name.lower().endswith((".htm", ".html", ".xhtml", ".txt", ".xml", ".xsd", ".csv")):
            continue
        payload = payload.strip()
        hashes = {_text_hash(payload)}
        if payload.startswith(b"<XML>") and payload.endswith(b"</XML>"):
            hashes.add(_text_hash(payload[5:-6]))
        expected[name] = hashes
    return expected


def _filer_ciks(header):
    # The same header may also identify a subject company or a reporting
    # owner. Only COMPANY DATA under a FILER role identifies a co-filer.
    filers = []
    section = None
    for line in header.splitlines():
        line = line.strip()
        if line == b"FILER:":
            filers.append([])
            section = "filer"
        elif line == b"COMPANY DATA:" and section == "filer":
            section = "company"
        elif line.endswith(b":"):
            section = None
        elif section == "company" and line.startswith(b"CENTRAL INDEX KEY:"):
            filers[-1].append(line.split(b":", 1)[1].strip())
    if any(len(keys) != 1 or not re.fullmatch(rb"[0-9]{10}", keys[0]) for keys in filers):
        raise SourceError("ambiguous filer")
    return {keys[0] for keys in filers}


def _check_submission(raw, event, names):
    cik, accession = event["cik"], event["identity"]
    header, marker, body = raw.partition(b"</SEC-HEADER>")
    if (not marker or b"<SEC-HEADER>" not in header or not FORMS.fullmatch(event["form"] or "")
            or re.findall(rb"(?m)^[ \t]*ACCESSION NUMBER:[ \t]*([\d-]+)\r?$", header) != [accession.encode()]
            or cik.encode() not in _filer_ciks(header)):
        raise SourceError("filing mismatch")
    # EDGAR's SGML header is Eastern wall time, while submissions supplies a
    # zoned instant. Convert that instant, never infer a UTC offset from a date.
    accepted = _instant(event["accepted"])
    local = accepted.astimezone(ZoneInfo("America/New_York")) if accepted else None
    expected = {
        b"CONFORMED SUBMISSION TYPE:": event["form"],
        b"CONFORMED PERIOD OF REPORT:": (event["period"] or "").replace("-", ""),
        b"FILED AS OF DATE:": (event["filed"] or "").replace("-", ""),
        b"<ACCEPTANCE-DATETIME>": local.strftime("%Y%m%d%H%M%S") if local else None,
        b"PUBLIC DOCUMENT COUNT:": str(len(names)),
    }
    for label, value in expected.items():
        fields = re.findall(rb"(?im)^[ \t]*" + re.escape(label) + rb"([^\r\n]*)", header)
        if label == b"CONFORMED PERIOD OF REPORT:" and not value and not fields:
            continue
        if not value or [s.strip() for s in fields] != [value.encode()]:
            raise SourceError("conflicting submission metadata")
    if (not names or len(set(names)) != len(names)
            or len(names) != len(re.findall(rb"(?im)^<DOCUMENT>\s*$", body))
            or len(names) != len(re.findall(rb"(?im)^</DOCUMENT>\s*$", body))
            or (b"<SEC-DOCUMENT>" in header and not body.rstrip().endswith(b"</SEC-DOCUMENT>"))):
        raise SourceError("incomplete submission")
    return _embedded_text(body.rstrip().removesuffix(b"</SEC-DOCUMENT>"), event, names)


def _generated(name, accession, submitted):
    """Directory additions made by EDGAR, only when absent from the submission."""
    if name in {accession + suffix for suffix in (
            ".txt", "-index.htm", "-index.html", "-index-headers.html", "-xbrl.zip")}:
        return True
    if name in {"FilingSummary.xml", "Financial_Report.xlsx", "MetaLinks.json", "report.css", "Show.js"}:
        return True
    return bool(re.fullmatch(r"R[0-9]+\.(htm|xml)", name)
                or name in {doc.replace(".", "_") + ".xml" for doc in submitted if doc.endswith(".htm")})


def documents(order: dict, event: dict, fetch: Fetch) -> Iterator[tuple[str, bytes]]:
    """Acquire original bytes, not just links to a mutable report viewer."""
    urls = [event["url"]]
    sec = order["source"] == "sec"
    if sec:
        cik, accession = order["cik"], event["identity"]
        _same_cik(event["cik"], cik)
        base = _base(cik, accession)
        if not event["url"].startswith(base):
            raise SourceError("wrong archive")
        _filename(event["url"][len(base):])
        submission = base + accession + ".txt"
        facts = f"{DATA}/api/xbrl/companyfacts/CIK{cik}.json"
        listing = base + "index.json"
        index = base + accession + "-index.html"
        urls.extend([submission, index, facts, listing])
    elif order["source"] == "issuer":
        urls.extend(event["enclosures"])
    else:
        raise SourceError("unknown source")
    tried = set()
    failed = False
    names = []
    expected, retained = {}, {}
    # Reconcile in both directions. A truncated submission can still contain
    # syntactically complete blocks while silently omitting an entire exhibit.
    for url in urls:
        if url in tried:
            continue
        tried.add(url)
        try:
            raw = fetch(_url(order, url))
            if not raw or not raw.strip():
                raise SourceError("empty document")
            yield url, raw
            if _blocked(raw) or (not sec and url == order["feed"]):
                failed = True
            if sec and url == submission:
                for entry in re.findall(rb"(?im)^<FILENAME>([^\r\n]+)", raw):
                    try:
                        name = _filename(entry.decode("ascii").strip())
                        names.append(name)
                        urls.append(base + name)
                    except _INVALID:
                        failed = True
                expected = _check_submission(raw, event, names)
                if event["url"][len(base):] not in names:
                    failed = True
            elif sec and url == facts:
                data = _json(raw)
                _same_cik(data["cik"], cik)
                if not isinstance(data["facts"], dict) or not data["facts"]:
                    failed = True
            elif sec and url == listing:
                directory = _json(raw)["directory"]
                if directory.get("name", "").rstrip("/") != urlsplit(base).path.rstrip("/"):
                    failed = True
                listed = set()
                for entry in directory["item"]:
                    try:
                        name = _filename(entry["name"])
                        if name in listed:
                            failed = True
                        listed.add(name)
                        if name not in names and not _generated(name, accession, names):
                            urls.append(base + name)
                            failed = True
                    except _INVALID:
                        failed = True
                if (event["url"][len(base):] not in listed or accession + ".txt" not in listed
                        or not set(names).issubset(listed)):
                    failed = True
            elif sec and url == index:
                if accession.encode() not in raw:
                    failed = True
            elif sec:
                retained[url[len(base):]] = _text_hash(raw)
        except (*_INVALID, OSError):
            failed = True
    if failed or any(retained.get(name) not in hashes for name, hashes in expected.items()):
        raise SourceError("incomplete or conflicting document bundle")
