"""Restricted, offline schedule diagnostics. No issuer names, requests or readiness verdict."""
from collections import defaultdict
import json
from math import ceil

from .journal import digest, require
from .monitor import CALENDAR, instant


def assess(calendar, orders, rps, poll, gap):
    """Optimistic floor for a full sweep at each opening, ignoring previous pending work."""
    require(digest(calendar) == CALENDAR and type(rps) is int and 1 <= rps <= 9
            and type(poll) is int and type(gap) is int and 0 < poll < gap)
    windows = json.loads(calendar)
    needed = {(w["key"], "sec") for w in windows}
    needed.update((w["key"], "issuer") for w in windows if w["announcement"])
    sources = {(o["window"], o["source"]) for o in orders.values()}
    changes = defaultdict(list)
    for o in orders.values():
        url = ("sec", o["cik"]) if o["source"] == "sec" else ("issuer", o["feed"])
        changes[instant(o["start"])].append((url, 1))
        changes[instant(o["end"])].append((url, -1))
    active = defaultdict(int)
    peak = 0
    for when in sorted(changes):
        for url, delta in changes[when]:
            active[url] += delta
            if active[url] == 0:
                del active[url]
        peak = max(peak, len(active))
    return dict(missing_source_classes=len(needed - sources), peak_distinct_roots=peak,
                minimum_sweep_seconds=ceil(peak / rps), poll_too_short=peak > poll * rps,
                gap_at_risk=peak >= gap * rps, coverage_verified=False)
