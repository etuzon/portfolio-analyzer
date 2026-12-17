"""Assemble and independently check the provenance of a human-reviewed record."""

import csv
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from collections import Counter

from evidence import HERE, checked_inputs, draw, visible, load_doc, write_csv

FIELDS = [name + "_" + lang for name in ("reason","revenue","margin","cash","financing","control")
          for lang in ("en","he")]


def read(file):
    with (HERE / file).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ratio(x, y):
    if x["currency"] != y["currency"] or x["taxonomy"] != y["taxonomy"]:
        raise ValueError("incompatible basis")
    sales = [Decimal(r["annual_sales"]) for r in (x, y)]
    if any(not s.is_finite() or s <= 0 for s in sales):
        raise ValueError("invalid sales")
    return Fraction(max(sales)) / Fraction(min(sales))


def base_records():
    members, docs = checked_inputs()
    for group in draw():
        target, first, second = group[4:7]  # peer order follows CIK, not sales
        for peer in (first, second):
            x, y = members[target], members[peer]
            source = "q3" if x["cohort"] == "new" else "annual"
            r = ratio(x, y)
            yield dict(target=target, peer=peer, cohort=x["cohort"], sic=x["sic"],
                       target_name=x["name"], peer_name=y["name"],
                       target_url=docs[target]["url"], peer_url=docs[peer]["url"],
                       target_filed=x[source + "_filed"], peer_filed=y[source + "_filed"],
                       currency=x["currency"], target_sales=x["annual_sales"],
                       peer_sales=y["annual_sales"],
                       target_annual_url=x["annual_url"], peer_annual_url=y["annual_url"],
                       sales_multiple=format(Decimal(r.numerator) / r.denominator, ".6f"))


def digests(positions):
    _, docs = checked_inputs()
    for cik, offsets in sorted(positions.items()):
        text = visible(load_doc(docs[cik]))
        for offset in sorted(set(offsets)):
            if not 0 <= offset < len(text):
                raise ValueError(f"bad offset {cik}")
            window = text[max(0, offset-80):offset+320]
            yield {"cik": cik, "offset": offset, "start": max(0, offset-80),
                   "length": len(window), "span_sha256": sha256(window.encode()).hexdigest(),
                   "url": docs[cik]["url"]}


def report(rows):
    members, _ = checked_inputs()
    grades, capacity = Counter(), Counter()
    for g in draw():
        target = g[4]
        group = [row for row in rows if row["target"] == target]
        if len(group) != 2:
            raise ValueError(target)
        grades.update(x["grade"] for x in group)
        ok = [x["grade"] in ("A", "B") for x in group]
        if any(x["grade"] == "U" for x in group):
            status = "unresolved"
        elif all(x["grade"] == "A" for x in group):
            status = "both_close"
        elif all(ok):
            status = "both_usable_with_limits"
        elif not any(ok):
            status = "neither"
        else:
            ratios = [ratio(members[target], members[x["peer"]]) for x in group]
            status = ("one_tie" if ratios[0] == ratios[1] else
                      "one_nearer" if ratios[ok.index(True)] == min(ratios) else "one_farther")
        capacity[status] += 1
        print(target, status)
    print(grades, capacity)


if __name__ == "__main__":
    import argparse
    rows = read("pairs.csv")
    for base, row in zip(base_records(), rows, strict=True):
        if any(row[k] != v for k, v in base.items()):
            raise ValueError(f"changed membership or evidence for {row['peer']}")
        if row["grade"] not in {"A", "B", "X", "U"} or not all(row[k] for k in FIELDS):
            raise ValueError(f"invalid review {row['peer']}")
    report(rows)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="Also verify archived source anchors")
    if parser.parse_args().archive:
        anchors = read("anchors.csv")
        positions = {}
        for anchor in anchors:
            positions.setdefault(anchor["cik"], []).append(int(anchor["offset"]))
        for ref, row in zip(digests(positions), anchors, strict=True):
            if any(str(v) != row[k] for k, v in ref.items()):
                raise ValueError(f"anchor changed for {row['cik']}")
        print(len(anchors), "source anchors verified")
