"""Validate displayed source addresses and all embedded data against local evidence."""

from audit import *
from urllib.parse import urlsplit
import re


def verify():
    payload = (
        (here / "report/index.html")
        .read_text()
        .split('type="application/json">')[1]
        .split("</script>")[0]
    )
    d = json.loads(payload)
    assert json.loads((here / "content.json").read_text()) == d["content"]
    for n in (
        "metrics",
        "calibration",
        "split",
        "simulation",
        "power",
        "training",
        "strict",
        "common",
        "subgroups",
        "levels",
        "reversal",
    ):
        assert d[n] == rows(n + ".csv")
    for k, n in [
        ("adjustments", "finance/interest_sensitivity"),
        ("pairs", "peers/pairs"),
        ("issuers", "peers/screen"),
        ("second", "finance/second"),
        ("yields", "finance/yield"),
    ]:
        assert d[k] == rows(n + ".csv")
    assert sorted(d["reviews"], key=lambda v: (v["control"], v["cik"])) == sorted(
        rows("finance/review.csv"), key=lambda v: (v["control"], v["cik"])
    )
    for k, n in [
        ("interest", "finance/forward_review"),
        ("schedules", "finance/schedules"),
        ("overlap", "overlap"),
        ("companies", "../cycle-12/coverage"),
    ]:
        assert d[k] == {r["cik"]: r for r in rows(n + ".csv")}
    for k, n in [("history", "history"), ("future", "forward")]:
        columns, records = d[k]
        for r, values in zip(rows(n + ".csv"), records, strict=True):
            assert [r[x] for x in columns] == values
    names = set()
    for t in rows("amounts.csv"):
        key = "-".join(t[l] for l in ("sample", "cik", "period", "year"))
        if key in d["amounts"]:
            same(t, **d["amounts"][key])
            names.add(key)
    assert names == set(d["amounts"])
    for key, file in [("prior", "prior_calls"), ("forward", "forward/forecasts")]:
        for t, v in zip(rows("../cycle-12/" + file + ".csv"), d[key], strict=True):
            same(v, **t)
    sources = set()
    for file in [
        "amounts",
        "finance/sources",
        "../cycle-12/coverage",
        "../cycle-12/quarter_match",
        "../cycle-12/forward/members",
        "../cycle-12/forward/documents",
        "../cycle-12/finance/extension/sources",
        "../cycle-12/finance/extension/notes",
        "../cycle-12/link_checks",
    ]:
        for r in rows(file + ".csv"):
            for k, u in r.items():
                if u.startswith("https://"):
                    sources.add(u)
    for n in (4, 6):
        p = here / f"../cycle-{n}/events/forward"
        for t in rows(p / "forecasts.csv"):
            rec = d["guidance"][t["cik"]]
            assert (
                rec["url"] in (p / "README.md").read_text()
                and t["accession"].replace("-", "") in rec["url"]
            )
            same(
                rec,
                midpoint=(Decimal(t["low_m"]) + Decimal(t["high_m"])) / 2,
                date=t["issued"],
                start=t.get("target_start", t.get("start")),
                end=t.get("target_end", t.get("end")),
            )
            sources.add(rec["url"])
    urls = set(re.findall(r'https?://[^"\s<>]+', payload))
    for url in urls:
        p = urlsplit(url)
        assert (
            p.scheme == "https"
            and p.hostname
            and not p.port
            and not p.username
            and not p.password
        )
    refs = {
        x["url"] for x in d["content"]["sources"] if "/Archives/edgar/" not in x["url"]
    }
    missing = urls - sources - refs
    print(
        "Embedded URLs",
        len(urls),
        "unmapped",
        len(missing),
        "general references",
        len(refs),
    )
    assert not missing, sorted(missing)[:5]


if __name__ == "__main__":
    verify()
