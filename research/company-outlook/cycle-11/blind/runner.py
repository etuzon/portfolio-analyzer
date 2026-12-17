"""Filter here, predict in an empty private filesystem and network namespace, grade only after a verified lock."""

import sys, subprocess, csv, gzip, datetime, hashlib, json, re
from pathlib import Path
from collect import VAULT, ROOT, tab, roster
from method import parse, assign, REVENUE

YEARS = (2018, 2021, 2024)


def read(f):
    return list(csv.DictReader((ROOT / f).open()))


def save(f, data):
    p = ROOT / f
    if p.exists():
        assert data == p.read_bytes(), f
    else:
        p.write_bytes(data)


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def verify(name):
    for s in (ROOT / (name + ".sha256")).read_text().splitlines():
        digest, p = s.split("  ")
        assert sha(Path(name).parent / p) == digest, p


def lock(name, paths):
    save(name + ".sha256", "".join(sha(p) + "  " + p + "\n" for p in paths).encode())
    if not (ROOT / (name + ".utc")).exists():
        save(
            name + ".utc",
            (datetime.datetime.now(datetime.UTC).isoformat() + "\n").encode(),
        )


def filtered(r):
    y = int(r["y"])
    k = r["k"]
    item = dict(
        y=y,
        k=k,
        sic=r["sic"],
        acc=r["acc"],
        filed=r["filed"],
        form=r["form"],
        values=[],
    )
    rec = sources[k]
    if rec["status"] != "ok":
        return item
    raw = gzip.decompress((VAULT / (k + ".gz")).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == rec["digest"]
    info = json.loads(raw)
    assert int(info["cik"]) == int(k)
    for typ in ["us-gaap", "ifrs-full"]:
        facts = info["facts"].get(typ, {})
        for tag in (
            *REVENUE,
            "RevenueFromContractWithCustomerIncludingAssessedTax",
            "Revenue",
            "ProfitLoss",
            "NetIncomeLoss",
            "ProfitLossAttributableToOwnersOfParent",
            "Assets",
            "PropertyPlantAndEquipment",
            "PropertyPlantAndEquipmentNet",
        ):
            instant = tag in [
                "Assets",
                "PropertyPlantAndEquipment",
                "PropertyPlantAndEquipmentNet",
            ]
            for unit, values in facts.get(tag, {}).get("units", {}).items():
                if not re.fullmatch("[A-Za-z]{3}", unit):
                    continue
                for v in values:
                    if (
                        v["accn"] != r["acc"]
                        or v["form"] != r["form"]
                        or v["filed"].replace("-", "") != r["filed"]
                        or v.get("fp") != "FY"
                    ):
                        continue
                    for yr in (y, y - 1):
                        if v["end"] == f"{yr}-12-31" and v.get("start") == (
                            None if instant else f"{yr}-01-01"
                        ):
                            item["values"].append(
                                [typ, unit.upper(), tag, yr, v["val"]]
                            )
    return item


def isolated(rows):
    flags = [
        "bwrap",
        "--clearenv",
        "--unshare-all",
        "--die-with-parent",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--ro-bind",
        str(ROOT / "method.py"),
        "/method.py",
        "--",
        "/usr/bin/python3",
        "-I",
        "-B",
        "-S",
    ]
    probe = 'import os,socket;assert set(os.listdir("/"))=={"method.py","usr","lib","lib64"};assert not os.path.exists("/proc");print(socket.if_nameindex())'
    s = subprocess.check_output(flags + ["-c", probe])
    assert s.strip() in (b"[(1, 'lo')]", b"[]"), s
    return subprocess.check_output(
        flags + ["/method.py"], input=json.dumps(rows, allow_nan=False).encode()
    )


def forecast():
    verify("design")
    verify("../controls")
    lock(
        "method",
        [
            "design.sha256",
            "clarifications.md",
            "sources.csv",
            "runner.py",
            "method.py",
            "../controls.sha256",
            "../controls-results.csv",
            "../control_check.py",
        ],
    )
    verify("method")
    files = []
    for y in YEARS:
        inputs = [
            filtered(r) for r in population if not r["reason"] and int(r["y"]) == y
        ]
        v = isolated(inputs)
        dest = f"base-{y}.json.gz"
        files.append(dest)
        save(dest, gzip.compress(v, mtime=0))
    lock("forecasts", ["method.sha256", *files])


def settle():
    verify("design")
    verify("method")
    verify("forecasts")
    for y in YEARS:
        if y != YEARS[0]:
            verify(str(y - 3))
        rows = json.loads(gzip.decompress((ROOT / f"base-{y}.json.gz").read_bytes()))
        byk = {r["k"]: r for r in rows if r.get("calls")}
        reports = roster([y + 1])
        data = {}
        for k, a in byk.items():
            r = reports.get((y + 1, k))
            if not r or r["form"] != a["form"] or r["joint"] != "1":
                data[k] = dict(error="absent_changed_or_joint", record=r)
                continue
            item = filtered(r)
            item.update(parse(item))
            if "error" not in item and (
                item["unit"] != a["unit"]
                or item["typ"] != a["typ"]
                or not set(item["tags"]).intersection(a["tags"])
            ):
                item["error"] = "basis"
            if "error" not in item and item["prior"] != a["sales"]:
                item["error"] = "comparative_changed"
            data[k] = item
        out = []
        for k, a in byk.items():
            group = [k, *a["peers"]]
            bad = " ".join(
                i + ":" + data[i]["error"] for i in group if "error" in data[i]
            )
            result = assign(data[k], [data[i] for i in a["peers"]]) if not bad else None
            out.append(
                dict(
                    y=y,
                    cik=k,
                    sic=a["sic"],
                    unit=a["unit"],
                    taxonomy=a["typ"],
                    peers=" ".join(a["peers"]),
                    proposed=" ".join(a["proposed"]),
                    **a["calls"],
                    tier=a["tier"],
                    actual=result,
                    missing=bad,
                )
            )
        path = f"outcome-{y}.json.gz"
        save(
            path,
            gzip.compress(
                json.dumps(data, sort_keys=True, allow_nan=False).encode(), mtime=0
            ),
        )
        name = f"grades-{y}.csv"
        import io

        f = io.StringIO()
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
        save(name, f.getvalue().encode())
        lock(str(y), ["forecasts.sha256", path, name])
        print(y, len(out), sum(bool(x["actual"]) for x in out))


if __name__ == "__main__":
    population = read("population.csv")
    sources = {r["k"]: r for r in read("sources.csv")}
    assert set(sources) == set(r["k"] for r in population if not r["reason"])
    {"forecast": forecast, "settle": settle}[sys.argv[1]]()
