"""Dated financial statements. Restrict topic matching to Item 1 prior to dated risk factors."""

import collections
import concurrent.futures
import gzip
import hashlib
import html
import math
import re

from documents11 import CACHE, R, read
from inputs11 import dump

DIMS = dict(
    business=[
        "manufactur",
        "licens",
        "royalt",
        "distribut",
        "retail",
        "wholesale",
        "franchis",
        "advertis",
        "platform",
        "subscription",
        "hardware",
        "software",
        "consult",
        "servic",
        "patent",
        "sell",
        "rent",
        "sell",
        "design",
        "mining",
        "explor",
        "wholesal",
        "supply",
        "outsourc",
        "clinical",
    ],
    customer=[
        "hospital",
        "enterprise",
        "government",
        "federal",
        "consumer",
        "retail",
        "wholesale",
        "distribut",
        "businesses",
        "residential",
        "industrial",
        "commercial",
        "automotive",
        "healthcare",
        "pharm",
        "patient",
        "institution",
        "military",
        "bank",
        "insurance",
        "small",
        "international",
        "utility",
        "utilities",
        "merchant",
        "manufacturer",
    ],
    geography=[
        "united states",
        "north america",
        "china",
        "canada",
        "europe",
        "africa",
        "asia",
        "emerging",
        "international",
        "foreign",
        "currency",
        "commodity",
        "oil",
        "inflation",
        "rate",
        "global",
        "latin america",
        "japan",
        "india",
        "mexico",
        "domestic",
        "export",
        "import",
        "tariff",
    ],
    recurring=[
        "subscription",
        "recurring",
        "renew",
        "retention",
        "maintenance",
        "annual contract",
        "multi year",
        "long term contract",
        "license",
        "transaction",
        "purchase order",
        "one time",
        "project",
        "spot market",
        "seasonal",
        "advertising",
        "fee",
        "volume",
    ],
)
STOP = set(
    "which shall also upon under similar including other their including these during against company companies customers customer annual sales products product revenue businesses business provide services based market about since through related financial operating approximately consolidated year ended certain such these report information industry common different fiscal states number offering incorporated subsidiaries stock section factors risks more with than from where other results costs significant include currently available other primarily total were been have operating operations dollar notes refer form part many that this that and for are our the may with into could can will not within business using they from each through assets management made these terms conditions which".split()
)


def parse(r):
    path = (
        R / "f011-cycle10-recruit/html" / (r["cik"] + "-annual.gz")
        if r["status"] == "archived"
        else CACHE / (r["acc"] + ".gz")
    )
    x = dict(year=r["year"], cik=r["cik"], acc=r["acc"], words=0)
    if not r["sha256"]:
        return x
    b = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(b).hexdigest() == r["sha256"]
    s = b.decode("utf8", "replace").lower()
    s = re.sub(
        r"<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        s,
        flags=re.S,
    )
    s = " ".join(html.unescape(re.sub(r"<[^>]*>", " ", s)).split())
    s = re.sub("[^a-z0-9]+", " ", s)
    candidates = []
    for match in re.finditer(r"\bitem 1 (?:description of (?:our )?)?business\b", s):
        a = match.end()
        z = re.search(
            r"\bitem 1 ?a risk factors\b|\bitem 1 ?b unresolved|\bitem 2 properties\b",
            s[a:],
        )
        if z and z.start() > 1300:
            candidates.append(s[a : a + z.start()])
    if not candidates:
        return x
    passage = max(candidates, key=len)[:160000]
    tokens = re.findall(r"\b[a-z]{4,25}\b", passage)
    if len(tokens) < 200:
        return x
    x["words"] = len(tokens)
    x["tokens"] = collections.Counter(t for t in tokens if t not in STOP)
    for topic, keys in DIMS.items():
        x[topic] = {
            k: math.log1p(n) for k in set(keys) if (n := passage.count(" " + k))
        }
    x["opening"] = " ".join(passage.split()[:16])
    return x


def cos(x, y):
    if not x or not y:
        return None
    return sum(x[k] * y.get(k, 0) for k in sorted(x)) / math.sqrt(
        sum(n * n for _, n in sorted(x.items()))
        * sum(n * n for _, n in sorted(y.items()))
    )


def run():
    docs = read("documents.csv") + read("extra.csv")
    assert len(docs) == 1559
    by = {(v["year"], v["cik"]): v for v in read("inputs.csv")}
    with concurrent.futures.ProcessPoolExecutor(6) as pool:
        records = list(pool.map(parse, docs, chunksize=7))
    words = []
    groups = collections.defaultdict(list)
    for v in sorted(records, key=lambda r: (r["year"], r["cik"])):
        assert by[v["year"], v["cik"]]["a"] == v["acc"]
        words.append(
            dict(
                year=v["year"],
                cik=v["cik"],
                accession=v["acc"],
                tokens=v["words"],
                excerpt=v.get("opening", ""),
                **{f: "|".join(sorted(v.get(f, {}))) for f in DIMS},
            )
        )
        groups[v["year"], by[v["year"], v["cik"]]["sic"]].append(v)
    dump("passages.csv", words)
    print(len(words), sum(bool(v["tokens"]) for v in words))
    pairs = []
    for (y, sic), pool in sorted(groups.items()):
        df = collections.Counter(w for v in pool for w in v.get("tokens", {}))
        for v in pool:
            v["peer"] = {
                k: (1 + math.log(n)) * (1 + math.log((1 + len(pool)) / (1 + df[k])))
                for k, n in v.get("tokens", {}).items()
                if df[k] > 1
            }
        for i, x in enumerate(pool):
            for z in pool[:i]:
                similarity = {t: cos(x.get(t), z.get(t)) for t in ["peer", *DIMS]}
                pairs.append(
                    dict(year=y, sic=sic, a=x["cik"], b=z["cik"], **similarity)
                )
    dump("similarity.csv", pairs)


if __name__ == "__main__":
    run()
