"""Reconcile reported figures with the first 10-Q or 10-K, independent of results."""
from datetime import timedelta
from extract import CIKS, CUT, DAY, ROOT, read, save


def span(fact):
    return (DAY(fact["end"]) - DAY(fact["start"])).days + 1


def quarter_data(symbol):
    # Keep same-period facts on the original accession. Ignore later comparative columns.
    facts = [r for r in read(ROOT/"inputs/facts.csv") if r["symbol"] == symbol
             and 0 <= (DAY(r["filed"])-DAY(r["end"])).days <= 90]
    assert all(int(r["cik"]) == CIKS[symbol] for r in facts)
    rows = {}
    for fact in sorted(facts,key=lambda r:r["filed"]):
        if 75<=span(fact)<=105:
            item = dict(symbol=symbol, start=fact["start"], end=fact["end"], filed=fact["filed"],
                        report=fact["accn"], deduct_9m="", usd=int(fact["val"]))
            assert rows.setdefault(fact["end"],item) == item
    for fact in facts:
        if 335<=span(fact)<=395 and fact["end"] not in rows and fact["end"]>="2021-07-01":
            nine, = (r for r in facts if 250<=span(r)<=300 and r["start"]==fact["start"])
            assert nine["filed"]<fact["filed"] and nine["tag"]==fact["tag"]
            start=(DAY(nine["end"])+timedelta(days=1)).isoformat()
            rows[fact["end"]] = dict(symbol=symbol, start=start, end=fact["end"],
                                    filed=fact["filed"], report=fact["accn"], deduct_9m=nine["accn"],
                                    usd=int(fact["val"])-int(nine["val"]))
    return [r for _,r in sorted(rows.items())]


def sales(release, key="sales"):
    return int(release[key]) * {"millions":1_000_000, "thousands":1_000}[release["usd_unit"]]


def check():
    audit=[]
    filings=read(ROOT/"inputs/filings.csv")
    releases=read(ROOT/"inputs/releases.csv")
    assert len(filings)==len(releases)==len({r["accession"] for r in filings})==85
    for symbol,cik in CIKS.items():
        rows=quarter_data(symbol)
        subset=[r for r in releases if r["symbol"]==symbol]
        assert len(subset)==17
        for i,release in enumerate(subset):
            stamp=release["released"]
            filing,=(f for f in filings if f["accession"]==release["accession"])
            assert filing["filed"]==stamp<=CUT and "2.02" in filing["items"]
            assert int(filing["cik"])==int(release["cik"])==cik
            entry,=(r for r in rows if r["end"]<stamp<=r["filed"] and
                    (DAY(stamp)-DAY(r["end"])).days<=75)
            assert 75<=span(entry)<=105
            if entry["filed"]>CUT:
                assert symbol=="JBL" and stamp=="2026-03-18"
            if i:
                assert (DAY(entry["start"])-DAY(audit[-1]["end"])).days==1
            gap=sales(release)-entry["usd"]
            # A rounded FY figure less a rounded nine months figure can differ by one display unit.
            tolerance = {"millions":1_000_000, "thousands":1_000}[release["usd_unit"]]
            if gap:
                print(symbol,stamp,"difference in dollars",gap,"tolerance",tolerance)
            assert abs(gap)<=tolerance
            audit.append(dict(released=stamp, accession=release["accession"], **entry, released_usd=sales(release),
                              gap_usd=gap, post_cut_audit=int(entry["filed"]>CUT)))
    save(ROOT/"reconciliation.csv",audit)


if __name__=="__main__":
    check()
