"""Single-owner, rate-limited source monitoring. A capture is never a grade."""
import http.client
import ipaddress
import json
import random
import re
import socket
import time
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from .journal import Journal, digest, encode, require, utc, blob
from .sources import discover, documents, period_issue, SourceError, _object, _url

CALENDAR = "79521db0f7555cda63ff3b854dbf62ee171ea6ce31ad3ae52b052dacab2f88cd"
MAX_BYTES = 128 * 1024 * 1024


def instant(s):
    require(isinstance(s, str) and re.fullmatch(r"[0-9]{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", s))
    return datetime.fromisoformat(s)


def midnight(day, offset=0):
    return (date.fromisoformat(day) + timedelta(days=offset)).isoformat() + "T00:00:00Z"


def load_orders(calendar, raw, pin):
    require(digest(calendar) == CALENDAR and digest(raw) == pin)
    windows = {r["key"]: r for r in json.loads(calendar)}
    orders = json.loads(raw, object_pairs_hook=_object)
    require(type(orders) is list and orders)
    result = {}
    for o in orders:
        sec = o["source"] == "sec"
        require(o["source"] in ("issuer", "sec") and set(o) == {
            "id", "window", "source", "recorded", "hosts", "cik" if sec else "feed"})
        key = o["id"]
        require(re.fullmatch("[a-f0-9]{32}", key) and key not in result)
        win = windows[o["window"]]
        hosts = o["hosts"]
        require(isinstance(hosts, list) and hosts and len(hosts) == len(set(hosts)))
        for host in hosts:
            require(re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,63}", host))
        if sec:
            require(set(hosts) == {"www.sec.gov", "data.sec.gov"}
                    and re.fullmatch("[0-9]{10}", o["cik"]) and int(o["cik"]))
        else:
            _url(o, o["feed"])
        if win["open"]:
            require(o["recorded"] is None)
            start = midnight(win["open"])
        else:
            recorded = instant(o["recorded"])
            require(recorded < instant("2027-01-01T00:00:00Z"))
            start = (recorded + timedelta(microseconds=1)).isoformat().replace("+00:00", "Z")
        result[key] = dict(o, start=start, end=midnight(win["close"], 1),
                           announce=midnight(win["announcement"], 1) if win["announcement"] else None)
    return result


def download(url, agent):
    """No proxy, cookies, redirect, ambient authentication or unbounded decompression."""
    parts = urlsplit(url)
    for addr in socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(addr[4][0]).is_global:
            raise OSError
    # A separate allowlisting egress firewall must enforce destination and shared quota.
    conn = http.client.HTTPSConnection(parts.hostname, timeout=20)
    try:
        target = (parts.path or "/") + ("?" + parts.query if parts.query else "")
        conn.request("GET", target, headers={"User-Agent": agent, "Accept-Encoding": "identity"})
        response = conn.getresponse()
        body = response.read(MAX_BYTES + 1)
        headers = {k: response.getheader(k) for k in
                   ("Retry-After", "Content-Length", "Content-Type", "ETag", "Last-Modified", "Content-Encoding")}
        return response.status, headers, body
    finally:
        conn.close()


def backoff(value, now):
    try:
        if value and value.isdecimal():
            delay = int(value)
        else:
            delay = (parsedate_to_datetime(value or "") - now).total_seconds()
        return max(60, delay)
    except (TypeError, ValueError, OverflowError):
        return 60


class Monitor:
    def __init__(self, root, pin, orders, agent, quota, gap, alert, *,
                 now=utc, request=download, sleep=time.sleep, monotonic=time.monotonic):
        require(type(quota) is int and 1 <= quota <= 9 and type(gap) is int and gap > 0)
        self.orders, self.now, self.alert = orders, now, alert
        self.request, self.agent, self.gap = request, agent, gap
        self.interval, self.sleep, self.clock = 1 / quota, sleep, monotonic
        self.next_at = self.clock() + self.interval
        self.last, self.blocks, self.pending, self.complete, self.deadlines = {}, {}, {}, {}, set()
        self.versions, self.discovered = {}, {}
        self.refusals, self.missing, self.first_observed = {}, {}, {}
        self.inventory = None
        self.interrupted, self.metadata = {}, {}
        self.watermark, self.regression = None, False
        self.schedule = digest(encode(list(orders.values())))
        self.j = Journal(root, pin, self.apply, now)
        if self.j.last == 0:
            self.write("plan", schedule=self.schedule)
        self.write("start", schedule=self.schedule)

    def apply(self, e):
        k = e["kind"]
        stamp = instant(e["at"])
        if self.watermark is not None and stamp < self.watermark:
            self.regression = True
        self.watermark = max(stamp, self.watermark or stamp)
        if k in ("start", "plan"):
            require(e["schedule"] == self.schedule)
        elif k == "scan":
            self.interrupted.pop(e["ref"], None)
            if e["complete"]:
                self.last[e["ref"]] = e["began"]
        elif k == "attempt" and not e["key"]:
            self.interrupted.setdefault(e["ref"], {})
        elif k == "response" and e["status"] in (403, 429):
            self.blocks[e["group"]] = e["until"]
            if e["status"] == 403:
                self.refusals[e["group"]] = e["id"]
        elif k == "access_reauthorized":
            group = e["group"]
            require(group in self.refusals and self.blocks[group] is None
                    and type(e["response"]) is int and self.refusals[group] == e["response"])
            del self.refusals[group], self.blocks[group]
        elif k == "inventory_check" and "as_of" in e and e.get("result") in ("provided", "empty"):
            self.inventory = (instant(e["as_of"]), e["inventory_sha256"])
            for ref, identity in e.get("items", ()):
                if identity not in self.discovered.get(ref, ()):
                    self.missing.setdefault(ref, set()).add(identity)
        elif k == "inventory_expectation":
            for ref, identity in e["items"]:
                self.missing.setdefault(ref, set()).add(identity)
        elif k == "alarm" and e["reason"] == "missed_publication":
            # Also recover unmet expectations from journals predating inventory_expectation.
            self.missing.setdefault(e["ref"], set()).add(e["identity"])
        elif k == "candidate":
            self.metadata[e["ref"], e["event"]["identity"]] = e["key"]
            self.pending[e["key"]] = (e["ref"], e["event"])
            self.first_observed.setdefault(e["key"], e.get("observed", e["at"]))
            self.discovered.setdefault(e["ref"], set()).add(e["event"]["identity"])
            self.missing.get(e["ref"], set()).discard(e["event"]["identity"])
        elif k == "bundle":
            self.pending.pop(e["key"], None)
            self.complete[e["key"]] = (e["id"], e["at"])
        elif k == "response" and e["valid"]:
            self.versions[e["url"]] = e["sha256"]
        if k in ("reuse", "response") and not e["key"] and e.get("valid", True):
            self.interrupted.setdefault(e["ref"], {})[e["url"]] = (
                e["sha256"], e.get("response", e["id"]), e.get("observed", e["at"]))
        elif k == "deadline":
            self.deadlines.add((e["ref"], e["boundary"]))

    def write(self, kind, **fields):
        if kind == "candidate":
            previous = self.metadata.get((fields["ref"], fields["event"]["identity"]))
            if previous and previous != fields["key"]:
                self.warn("identity_conflict", ref=fields["ref"], previous=previous, key=fields["key"])
        event = self.j.record(kind, **fields)
        self.apply(event)
        if self.regression and kind != "alarm" and not getattr(self, "reported", False):
            self.reported = True
            self.warn("clock_regressed")
        return event

    def warn(self, reason, **scope):
        self.write("alarm", reason=reason, **scope)
        self.alert(reason)

    def saved_blob(self, sha):
        try:
            return blob(self.j.root, sha)
        except OSError as exc:
            # Never let discovery mistake a local custody failure for a remote outage.
            raise RuntimeError("spool unavailable") from exc

    def fetch(self, o, url, key):
        _url(o, url)
        ref = o["id"]
        if url in self.cache:
            ident, sha, observed, received_at = self.cache[url]
            now = instant(self.now())
            if (not 0 <= (now - observed).total_seconds() < self.gap
                    or any(b and observed < instant(b) <= now for b in (o["start"], o["announce"], o["end"]))):
                del self.cache[url]
        if url in self.cache:
            if sha is None:
                self.write("deferred", ref=ref, url=url, key=key, response=ident,
                           reason="shared_request_failed")
                raise OSError
            raw = self.saved_blob(sha)
            self.write("reuse", ref=ref, url=url, key=key, response=ident, observed=received_at,
                       sha256=sha, bytes=len(raw))
            return raw
        host = urlsplit(url).hostname
        group = "sec" if host == "sec.gov" or host.endswith(".sec.gov") else host
        for retry in range(3):
            until = self.blocks.get(group, "")
            if until is None or (until and instant(until) > instant(self.now())):
                self.write("deferred", ref=ref, group=group, key=key, url=url)
                raise OSError
            self.sleep(max(0, self.next_at - self.clock()))
            attempt = self.write("attempt", ref=ref, key=key, url=url, retry=retry)
            self.next_at = self.clock() + self.interval
            try:
                code, headers, raw = self.request(url, self.agent)
            except (OSError, http.client.HTTPException, ValueError):
                code, headers, raw = 0, {}, b""
            length = headers.get("Content-Length")
            valid = (code == 200 and 0 < len(raw) <= MAX_BYTES
                     and length in (None, str(len(raw)))
                     and headers.get("Content-Encoding") in (None, "identity"))
            old = self.versions.get(url)
            until = None
            if code == 429:
                now = instant(self.now())
                try:
                    until = (now + timedelta(seconds=backoff(headers.get("Retry-After"), now))
                             ).isoformat().replace("+00:00", "Z")
                except OverflowError:
                    pass  # unrepresentable hold requires manual review
            received = self.write("response", group=group, until=until, ref=ref, url=url, key=key, attempt=attempt["id"],
                                  status=code, headers=headers, valid=valid, raw=raw)
            if valid:
                if key and old and old != received["sha256"]:
                    if url.startswith("https://data.sec.gov/api/xbrl/companyfacts/"):
                        self.write("facts_revision", ref=ref, key=key, previous=old, url=url)
                    else:
                        self.warn("changed_document", ref=ref, key=key, previous=old, url=url)
                self.cache[url] = (received["id"], received["sha256"], instant(attempt["at"]), received["at"])
                return raw
            if code in (403, 429):
                self.warn("access_stopped" if code == 403 else "quota_pause", ref=ref)
                break
            if retry == 2 or (code and code < 500 and code != 408):
                # Share a failed request budget across overlapping obligations
                # for this pass only, with the same age and boundary checks.
                self.cache[url] = (received["id"], None, instant(attempt["at"]), received["at"])
                break
            self.sleep(2**retry + random.random())
        raise OSError

    def boundaries(self, o):
        for boundary in (o["announce"], o["end"]):
            if not boundary:
                continue
            left = (instant(boundary) - instant(self.now())).total_seconds()
            if left <= 0 and (o["id"], boundary) not in self.deadlines:
                self.write("deadline", ref=o["id"], boundary=boundary)
                self.warn("reconcile_close", ref=o["id"], boundary=boundary)
            elif 0 < left <= self.gap * 2:
                self.warn("deadline_near", ref=o["id"], boundary=boundary)

    def candidates(self, order, *, replay=False):
        """Bind each event to its discovery page, including cached and interrupted scans."""
        ref = order["id"]
        page = None

        def read(url):
            nonlocal page
            if replay:
                page = self.interrupted[ref].get(url)
                if not page:
                    raise OSError
                return self.saved_blob(page[0])
            raw = self.fetch(order, url, None)
            page = self.interrupted[ref][url]
            return raw

        for event in discover(order, read):
            _, response, observed = page
            yield event, response, observed

    def queue_candidate(self, order, event, response, observed):
        ref = order["id"]
        key = digest(encode([ref, event]))
        if key in self.pending:
            return
        if key in self.complete:
            bundled, at = self.complete[key]
            # During replay only a bundle recorded *after* this discovery
            # satisfies its revisit. An older bundle may predate a correction.
            if bundled > response:
                return
            if order["source"] == "sec" and 0 <= (instant(observed) - instant(at)).total_seconds() < 86400:
                return
        self.write("candidate", ref=ref, event=event, key=key,
                   source_response=response, observed=observed)

    def recover(self, order):
        ref = order["id"]
        self.warn("interrupted_scan", ref=ref)
        try:
            for event, response, observed in self.candidates(order, replay=True):
                self.queue_candidate(order, event, response, observed)
        except SourceError:
            self.warn("incomplete_replay", ref=ref)
        self.write("scan", ref=ref, began=self.now(), complete=False, count=None)

    def run(self, expected=()):
        """Rescan history after gaps. Keep known failed links even after feed eviction."""
        self.cache = {}
        self.flushed = self.clock()
        # Pin all missing identities before the first network request. A later
        # inventory outage or removal must not silently cancel reconciliation.
        newly_expected = set()
        for ref, identity in expected:
            require(ref in self.orders and isinstance(identity, str) and identity.strip())
            if identity not in self.discovered.get(ref, ()) and identity not in self.missing.get(ref, ()):
                newly_expected.add((ref, identity))
        if newly_expected:
            self.write("inventory_expectation", items=sorted(newly_expected))
        for ref, o in self.orders.items():
            now = instant(self.now())
            if now < instant(o["start"]):
                continue
            self.boundaries(o)
            last = self.last.get(ref, o["start"])
            # One successful late reconciliation plus outstanding work. Never backfill a receipt.
            if (instant(last) >= instant(o["end"]) and not self.missing.get(ref)
                    and ref not in self.interrupted and not any(r == ref for r, _ in self.pending.values())):
                continue
            if now < instant(last):
                self.warn("clock_regressed", ref=ref)
            if (now - instant(last)).total_seconds() > self.gap:
                self.warn("coverage_gap", ref=ref, since=last)
            if ref in self.interrupted:
                self.recover(o)
            begin = self.now()
            complete = True
            current = set()
            try:
                for event, response, observed in self.candidates(o):
                    current.add(event["identity"])
                    self.queue_candidate(o, event, response, observed)
            except SourceError:
                complete = False
                self.warn("scan_incomplete", ref=ref)
            if self.discovered.get(ref, set()) - current:
                self.warn("source_item_absent", ref=ref)
            for key, (owner, event) in list(self.pending.items()):
                if owner != ref:
                    continue
                period_error = period_issue(event, self.first_observed[key])
                if period_error:
                    complete = False
                try:
                    files = {url: digest(data) for url, data in documents(
                        o, event, lambda url: self.fetch(o, url, key))}
                except SourceError:
                    complete = False
                    self.warn("bundle_incomplete", ref=ref, key=key)
                    if period_error:
                        self.warn("timing_review", ref=ref, key=key, exceptions=[period_error])
                    continue
                received = self.now()
                source_at = event["accepted"] or event["published"]
                issues = [period_error] if period_error else []
                if self.regression or instant(received) < self.watermark:
                    issues.append("clock_review")
                if not source_at or not (instant(o["start"]) <= instant(source_at)
                                         <= instant(self.first_observed[key]) <= instant(received)):
                    issues.append("source_time")
                if source_at and instant(source_at) >= instant(o["end"]):
                    issues.append("late_acceptance" if event["accepted"] else "late_publication")
                if instant(received) >= instant(o["end"]):
                    issues.append("late_receipt")
                if o["announce"] and event["form"].startswith(("announcement", "8-K")):
                    if instant(received) >= instant(o["announce"]):
                        issues.append("late_announcement_receipt")
                    if not source_at or instant(source_at) >= instant(o["announce"]):
                        issues.append("announcement_cutoff")
                if o["window"].startswith("c13-"):
                    if event.get("filed") != event.get("eastern") or any(
                            event.get(field) and date.fromisoformat(event[field]).weekday() >= 5
                            for field in ("filed", "eastern")):
                        issues.append("business_date_review")
                    for field in ("filed", "eastern"):
                        if not event.get(field) or not o["start"][:10] <= event[field] < o["end"][:10]:
                            issues.append(field)
                self.write("bundle", ref=ref, key=key, files=files, received=received,
                           exceptions=issues, disposition="awaiting_independent_review")
                if issues:
                    self.warn("timing_review", ref=ref, key=key)
            self.write("scan", ref=ref, began=begin, complete=complete and not self.missing.get(ref),
                       count=len(current))
            self.boundaries(o)
            if self.clock() - self.flushed >= 15:
                self.j.flush()
                self.flushed = self.clock()
        for ref, missing in self.missing.items():
            for identity in sorted(missing):
                self.warn("missed_publication", ref=ref, identity=identity)
        self.j.flush()
