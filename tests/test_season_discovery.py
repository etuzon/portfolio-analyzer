"""Offline publication discovery, audit and restart regressions."""
import pytest

from collector.sources import SourceError, discover, documents
from test_season_collection import REF, RELEASE, Rig, events, order, plan
from test_season_sources import ACCESSION, ARCHIVE, FEED, ISSUER, MAIN, SEC, bundle, main, rows, rss


EMPTY = b"<rss><channel/></rss>"
CONTENT = "https://issuer.invalid/release.pdf"


def atom(links):
    return (f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>release</id>'
            f'<published>2027-01-01T00:00:00Z</published>{links}</entry></feed>').encode()


@pytest.mark.parametrize("alternate", ["", '<link href="/first"/>'])
def test_atom_external_content_is_an_original_even_beside_an_alternate(alternate):
    raw = atom(alternate + '<content type="application/pdf" src="/release.pdf"/>')
    event, = discover(ISSUER, lambda _: raw)
    files = dict(documents(ISSUER, event, lambda url: b"original"))
    assert set(files) == ({CONTENT, RELEASE} if alternate else {CONTENT})


def test_unapproved_atom_content_does_not_hide_approved_alternate():
    raw = atom('<link href="/first"/><content src="https://untrusted.invalid/release"/>')
    found = []
    with pytest.raises(SourceError):
        found.extend(discover(ISSUER, lambda _: raw))
    assert [event["url"] for event in found] == [RELEASE]


@pytest.mark.parametrize("after_close", [False, True])
def test_inventory_miss_survives_close_restart_and_inventory_loss(tmp_path, after_close):
    rig = Rig(tmp_path)
    rig.now = rig.orders[REF]["end"]
    rig.web[FEED] = EMPTY
    m = rig.open()
    if after_close:
        m.run()
    m.run([(REF, "abc")])
    assert "missed_publication" in rig.alarms
    assert events(tmp_path, "scan")[-1]["complete"] is False
    m.j.close()
    rig.alarms.clear()
    m = rig.open()
    m.run()
    assert "missed_publication" in rig.alarms
    rig.web[FEED] = rss()
    rig.alarms.clear()
    m.run()
    assert "missed_publication" not in rig.alarms
    assert events(tmp_path, "bundle")[-1]["exceptions"] == ["late_receipt"]
    count = len(rig.urls)
    m.run([(REF, "abc")])
    assert len(rig.urls) == count
    m.j.close()


def test_inventory_obligations_are_durable_before_the_first_source_request(tmp_path):
    rig = Rig(tmp_path)
    rig.now = rig.orders[REF]["end"]
    m = rig.open()
    rig.web[FEED] = EMPTY
    m.run()

    def crash(*_):
        raise KeyboardInterrupt

    m.request = crash
    with pytest.raises(KeyboardInterrupt):
        m.run([(REF, "abc")])
    m.j.lock.close()
    m = rig.open()
    rig.web[FEED] = rss()
    m.run()
    assert len(events(tmp_path, "bundle")) == 1
    m.j.close()


@pytest.mark.parametrize("crash", [True, False])
def test_first_observation_precedes_claimed_publication_despite_slow_download_or_restart(tmp_path, crash):
    rig = Rig(tmp_path)
    rig.web[FEED] = rss(date="2027-01-05T00:00:01Z")
    m = rig.open()

    def delayed(url, agent):
        if url == RELEASE:
            rig.now = "2027-01-05T00:00:02Z"
            if crash:
                raise KeyboardInterrupt
        return rig.get(url, agent)

    m.request = delayed
    if crash:
        with pytest.raises(KeyboardInterrupt):
            m.run()
        m.j.lock.close()
        m = rig.open()
        rig.web[FEED] = EMPTY
    m.run()
    assert events(tmp_path, "bundle")[0]["exceptions"] == ["source_time"]
    assert "timing_review" in rig.alarms
    m.j.close()


def test_cached_order_uses_original_source_observation(tmp_path):
    rig = Rig(tmp_path, plan(order(), order(ref="b" * 32)))
    rig.web[FEED] = rss(date="2027-01-05T00:00:01Z")
    m = rig.open()

    def delayed(url, agent):
        if url == RELEASE:
            rig.now = "2027-01-05T00:00:02Z"
        return rig.get(url, agent)

    m.request = delayed
    m.run()
    response = events(tmp_path, "response")[0]
    assert len(events(tmp_path, "response")) == 2
    for candidate in events(tmp_path, "candidate"):
        assert candidate["source_response"] == response["id"]
        assert candidate["observed"] == response["at"]
    assert [e["exceptions"] for e in events(tmp_path, "bundle")] == [["source_time"]] * 2
    m.j.close()


def test_reauthorization_only_clears_the_named_refusal(tmp_path):
    rig = Rig(tmp_path)
    rig.web[FEED] = (403, {}, b"forbidden")
    m = rig.open()
    m.run()
    refusal = events(tmp_path, "response")[-1]
    group = refusal["group"]
    assert m.refusals == {group: refusal["id"]}
    m.write("access_reauthorized", group=group, response=refusal["id"])
    m.j.close()
    m = rig.open()
    assert not m.refusals and not m.blocks
    m.run()
    assert m.refusals[group] != refusal["id"]
    with pytest.raises(RuntimeError):
        m.apply(dict(kind="access_reauthorized", group=group, response=refusal["id"], at=rig.now))
    assert group in m.blocks
    m.j.close()


def test_permanent_throttle_is_not_a_releasable_refusal(tmp_path):
    rig = Rig(tmp_path)
    rig.web[FEED] = (429, {"Retry-After": "9" * 30}, b"throttled")
    m = rig.open()
    m.run()
    response = events(tmp_path, "response")[-1]
    assert m.blocks[response["group"]] is None
    with pytest.raises(RuntimeError):
        m.apply(dict(kind="access_reauthorized", group=response["group"], response=response["id"], at=rig.now))
    m.j.close()


@pytest.mark.parametrize("content", [
    b"<html><body>Loading... Enable JavaScript to continue.</body></html>",
    b"<title>JavaScript required</title>",
    b"<p>Verify you are human</p>",
    b"<html><head><title>News</title></head><body><script>loadNews()</script></body></html>",
])
def test_interstitial_never_completes_a_release(tmp_path, content):
    rig = Rig(tmp_path)
    rig.web[RELEASE] = content
    m = rig.open()
    m.run()
    assert "bundle_incomplete" in rig.alarms
    assert not events(tmp_path, "bundle")
    assert m.pending
    rig.web[FEED] = EMPTY
    rig.web[RELEASE] = b"actual original"
    m.run()
    assert len(events(tmp_path, "bundle")) == 1 and not m.pending
    m.j.close()


def test_feed_cannot_be_its_own_release(tmp_path):
    rig = Rig(tmp_path)
    rig.web[FEED] = rss(link=FEED)
    m = rig.open()
    m.run()
    assert "bundle_incomplete" in rig.alarms and m.pending
    assert not events(tmp_path, "bundle")
    m.j.close()


@pytest.mark.parametrize("old,new", [
    (b"FILER:\n", b"FILER:\n\tCOMPANY DATA:\n\t\tCENTRAL INDEX KEY:\t0000000999\nSUBJECT COMPANY:\n"),
    (b"FILER:\n", b"SUBJECT COMPANY:\n"),
    (b"COMPANY DATA:\n", b"COMPANY DATA:\n\t\tCENTRAL INDEX KEY:\t0000000999\n"),
    (b"</DOCUMENT>\r\n<DOCUMENT>", b"<DOCUMENT>\r\n</DOCUMENT>"),
    (b"</TEXT>\r\n</DOCUMENT>", b"</DOCUMENT>\r\n</TEXT>"),
])
def test_invalid_filer_or_block_boundaries_retain_all_documents_for_review(old, new):
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    url = ARCHIVE + ACCESSION + ".txt"
    storage[url] = storage[url].replace(old, new)
    captured = []
    with pytest.raises(SourceError):
        captured.extend(documents(SEC, event, storage.__getitem__))
    assert dict(captured) == storage


def test_joint_filing_allows_original_filer_among_cofilers():
    event, = discover(SEC, {MAIN: main()}.__getitem__)
    storage = bundle()
    url = ARCHIVE + ACCESSION + ".txt"
    storage[url] = storage[url].replace(
        b"FILER:\n", b"FILER:\n\tCOMPANY DATA:\n\t\tCENTRAL INDEX KEY:\t0000000999\nFILER:\n")
    assert dict(documents(SEC, event, storage.__getitem__)) == storage


@pytest.mark.parametrize("form", [None, "10-k", " 10-K "])
def test_unreliable_form_does_not_discard_recoverable_accession(form):
    found = []
    with pytest.raises(SourceError):
        found.extend(discover(SEC, {MAIN: main(rows(form=form))}.__getitem__))
    event, = found
    assert event["identity"] == ACCESSION
    storage = bundle(form="10-K")
    captured = []
    with pytest.raises(SourceError):
        captured.extend(documents(SEC, event, storage.__getitem__))
    assert dict(captured) == storage


def test_shared_transport_failure_is_retried_next_pass_without_duplicate_budgets(tmp_path):
    rig = Rig(tmp_path, plan(order(), order(ref="b" * 32)))
    rig.web[RELEASE] = OSError()
    m = rig.open()
    m.run()
    assert [url for url, _ in rig.urls].count(RELEASE) == 3
    assert len(m.pending) == 2 and not m.last
    assert events(tmp_path, "deferred")[-1]["response"] == events(tmp_path, "response")[-1]["id"]
    rig.web[FEED] = EMPTY
    rig.web[RELEASE] = b"original"
    m.run()
    assert [url for url, _ in rig.urls].count(RELEASE) == 4
    assert not m.pending and len(m.last) == 2
    m.j.close()


def test_shared_transport_failure_expires_across_opening(tmp_path):
    rig = Rig(tmp_path, plan(order(), order(window="c8-q1-1", ref="b" * 32)))
    rig.now = "2027-03-31T23:59:59Z"
    m = rig.open()
    rig.web[FEED] = [(404, {}, b"not found"), rss(date="2027-04-01T00:00:00Z")]

    def cross(url, agent):
        rig.now = "2027-04-01T00:00:01Z"
        return rig.get(url, agent)

    m.request = cross
    m.run()
    assert [url for url, _ in rig.urls].count(FEED) == 2
    assert events(tmp_path, "bundle")[-1]["ref"] == "b" * 32
    m.j.close()


def test_lost_spool_during_reuse_is_not_a_remote_failure(tmp_path, monkeypatch):
    rig = Rig(tmp_path, plan(order(), order(ref="b" * 32)))
    m = rig.open()

    def missing(*args):
        raise FileNotFoundError

    monkeypatch.setattr("collector.monitor.blob", missing)
    with pytest.raises(RuntimeError, match="spool unavailable"):
        m.run()
    assert "scan_incomplete" not in rig.alarms
    m.j.close()


def test_replayed_page_does_not_move_first_observation(tmp_path):
    rig = Rig(tmp_path)
    rig.web[FEED] = rss(date="2027-01-05T00:00:01Z")
    m = rig.open()
    original = m.write

    def crash(kind, **fields):
        event = original(kind, **fields)
        if kind == "response":
            raise KeyboardInterrupt
        return event

    m.write = crash
    with pytest.raises(KeyboardInterrupt):
        m.run()
    m.j.lock.close()
    rig.now = "2027-01-05T00:00:02Z"
    rig.web[FEED] = EMPTY
    m = rig.open()
    m.run()
    assert "interrupted_scan" in rig.alarms
    assert events(tmp_path, "bundle")[0]["exceptions"] == ["source_time"]
    assert events(tmp_path, "candidate")[0]["observed"] == events(tmp_path, "response")[0]["at"]
    m.j.close()


@pytest.mark.parametrize("cut", ["response", "bundle"])
def test_repeat_issuer_observation_replays_only_unfinished_rechecks(tmp_path, cut):
    rig = Rig(tmp_path)
    m = rig.open()
    m.run()
    original = m.write

    def crash(kind, **fields):
        event = original(kind, **fields)
        if kind == cut:
            raise KeyboardInterrupt
        return event

    m.write = crash
    rig.web[RELEASE] = b"changed release"
    with pytest.raises(KeyboardInterrupt):
        m.run()
    m.j.lock.close()
    rig.web[FEED] = EMPTY
    m = rig.open()
    m.run()
    assert "changed_document" in rig.alarms
    assert len(events(tmp_path, "bundle")) == 2
    m.j.close()


def periodic_rig(root, form, period, *, accepted="2027-01-04T00:01:00Z", eastern="20270103190100",
                 filed="2027-01-04", header_matches=True):
    rig = Rig(root, plan(order(SEC, "c2-annual", recorded="2026-12-22T00:00:00Z")))
    row = rows(form=form)
    row.update(reportDate=[period], acceptanceDateTime=[accepted], filingDate=[filed])
    rig.web = {MAIN: main(row), **bundle(form=form, accepted=eastern, filed=filed.replace("-", ""))}
    txt = ARCHIVE + ACCESSION + ".txt"
    if header_matches:
        old = b"CONFORMED PERIOD OF REPORT:\t20261231\n"
        new = old.replace(b"20261231", period.replace("-", "").encode()) if period else b""
        rig.web[txt] = rig.web[txt].replace(old, new)
    return rig


@pytest.mark.parametrize("form,period,issue", [
    ("10-K", "2027-12-31", "period_after_source"),
    ("10-Q", "2026-02-30", "period_invalid"),
    ("40-F", None, "period_missing"),
    ("20-F/A", "", "period_missing"),
    ("10-QT", "20270101", "period_invalid"),
    ("10-KT/A", "2027-01-05", "period_after_source"),
])
def test_periodic_timing_review_even_when_conflicting_metadata_agrees_across_files(tmp_path, form, period, issue):
    rig = periodic_rig(tmp_path, form, period)
    m = rig.open()
    m.run()
    record, = events(tmp_path, "bundle")
    assert record["exceptions"] == [issue]
    assert "timing_review" in rig.alarms and "scan_incomplete" in rig.alarms
    assert not events(tmp_path, "scan")[-1]["complete"]
    assert ARCHIVE + "result.htm" in record["files"]
    m.j.close()


def test_missing_period_also_flags_timing_if_header_disagrees(tmp_path):
    rig = periodic_rig(tmp_path, "10-K", None, header_matches=False)
    m = rig.open()
    m.run()
    assert {"timing_review", "bundle_incomplete", "scan_incomplete"} <= set(rig.alarms)
    assert m.pending and not events(tmp_path, "bundle")
    m.j.close()


@pytest.mark.parametrize("accepted,eastern,filed,now", [
    ("2027-01-04T00:01:00Z", "20270103190100", "2027-01-05", "2027-01-06T00:00:00Z"),
    ("2027-01-05T00:01:00Z", "20270104190100", "2027-01-04", "2027-01-06T00:00:00Z"),
    ("2027-01-05T00:01:00Z", "20270104190100", "2027-01-05", "2027-01-04T00:00:00Z"),
])
def test_period_must_not_postdate_filing_acceptance_or_discovery(tmp_path, accepted, eastern, filed, now):
    rig = periodic_rig(tmp_path, "10-K", "2027-01-05", accepted=accepted, eastern=eastern, filed=filed)
    rig.now = now
    m = rig.open()
    m.run()
    assert "period_after_source" in events(tmp_path, "bundle")[0]["exceptions"]
    assert not events(tmp_path, "scan")[-1]["complete"]
    m.j.close()


@pytest.mark.parametrize("form,period", [
    ("10-K", "2027-01-04"), ("10-Q/A", "2026-12-31"), ("20-F", "2026-06-30"),
    ("40-F", "2024-02-29"), ("6-K", "2027-12-31"), ("8-K", None), ("8-K/A", "2027-02-28"),
])
def test_period_check_preserves_same_day_prior_periods_and_nonperiodic_controls(tmp_path, form, period):
    rig = periodic_rig(tmp_path, form, period)
    m = rig.open()
    m.run()
    assert not events(tmp_path, "bundle")[0]["exceptions"]
    assert events(tmp_path, "scan")[-1]["complete"]
    assert "timing_review" not in rig.alarms
    m.j.close()
