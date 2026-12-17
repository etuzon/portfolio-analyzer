"""Select verified full-year rows of original releases, using 1-based row offsets in extract.display."""

from decimal import Decimal
from extract import CACHE, display

# KO 2017/18 are continuing operations only. Use the separate GAAP row for actuals.
# KDP's merger year is a change of business, the original DPS 2017 has no 2.02 row.
starts = {
    "KO": [541, 554, 653, 534, 516, None, None, 488, 386, 380, 360, 361, 359, 354],
    "PEP": [459, 440, 351, 349, 410, 399, 413, 315, 285, 287, 298, 298, 293, 387],
    "KDP": [8, 8, 8, 8, 8, None, None, 376, 219, 233, 261, 288, 295, 317],
}
horiz = {
    2012: [
        "Commodity mark-to-market",
        "Merger and integration",
        "Restructuring and impairment",
        "Restructuring and other Tingyi transaction",
        "Pension settlement",
        "Tax benefit",
    ],
    2013: [
        "Commodity mark-to-market",
        "Merger and integration",
        "Restructuring and impairment",
        "Venezuela currency",
        "Tax benefits",
    ],
    2014: [
        "Commodity mark-to-market",
        "Restructuring and impairment",
        "Pension settlement",
        "Venezuela currency",
    ],
    2015: [
        "Commodity mark-to-market",
        "Restructuring and impairment",
        "Pension-related settlement",
        "Tingyi transaction",
        "Venezuela impairment",
        "Tax benefit",
    ],
}


def cents(x):
    if x in ("—", "–", "-"):
        return 0
    v = Decimal(x.strip("$").replace("(", "-").replace(")", "")) * 100
    assert v == int(v)
    return int(v)


def amounts(s, y):
    offset = starts[s][y - 2012]
    if s == "KDP" and y == 2017:
        return "", "", [], "No original Item 2.02 annual release found"
    file = CACHE / f"{s}{y}-ex0.gz"
    lines = display(file).splitlines()
    if offset is None:
        if s == "KO":
            li = 247 if y == 2017 else 235
            r = lines[li - 1].split(" | ")
            assert r[0] == "Diluted Net Income Per Share"
            return (
                cents(r[1]),
                "",
                [],
                f"Continuing-only bridge. Consolidated GAAP row {li}",
            )
        row = lines[54].split(" | ")
        assert s == "KDP" and y == 2018 and row[0] == "Diluted"
        return (
            cents(row[3]),
            "",
            [],
            "Reverse acquisition. Combined operations cover part of FY. Pro forma bridge excluded",
        )
    if s == "PEP" and y in horiz:
        r = lines[offset - 1].split(" | ")
        assert "diluted" in r[0].lower()
        return (
            cents(r[1]),
            cents(r[-1]),
            list(zip(horiz[y], map(cents, r[2:-1]), strict=True)),
            "",
        )
    rg = lines[offset - 1 : offset + 30]
    head = rg[0].split(" | ")
    assert head[0].startswith("Reported"), head
    idx = -2 if s == "PEP" else -1
    dps = s == "KDP" and y <= 2016
    first = cents(head[4 if dps else idx])
    adj = []
    for line in rg[1:]:
        cells = line.split(" | ")
        if cells[0].startswith(("Adjusted", "Core", "After Considering", "Comparable")):
            return first, cents(cells[4 if dps else idx]), adj, ""
        if len(cells) == 1 and cells[0].lower().startswith("items "):
            continue
        adj.append((cells[0], cents(cells[3 if dps else idx])))
    raise ValueError((s, y, rg))


if __name__ == "__main__":
    names = set()
    for s in starts:
        for y in range(2012, 2026):
            try:
                g, a, l, r = amounts(s, y)
            except Exception as err:
                print(s, y, type(err).__name__, str(err)[:100])
                continue
            print(s, y, g, a, len(l), r or a - g - sum(v for k, v in l))
            names.update(k for k, v in l)
    print("\n".join(sorted(names)))
