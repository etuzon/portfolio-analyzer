"""Invented EDGAR and issuer wire data. No transport or application imports."""
import json

import pytest

from collector.sources import SourceError, discover, documents


START = "2027-01-01T00:00:00Z"
END = "2027-07-01T00:00:00Z"
CIK = "0000000001"
ACCESSION = "0000000012-27-000003"  # filing agent differs from issuer
SEC = dict(source="sec", cik=CIK, start=START, end=END, hosts=["data.sec.gov", "www.sec.gov"])
SUB = "https://data.sec.gov/submissions/"
MAIN = SUB + f"CIK{CIK}.json"
HISTORY = f"CIK{CIK}-submissions-001.json"
DIR = "/Archives/edgar/data/1/000000001227000003"
ARCHIVE = "https://www.sec.gov" + DIR + "/"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json"
ISSUER = dict(source="issuer", feed="https://issuer.invalid/news", start=START, end=END,
              hosts=["issuer.invalid", "cdn.invalid"])
FEED = ISSUER["feed"]


def blob(obj):
    return json.dumps(obj).encode()


def rows(accession=ACCESSION, form="8-K"):
    return dict(accessionNumber=[accession], form=[form], filingDate=["2027-01-04"],
                acceptanceDateTime=["2027-01-04T00:01:00.000Z"], reportDate=["2026-12-31"],
                primaryDocument=["result.htm"], items=["2.02"])


def main(recent=None, files=None, cik=CIK):
    return blob(dict(cik=cik, filings=dict(recent=rows() if recent is None else recent,
                                           files=[] if files is None else files)))


def results_then_error(stream):
    found = []
    with pytest.raises(SourceError):
        found.extend(stream)
    return found


def bundle(form="8-K", accepted="20270103190100", filed="20270104"):
    names = ["result.htm", "sales-ex99.htm"]
    body = "".join(
        f"<DOCUMENT>\r\n<FILENAME>{name}\r\n<TYPE>{kind}\r\n<SEQUENCE>{index}\r\n"
        f"<TEXT>\r\n{content}\r\n</TEXT>\r\n</DOCUMENT>\r\n"
        for index, (name, kind, content) in enumerate(
            zip(names, (form, "EX-99"), ("ORIGINAL SALES", "sales exhibit")), 1))
    header = (f"<SEC-HEADER>\n<ACCEPTANCE-DATETIME>{accepted}\nACCESSION NUMBER:\t{ACCESSION}\n"
              f"CONFORMED SUBMISSION TYPE:\t{form}\nPUBLIC DOCUMENT COUNT:\t2\n"
              f"CONFORMED PERIOD OF REPORT:\t20261231\nFILED AS OF DATE:\t{filed}\n"
              f"FILER:\n\tCOMPANY DATA:\n\t\tCENTRAL INDEX KEY:\t{CIK}\n</SEC-HEADER>\n")
    return {
        ARCHIVE + ACCESSION + ".txt": (header + body).encode(),
        ARCHIVE + ACCESSION + "-index.html": ACCESSION.encode(),
        ARCHIVE + "index.json": blob({"directory": {"name": DIR, "item": [
            {"name": name} for name in names + [ACCESSION + ".txt"]]}}),
        ARCHIVE + names[0]: b"ORIGINAL SALES\n",
        ARCHIVE + names[1]: b"sales exhibit",
        FACTS: blob(dict(cik=1, facts={"synthetic": {"x": {}}})),
    }


def test_sec_original_bundle():
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    assert event == dict(identity=ACCESSION, cik=CIK, form="8-K", url=ARCHIVE + "result.htm",
                         filed="2027-01-04", eastern="2027-01-03", accepted="2027-01-04T00:01:00Z",
                         published=None, period="2026-12-31", items="2.02")
    storage = bundle()
    assert dict(documents(SEC, event, storage.__getitem__)) == storage


@pytest.mark.parametrize("form", ["8-K/A", "40-F", "20-F", "6-K", "10-K", "10-Q/A", "NT 10-K"])
def test_full_history_including_amendments_and_old_pages(form):
    files = [dict(name=HISTORY, filingCount=1, filingTo="2025-03-01")]
    other = "0000000012-27-000004"
    storage = {MAIN: main(rows(other, form), files), SUB + HISTORY: blob(rows())}
    events = list(discover(SEC, storage.__getitem__))
    assert [e["identity"] for e in events] == [other, ACCESSION]
    assert events[0]["form"] == form


@pytest.mark.parametrize("target", ["../evil", "CIK0000000002-submissions-001.json", "bad.json", HISTORY])
def test_partial_history_survives_bad_page(target):
    scanned = []

    def read(url):
        scanned.append(url)
        if url == MAIN:
            return main(files=[dict(name=target)])
        raise OSError

    event, = results_then_error(discover(SEC, read))
    assert event["identity"] == ACCESSION
    assert scanned == ([MAIN, SUB + HISTORY] if target == HISTORY else [MAIN])


@pytest.mark.parametrize("raw", [main(cik=2), main(cik=True), main(cik=""), b'{"cik":2,"cik":1}',
                                 b'{"error":"access denied"}', main(rows("../0003"))])
def test_sec_bad_identity(raw):
    assert results_then_error(discover(SEC, {MAIN: raw}.__getitem__)) == []


@pytest.mark.parametrize("key", ["acceptanceDateTime", "filingDate", "primaryDocument", "reportDate"])
def test_missing_data_preserves_candidate(key):
    recent = rows()
    del recent[key]
    event, = results_then_error(discover(SEC, {MAIN: main(recent)}.__getitem__))
    assert event["identity"] == ACCESSION
    if key == "primaryDocument":
        assert event["url"] == ARCHIVE + ACCESSION + ".txt"
    if key == "acceptanceDateTime":
        assert event["accepted"] is event["eastern"] is None


def test_conflicting_metadata_preserved():
    files = [dict(name=HISTORY)]
    scan = {MAIN: main(files=files), SUB + HISTORY: blob(rows(form="10-Q"))}
    assert [e["form"] for e in results_then_error(discover(SEC, scan.__getitem__))] == ["8-K", "10-Q"]


@pytest.mark.parametrize(("url", "replacement"), [
    (FACTS, b'{"cik":"0000000002","facts":{"x":1}}'),
    (ARCHIVE + ACCESSION + "-index.html", b"other filing"),
    (ARCHIVE + "index.json", b'{"directory":{"name":"wrong","item":[]}}'),
    (ARCHIVE + ACCESSION + ".txt", b"unreadable original"),
    (ARCHIVE + "result.htm", b""),
    (ARCHIVE + "result.htm", None),
])
def test_bad_document_preserves_rest(url, replacement):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()

    def read(key):
        if key == url:
            if replacement is None:
                raise OSError
            return replacement
        return storage[key]

    captured = dict(results_then_error(documents(SEC, event, read)))
    assert captured[ARCHIVE + "sales-ex99.htm"] == b"sales exhibit"
    assert captured.get(url) == (replacement or None)


def rss(link="/first", date="Fri, 01 Jan 2027 02:00:00 +0200", extra=""):
    return (f'<rss><channel><item><guid>abc</guid><link>{link}</link><pubDate>{date}</pubDate>'
            f'{extra}</item></channel></rss>').encode()


def test_issuer_pagination_timing_and_enclosures():
    second = "https://issuer.invalid/p2"
    release = "https://issuer.invalid/first"
    enclosure = "https://cdn.invalid/original.pdf"
    page = rss(extra=f'<enclosure url="{enclosure}"/>').replace(
        b"</channel>", b'<a:link xmlns:a="http://www.w3.org/2005/Atom" rel="next" href="/p2"/></channel>')
    storage = {FEED: page, second: b'<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
               b'<id>second</id><link href="/second"/><published>2027-07-01T00:00:00Z</published>'
               b'<link rel="enclosure" href="https://cdn.invalid/original.pdf"/></entry></feed>',
               release: b"original", enclosure: b"%PDF-1.4"}
    first, late = discover(ISSUER, storage.__getitem__)
    assert first["published"] == START and first["accepted"] is None and first["identity"] == "abc"
    assert late["published"] == END and late["enclosures"] == [enclosure]
    assert dict(documents(ISSUER, first, storage.__getitem__)) == {
        release: b"original", enclosure: b"%PDF-1.4"}
    storage[release] = b"changed"
    assert dict(documents(ISSUER, first, storage.__getitem__))[release] == b"changed"


def test_feed_old_item_ignored_and_unknown_time_retained():
    assert list(discover(ISSUER, lambda _: rss(date="2026-12-31T23:59:59Z"))) == []
    atom = (b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><updated>2027-02-01T00:00:00Z</updated>'
            b'<link href="/unknown"/></entry></feed>')
    event, = results_then_error(discover(ISSUER, lambda _: atom))
    assert event["published"] is None


@pytest.mark.parametrize("href", ["http://issuer.invalid/x", "https://evil.invalid/doc",
                                  "https://hidden@issuer.invalid/x", "https://issuer.invalid:443/x",
                                  "https://issuer.invalid\\@evil.invalid/", "//127.0.0.1/local"])
def test_wrong_origins_blocked(href):
    assert results_then_error(discover(ISSUER, lambda _: rss(link=href))) == []


def test_bad_extra_preserves_first():
    event, = results_then_error(discover(ISSUER, lambda _: rss(extra='<enclosure url="https://x.invalid"/>')))
    assert event["url"] == "https://issuer.invalid/first"
    assert not event["enclosures"]


@pytest.mark.parametrize("bad", [b"<html>denied</html>", b"not xml", b"<rss/>",
                                 b'<?xml version="1.0" encoding="bogus"?><rss><channel/></rss>',
                                 b'<!DOCTYPE rss [<!ENTITY x "boom">]><rss><channel>&x;</channel></rss>',
                                 '<!DOCTYPE rss><rss><channel/></rss>'.encode("utf-16")])
def test_reject_malformed_or_unsafe_xml(bad):
    assert results_then_error(discover(ISSUER, lambda _: bad)) == []


def test_circular_pagination_stops():
    cycle = rss().replace(b"</channel>", b'<a:link xmlns:a="http://www.w3.org/2005/Atom" '
                          b'rel="next" href="/news"/></channel>')
    assert len(results_then_error(discover(ISSUER, lambda _: cycle))) == 1


def test_storage_fault_never_hidden():
    def failure(_):
        raise RuntimeError("seal failure")

    with pytest.raises(RuntimeError, match="seal failure"):
        list(discover(SEC, failure))
    event, = discover(ISSUER, lambda _: rss())
    with pytest.raises(RuntimeError, match="seal failure"):
        list(documents(ISSUER, event, failure))


@pytest.mark.parametrize("replacement", [
    (b"</DOCUMENT>", b""),
    (b"CENTRAL INDEX KEY:\t0000000001", b"CENTRAL INDEX KEY:\t0000000002"),
    (b"<SEC-HEADER>", b"<SEC-HEADER>\nCONFORMED SUBMISSION TYPE:\t10-Q"),
])
def test_inconsistent_or_truncated_bundle_still_rescues_exhibits(replacement):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + ACCESSION + ".txt"
    storage[key] = storage[key].replace(*replacement)
    captured = dict(results_then_error(documents(SEC, event, storage.__getitem__)))
    assert captured == storage


def test_conflicting_dates_cannot_hide_release():
    raw = rss(date="2026-12-31T23:59:59Z", extra=f"<pubDate>{START}</pubDate>")
    event, = results_then_error(discover(ISSUER, lambda _: raw))
    assert event["published"] is None


def test_feed_namespace_drift_not_empty_scan():
    raw = b'<rss><channel><item xmlns="urn:unsupported"/></channel></rss>'
    assert not results_then_error(discover(ISSUER, lambda _: raw))


def test_complete_block_truncation_rescues_directory_only_exhibit():
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + ACCESSION + ".txt"
    storage[key] = storage[key].partition(b"<DOCUMENT>\r\n<FILENAME>sales")[0]
    captured = dict(results_then_error(documents(SEC, event, storage.__getitem__)))
    assert captured == storage


def test_generated_files_do_not_falsely_signal_truncation():
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + "index.json"
    index = json.loads(storage[key])
    index["directory"]["item"].extend({"name": name} for name in [
        ACCESSION + "-index.html", ACCESSION + "-index-headers.html", ACCESSION + "-xbrl.zip",
        "FilingSummary.xml", "Financial_Report.xlsx", "MetaLinks.json", "R1.htm",
        "report.css", "Show.js", "result_htm.xml"])
    storage[key] = blob(index)
    assert dict(documents(SEC, event, storage.__getitem__)) == storage


@pytest.mark.parametrize("line", [
    b"CONFORMED PERIOD OF REPORT:\t20000101", b"FILED AS OF DATE:\t19991231",
    b"<ACCEPTANCE-DATETIME>20190101000000", b"<ACCEPTANCE-DATETIME>not-known",
    b"PUBLIC DOCUMENT COUNT:\t4",
])
def test_header_conflicts_preserved_not_cleared(line):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + ACCESSION + ".txt"
    storage[key] = storage[key].replace(b"</SEC-HEADER>", line + b"\n</SEC-HEADER>")
    assert dict(results_then_error(documents(SEC, event, storage.__getitem__))) == storage


@pytest.mark.parametrize(("accepted", "eastern"), [
    ("2027-01-04T00:01:00Z", "20270103190100"), ("2027-06-30T13:05:01Z", "20270630090501")])
def test_header_agreement_across_eastern_offsets(accepted, eastern):
    recent = rows()
    recent["acceptanceDateTime"] = [accepted]
    recent["filingDate"] = [accepted[:10]]
    event, = discover(SEC, {MAIN: main(recent)}.__getitem__)
    storage = bundle(accepted=eastern, filed=accepted[:10].replace("-", ""))
    assert dict(documents(SEC, event, storage.__getitem__)) == storage


def test_unknown_filed_date_cannot_hide_earlier_acceptance():
    recent = rows()
    recent.update(filingDate=["bad"], acceptanceDateTime=["2026-12-31T23:59:59Z"])
    event, = results_then_error(discover(SEC, {MAIN: main(recent)}.__getitem__))
    assert event["filed"] is None


@pytest.mark.parametrize("body", [
    b"<html>Access Denied</html>", b"<!DOCTYPE html><title>Page not found</title>",
    b"<html><head><title>SEC.gov | Request Rate Threshold Exceeded</title></head></html>",
    b"<body><h1>410 Gone</h1></body>", b"Service Unavailable",
    b"<html><body>This release has been removed.</body></html>",
])
def test_tombstones_are_captured_but_never_counted_as_releases(body):
    event, = discover(ISSUER, lambda _: rss())
    assert results_then_error(documents(ISSUER, event, lambda _: body)) == [(event["url"], body)]


@pytest.mark.parametrize(("name", "content"), [
    ("result.htm", b"<html>Access Denied</html>"), ("result.htm", b"OTHER SALES"),
    ("sales-ex99.htm", b"later restatement"),
])
def test_changed_text_quarantines_original_bundle(name, content):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    storage[ARCHIVE + name] = content
    assert dict(results_then_error(documents(SEC, event, storage.__getitem__))) == storage


@pytest.mark.parametrize("label", [
    b"<ACCEPTANCE-DATETIME>", b"CONFORMED SUBMISSION TYPE:", b"FILED AS OF DATE:",
    b"PUBLIC DOCUMENT COUNT:", b"CONFORMED PERIOD OF REPORT:", b"<SEQUENCE>1", b"<TYPE>8-K",
])
def test_essential_header_or_primary_identity_missing(label):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + ACCESSION + ".txt"
    storage[key] = b"".join(line for line in storage[key].splitlines(keepends=True)
                            if not line.startswith(label))
    assert dict(results_then_error(documents(SEC, event, storage.__getitem__))) == storage


def test_primary_cannot_point_to_exhibit():
    recent = rows()
    recent["primaryDocument"] = ["sales-ex99.htm"]
    event, = discover(SEC, {MAIN: main(recent)}.__getitem__)
    storage = bundle()
    assert dict(results_then_error(documents(SEC, event, storage.__getitem__))) == storage


@pytest.mark.parametrize(("name", "embedded", "retained"), [
    ("ex.xml", b"<XML>\r\n<x>\r\n123</x>\n</XML>", b"<x>\n123</x>"),
    ("ex.pdf", b"begin 644 ex.pdf\ndata\nend", b"%PDF-1.4\xff"),
    ("ex.htm", b"Sales\r\n$0\n", b"Sales\n$0\r\n"),
])
def test_line_endings_transport_wrappers_and_binary_payloads(name, embedded, retained):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    key = ARCHIVE + ACCESSION + ".txt"
    storage[key] = storage[key].replace(b"sales-ex99.htm", name.encode()).replace(b"sales exhibit", embedded)
    storage[ARCHIVE + "index.json"] = storage[ARCHIVE + "index.json"].replace(b"sales-ex99.htm", name.encode())
    del storage[ARCHIVE + "sales-ex99.htm"]
    storage[ARCHIVE + name] = retained
    assert dict(documents(SEC, event, storage.__getitem__)) == storage
