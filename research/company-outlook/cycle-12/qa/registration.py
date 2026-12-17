"""Independent registration reconstruction and archived SEC custody checks."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from support import *


def verify(path, base):
    lines = path.read_text().splitlines()
    for row in lines:
        checksum, name = row.split("  ", 1)
        assert digest((base / name).read_bytes()) == checksum, name
    return len(lines)


def locks():
    counts = [verify(C / "prior.sha256", ROOT), verify(QA / "production.sha256", ROOT)]
    assert counts == [1475, 598]
    for folder in ("forward", "peers", "finance"):
        for p in (C / folder).glob("*.sha256"):
            if p.name != "checksums.sha256":
                verify(p, p.parent)
    for f in ("study", "overlay", "controls", "extended", "lag_design"):
        verify(C / (f + ".sha256"), C)
    for prefix, names in [
        ("forward", "design membership registration followup"),
        ("peers", "rubric design judgments"),
        ("peers", "historical-design historical"),
    ]:
        t = [iso((C / prefix / (x + ".utc")).read_text()) for x in names.split()]
        assert t == sorted(set(t)) and t[-1] < CUT
    print(
        "Integrity",
        counts,
        "prior research and production files, local timestamps and method digests.",
    )


def legacy():
    histories = {}
    for r in read("checkpoint.csv"):
        k = r["cik"]
        p = CACHE / "f011-cycle12-check" / f"{k}.gz"
        assert r["url"] == f"https://data.sec.gov/submissions/CIK{k}.json"
        body = json.loads(raw(p, r["sha256"]))
        assert int(body["cik"]) == int(k)
        assert iso(p.with_suffix(".utc").read_text()) == iso(r["retrieved"]) < CUT
        h = body["filings"]["recent"]
        assert all(f["filingTo"] < "2026-12-12" for f in body["filings"]["files"])
        assert max(h["filingDate"]) < "2026-12-12"
        j = max(range(len(h["form"])), key=h["acceptanceDateTime"].__getitem__)
        assert [
            h[z][j]
            for z in ("acceptanceDateTime", "filingDate", "form", "accessionNumber")
        ] == [r[z] for z in ("latest", "filed", "form", "accession")]
        assert iso(r["latest"]) < iso("2026-12-12T18:29:09Z")
        histories[k] = r["latest"]
    ledger = read("../cycle-11/forward/ledger.csv") + [
        dict(source="cycle-11/forward/forecasts.csv")
    ]
    originals = {}
    for L in ledger:
        path = C.parent / L["source"]
        checksum = digest(path.read_bytes())
        if "sha256" in L:
            assert checksum == L["sha256"]
        for j, v in enumerate(read(path), 2):
            key = L.get("panel", v.get("panel")), v["cik"]
            assert key not in originals
            originals[key] = (
                L["source"],
                j,
                checksum,
                L.get("deadline", v.get("deadline")),
                v,
            )
    calls = read("prior_calls.csv")
    roles = defaultdict(set)
    previous = {}
    for r in calls:
        panel, k = r["panel"], r["cik"]
        f, j, sha, deadline, v = originals.pop((panel, k))
        assert (f, str(j), sha, deadline) == tuple(
            r[x] for x in ("source", "row", "sha256", "deadline")
        )
        assert r["status"] == v.get("status", "pending") == "pending"
        assert all(r[x] == v.get(x, "") for x in ("peers", "alternate", "third", "v6"))
        assert r["midpoint_m"] == v.get("raw_m", "")
        h = {
            "06/03/2028": "FY_2026",
            "30/06/2027": "Q1_2027",
            "30/09/2027": "Q2_2027",
            "30/04/2027": "guidance",
        }[deadline]
        if h == "guidance":
            assert r["announcement"] == "31/03/2027"
            close(r["midpoint_m"], (num(v["low_m"]) + num(v["high_m"])) / 2)
        ids = [k] + r["peers"].split() + r["alternate"].split()
        assert max(histories[i] for i in ids) == r["latest"]
        previous[panel, k] = v
        for i in ids:
            roles[i].add(h)
    assert (
        not originals and len(calls) == 409 and len({r["panel"] for r in calls}) == 15
    )
    assert set(roles) == set(histories) and len(histories) == 592
    print(
        "Earlier 409 calls, 15 panels, 592 submission histories, latest acceptance",
        max(histories.values()),
    )
    return roles, previous


def source_data():
    deadline = iso((C / "forward/membership.utc").read_text())
    files = read("forward/sources.csv")
    index = {(s["cik"], s["kind"]): s for s in files}
    members = read("forward/members.csv")
    periods = {
        "annual": ("FY", 2025, "01-01", "12-31", "2026-01-01", "2026-06-30"),
        "q2": ("Q2", 2026, "04-01", "06-30", "2026-07-01", "2026-09-30"),
        "q3": ("Q3", 2026, "07-01", "09-30", "2026-10-01", "2026-12-13"),
        "nine": ("Q3", 2026, "01-01", "09-30", "2026-10-01", "2026-12-13"),
    }
    readings = 0
    for x in members:
        k = x["cik"]
        a, b = index[k, "sub"], index[k, "facts"]
        assert iso(a["utc"]) < deadline and iso(b["utc"]) < deadline
        assert a["url"] == f"https://data.sec.gov/submissions/CIK{k}.json"
        assert b["url"] == f"https://data.sec.gov/api/xbrl/companyfacts/CIK{k}.json"
        sub, facts = [json.loads(raw(s["path"], s["sha256"])) for s in (a, b)]
        assert int(sub["cik"]) == int(facts["cik"]) == int(k) and sub["sic"] == x["sic"]
        h = sub["filings"]["recent"]
        for name, (fp, y, start, end, day0, day1) in periods.items():
            if name != "annual" and x["cohort"] == "foreign":
                continue
            tag = "q3" if name == "nine" else name
            form = x["form"] if fp == "FY" else "10-Q"
            options = [
                (
                    h["filingDate"][i],
                    h["acceptanceDateTime"][i],
                    h["accessionNumber"][i],
                    i,
                )
                for i, m in enumerate(h["form"])
                if m == form and day0 <= h["filingDate"][i] <= day1
            ]
            day, accepted, acc, j = min(options)
            assert (
                acc == x[tag]
                and day == x[tag + "_filed"]
                and f"{y}-{end}" == h["reportDate"][j]
            )
            assert iso(accepted) <= min(iso(a["utc"]), iso(b["utc"]))
            assert (
                x[tag + "_url"]
                == f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{h['primaryDocument'][j]}"
            )
            basis = facts["facts"][x["taxonomy"]]

            def amounts(t, year):
                return [
                    q["val"]
                    for u, v in basis.get(t, {}).get("units", {}).items()
                    if u.upper() == x["currency"]
                    for q in v
                    if (
                        q.get("accn"),
                        q.get("filed"),
                        q.get("form"),
                        q.get("fp"),
                        q.get("start"),
                        q.get("end"),
                    )
                    == (acc, day, form, fp, f"{year}-{start}", f"{year}-{end}")
                ]

            owner = (
                "NetIncomeLoss"
                if x["taxonomy"] == "us-gaap"
                else "ProfitLossAttributableToOwnersOfParent"
            )
            for field, tags, year in [
                ("sales", x[name + "_tags"].split(), y),
                ("prior_sales", x[name + "_tags"].split(), y - 1),
                ("net_income", [owner], y),
                ("profit_loss", ["ProfitLoss"], y),
            ]:
                expected = num(x[name + "_" + field])
                for t in tags:
                    obs = amounts(t, year)
                    if expected is not None:
                        assert set(obs) == {expected} and all(
                            type(n) in (int, float) and math.isfinite(n) for n in obs
                        ), (k, name, field)
                        readings += 1
                    else:
                        assert len(set(obs)) != 1, (k, name, field, obs)
        assert bool(
            set.intersection(
                *[set(x[z + "_tags"].split()) for z in periods if x[z + "_tags"]]
            )
        )
    docs = read("forward/documents.csv") + read("forward/covers.csv")
    for x in docs:
        assert iso(x["utc"]) <= deadline and x["status"] == "ok"
        raw(x["path"], x["sha256"])
    withheld = {
        x["cik"] for x in read("forward/attempts.csv") if x["reason"] == "reserved"
    }
    assert not withheld & {x for x, t in index}
    print(
        "Dated first original figures",
        readings,
        "for",
        len(members),
        "members,",
        len(docs),
        "document digests,",
        len(withheld),
        "reserved issuer IDs absent from collection.",
    )


def prospective(existing, transfers):
    members = read("forward/members.csv")
    byid = {r["cik"]: r for r in members}
    groups = defaultdict(list)
    for m in members:
        groups[m["target"]].append(m["cik"])
    assert len(members) == len(byid) == 607 and len(groups) == 202
    assert len(set(byid) - set(existing)) == 192
    positions = set()
    calls = read("forward/forecasts.csv")
    panels = read("forward/panels.csv")
    assert len(calls) == 1702 and len(panels) == 127
    bypanel = defaultdict(list)
    for r in calls:
        t, h = r["cik"], r["horizon"]
        ids = groups[t]
        assert ids == [t, *r["peers"].split()]
        assert r["status"] == "pending" and r["as_of"] == "13/12/2026"
        g = [byid[i] for i in ids]
        assert (
            len(set((x["sic"], x["taxonomy"], x["currency"], x["cohort"]) for x in g))
            == 1
        )
        assert all(x["sic"] == r["sic"] and x["cohort"] == r["cohort"] for x in g)
        if g[0]["prior_panel"]:
            v = transfers[g[0]["prior_panel"], t]
            assert v["peers"] == r["peers"]
            assert all(
                r[z] == v.get(z, "")
                for z in (
                    "third",
                    "nine",
                    "persistence",
                    "v6",
                    "growth",
                    "margin",
                    "both",
                )
            )
        else:
            assert not set(ids).intersection(existing)
            assert not any(r[z] for z in ("v6", "growth", "margin", "both"))
        for k in ids:
            assert h not in existing.get(k, set()) and (k, h) not in positions
            positions.add((k, h))
        term, y = h.split("_")
        first = date(int(y), 1 if term == "FY" else 3 * int(term[1]) - 2, 1)
        stop = (
            date(int(y) + 1, 1, 1)
            if term in ("FY", "Q4")
            else date(int(y), first.month + 3, 1)
        )
        next_date = date(
            stop.year + (stop.month == 10),
            1 if stop.month == 10 else stop.month + (6 if term in ("FY", "Q4") else 3),
            1,
        )
        assert tuple(r[f] for f in ("start", "end", "open", "deadline")) == tuple(
            d.strftime("%d/%m/%Y")
            for d in [
                first,
                stop - timedelta(days=1),
                stop,
                next_date - timedelta(days=1),
            ]
        )

        def vals(which, metric="net_income"):
            return [
                [num(x[which + "_" + z]) for z in ("sales", "prior_sales", metric)]
                for x in g
            ]

        assert (
            r["persistence"] == group_label(vals("annual"))
            and r["neutral"] == "neutral"
        )
        if r["cohort"] == "foreign":
            assert term == "FY"
            pm, ref, basis = "persistence", "neutral", "annual"
        else:
            for source, field in [("q2", "second"), ("q3", "third"), ("nine", "nine")]:
                assert r[field] == group_label(vals(source))
            assert r["agreement"] == (r["third"] if r["nine"] == r["third"] else "")
            a, b = [gap([100 * s / p for s, p, n in vals(q)]) for q in ("q3", "q2")]
            mg = gap([100 * n / s for s, p, n in vals("q3")])
            assert r["accel"] == label((3 * a - b) / 2, mg)
            pm, ref, basis = {
                "FY_2026": ("nine", "persistence", "nine"),
                "FY_2027": ("persistence", "nine", "annual"),
            }.get(h, ("third", "nine", "q3"))
        assert (
            r["primary_method"] == pm
            and r["benchmark_method"] == ref
            and (r["primary"], r["benchmark"]) == (r[pm], r[ref])
        )
        assert r["strict"] == group_label(vals(basis, "profit_loss"))
        bypanel[r["panel"]].append(r)
    assert len(bypanel) == len(panels)
    for p in panels:
        rr = bypanel[p["panel"]]
        assert int(p["calls"]) == len(rr)
        assert int(p["changes"]) == sum(r["primary"] != r["benchmark"] for r in rr)
        assert all(
            (r["primary_method"], r["benchmark_method"], r["horizon"])
            == (p["primary"], p["benchmark"], p["horizon"])
            for r in rr
        )
    print(
        "Pending",
        len(calls),
        "panels",
        len(panels),
        "groups",
        len(groups),
        "different calls",
        sum(r["primary"] != r["benchmark"] for r in calls),
        "with new issuers",
        sum(r["cik"] not in existing for r in calls),
        "signs",
        dict(Counter(r["primary"] for r in calls)),
    )


if __name__ == "__main__":
    locks()
    prospective(*legacy())
    source_data()
