"""Primary statement cross-check independent of the SEC fact API. No outcome retrieval."""

import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, InvalidOperation
from html import unescape

from collect12 import D, R, archives, exhibit, local, readfile, rows, save

TEXT = {
    "control": r"controlling (?:shareholder|stockholder)|controlled company|wholly[- ]owned subsidiary of|ultimate parent|controlled by",
    "deal": r"reverse acquisition|merger agreement|pending merger|take[- ]private|plan of merger|change in control",
    "scope": r"real estate investment trust|deconsolidation|discontinued operations|restatement|reverse merger",
    "demand": r"order backlog|backlog of orders|remaining performance obligation",
    "fx": r"foreign currency translation|exchange rate fluctuations|constant currency|foreign exchange (?:gain|loss)",
}


def names(s):
    return " ".join(re.findall("[A-Z0-9]+", s.upper()))


def check(raw, row):
    k = row["cik"]
    body = ET.fromstring(
        re.sub(rb"<(script|noscript)\b.*?</\1>", b"", raw, flags=re.DOTALL | re.IGNORECASE)
    )
    resources = body
    if row["form"] == "40-F" and not body.findall(".//{*}context"):
        # Some iXBRL document sets provide shared contexts in the filing cover.
        cover = readfile(local(k, "doc", row["annual_url"]))
        assert row["annual_url"].rsplit("/", 1)[0] == row["source"].rsplit("/", 1)[0]
        resources = ET.fromstring(
            re.sub(rb"<(script|noscript)\b.*?</\1>", b"", cover, flags=re.DOTALL | re.IGNORECASE)
        )
    unit_ids = {
        u.attrib["id"]
        for u in resources.findall(".//{*}unit")
        if len(u) == 1 and (u.findtext("{*}measure") or "").upper() == "ISO4217:" + row["currency"]
    }
    contexts = {}
    for ctx in resources.findall(".//{*}context"):
        if ctx.find(".//{*}scenario") is not None or ctx.find(".//{*}segment") is not None:
            continue
        if (ctx.findtext(".//{*}identifier") or "").zfill(10) != k:
            continue
        contexts[ctx.attrib["id"]] = (ctx.findtext(".//{*}startDate"), ctx.findtext(".//{*}endDate"))
    values = defaultdict(set)
    missing = []
    prefixes = ["q3", "nine"] if row["form"] == "10-K" else ["annual"]
    expected = {}
    for prefix in prefixes:
        yr = 2025 if prefix == "annual" else 2026
        begin = "07-01" if prefix == "q3" else "01-01"
        finish = "12-31" if prefix == "annual" else "09-30"
        for label in ("sales", "prior_sales", "net_income", "profit_loss"):
            field = prefix + "_" + label
            if not row[field]:
                continue
            year = yr - (label == "prior_sales")
            tags = row[prefix + "_tags"].split()
            if label == "net_income":
                tags = [
                    "NetIncomeLoss"
                    if row["taxonomy"] == "us-gaap"
                    else "ProfitLossAttributableToOwnersOfParent"
                ]
            if label == "profit_loss":
                tags = ["ProfitLoss"]
            for tag in tags:
                idx = (f"{year}-{begin}", f"{year}-{finish}", row["taxonomy"] + ":" + tag)
                expected[idx] = (field, Decimal(row[field]))
    for f in body.findall(".//{*}nonFraction"):
        ref = f.get("contextRef")
        if ref not in contexts or f.get("unitRef") not in unit_ids:
            continue
        idx = (*contexts[ref], f.get("name"))
        if idx not in expected or f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in (
            "1",
            "true",
        ):
            continue
        fmt = f.get("format", "").lower().split(":")[-1]
        text = "".join("".join(f.itertext()).split())
        if fmt in ("zerodash", "fixed-zero"):
            text = "0"
        elif fmt in ("num-dot-decimal", "numdotdecimal", ""):
            text = text.replace(",", "")
        elif fmt in ("num-comma-decimal", "numcommadecimal"):
            text = text.replace(".", "").replace(",", ".")
        else:
            continue
        try:
            n = Decimal(f.get("sign", "") + text).scaleb(int(f.get("scale", "0")))
            if n.is_finite():
                values[idx].add((n, f.get("decimals", "INF")))
        except InvalidOperation:
            continue
    for idx, (label, v) in expected.items():
        if not any(n == v for n, _ in values[idx]) or any(
            n != v and (dec == "INF" or 2 * abs(n - v) > Decimal(10) ** (-int(dec)))
            for n, dec in values[idx]
        ):
            missing.append(label)
    return len(expected), len(missing), " ".join(missing)


def scan(job):
    row, rec, group = job
    output = dict(
        **rec,
        target=row["target"],
        cohort=row["cohort"],
        expected="",
        unconfirmed="",
        issues="",
        within_group="",
        **dict.fromkeys(TEXT, ""),
    )
    if rec["status"] != "ok":
        return output
    raw = readfile(rec)
    s = raw.decode("utf-8", errors="replace")
    s = re.sub(r"<(ix:header|script|style)\b.*?</\1>", " ", s, flags=re.IGNORECASE | re.DOTALL)
    s = " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())
    for key, reg in TEXT.items():
        output[key] = len(re.findall(reg, s, re.IGNORECASE))
    clean = " " + names(s) + " "
    output["within_group"] = " ".join(
        q for q, v in group.items() if q != row["cik"] and len(v) >= 7 and " " + v + " " in clean
    )
    try:
        output["expected"], output["unconfirmed"], output["issues"] = check(raw, row)
    except ET.ParseError:
        output["issues"] = "xml"
    return output


def main(preview):
    index = archives()
    selected = rows(R / "selected.csv")
    candidates = defaultdict(dict)
    for row in selected:
        candidates[row["target"]][row["cik"]] = " ".join(names(row["name"]).split()[:2])
    jobs = []
    covers = []
    for row in selected:
        k = row["cik"]
        rec = index.get((k, "doc")) or local(k, "doc", row["source"])
        if preview and not rec:
            continue
        assert rec and rec["url"] == row["source"], (k, rec)
        if row["form"] == "40-F":
            covers.append(rec)
            row["source"] = exhibit(k, row["source"])
            rec = local(k, "exhibit", row["source"])
        jobs.append((row, rec, candidates[row["target"]]))
    with ProcessPoolExecutor(6) as pool:
        output = list(pool.map(scan, jobs))
    print(len(output), "documents", Counter(r["issues"] for r in output))
    print(
        "possible internal references",
        [(r["cik"], r["within_group"]) for r in output if r["within_group"]],
    )
    if not preview:
        save(D / "documents.csv", output)
        save(D / "covers.csv", covers)
        removed = {"0001791863": "common_control", "0001018724": "guidance"}
        save(
            D / "exclusions.csv",
            [dict(reason=removed[r["target"]], **r) for r in selected if r["target"] in removed],
        )
        save(D / "members.csv", [r for r in selected if r["target"] not in removed])
    return output


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--preview"])
    main(bool(sys.argv[1:]))
