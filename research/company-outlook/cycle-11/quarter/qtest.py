"""Additional isolated quarterly replication, using a frozen classifier and different SEC universe."""

from acquire import D, subs, R, collect
import runner
from method import parse, assign, REVENUE
from pathlib import Path
import json, datetime, hashlib, gzip, sys, os, time, httpx

runner.ROOT = D
V = collect.VAULT
years = (2011, 2019, 2026)


def thin(r, quarter):
    k = r["k"]
    y = int(r["y"])
    z = dict(k=k, y=y, sic=r["sic"], acc=r["acc"], filed=r["filed"], values=[])
    if sources[k]["status"] != "ok":
        return z
    raw = gzip.decompress((V / (k + ".gz")).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == sources[k]["digest"]
    info = json.loads(raw)
    assert int(info["cik"]) == int(k)
    for tag in (
        *REVENUE,
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "NetIncomeLoss",
        "ProfitLoss",
        "Assets",
        "PropertyPlantAndEquipmentNet",
    ):
        units = info["facts"].get("us-gaap", {}).get(tag, {}).get("units", {})
        for v in units.get("USD") or units.get("usd") or []:
            if (v["accn"], v["form"], v["filed"].replace("-", ""), v.get("fp")) != (
                r["acc"],
                "10-Q",
                r["filed"],
                f"Q{quarter}",
            ):
                continue
            if tag in ("Assets", "PropertyPlantAndEquipmentNet"):
                if v["end"] == f"{y - 1}-12-31" and v.get("start") == None:
                    z["values"].append(["us-gaap", "USD", tag, y - 1, v["val"]])
            else:
                a, b = ("04-01", "06-30") if quarter == 2 else ("07-01", "09-30")
                for t in (y, y - 1):
                    if v.get("start") == f"{t}-{a}" and v["end"] == f"{t}-{b}":
                        z["values"].append(["us-gaap", "USD", tag, t, v["val"]])
    return z


def forecast():
    runner.lock(
        "method",
        [
            "design.sha256",
            "sources.csv",
            "qtest.py",
            "../blind/runner.py",
            "../controls.sha256",
        ],
    )
    runner.verify("method")
    files = []
    for y in years:
        rows = [
            thin(r, 2)
            for r in runner.read("population.csv")
            if not r["reason"] and r["y"] == str(y)
        ]
        runner.ROOT = D.parent / "blind"
        data = runner.isolated(rows)
        runner.ROOT = D
        files.append(f"base-{y}.json.gz")
        runner.save(files[-1], gzip.compress(data, mtime=0))
    runner.lock("forecasts", ["method.sha256", *files])


def history(k):
    # Called only after the signed forecasts verify.
    url = f"https://data.sec.gov/submissions/CIK{k}.json"
    path = V / (k + ".history.gz")
    receipt = V / (k + ".history.receipt")
    if not path.exists():
        for i in range(3):
            time.sleep(0.38)
            try:
                request = httpx.get(
                    url,
                    headers={
                        "User-Agent": os.environ.get(
                            "SEC_USER_AGENT",
                            "Accounts Manager public financial research",
                        )
                    },
                    timeout=30,
                )
                request.raise_for_status()
                assert int(request.json()["cik"]) == int(k)
                path.write_bytes(gzip.compress(request.content, mtime=0))
                receipt.write_text(
                    json.dumps(
                        [
                            url,
                            datetime.datetime.now(datetime.UTC).isoformat(),
                            hashlib.sha256(request.content).hexdigest(),
                        ]
                    )
                )
                break
            except httpx.HTTPError:
                time.sleep(2)
    if not path.exists():
        return None
    raw = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads(receipt.read_text())[2]
    h = json.loads(raw)["filings"]["recent"]
    assert min(h["filingDate"]) < "2026-10-01"
    options = [
        (
            h["acceptanceDateTime"][i],
            h["accessionNumber"][i],
            h["filingDate"][i],
            h["reportDate"][i],
        )
        for i, f in enumerate(h["form"])
        if f == "10-Q" and "2026-10-01" <= h["filingDate"][i] <= "2026-12-13"
    ]
    if options:
        tm, a, f, d = min(options)
        if d == "2026-09-30":
            return dict(
                k=k,
                acc=a,
                filed=f.replace("-", ""),
                y=2026,
                sic="",
                source=json.loads(receipt.read_text()),
                accepted=tm,
            )


def settle():
    runner.verify("method")
    runner.verify("forecasts")
    for y in years:
        z = json.loads(gzip.decompress((D / f"base-{y}.json.gz").read_bytes()))
        byk = {a["k"]: a for a in z if a.get("calls")}
        reports = {}
        if y == 2026:
            reports = {k: history(k) for k in sorted(byk)}
        else:
            for r in subs():
                k = r["cik"].zfill(10)
                if (
                    k in byk
                    and r["form"] == "10-Q"
                    and f"{y}1001" <= r["filed"] <= f"{y}1231"
                ):
                    if k not in reports or r["accepted"] < reports[k]["accepted"]:
                        reports[k] = dict(
                            y=y,
                            k=k,
                            acc=r["adsh"],
                            filed=r["filed"],
                            sic=r["sic"],
                            accepted=r["accepted"],
                            invalid=r["period"] != f"{y}0930" or r["fp"] != "Q3",
                        )
        data = {}
        out = []
        for k, a in byk.items():
            r = reports.get(k)
            if not r or r.get("invalid"):
                data[k] = {"error": "missing_or_off_period", "record": r}
                continue
            item = thin(r, 3)
            item.update(parse(item))
            item["record"] = r
            if "error" not in item and not set(item["tags"]).intersection(a["tags"]):
                item["error"] = "changed_support"
            data[k] = item
        for k, a in byk.items():
            bad = " ".join(
                i + ":" + data[i]["error"]
                for i in [k, *a["peers"]]
                if "error" in data[i]
            )
            result = assign(data[k], [data[i] for i in a["peers"]]) if not bad else None
            out.append(
                dict(
                    y=y,
                    cik=k,
                    sic=a["sic"],
                    peers=" ".join(a["peers"]),
                    proposed=" ".join(a["proposed"]),
                    **a["calls"],
                    tier=a["tier"],
                    actual=result,
                    missing=bad,
                )
            )
        name = f"outcome-{y}.json.gz"
        runner.save(
            name,
            gzip.compress(
                json.dumps(
                    dict(reports=reports, data=data, rows=out),
                    sort_keys=True,
                    allow_nan=False,
                ).encode(),
                mtime=0,
            ),
        )
        runner.lock(str(y), ["forecasts.sha256", name])
        print(y, len(out), sum(bool(a["actual"]) for a in out))


if __name__ == "__main__":
    runner.verify("design")
    sources = {r["k"]: r for r in runner.read("sources.csv")}
    {"forecast": forecast, "settle": settle}[sys.argv[1]]()
