"""Independent original statement, period, partner and exposure checks."""

from eps import lines, html, re, np
from baseline import *
from fractions import Fraction as F
from statistics import mean


def raw(name):
    return gzip.decompress((R / "f011-cycle14-links" / (name + ".gz")).read_bytes())


def check():
    folder = C / "links"
    for name in ("protocol", "inputs"):
        verify(folder / (name + ".sha256"))
    docs = {}
    for row in read(folder / "metadata.csv"):
        data = raw(row["url"].split("/")[-1])
        assert digest(data) == row["sha256"]
        doc = json.loads(data)
        docs[str(doc["cik"]).zfill(10)] = doc["filings"]["recent"]
    receipts = {}
    for r in read(folder / "reports.csv"):
        k = r["key"]
        name, year, p = k[:-6], int(k[-6:-2]), k[-2:]
        doc = docs[r["cik"]]
        end = str(year) + "-" + {"FY": "12-31", "Q1": "03-31", "Q3": "09-30"}[p]
        form = "10-K" if p == "FY" else "10-Q"
        t, i = min(
            (v, j)
            for j, v in enumerate(doc["acceptanceDateTime"])
            if doc["reportDate"][j] == end and doc["form"][j] == form
        )
        stem = (
            "https://www.sec.gov/Archives/edgar/data/"
            + str(int(r["cik"]))
            + "/"
            + doc["accessionNumber"][i].replace("-", "")
            + "/"
        )
        same(
            r,
            filed=doc["filingDate"][i],
            accepted=t,
            end=end,
            url=stem + doc["primaryDocument"][i],
        )
        assert r["accepted"][:10] > end and r["filed"] > end
        data = raw(k)
        assert digest(data) == r["sha256"]
        receipts[name, year, p] = r
        if p == "FY":
            text = " ".join(
                html.unescape(
                    re.sub("<[^>]+>", " ", data.decode("utf8", "ignore"))
                ).split()
            )
            assert re.search(
                r"Sales to GM .{0,38}?" + r["GM_sales_pct"] + r"\s?%", text, re.I
            ), k
        else:
            label = "net sales" if name == "AXL" else "automotive"
            row = next(s for s in lines(data) if len(s) >= 3 and s[0].lower() == label)
            a, b = [F(z.replace(",", "")) for z in row[1:3]]
            assert a > 0 and b > 0
            same(r, USD_m=a, comparative_USD_m=b)
    assert len(receipts) == 41

    def growth(name, year, p):
        x = receipts[name, year, p]
        prev = receipts[name, year - 1, p]
        if F(prev["USD_m"]) != F(x["comparative_USD_m"]):
            assert (name, year, p) == ("GM", 2018, "Q1")
            return None
        return 100 * (F(x["USD_m"]) / F(prev["USD_m"]) - 1)

    rows = read(folder / "evaluated.csv")
    for r in rows:
        c, t, y = r["target"], r["partner"], int(r["origin"])
        dt = f"{y}-12-12"
        assert {t, c} == {"GM", "AXL"}
        ann = receipts["AXL", y - 1, "FY"]
        for s in [
            receipts[c, y, "Q3"],
            receipts[c, y, "Q1"],
            receipts[t, y, "Q3"],
            ann,
        ]:
            assert s["filed"] <= dt and s["accepted"][:10] <= dt
        actual = receipts[c, y + 1, "Q1"]
        assert f"{y + 1}-04-01" <= actual["filed"] <= f"{y + 1}-06-30"
        same(
            r,
            own_q1=growth(c, y, "Q1"),
            own_q3=growth(c, y, "Q3"),
            partner_q3=growth(t, y, "Q3"),
            zero=0,
            exposure=ann["GM_sales_pct"],
            cutoff=dt,
            outcome_date=actual["filed"],
            actual=growth(c, y + 1, "Q1"),
        )

    def sign(x):
        return 0 if abs(x) <= F("1.0000000001") else (1 if x > 0 else -1)

    omissions = {}
    for z in read(folder / "results.csv"):
        k, c = z["method"], z["target"]
        allrows = [x for x in rows if x["target"] == c]
        eligible = [x for x in allrows if x["own_q1"]]
        n = len(eligible)
        grid = Counter((sign(F(x["actual"])), sign(F(x[k]))) for x in eligible)
        hits = sum(grid[t, t] for t in [-1, 0, 1])
        balanced = (
            sum(grid[t, t] / sum(grid[t, g] for g in [-1, 0, 1]) for t in [-1, 0, 1])
            / 3
        )

        def errors(name):
            return np.asarray(
                [float(abs(F(x["actual"]) - F(x[name]))) for x in eligible]
            )

        e = errors(k)
        d = e - errors("own_q3")
        lo, hi = np.quantile(
            np.random.default_rng(14012)
            .choice(d, size=(5000, n), replace=True)
            .mean(axis=1),
            [0.025, 0.975],
        )
        same(
            z,
            attempts=7,
            issued=sum(bool(x[k]) for x in allrows),
            n=n,
            hits=hits,
            balanced=balanced,
            accuracy=hits / n,
            opposite=grid[-1, 1] + grid[1, -1],
            mae=e.mean(),
            rmse=np.linalg.norm(e) / sqrt(n),
            delta_vs_own_q3=d.mean(),
            wins=sum(d < 0),
            losses=sum(d > 0),
            lo=lo,
            hi=hi,
            actual_rows_pred_cols_DFU=" / ".join(
                " ".join(str(grid[i, j]) for j in (-1, 0, 1)) for i in (-1, 0, 1)
            ),
        )
        for x, v in zip(eligible, d):
            omissions[c, k, x["origin"]] = (sum(d) - v) / (n - 1)
    for r in read(folder / "omit.csv"):
        same(
            r,
            delta_vs_own_q3=omissions.pop(
                (r["target"], r["method"], r["origin_removed"])
            ),
        )
    assert not omissions
    print(
        "Customer and supplier checks. 41 first originals, 34 matched quarter revenue rows, 7 customer shares, 14 attempts, 13 common observations across separate directions, 8 summaries and 52 omission results."
    )

    units = {}
    for r in read("links/units.csv"):
        x, y = r["current_thousands"], r["prior_thousands"]
        j = r["key"][2:6]
        body = list(lines(raw(r["key"])))
        assert any(
            v[0].startswith("GMNA")
            and len(v) > 3
            and v[1] == x
            and v[3].replace(",", "") == y
            for v in body
        )
        assert any(
            v[0] == "Wholesale vehicle sales"
            and v[1] == x
            and v[2].replace(",", "") == y
            for v in body
        )
        units[j] = 100 * (F(x) / F(y) - 1)
    assert len(units) == 8
    for rec in read("links/sensitivity.csv"):
        block = [t for t in rows if t["target"] == rec["target"]]
        k = rec["method"]
        predictions = [
            F(r[k]) if k != "GMNA_units" else units[r["origin"]] for r in block
        ]
        truth = [F(r["actual"]) for r in block]
        mae = mean(abs(a - b) for a, b in zip(truth, predictions))
        mse = mean((a - b) ** 2 for a, b in zip(truth, predictions))
        m = Counter((sign(a), sign(b)) for a, b in zip(truth, predictions))
        recall = mean(m[z, z] / sum(m[z, v] for v in [-1, 0, 1]) for z in [-1, 0, 1])
        same(
            rec,
            n=7,
            mae=mae,
            rmse=sqrt(mse),
            balanced=recall,
            opposite=m[1, -1] + m[-1, 1],
            hits=sum(m[i, i] for i in [-1, 0, 1]),
            actual_rows_pred_cols_DFU=" / ".join(
                " ".join(str(m[i, j]) for j in (-1, 0, 1)) for i in (-1, 0, 1)
            ),
        )
    print(
        "Verified eight GM North America wholesale disclosures in both rows and seven follow-up comparisons."
    )


if __name__ == "__main__":
    check()
