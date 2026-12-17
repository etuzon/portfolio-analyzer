"""Verify selected international inline statements, plus historic and current comparative pairs."""

import re
from collections import Counter, defaultdict
from decimal import Decimal as D
from xml.etree import ElementTree as ET

from audit import amount
from extracts import HERE, SALES, P, rows, save, tables
from obtain import source, verify


def inline():
    for r in rows(HERE / "foreign-sources.csv"):
        if r["year"] == "2018":
            continue  # original HTML for ownership review only
        raw, _stamp, h = verify(source(r["accession"]), r["url"])
        assert h == r["sha256"]
        doc = ET.fromstring(
            re.sub(
                rb"<(script|noscript)\b.*?</\1>",
                b"",
                raw,
                flags=re.IGNORECASE | re.DOTALL,
            )
        )
        usd = {
            u.get("id")
            for u in doc.findall(".//{*}unit")
            if len(u) == 1 and u.findtext("{*}measure") == "iso4217:USD"
        }
        y = int(r["year"])
        when = {}
        for c in doc.findall(".//{*}context"):
            if (
                c.find(".//{*}segment") is not None
                or c.find(".//{*}scenario") is not None
            ):
                continue
            for yr in (y, y - 1):
                if (
                    c.findtext(".//{*}startDate") == f"{yr}-01-01"
                    and c.findtext(".//{*}endDate") == f"{yr}-12-31"
                ):
                    assert int(c.findtext(".//{*}identifier")) == int(r["cik"])
                    when[c.get("id")] = yr
        fields = defaultdict(set)
        for f in doc.findall(".//{*}nonFraction"):
            tag = f.get("name").split(":")[-1]
            ctx = f.get("contextRef")
            if ctx not in when or f.get("unitRef") not in usd:
                continue
            if tag not in (
                *SALES,
                "Revenue",
                "ProfitLossAttributableToOwnersOfParent",
                "ProfitLoss",
                "NetIncomeLoss",
            ):
                continue
            v = "".join(f.itertext()).replace(",", "").strip()
            if f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in ["true", "1"]:
                continue
            if (f.get("format") or "").endswith(("zerodash", "fixed-zero")):
                v = "0"
            usd_value = D(f.get("sign", "") + v).scaleb(int(f.get("scale", 0)))
            yr = when[ctx]
            if tag in (*SALES, "Revenue"):
                key = "sales" if yr == y else "prior"
            elif yr != y:
                continue
            elif tag == "ProfitLoss":
                key = "group"
            else:
                key = "owner"
            fields[key].add(usd_value)
            yield {
                "cik": r["cik"],
                "accession": r["accession"],
                "year": yr,
                "tag": tag,
                "context": ctx,
                "fact_id": f.get("id"),
                "sign": f.get("sign"),
                "scale": f.get("scale"),
                "value": v,
                "usd": format(usd_value, "f"),
            }
        for key in ("sales", "prior", "owner", "group"):
            if r[key]:
                assert D(r[key]) in fields[key], (r[key], key, r["cik"], fields)


def status(a, b):
    return "unresolved" if a is None or b is None else "equal" if a == b else "changed"


def originals():
    p = tables("prior")
    d = tables("current")
    orig = {(r["cik"], r["end"]): r for r in rows(HERE / "prior-sources.csv")}
    for r in rows(P / "recruit/comparatives.csv"):
        k = r["cik"]
        stop = r["period_end"]
        old = orig.get((k, stop), {})
        for scope in ["quarter", "ytd"]:
            start = (
                ("2025-04-01" if r["part"] == "second" else "2025-07-01")
                if scope == "quarter"
                else "2025-01-01"
            )
            before = p.get((old.get("accession"), start, stop), {})
            after = d[r["comparison"], start, stop]
            sal = amount(before) if before else None
            ni = before.get("NetIncomeLoss")
            cmp = amount(after)
            cmp_ni = after.get("NetIncomeLoss")
            treatment = (
                "no_filing"
                if not old
                else "period"
                if old["accession"] != r["original"]
                else "direct"
            )
            if (
                k in ["0001831915", "0000728385", "0000764065", "0001916558"]
                and ni is None
                and before
            ):
                if k == "0000764065":
                    assert before["ProfitLoss"] == (
                        -470000000 if scope == "quarter" else -953000000
                    )
                    ni = (
                        before["ProfitLoss"]
                        - before["NetIncomeLossAttributableToNoncontrollingInterest"]
                    )
                    assert ni == (
                        -483000000 if scope == "quarter" else -978000000
                    )  # Direct Cliffs shareholder loss
                    treatment = "face_parent"
                else:
                    ni = before[
                        "ProfitLoss"
                    ]  # single net income line confirmed manually for the listed issuers
                    treatment = "face_net"
            if scope == "quarter":
                for f, v in [
                    ("comparative_sales", cmp),
                    ("comparative_income", cmp_ni),
                    ("original_sales", sal),
                    ("original_income", ni),
                ]:
                    if r[f]:
                        assert D(r[f]) == v, (k, f, v, r[f])
            yield {
                "panel": r["panel"],
                "target": r["target"],
                "cik": k,
                "scope": scope,
                "start": start,
                "end": stop,
                "part": r["part"],
                "original_screen": r["original"],
                "original": old.get("accession"),
                "current": r["comparison"],
                "review": treatment,
                "old_sales": sal,
                "comparative_sales": cmp,
                "sales_delta": cmp - sal if sal is not None else None,
                "sales_check": status(sal, cmp),
                "old_income": ni,
                "comparative_income": cmp_ni,
                "income_delta": cmp_ni - ni if None not in (ni, cmp_ni) else None,
                "income_check": status(ni, cmp_ni),
                "old_url": old.get("url"),
                "current_url": r["comparison_link"],
            }


if __name__ == "__main__":
    save("foreign-inline.csv", inline())
    ledger = list(originals())
    save("bridges.csv", ledger)
    for label in ["quarter", "ytd"]:
        subset = [r for r in ledger if r["scope"] == label]
        print(label, Counter(r["review"] for r in subset))
        for key in ["sales", "income"]:
            print(key, Counter(r[key + "_check"] for r in subset))
        print(
            "flagged",
            len(
                {
                    r["target"]
                    for r in subset
                    if r["sales_check"] != "equal" or r["income_check"] != "equal"
                }
            ),
        )
