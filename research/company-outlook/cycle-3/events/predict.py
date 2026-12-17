"""Walk forward strictly on releases and filings already public at each issue."""
from hashlib import sha256
from statistics import median

from calendar_check import quarter_data, sales
from extract import CIKS, DAY, ROOT, read, save


def forecast(available, facts):
    # available[-1] contains only the current announcement. The next is still hidden.
    now = available[-1]
    date = now["released"]
    symbol = now["symbol"]
    assert all(r["released"] < date and r["symbol"] == symbol for r in available[:-1])
    assert all(f["filed"] < date and f["symbol"] == symbol for f in facts)

    # The three latest earlier 10-Q/K quarters run from the target a year ago
    # to the quarter immediately preceding the current earnings announcement.
    prior = facts[-3]
    assert 250 <= (DAY(date) - DAY(prior["end"])).days <= 345
    last = sales(now) / 1e6
    comparable = sales(now, "comparable_prior") / 1e6
    year = prior["usd"] / 1e6
    lo, hi = int(now["next_low_m"]), int(now["next_high_m"])
    mid = (lo + hi) / 2
    assert 0 < lo <= hi and min(last, comparable, year) > 0
    past = [(int(r["next_low_m"]) + int(r["next_high_m"])) * 500000 / sales(actual)
            for r, actual in zip(available, available[1:]) if actual["released"] < date]
    split = "early" if date < "2024-01-01" else "final"
    ratio = median(past) if split == "final" and len(past) >= 2 else None
    return dict(symbol=symbol, issued=date, accession=now["accession"], split=split,
                year_end=prior["end"], year_filed=prior["filed"], year_report=prior["report"],
                subtract_9m=prior["deduct_9m"], last_comparable_m=comparable,
                last_m=last, year_m=year, growth_m=year*last/comparable,
                low_m=lo, high_m=hi, raw_m=mid, prior_settled=len(past),
                last_settled=available[-2]["released"] if past else "",
                median_ratio=ratio, corrected_m=mid/ratio if ratio else None)


def predict():
    for file in ("protocol", "supplement"):
        assert sha256((ROOT/f"{file}.md").read_bytes()).hexdigest() == (
            ROOT/f"{file}.sha256").read_text().split()[0]
    releases = read(ROOT/"inputs/releases.csv")
    predictions = []
    for symbol in sorted(CIKS):
        rows = sorted((r for r in releases if r["symbol"] == symbol and r["released"] < "2026-01-01"),
                      key=lambda r: r["released"])
        assert len(rows) == len({r["released"] for r in rows}) == 16
        quarters = quarter_data(symbol)
        for i, row in enumerate(rows):
            known = [f for f in quarters if f["filed"] < row["released"]]
            call = forecast(rows[:i+1], known)
            assert call["prior_settled"] == max(0,i-1)
            predictions.append(call)
    save(ROOT/"predictions.csv", predictions)


if __name__ == "__main__":
    predict()
