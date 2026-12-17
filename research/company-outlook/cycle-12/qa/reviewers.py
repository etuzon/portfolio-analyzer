"""Check disclosed accounting mechanisms, peer definitions and ranking data."""

from collections import defaultdict
from html import unescape
import re
from filings import document
from support import *


def text(rawbytes):
    s = rawbytes.decode(errors="replace")
    s = re.sub("<ix:header[ >].*?</ix:header>", " ", s, flags=re.I | re.S)
    return " ".join(unescape(re.sub("<[^>]*>", " ", s)).split()).casefold()


def statements():
    src = {(int(r["cik"]), r["end"]): r for r in read("finance/statements.csv")}
    terms = {
        1555280: "one-month financial reporting lag",
        1834488: "trade-ins",
        1232524: "1,126.1",
        764065: "employment",
        1881487: "capitalized as property, plant and equipment at flotek",
        1962481: "reclassified to conform",
        1856485: "discontinued operations, net of taxes",
        1627223: "revision of previously issued",
        1178670: "modified retrospective basis",
        1337298: "weighted average",
        1111335: "assessing realizability",
        1816708: "employee stock purchase",
        788965: "interest income 855 289",
        1772720: "drivetrain",
        1556739: "64,128",
        948320: "448,009",
        1282224: "1,996",
    }
    for k, v in terms.items():
        end = (
            "2025-09-30"
            if k in (1772720, 1881487)
            else "2026-06-30"
            if k == 764065
            else "2026-09-30"
        )
        body = text(document(src[k, end]))
        assert v in body, (k, v)
    for r in read("finance/sources.csv"):
        data = text(raw("f011-cycle12-finance/" + r["accession"] + ".gz", r["sha256"]))
        assert iso(r["accepted"]) <= iso(r["retrieved_utc"]) < CUT
        if r["form"] == "424B4":
            for case in read("finance/cases.csv"):
                if case["cik"] == r["cik"]:
                    for f in ("support_sales", "support_income"):
                        assert f"{abs(int(case[f])) // 1000:,}" in data, (
                            r["cik"],
                            case[f],
                        )
    for r in read("expert_bridges.csv"):
        if r["annual"] != "1":
            continue
        s = next(x for x in read("annual_match.csv") if x["url"] == r["url"])
        body = text(raw("f011-cycle11/annual/" + s["accession"] + ".gz", r["source"]))
        anchors = {
            "0001062231": ["2,751.9", "2,811.7", "42.8"],
            "0001411207": [
                "2,518",
                "2,497",
                "current maturities of long-term debt 6",
                "deferred financing costs, net (see note 2) 15",
            ],
            "0001881487": ["923.5", "126.4", "1,107.9"],
            "0001175454": ["3,757,719", "3,427,129"],
            "0001693256": ["no outstanding debt", "17.1"],
        }
        for anchor in anchors[r["cik"]]:
            assert anchor in body, (r["cik"], anchor)
    print(
        "Statement and supplement disclosures located for all 19 comparative issuers, Dolphin and five post-result bridge cases."
    )


def peers():
    d = json.loads((C / "peers/review.json").read_text())
    firms = {x["cik"]: x for x in d["issuers"]}
    code = {x["code"]: x["cik"] for x in firms.values()}
    old = {
        r["cik"]: r
        for r in read("prior_calls.csv")
        if r["panel"].startswith(("Q", "forward"))
    }
    orig = {
        r["cik"]: r for r in read("finance/statements.csv") if r["end"] == "2026-09-30"
    }
    for k, x in firms.items():
        s = orig[k]
        assert (
            x["accession"] == s["accession"]
            and x["url"] == s["url"]
            and x["filed"] == s["filed"] <= d["cutoff"]
        )
        assert (
            x["annual_filed"] <= d["cutoff"]
            and x["annual_accession"].replace("-", "") in x["annual_url"]
        )
        body = text(document(s))
        for t in x["search_terms"]:
            assert t.casefold() in body, (k, t)
        close(x["margin_percent"], 100 * x["net_income"] / x["sales"])
        close(x["growth_percent"], 100 * (x["sales"] / x["prior_sales"] - 1))
        if x["mix_sales"] is not None:
            close(x["mix_percent"], 100 * x["mix_sales"] / x["sales"])
        if x["ppe"] is not None:
            close(x["ppe_assets"], x["ppe"] / x["assets"])
    grades = {}
    for z in read("peers/decisions.psv"):
        for m in z["candidates"].split():
            key = code[z["target"]], code[m]
            assert key not in grades
            grades[key] = z["grade"]
    for row in d["pairs"]:
        assert grades[row["target"], row["candidate"]] == row["grade"]
    for row in d["calls"]:
        k = row["target"]
        size = row["k"]
        candidates = {
            i for i, v in firms.items() if v["sic"] == firms[k]["sic"] and i != k
        }
        assert candidates == {i for x, i in grades if x == k}
        exact = all(firms[t]["ppe_assets"] is not None for t in candidates | {k})

        def price(i):
            return abs(math.log(firms[i]["fy_sales"]) - math.log(firms[k]["fy_sales"]))

        def dist(i):
            return price(i) + (
                abs(firms[i]["ppe_assets"] - firms[k]["ppe_assets"]) if exact else 0
            )

        expert = [i for (t, i), v in grades.items() if t == k and v in ("A", "B")]
        automated = sorted(candidates, key=lambda v: (dist(v), v))
        base = old[k]
        assert (
            row["outcome_peers"] == base["peers"].split()
            and row["deadline"] == base["deadline"]
            and row["status"] == "pending"
        )
        order = {
            "original": base["peers"].split(),
            "sales": sorted(candidates, key=lambda v: (price(v), v)),
            "automated": automated,
            "complete": automated if exact else [],
            "expert": expert,
            "strict": [i for i in expert if grades[k, i] == "A"],
            "hybrid": sorted(expert, key=lambda v: (grades[k, v], dist(v), v)),
        }[row["method"]]
        assert row["capacity"] == len(order) and row["original"] == base["third"]
        if len(order) < size:
            assert not row["peers"] and not row["call"] and row["abstention"]
            continue
        assert row["peers"] == order[:size]
        selected = [firms[i] for i in [k, *order[:size]]]
        assert row["call"] == group_label(
            [
                [num(str(item[t])) for t in ("sales", "prior_sales", "net_income")]
                for item in selected
            ]
        )
        close(row["growth_gap"], gap([item["growth_percent"] for item in selected]))
        close(row["margin_gap"], gap([item["margin_percent"] for item in selected]))
    a, b = 0, 0
    for r in read("finance/second.csv"):
        y, x = grades[r["target"], r["candidate"]], r["grade"]
        a += x == y
        b += (x in "AB") == (y in "AB")
    frozen = {r["cik"]: r for r in read("peers/historical-sources.csv")}
    for r in read("peers/historical-notes.psv"):
        x = frozen[r["cik"]]
        original = text(raw("f011-cycle11/annual/" + x["a"] + ".gz", x["sha256"]))
        terms = r["term"].split(";")
        assert all(t.casefold() in original for t in terms), (r["cik"], terms)
        path = Path("/tmp/c12-expert") / (r["cik"] + ".txt")
        assert x["afiled"] <= "2024-12-12"
        if not path.exists():
            continue
        passage = path.read_bytes()
        assert digest(passage) == x["passage"] and x["afiled"] <= "2024-12-12"
        assert all(
            k.casefold() in " ".join(passage.decode().split()).casefold()
            for k in r["term"].split(";")
        )
    print(
        "Peer filings",
        len(firms),
        "ordered pairs",
        len(grades),
        "method records",
        len(d["calls"]),
        "agreements on 18 pairs",
        a,
        "exact and",
        b,
        "eligibility. Historical passages",
        len(frozen),
    )


if __name__ == "__main__":
    statements()
    peers()
