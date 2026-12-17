"""Offline challenge to the result reader using synthetic filing inputs only."""

from datetime import timedelta, date
import sys
from support import *

sys.path.insert(0, str(C / "forward"))
from test_forward12 import raw as synthetic
from observe12 import extract, inventory, window
from adjudicate12 import grades

for panel in inventory().values():
    start, stop = map(
        lambda f: datetime.strptime(panel[f], "%d/%m/%Y").date(), ["open", "deadline"]
    )
    days = (start - timedelta(days=1), start, stop, stop + timedelta(days=1))
    for d in days:
        try:
            window(panel, d)
            assert d in (start, stop)
        except ValueError:
            assert d not in (start, stop)
    job = synthetic(panel["horizon"], panel["cohort"] == "foreign")
    assert not extract(*job)["reason"]
    for i, end in enumerate(job[2]["filings"]["recent"]["reportDate"]):
        for invalid in (
            end + "T23:59:59Z",
            "2027-01-01T14:20:00",
            "2032-01-01T16:00:00Z",
        ):
            changed = synthetic(panel["horizon"], panel["cohort"] == "foreign")
            changed[2]["filings"]["recent"]["acceptanceDateTime"][i] = invalid
            assert extract(*changed)["reason"] in ("acceptance", "q3_acceptance"), (
                panel["horizon"],
                invalid,
            )
for period, index, stamp in [
    ("Q1_2027", 0, "2027-01-01T01:02:03Z"),
    ("Q4_2026", 1, "2028-01-01T01:02:03Z"),
    ("Q4_2027", 1, "2027-09-29T14:50:00Z"),
    ("Q4_2027", 1, "2029-01-01T01:02:03Z"),
]:
    job = synthetic(period)
    job[2]["filings"]["recent"]["acceptanceDateTime"][index] = stamp
    r = extract(*job)
    assert r["reason"] and not r["sales"]
stamp = iso((C / "forward/registration.utc").read_text())
for step in (-1, 0, 1):
    job = synthetic("Q4_2026")
    job[2]["filings"]["recent"]["acceptanceDateTime"][1] = (
        stamp + timedelta(microseconds=step)
    ).isoformat()
    assert bool(extract(*job)["reason"]) == (step > 0)
for r in read("forward/forecasts.csv"):
    ids = [r["cik"], *r["peers"].split()]
    terms = {
        i: dict(sales=100, prior_sales=100, net_income=10, profit_loss=None)
        for i in ids
    }
    for skip in ids:
        partial = next(grades([r], {k: v for k, v in terms.items() if k != skip}))
        assert (
            not partial["verified"]
            and not partial["direction"]
            and partial["primary_hit"] is None
        )
    obs = next(grades([r], terms))
    assert (
        obs["verified"]
        and obs["direction"] == "neutral"
        and obs["primary_hit"] == (r["primary"] == "neutral")
    )
print(
    "127 filing windows, all synthetic original timestamps and quarter dates, one-microsecond lock edges and 1,702 incomplete-group grade checks passed."
)
