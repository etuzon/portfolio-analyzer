"""Review the newly registered cohorts separately. Original calls remain immutable."""

from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from support import *
from filings import decode
from reviewers import text
from registration import verify

D = C / "finance/extension"
ANCHORS = {
    "0001815566": [("annual", -57203388, -17455, -57185933)],
    "0001841209": [("annual", -50173603, 2540154, -52713757)],
    "0001527702": [
        ("q3", -1336468, 222451, -1558919),
        ("nine", -5128025, 412345, -5540370),
    ],
}


def original(bundle):
    r, m, doc, cover, rows = bundle
    k = r["cik"]
    assert iso(r["accepted"]) < iso(r["utc"]) < CUT
    assert r["url"] == doc["url"] == m["source"]
    assert r["sha256"] == doc["sha256"]
    data = raw(doc["path"], r["sha256"])
    header = None
    if cover:
        assert r["cover"] == cover["url"] == m["annual_url"]
        b = raw(cover["path"], r["cover_sha256"])
        assert r["url"].split("/")[-1].encode() in b
        if r["shared_contexts"] == "1":
            header = b
    amounts = decode(data, k, m["currency"], m["taxonomy"], header)
    periods = {
        "balance": ("", r["end"]),
        "annual": ("2025-01-01", "2025-12-31"),
        "prior_annual": ("2024-01-01", "2024-12-31"),
        "q3": ("2026-07-01", "2026-09-30"),
        "prior_q3": ("2025-07-01", "2025-09-30"),
        "nine": ("2026-01-01", "2026-09-30"),
        "prior_nine": ("2025-01-01", "2025-09-30"),
    }
    for x in rows:
        assert x["currency"] == m["currency"] and x["taxonomy"] == m["taxonomy"]
        if x["issue"]:
            assert x["amount"] == ""
            continue
        key = (*periods[x["period"]], x["tag"])
        assert amounts.get(key) == num(x["amount"]), (
            k,
            key,
            x["amount"],
            amounts.get(key),
        )
    if k in ANCHORS:
        page = text(data)
        for prefix, group, nci, owner in ANCHORS[k]:
            assert group - nci == owner and num(m[prefix + "_net_income"]) == group
            assert all(f"{abs(n):,}" in page for n in (group, nci, owner))
            assert num(m[prefix + "_profit_loss"]) == (
                owner if k == "0001815566" else group
            )
    return k, len([x for x in rows if x["amount"]])


def review():
    for p in D.glob("*.sha256"):
        verify(p, D)
    rows = defaultdict(list)
    for x in read(D / "ledger.csv"):
        rows[x["cik"]].append(x)
    docs = {r["cik"]: r for r in read("forward/documents.csv")}
    cover = {r["cik"]: r for r in read("forward/covers.csv")}
    members = {
        r["cik"]: r
        for r in read("forward/members.csv")
        if r["cohort"] in ("new", "foreign")
    }
    source = {r["cik"]: r for r in read(D / "sources.csv")}
    assert set(members) == set(rows) == set(source) and len(rows) == 192
    with ProcessPoolExecutor(4) as pool:
        checked = dict(
            pool.map(
                original,
                [
                    (source[k], m, docs[k], cover.get(k), rows[k])
                    for k, m in members.items()
                ],
            )
        )
    print(
        len(checked),
        "supplementary statements.",
        sum(checked.values()),
        "verified unit/period/tag amounts.",
        sum(map(len, rows.values())) - sum(checked.values()),
        "amounts withheld.",
    )
    edits = {(k, p): owner for k, vs in ANCHORS.items() for p, g, n, owner in vs}
    from ext_methods import ratios

    ratios(members, edits)
    tested = Counter()
    for x in read("forward/forecasts.csv"):
        ids = [x["cik"], *x["peers"].split()]
        if set(ids) & set(ANCHORS):
            tested["in group"] += 1
            p = {"third": "q3", "nine": "nine", "persistence": "annual"}[
                x["primary_method"]
            ]
            changed = [(k, p) for k in ids if (k, p) in edits]
            if changed:
                tested["direct"] += 1

                def corrected(k):
                    s = members[k]
                    return (
                        num(s[p + "_sales"]),
                        num(s[p + "_prior_sales"]),
                        edits.get((k, p), num(s[p + "_net_income"])),
                    )

                tested["changed"] += (
                    group_label([corrected(k) for k in ids]) != x["primary"]
                )
    print("Face-to-tag sensitivity", dict(tested))


if __name__ == "__main__":
    review()
