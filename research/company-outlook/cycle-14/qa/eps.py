"""Independent checks of diluted per-share releases, recurrence and subsequent differences."""

from baseline import *
from statistics import median, mean
from decimal import Decimal as D
import html, re
import numpy as np

folder = R / "f011-cycle14-earnings"
if not folder.exists():
    folder = C / "earnings/archive"


def lines(doc):
    for row in re.findall(
        "<tr[^>]*>(.*?)</tr>", doc.decode("utf8", "ignore"), re.I | re.S
    ):
        cols = re.findall("<td[^>]*>(.*?)</td>", row, re.I | re.S)
        cells = [
            v
            for cell in cols
            for v in [" ".join(html.unescape(re.sub("<[^>]*>", "", cell)).split())]
            if v and v not in ("%", "$")
        ]
        if cells:
            normalized = re.sub(r"\|\)", ")", "|".join(cells)).split("|")
            yield normalized


def get(n):
    return gzip.decompress((folder / (n + ".gz")).read_bytes())


def cents(v):
    v = v.replace("(", "-").replace(")", "").replace("—", "0")
    try:
        return int(D(v) * 100)
    except Exception:
        return None


def more():
    e = C / "earnings"
    for name in ("protocol", "inputs"):
        verify(e / (name + ".sha256"))
    annual = {(r["id"], int(r["year"])): r for r in read(e / "annual.csv")}
    assert len(annual) == 42
    archives = {}
    tenks = {}
    for rec in read(e / "receipts.csv"):
        sym = rec["id"]
        c = annual[sym, 2024]["cik"]
        blob = (
            get(rec["url"].rsplit("/", 1)[-1])
            if rec["kind"] == "submissions"
            else gzip.decompress(
                (R / "f011-cycle10-recruit" / (c + ".gz")).read_bytes()
            )
        )
        assert digest(blob) == rec["sha256"]
        doc = json.loads(blob, parse_float=D)
        if rec["kind"] == "companyfacts":
            tenks[sym] = doc["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"][
                "USD/shares"
            ]
        else:
            recent = doc.get("filings", {}).get("recent", doc)
            for i, a in enumerate(recent["accessionNumber"]):
                archives[sym, a.replace("-", "")] = {k: v[i] for k, v in recent.items()}
    adjustments = defaultdict(Counter)
    rawvals = defaultdict(list)
    for r in read(e / "items.csv"):
        k = r["id"], int(r["year"])
        adjustments[k][r["family"]] += int(r["cents"])
        rawvals[k].append(int(r["cents"]))
    totals = Counter()
    for k, z in annual.items():
        sym, y = k
        name = sym + str(y)
        a = z["audit_url"].split("/")[-2]
        t = archives[sym, a]
        same(
            z,
            audit_filed=t["filingDate"],
            audit_accepted=t["acceptanceDateTime"],
            audit_end=t["reportDate"],
        )
        assert t["form"] == "10-K"
        facts = {
            v["val"]
            for v in tenks[sym]
            if v["accn"] == t["accessionNumber"]
            and v["filed"] == t["filingDate"]
            and v.get("start") == z["audit_start"]
            and v["end"] == z["audit_end"]
            and v["form"] == "10-K"
            and v.get("fp") == z["audit_label"]
        }
        assert facts == {D(z["audit_eps"]) / 100}, (k, facts)
        if not z["url"]:
            assert k == ("KDP", 2017)
            continue
        blob = get(name + "-ex0")
        assert digest(blob) == z["sha256"]
        sec = archives[sym, z["url"].split("/")[-2]]
        assert sec["form"] == "8-K" and "2.02" in sec["items"]
        same(
            z,
            filed=sec["filingDate"],
            accepted=sec["acceptanceDateTime"],
            reported=z["audit_eps"],
        )
        assert z["url"].rsplit("/", 1)[0] == z["filing"].rsplit("/", 1)[0]
        assert z["url"].split("/")[-1] in get(
            name + ("-8k" if y >= 2017 else "-index")
        ).decode("utf8", "ignore")
        assert z["end"] < z["filed"] <= f"{y + 1}-03-31"
        totals["originals"] += 1
        if not z["adjusted"]:
            assert k in {("KO", 2017), ("KO", 2018), ("KDP", 2018)}
            continue
        g, a = int(z["reported"]), int(z["adjusted"])
        diff = a - g - sum(rawvals[k])
        same(z, rounding=diff)
        assert 2 * abs(diff) <= 2 + len(rawvals[k])
        rows = list(lines(blob))
        if sym == "PEP" and y < 2016 or sym == "KDP" and y < 2017:
            selected = [
                list(map(cents, x[1:]))
                for x in rows
                if "diluted" in x[0].lower()
                and len(x) > 3
                and cents(x[1]) == g
                and any(cents(v) == a for v in x)
            ]
            assert len(selected) == 1
            nums = selected[0]
            if sym == "KDP":
                assert nums.index(a) > 0
                j = nums.index(a)
                # Original horizontal row has a subtotal and sometimes a separate FX-neutral column.
                assert nums[j - 1] == a - g
                assert sorted(w for w in nums[1 : j - 1] if w) != [] and sorted(
                    w for w in nums[1 : j - 1] if w
                ) == sorted(w for w in rawvals[k] if w)
                totals["horizontal subtotal"] += 1
            else:
                assert nums == [g, *rawvals[k], a]
                totals["horizontal"] += 1
        else:
            col = -2 if sym == "PEP" else -1
            start = [
                j
                for j, x in enumerate(rows)
                if len(x) >= 4
                and x[0]
                .lower()
                .startswith(("reported, gaap measure", "reported (gaap)", "reported"))
                and len(x[0]) <= 24
                and cents(x[col]) == g
            ]
            assert len(start) == 1, (k, start)
            trail = [z for z in rows[start[0] + 1 :] if len(z) >= 4][
                : len(rawvals[k]) + 1
            ]
            assert [cents(x[col]) for x in trail] == [*rawvals[k], a], k
            totals["vertical"] += 1
    print(
        "SEC diluted EPS. 42 FY audit facts and",
        dict(totals),
        "verified including 38 GAAP-to-adjusted bridges.",
    )
    for r in read(e / "evaluated.csv"):
        sym, y = r["id"], int(r["origin"])
        k = sym, y
        p = sym, y - 1
        f = sym, y + 1
        a = annual[k]
        legacy = a["basis"] == "gap"
        last = not legacy and a["basis"] == annual[p]["basis"]
        forecast = not legacy and a["basis"] == annual[f]["basis"]
        actual = int(annual[f]["reported"]) if forecast else ""
        same(
            r,
            cutoff=a["filed"],
            actual=actual,
            sample="main" if y >= 2020 else "stress",
        )
        levels = dict.fromkeys("GARCPT", "")
        if legacy:
            same(r, **levels)
            continue
        levels["G"] = g = int(a["reported"])
        if last:
            levels["T"] = 2 * g - int(annual[p]["reported"])
        if a["adjusted"]:
            levels["A"] = v = int(a["adjusted"])
            if last and annual[p]["adjusted"]:
                matching = {
                    n: q for n, q in adjustments[k].items() if q * adjustments[p][n] > 0
                }
                levels["R"] = v - sum(matching.values())
                levels["C"] = v - sum(w for w in matching.values() if w > 0)
                levels["P"] = v - matching.get("restructuring", 0)
        same(r, **levels)
    rows = read(e / "evaluated.csv")
    assert len(rows) == 36 and len({(r["id"], r["origin"]) for r in rows}) == 36

    def cases(s):
        return [
            r
            for r in rows
            if r["sample"] == s and all(r[m] for m in "GARCPT") and r["actual"]
        ]

    def err(r, k):
        return int(r[k]) - int(r["actual"])

    for v in read(e / "results.csv"):
        m = v["method"]
        obs = cases(v["sample"])
        n = len(obs)
        errors = [err(r, m) for r in obs]
        costs = list(map(abs, errors))
        dist = Counter(
            (np.sign(int(r["actual"]) - int(r["G"])), np.sign(int(r[m]) - int(r["G"])))
            for r in obs
        )
        grid = " / ".join(
            " ".join(str(dist[i, j]) for j in (-1, 0, 1)) for i in (-1, 0, 1)
        )
        same(
            v,
            n=n,
            mae=round(mean(costs), 4),
            abs_sum=sum(costs),
            median_abs=median(costs),
            rmse=round(sqrt(mean(i * i for i in errors)), 4),
            bias=round(mean(errors), 4),
            hits=sum(dist[i, i] for i in (-1, 0, 1)),
            opposite=dist[-1, 1] + dist[1, -1],
            balanced="",
            actual_rows_pred_cols_DFU=grid,
        )
    for v in read(e / "paired.csv"):
        obs = cases(v["sample"])
        delta = np.array(
            [abs(err(r, v["method"])) - abs(err(r, v["ref"])) for r in obs]
        )
        same(
            v,
            n=len(obs),
            win=(delta < 0).sum(),
            lose=(delta > 0).sum(),
            tie=(delta == 0).sum(),
            diff_mae=round(delta.mean(), 4),
        )
        rng = np.random.default_rng(14011)
        weights = []
        for dim in ("id", "origin"):
            labels = [r[dim] for r in obs]
            keys = sorted(set(labels))
            n = len(keys)
            freq = rng.multinomial(n, [1 / n] * n, 5000)
            weights.append(freq[:, [keys.index(x) for x in labels]])
        for axis, w in zip(
            ["issuer", "year", "cross"], weights + [weights[0] * weights[1]]
        ):
            mask = w.sum(axis=1) > 0
            z = (w @ delta)[mask] / w.sum(axis=1)[mask]
            l, h = np.quantile(z, [0.025, 0.975])
            same(
                v,
                **{
                    axis + "_lo": round(l, 4),
                    axis + "_hi": round(h, 4),
                    axis + "_n": len(z),
                },
            )
    for v in read(e / "omit.csv"):
        d = [
            abs(err(r, v["method"])) - abs(err(r, v["ref"]))
            for r in cases(v["sample"])
            if r[v["axis"]] != v["omitted"]
        ]
        same(v, n=len(d), diff_mae=round(mean(d), 4))
    for v in read(e / "by_company.csv"):
        method = v["method"]
        group = [r for r in cases(v["sample"]) if r["id"] == v["id"]]
        outcomes = [
            (
                np.sign(int(r["actual"]) - int(r["G"])),
                np.sign(int(r[method]) - int(r["G"])),
            )
            for r in group
        ]
        same(
            v,
            n=len(group),
            mae=round(mean(abs(err(r, method)) for r in group), 4),
            hits=sum(u == a for u, a in outcomes),
            opposite=sum(u * a < 0 for u, a in outcomes),
        )
    for v in read(e / "scaled.csv"):
        group = cases(v["sample"])
        risks = [100 * abs(err(r, v["method"])) / int(r["G"]) for r in group]
        same(v, n=len(group), error_pct_of_baseline=round(mean(risks), 4))
    families = read(e / "isolated.csv")
    for v in families:
        k = v["family"]
        delta = []
        changed = 0
        for r in cases(v["sample"]):
            s, y = r["id"], int(r["origin"])
            prev, current = adjustments[s, y - 1][k], adjustments[s, y][k]
            val = err(r, "A")
            shifted = val - current if prev * current > 0 else val
            changed += val != shifted
            delta.append(abs(shifted) - abs(val))
        same(
            v,
            n=len(delta),
            changed=changed,
            smaller=sum(i < 0 for i in delta),
            larger=sum(i > 0 for i in delta),
            same=delta.count(0),
            delta_mae=round(mean(delta), 4),
            largest_help=min(delta),
            largest_harm=max(delta),
        )
    print(
        "Verified individual EPS issuers, scaling and",
        len(families),
        "isolated family effects.",
    )
    print(
        "36 historical opportunities, main and stress error and direction tables, paired spreads, 5,000-draw sensitivities and exclusions verified."
    )


if __name__ == "__main__":
    more()
