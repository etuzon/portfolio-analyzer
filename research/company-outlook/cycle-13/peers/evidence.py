"""P2 issuer screen. Local archived originals only. No network or forecast inputs."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import gzip
from hashlib import sha256
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from collections import Counter

from select_groups import HERE, INPUT, draw, roster

CONCEPTS = {
    "us-gaap": {
        "cfo": "NetCashProvidedByUsedInOperatingActivities",
        "capex": "PaymentsToAcquirePropertyPlantAndEquipment",
        "financing": "NetCashProvidedByUsedInFinancingActivities",
        "current_ltd": "LongTermDebtCurrent",
        "noncurrent_ltd": "LongTermDebtNoncurrent",
    },
    "ifrs-full": {
        "cfo": "CashFlowsFromUsedInOperatingActivities",
        "capex": "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
        "financing": "CashFlowsFromUsedInFinancingActivities",
        "current_ltd": "CurrentPortionOfNoncurrentBorrowings",
        "noncurrent_ltd": "NoncurrentBorrowings",
    },
}
RELATED = r"\brelated[\s-]+part(?:y|ies)\b"
CONTROL = (r"\b(?:under common control|common ownership|controlling (?:stockholder|shareholder)s?|"
           r"controlled by|ultimate parent|majority[- ]owned|variable interest entit(?:y|ies))\b")
NS = "{http://www.xbrl.org/2003/instance}"
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
DATA = HERE.parents[3] / ".runtime"


def checked_inputs():
    for line in (HERE / "selection.sha256").read_text().splitlines():
        digest, name = line.split("  ")
        if sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"changed input {name}")
    members = {m["cik"]: m for m in roster()}
    if len(members) != 192 or len(roster()) != 192:
        raise ValueError("unexpected roster")
    docs = {}
    with (INPUT / "documents.csv").open(encoding="utf-8") as f:
        for d in csv.DictReader(f):
            cik = d["cik"]
            if cik not in members:
                continue
            m = members[cik]
            period = "q3" if m["cohort"] == "new" else "annual"
            path = f"f011-cycle12-forward/{d['kind']}/{cik}.gz"
            if (d["kind"] not in {"exhibit", "doc"} or d["path"] != path or
                    cik in docs or d["status"] != "ok" or d["url"] != m["source"] or
                    not d["url"].startswith(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                                            f"{m[period].replace('-', '')}/") or
                    (d["target"], d["cohort"]) != (m["target"], m["cohort"]) or
                    not m[period + "_filed"] <= d["utc"][:10] <= "2026-12-13"):
                raise ValueError(f"bad source {cik}")
            docs[cik] = d
    if docs.keys() != members.keys():
        raise ValueError("incomplete source list")
    return members, docs


def load_doc(source):
    raw = gzip.open(DATA / source["path"]).read()
    if sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("archive content mismatch")
    # Some SEC HTML wrappers inject non-XML script tags into XHTML.
    return ET.fromstring(re.sub(br"<script\b.*?</script>", b"", raw, flags=re.I | re.S))


def visible(root):
    for h in root.findall(".//" + IX + "header"):
        h.clear()
    body = root.find("{*}body")
    if body is None:
        raise ValueError("no filing body")
    return " ".join(" ".join(body.itertext()).replace("\u200b", "").split())


def money(fact):
    """No locale inference or conversion. Refuse unsupported or ambiguous values."""
    t = "".join("".join(fact.itertext()).split())
    fmt = fact.get("format", "").split(":")[-1].replace("-", "")
    sign = fact.get("sign", "")
    if sign not in {"", "-"} or fact.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in {"1", "true"}:
        raise ValueError("invalid fact")
    if fmt in {"zerodash", "fixedzero", "numdash"} and t in {"-", "‐", "–", "—", "−"}:
        return Decimal(0)
    if fmt not in {"", "numdotdecimal"} or not re.fullmatch(r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?", t):
        raise ValueError(f"invalid rendering {fmt} {t}")
    return Decimal(sign + t.replace(",", "")).scaleb(int(fact.get("scale", "0")))


def resolve(candidates):
    if not candidates:
        return "", "absent"
    if not any(ok for ok, _ in candidates):
        return "", "wrong_scope_date_or_unit"
    chosen = [f for ok, f in candidates if ok]
    if all(f.get("{http://www.w3.org/2001/XMLSchema-instance}nil") in {"true", "1"} for f in chosen):
        return "", "filed_nil"
    try:
        values = {money(f) for f in chosen}
    except ValueError:
        return "", "unreadable"
    if len(values) > 1:
        return "", "conflict"
    return format(values.pop(), "f"), "reported"


def facts(root, m, start, end):
    periods = {}
    for ctx in root.iter(NS + "context"):
        if (ctx.find(".//" + NS + "segment") is not None or ctx.find(NS + "scenario") is not None
                or ctx.findtext(".//" + NS + "identifier") != m["cik"]):
            continue
        period = ctx.find(NS + "period")
        if (period.findtext(NS + "startDate"), period.findtext(NS + "endDate")) == (start, end):
            periods[ctx.get("id")] = "flow"
        elif period.findtext(NS + "instant") == end:
            periods[ctx.get("id")] = "balance"

    units = {u.get("id") for u in root.iter(NS + "unit")
             if len(u) == 1 and u.findtext(NS + "measure") == "iso4217:" + m["currency"]}
    tags = {m["taxonomy"] + ":" + concept: key for key, concept in CONCEPTS[m["taxonomy"]].items()}
    buckets = {key: [] for key in tags.values()}
    for f in root.iter(IX + "nonFraction"):
        field = tags.get(f.get("name"))
        if field:
            expected = "balance" if field.endswith("ltd") else "flow"
            ok = periods.get(f.get("contextRef")) == expected and f.get("unitRef") in units
            buckets[field].append((ok, f))
    result = {}
    for field, candidates in buckets.items():
        result[field], result[field + "_status"] = resolve(candidates) if periods else ("", "missing_context")
        result[field + "_refs"] = "|".join(f.get("contextRef") + "/" + f.get("unitRef") for ok, f in candidates if ok)
    return result


def stem(name):
    tokens = re.findall("[a-z0-9]+", name.casefold())
    while tokens and tokens[-1] in {"inc", "ltd", "corp", "corporation", "plc", "limited", "co",
                                    "group", "holdings", "company", "de", "fi", "nv", "llc"}:
        tokens.pop()
    return r"\W+".join(tokens) if len("".join(tokens)) >= 3 else r"q2\W+holdings" if tokens == ["q2"] else ""


def leads(text, others):
    result = {}
    for key, regex in [("related", RELATED), ("control", CONTROL)]:
        starts = [m.start() for m in re.finditer(regex, text, re.I)]
        result[key + "_mentions"] = len(starts)
        result[key + "_first"] = starts[0] if starts else ""
    result["other_names"] = "|".join(
        cik for cik, name in sorted(others.items())
        if stem(name) and re.search(r"\b" + stem(name) + r"\b", text, re.I))
    result["names_unchecked"] = "|".join(cik for cik, name in sorted(others.items()) if not stem(name))
    return result


def screen():
    members, docs = checked_inputs()
    selected = {x for group in draw() for x in group[4:7]}
    for cik, m in members.items():
        source = docs[cik]
        root = load_doc(source)
        p = "q3" if m["cohort"] == "new" else "annual"
        start, end = ("2026-01-01", "2026-09-30") if p == "q3" else ("2025-01-01", "2025-12-31")
        others = {k: v["name"] for k, v in members.items() if v["target"] == m["target"] and k != cik}
        amounts = facts(root, m, start, end)
        text = visible(root)
        yield {**{k: m[k] for k in ("cik", "target", "cohort", "role", "sic", "name", "currency", "taxonomy")},
               "form": "10-Q" if p == "q3" else m["form"], "filed": m[p + "_filed"],
               "accession": m[p], "start": start, "end": end, "reviewed": int(cik in selected),
               **{k: source[k] for k in ("url", "utc", "sha256")},
               **leads(text, others), **amounts}


def write_csv(dest, rows):
    rows = list(rows)
    with dest.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "screen.csv")
    args = parser.parse_args()
    rows = list(screen())
    write_csv(args.output, rows)
    print(len(rows), "source documents")
    for key in CONCEPTS["us-gaap"]:
        print(key, Counter(r[key + "_status"] for r in rows))
