"""Index every earlier paper including protocols, finance, QA, supplementary and failed experiments."""

import hashlib
import json
import re

from checkpoint12 import D, sha, write


def papers():
    docs = []
    for p in sorted(D.parent.rglob("*.md")):
        if D in p.parents:
            continue
        s = p.read_text()
        path = str(p.relative_to(D.parent))
        paragraphs = [re.sub(r"\s+", " ", p).strip() for p in s.split("\n\n")]
        headings = " / ".join(h.strip("# ") for h in s.splitlines() if h.startswith("#"))
        topics = {
            name: " | ".join(x for x in paragraphs if re.search(rf"\b({kw})\b", x, re.I))
            for name, kw in [
                ("decision", r"reject\w*|retain\w*|keep|abstain\w*|decision\w*|defer\w*|no change"),
                (
                    "risks",
                    r"bias|issuer\w*|uncertain\w*|incomplete|missing|leak\w*|overlap|limitation\w*|incorrect|fail\w*|weak\w*|unseen|confidence|exclu\w*|defect\w*",
                ),
                (
                    "registration",
                    "prospective|freeze|frozen|deadline|cutoff|criteria|acceptance|registered|pending",
                ),
            ]
        }
        docs.append(
            dict(
                path=path,
                sha256=sha(p.read_bytes()),
                words=len(s.split()),
                sections=headings,
                **{k: v[:430] for k, v in topics.items()},
            )
        )
    write(D / "readings.csv", docs)
    print(len(docs), sum(r["words"] for r in docs))
    for d in docs:
        if re.search(
            r"qa(-review|/README)|finance(-review|/README)|events/README|^README|cycle-\d+/README|prospective",
            d["path"],
        ):
            print(d["path"], (d["decision"] or d["risks"] or d["registration"])[:163])


def reserve():
    cache = D.parents[2] / ".runtime/f011-cycle12-int"
    raw = (cache / "index2023").read_bytes()
    idx = json.loads(raw)
    w = []
    entities = {r["id"]: r["attributes"] for r in idx["included"]}
    for r in idx["data"]:
        a = r["attributes"]
        if a["period_end"] != "2023-12-31":
            continue
        lei = entities[r["relationships"]["entity"]["data"]["id"]]["identifier"]

        def timely(key):
            return bool(a[key]) and "2024-01-01" <= a[key][:10] <= "2024-06-30"

        w.append(
            dict(
                country=a["country"],
                lei=lei,
                fxo_id=a["fxo_id"],
                publication=a["published"],
                indexed=a["date_added"],
                published=int(timely("published")),
                present=int(timely("date_added")),
                clear=int(not a["error_count"] and not a["inconsistency_count"]),
                report=a["report_url"],
            )
        )
    write(D / "reserve.csv", w)
    stats = []
    for c in ["all"] + sorted({r["country"] for r in w}):
        q = [r for r in w if c in ["all", r["country"]]]
        m = dict(country=c, records=len(q))
        for field, keys in [
            ("unique", []),
            ("authority", ["published"]),
            ("indexed", ["present"]),
            ("both", ["published", "present"]),
            ("screen", ["published", "present", "clear"]),
        ]:
            m[field] = len({r["lei"] for r in q if all(r[k] for k in keys)})
            m[field + "_triples"] = m[field] // 3
        stats.append(m)
    write(D / "capacity.csv", stats)
    write(
        D / "reserve_source.csv",
        [
            dict(
                url="https://filings.xbrl.org/indexes/filings-2023.json",
                retrieved=(cache / "stamp2023").read_text(),
                sha256=hashlib.sha256(raw).hexdigest(),
                records=len(idx["data"]),
            )
        ],
    )
    print(stats[0])


if __name__ == "__main__":
    papers()
    reserve()
