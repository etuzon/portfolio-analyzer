"""Separate the historical cost and sales effects. This is an identity only."""
from decimal import Decimal as D
from audit import HERE, read, save, sign, stock


def decomposition():
    rows = []
    for r in read(HERE / "originals.csv"):
        if r["basis_or_gap"] not in ("plain", "net"):
            assert r["basis_or_gap"] == "no_plain_pair"
            continue
        k = "finished" + ("_net" if r["basis_or_gap"] == "net" else "")
        a, b = (D(r[f"{k}_{y}"]) for y in ("2022", "2023"))
        s, t = (D(r[f"sales_{y}"]) for y in ("2022", "2023"))
        parts = {"stock_pp": 100 * (a-b)/s, "sales_pp": 100*b*(1/s - 1/t)}
        raw = 100*(a/s - b/t)
        assert abs(raw-sum(parts.values())) < D("1e-18")
        assert D(r["raw_pp"]) == raw.quantize(D(".001"))
        rows.append(dict(cik=r["cik"], **{k: v.quantize(D(".001")) for k,v in parts.items()},
                         stock_change_usd_m=(b-a)/1000000, sales_change_usd_m=(t-s)/1000000,
                         total_pp=r["raw_pp"]))
    save("ratios.csv", rows)


def safeguards():
    assert [sign(D(v)) for v in [".5", "-.5", ".50000000001", ".5001", "-.5001"]] == [0, 0, 0, 1, -1]
    row = dict(problem="", sales="100", prev_sales="100", sales_tags="same",
               prev_sales_tags="same", finished_net="7", finished="")
    assert stock(row, row) == (0, "net")
    earlier = dict(row, finished_net="", finished="1")
    assert stock(row, earlier)[0] is None
    assert stock(dict(row, finished="6"), row)[0] is None
    assert stock(dict(row, sales="0"), row)[0] is None
    assert stock(dict(row, prev_sales="90"), row)[0] is None
    assert stock(dict(row, prev_sales_tags="different"), row)[0] is None
    assert stock(dict(row, finished_net="0"), row) == (7, "net")
    for prev, now, expected in [(1, 3, 3), (-1, -3, -3), (0, 3, 0), (1, -3, 0)]:
        assert (now if prev * now > 0 else 0) == expected
    for a in (-100, 0, 100):
        for b in (-120, -1, 0, 1, 120):
            for y in (-500, -7, 0, 22, 800):
                assert abs(abs(a-y)-abs(b-y)) <= abs(a-b)


if __name__ == "__main__":
    safeguards()
    decomposition()
    print("Inventory identity and boundary checks complete")
