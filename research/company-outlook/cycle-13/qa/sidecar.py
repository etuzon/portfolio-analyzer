"""Closed-world malformed and boundary tests. Synthetic files under a temporary directory."""

from audit import *
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
import sys

sys.path.insert(0, str(here))
import observe13 as observe, grade13 as grade

C = "0000001800"


def packet(folder, k, **mod):
    assert k in ("q1", "base", "fy")
    month = "03-31" if k == "q1" else "12-31"
    y = 2026 if k == "base" else 2027
    fyear = y + int(k != "q1")
    a = f"{C}-{fyear % 100:02d}-000001"
    typ = "10-Q" if k == "q1" else "10-K"
    stamp = f"{fyear}-06-29T00:00:00Z"
    acc = mod.get("accept", f"{fyear}-04-14T18:00:00Z")
    filed = mod.get("filed", f"{fyear}-04-14")
    fp = "Q1" if k == "q1" else "FY"
    rec = dict(
        form=[mod.get("form", typ)],
        filingDate=[filed],
        reportDate=[f"{y}-{month}"],
        accessionNumber=[a],
        acceptanceDateTime=[acc],
        primaryDocument=["fake.htm"],
    )
    if mod.get("second"):
        for col, values in rec.items():
            values.append(values[0])
        rec["accessionNumber"][1] = a[:-1] + "2"
        rec["primaryDocument"][1] = "alternate.htm"
        rec["acceptanceDateTime"][1] = mod["second"]
    sub = dict(cik=C, filings=dict(recent=rec, files=mod.get("gaps", [])))
    data = {}
    for field, present, prior in [
        (
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            12000000000,
            11164000000,
        ),
        ("OperatingIncomeLoss", mod.get("income", 1800000000), 1345000000),
        ("NetIncomeLoss", 1100000000, 1077000000),
    ]:
        if k != "q1" and y == 2026:
            present = prior
        unit = mod.get("unit", "USD")
        data[field] = {
            "units": {
                unit: [
                    dict(
                        start=str(y - j) + "-01-01",
                        end=f"{y - j}-{month}",
                        val=value,
                        accn=a,
                        fp=fp,
                        filed=filed,
                        form=typ,
                    )
                    for j, value in enumerate((present, prior))
                ]
            }
        }
    container = {
        "submissions.json": json.dumps(sub).encode(),
        "facts.json": json.dumps(
            dict(cik=mod.get("id", C), facts={"us-gaap": data})
        ).encode(),
        a + ".htm": b'<html lang="en">Illustrative 10-Q only</html>',
    }
    root = folder / k
    root.mkdir(exist_ok=True)
    for name, buf in container.items():
        (root / name).write_bytes(buf)
    receipt = dict(
        cik=C,
        sha256={k: digest(b) for k, b in container.items()},
        window=k,
        custodian="archive",
        received_utc=mod.get("stamp", stamp),
        url=f"https://www.sec.gov/Archives/edgar/data/1800/{a.replace('-', '')}/fake.htm",
    )
    (root / "receipt.json").write_text(json.dumps(receipt))
    if mod.get("edit"):
        (root / "facts.json").write_text("{}")
    return root


NOW = datetime(2028, 7, 1, tzinfo=UTC)


def negative(fn):
    try:
        fn()
    except (ValueError, KeyError, TypeError):
        return True
    return False


def run(d):
    failures = []
    tests = [
        dict(filed="2027-04-01", accept="2027-04-01T00:00:00Z"),
        dict(accept="2027-06-20T00:00:00Z"),
        dict(accept="2027-04-14T11:00:00Z", second="2027-04-14T12:00:00+02:00"),
        dict(accept="2027-03-31T23:59:59.999999Z"),
        dict(accept="2027-04-02T09:20:10"),
        dict(accept="2027-06-29T00:00:00.000001Z"),
        dict(stamp="2027-07-01T00:00:00Z"),
        dict(form="10-Q/A"),
        dict(gaps=[dict(filingFrom="2027-04-01", filingTo="2027-04-19")]),
        dict(id="0000001801"),
        dict(edit=True),
    ]
    for args in tests:
        root = packet(d, "q1", **args)
        if not negative(lambda: observe.packet(root, C, "q1", NOW)):
            failures.append(args)
    for k in ("base", "q1", "fy"):
        root = packet(d, k)
        assert negative(
            lambda: observe.packet(root, C, k, datetime(2026, 12, 13, tzinfo=UTC))
        )
        obs, _ = observe.packet(root, C, k, NOW)
        assert obs["operating"]
    vals, src = observe.pair(d, C, "q1", NOW)
    assert vals[1]["acc"] == "0001628280-26-028357"
    info = dict(
        cik=C,
        horizon="q1",
        receipts=[s["receipt_sha256"] for s in src],
        reviewer="finance",
        reviewed_utc="2027-07-04T19:30:00Z",
        decisions={
            k: dict(status="unresolved", note="No opinion pending review")
            for k in grade.INDICATORS
        },
    )

    def approve(k):
        info["decisions"][k] = dict(
            status="verified",
            note="Illustrative page and amount",
            checks=dict.fromkeys(grade.CHECKS, True),
            amounts={a: vals[0][a] for a in ("sales", "prev_sales", k, "prev_" + k)},
        )

    def assess(judge="judge"):
        return grade.adjudicate(C, "q1", vals, src, json.dumps(info), judge, NOW)

    approve("operating")
    assert assess()["operating"]["actual"] == "up"
    for who in ("finance", "ARCHIVE", "Judge ", ""):
        assert negative(lambda: assess(who))
    for test in grade.CHECKS:
        checks = info["decisions"]["operating"]["checks"]
        checks[test] = 1
        assert negative(assess)
        checks[test] = True
    info["decisions"]["operating"]["amounts"]["sales"] = "1"
    assert negative(assess)
    approve("operating")

    class Clock:
        @classmethod
        def now(cls, tz):
            return NOW

    def publish():
        (d / "q1" / "review.json").write_text(json.dumps(info))
        with redirect_stdout(StringIO()):
            grade.publish(d, C, "q1", "judge")

    with (
        patch.object(grade, "STORE", d / "out"),
        patch.object(grade, "datetime", Clock),
    ):
        grade.integrity()
        publish()
        assert negative(publish)
        info["decisions"]["operating"]["status"] = "unresolved"
        packet(d, "q1", income=0)
        vals, src = observe.pair(d, C, "q1", NOW)
        info["receipts"] = [s["receipt_sha256"] for s in src]
        approve("net")
        if not negative(publish):
            failures.append("merged corrected source packet")
    files = list((d / "out" / "q1" / C).glob("*.json"))
    assert len(files) == 1 and files[0].stem == digest(files[0].read_bytes())
    event = json.loads(files[0].read_bytes())
    assert event["rows"][0]["actual"] == "up" and event["rows"][0]["hits"]["call"] == 0
    print(
        "Prospective packet tests, including",
        len(tests),
        "rejected packets. Failures",
        failures,
    )
    assert not failures


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        run(Path(d))
