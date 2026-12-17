"""Recover every amount directly from first 10-Q or 10-K, using existing public cache only."""

import hashlib, json, re, gzip
from decimal import Decimal as Q
from lines import rows, paragraphs
from archive import CACHE, CODES, dates
from evaluate import save


def amount(s):
    val = Q(s.replace(",", "").replace("(", "-").replace(")", ""))
    assert val.is_finite()
    return val


def ledgers():
    statements = []
    receipts = []
    for f in sorted(CACHE.glob("CIK*.gz")):
        data = gzip.decompress(f.read_bytes())
        m = json.loads(f.with_suffix(".json").read_text())
        assert hashlib.sha256(data).hexdigest() == m["sha256"]
        receipts.append(m)
    assert len(receipts) >= 2
    for s, c in CODES.items():
        for code, filed, accepted, url in dates(s):
            y = int(code[-6:-2])
            p = code[-2:]
            end = f"{y}-" + {"Q1": "03-31", "Q3": "09-30", "FY": "12-31"}[p]
            cutoff = {"Q1": f"{y}-06-30", "Q3": f"{y}-12-12", "FY": f"{y + 1}-06-30"}[p]
            assert end < accepted[:10] <= filed <= cutoff
            src = CACHE / (code + ".gz")
            meta = json.loads(src.with_suffix(".json").read_text())
            raw = gzip.decompress(src.read_bytes())
            assert (
                url == meta["url"] and hashlib.sha256(raw).hexdigest() == meta["sha256"]
            )
            doc = raw.decode("utf-8", "replace")
            line = ""
            first = second = share = gap = prev_gap = ""
            if p == "FY":
                expr = (
                    r"sales to GM (?:were|accounted for|represented) (?:approximately )?([0-9.]+)% of (?:our )?(?:consolidated )?net sales in "
                    + str(y)
                )
                hits = {
                    x for par in paragraphs(doc) for x in re.findall(expr, par, re.I)
                }
                assert len(hits) == 1, (code, hits)
                share = Q(hits.pop())
            else:
                values = list(rows(doc))
                label = "net sales" if s == "AXL" else "automotive"
                k = next(
                    i
                    for i, line in enumerate(values)
                    if line.lower().startswith(label + " | ")
                )
                context = " ".join(values[k - 5 : k]).lower()
                assert (
                    "three months ended" in context
                    and str(y) in context
                    and str(y - 1) in context
                ), (code, context)
                assert ("march 31" if p == "Q1" else "september 30") in context, (
                    code,
                    context,
                )
                assert (p == "Q1") or (
                    "nine months" in context
                    and context.index("three months") < context.index("nine months")
                )
                line = k + 1
                fields = values[k].split(" | ")[1:]
                assert len(fields) == (2 if p == "Q1" else 4), (code, fields)
                first, second = map(amount, fields[:2])
                assert min(first, second) > 0
                check = values[k + 1 : k + 3]
                labels = (
                    ["cost of goods sold", "gross profit"]
                    if s == "AXL"
                    else ["gm financial", "total net sales"]
                )
                assert all(
                    line_.lower().startswith(phrase)
                    for line_, phrase in zip(check, labels)
                ), (code, check)
                v1, v2 = (
                    [amount(x) for x in line_.split(" | ")[1:3]] for line_ in check
                )
                gap, prev_gap = [
                    x - a - b if s == "AXL" else x + a - b
                    for x, a, b in zip((first, second), v1, v2)
                ]
                assert max(abs(gap), abs(prev_gap)) <= (
                    Q("0.1") if s == "AXL" else Q(1)
                ), (code, gap, prev_gap)
            statements.append(
                dict(
                    key=code,
                    cik=c,
                    period=p,
                    end=end,
                    filed=filed,
                    accepted=accepted,
                    line=line,
                    USD_m=first,
                    comparative_USD_m=second,
                    tie_gap_USD_m=gap,
                    prior_gap_USD_m=prev_gap,
                    GM_sales_pct=share,
                    **meta,
                )
            )
    assert len(statements) == 41
    save("reports.csv", statements)
    save("metadata.csv", receipts)


if __name__ == "__main__":
    ledgers()
