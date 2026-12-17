"""Compare original domestic statements with selected accounting amounts."""

from evidence import *
import xml.etree.ElementTree as xml
from concurrent.futures import ProcessPoolExecutor


def path(r):
    k = r["cik"]
    acc = r["accession"]
    if r.get("source"):
        return F / r["source"] / (k + ".gz")
    for bucket in ("f011-cycle11-finance", "f011-cycle10-finance"):
        p = R / bucket / (acc + ".gz")
        if p.exists():
            return p
    tail = {"06-30": "q2", "09-30": "q3", "12-31": "annual"}[r["end"][5:]]
    return R / "f011-cycle10-recruit/html" / f"{k}-{tail}.gz"


def parse(r):
    raw = gzip.decompress(path(r).read_bytes())
    assert digest(raw) == r["sha256"]
    assert f"/{int(r['cik'])}/{r['accession'].replace('-', '')}/" in r["url"]
    x = xml.fromstring(
        re.sub(rb"<(?:no)?script\b.*?</(?:no)?script>", b"", raw, flags=re.I | re.S)
    )
    units = {
        item.attrib["id"]
        for item in x.findall(".//{*}unit")
        if item.findtext("{*}measure") == "iso4217:USD" and len(item) == 1
    }
    ctx = {}
    for c in x.findall(".//{*}context"):
        if c.find(".//{*}segment") is not None or c.find(".//{*}scenario") is not None:
            continue
        if int(c.findtext(".//{*}identifier")) != int(r["cik"]):
            continue
        s = c.findtext(".//{*}startDate")
        e = c.findtext(".//{*}endDate")
        if s and e:
            ctx[c.attrib["id"]] = (s, e)
    facts = collections.defaultdict(set)
    for f in x.findall(".//{*}nonFraction"):
        if f.get("contextRef") not in ctx or f.get("unitRef") not in units:
            continue
        nm = f.get("name").removeprefix("us-gaap:")
        if (
            nm not in GAAP | {TAX, "NetIncomeLoss", "ProfitLoss"}
            and "Noncontrolling" not in nm
        ):
            continue
        if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ("1", "true"):
            continue
        val = "".join(f.itertext()).strip().replace(",", "")
        if (
            "zero" in f.get("format", "").lower()
            or "dash" in f.get("format", "").lower()
        ):
            val = "0"
        v = Decimal(val) * (Decimal(10) ** int(f.get("scale", "0")))
        if f.get("sign") == "-":
            v = -v
        prec = f.get("decimals", "0")
        dp = 99 if prec == "INF" else int(prec)
        facts[*ctx[f.get("contextRef")], nm].add((dp, v))
    return r["accession"], dict(facts)


def decimal(s):
    return Decimal(s) if s else None


def check():
    sources = [
        r
        for f in [
            "finance/current-sources",
            "finance/prior-sources",
            "finance/annual-sources",
            "forward/originals",
        ]
        for r in table(f + ".csv")
    ]
    with ProcessPoolExecutor(4) as ex:
        original = dict(ex.map(parse, sources, chunksize=5))
    print("original statements", len(original))

    def read(acc, s, e, t):
        values = set().union(
            *(
                original[acc].get((s, e, tag), set())
                for tag in (GAAP | {TAX} if t == "sales" else [t])
            )
        )
        if values:
            precision, value = max(values)
            if all(
                (p == precision and value == v)
                or (
                    precision > p
                    and abs(value - v) <= Decimal("0.5") * Decimal(10) ** (-p)
                )
                for p, v in values
            ):
                return value

    for source in ("finance/members", "forward/members"):
        for r in table(source + ".csv"):
            for s, e, t, key in [
                ("2025-07-01", "2025-09-30", "sales", "prior_sales"),
                ("2026-07-01", "2026-09-30", "sales", "sales"),
                (
                    "2026-07-01",
                    "2026-09-30",
                    "NetIncomeLoss",
                    "income" if source.startswith("finance") else "net_income",
                ),
                ("2026-07-01", "2026-09-30", "ProfitLoss", "profit_loss"),
            ]:
                v = read(r["q3"], s, e, t)
                assert v == decimal(r[key]), (r["cik"], key, v, r[key])
        print(source, "all Q3 inputs and earnings", len(table(source + ".csv")))
    bridges = table("finance/bridges.csv")
    for r in bridges:
        s, e = r["start"], r["end"]
        for side, field in [("old", "original"), ("comparative", "current")]:
            acc = r[field]
            if not acc:
                assert not r[side + "_sales"] and not r[side + "_income"]
                continue
            income = read(acc, s, e, "NetIncomeLoss")
            if side == "old" and r["review"].startswith("face"):
                income = read(acc, s, e, "ProfitLoss")
                if r["review"] == "face_parent":
                    income -= read(
                        acc, s, e, "NetIncomeLossAttributableToNoncontrollingInterest"
                    )
            assert income == decimal(r[side + "_income"]) and read(
                acc, s, e, "sales"
            ) == decimal(r[side + "_sales"]), (r, side)
        for item in ("income", "sales"):
            a, b = decimal(r["old_" + item]), decimal(r["comparative_" + item])
            expected = (
                "unresolved" if None in (a, b) else "equal" if a == b else "changed"
            )
            assert expected == r[item + "_check"]
    print(
        "comparatives",
        len(bridges),
        collections.Counter(r["income_check"] for r in bridges),
        collections.Counter(r["sales_check"] for r in bridges),
    )
    prior = table("../cycle-10/recruit/comparatives.csv")
    flagged = {
        r["target"]
        for r in prior
        if r["sales_check"] != "equal" or r["income_check"] != "equal"
    }
    assert len(flagged) == 22 and {
        (r["target"], r["cik"], r["part"]) for r in prior
    } == {(r["target"], r["cik"], r["part"]) for r in bridges}
    att = set()
    tally = collections.Counter()
    for m in table("finance/members.csv"):
        n, g = decimal(m["income"]), decimal(m["profit_loss"])
        if g is None or g == n:
            continue
        att.add(m["target"])
        k = m["cik"]
        tags = m["nci_basis"].split()
        if k == "0001282224":
            assert g - n == 1 and m["nci"] == "" and decimal(m["unexplained"]) == 1
            tally["unresolved"] += 1
            continue
        if k == "0002024218":
            tags = [tags[0], "IncomeLossAttributableToNoncontrollingInterest"]
            assert decimal(m["preferred"]) == 1884000
        vals = [read(m["q3"], "2026-07-01", "2026-09-30", t) for t in tags]
        assert None not in vals, (k, tags, vals)
        assert sum(vals) == g - n == decimal(m["nci"]) + (decimal(m["preferred"]) or 0)
        tally["reconciled"] += 1
    print(
        "flagged",
        len(flagged),
        "attribution",
        len(att),
        "overlap",
        len(flagged & att),
        tally,
    )
    assert len(att) == 46


if __name__ == "__main__":
    check()
