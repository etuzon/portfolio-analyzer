"""Secondary vintage comparison and GM North America wholesale volume sensitivity."""

import csv, gzip, hashlib, sys
from evaluate import D, Q, save, direction, data
from statistics import mean
from math import sqrt


def replay():
    from lines import rows, CACHE

    sources = data()
    observations = []
    for year in range(2017, 2025):
        key = f"GM{year}Q3"
        src = gzip.decompress((CACHE / (key + ".gz")).read_bytes())
        assert hashlib.sha256(src).hexdigest() == sources[key]["sha256"]
        r = list(rows(src.decode("utf-8", "replace")))
        i = next(
            j for j, x in enumerate(r) if x.startswith("Wholesale vehicle sales | ")
        )
        assert r[i - 1] == "(Vehicles in thousands)"
        assert r[i - 7].startswith("Three Months Ended")
        assert r[i - 6].startswith(
            f"September 30, {year} | September 30, {year - 1} | "
        )
        a, b = [int(z.replace(",", "")) for z in r[i].split(" | ")[1:3]]
        group = [
            row.split(" | ") for row in r if row.startswith("GMNA") and " | % | " in row
        ]
        assert any(g[1] == f"{a:,}" and g[4] == f"{b:,}" for g in group)
        observations.append(
            dict(key=key, display_line=i + 1, current_thousands=a, prior_thousands=b)
        )
    save("units.csv", observations)


def table(name):
    with (D / name).open() as f:
        return list(csv.DictReader(f))


def run():
    units = {r["key"]: r for r in table("units.csv")}
    grades = table("evaluated.csv")
    sales = []
    for target in ("AXL", "GM"):
        rs = [r for r in grades if r["target"] == target]
        options = ["partner_q3", "own_q3", "zero"]
        if target == "AXL":
            options.append("GMNA_units")
            for r in rs:
                y = int(r["origin"])
                x = units[f"GM{y}Q3"]
                assert (
                    x["prior_thousands"] == units[f"GM{y - 1}Q3"]["current_thousands"]
                )
                r["GMNA_units"] = 100 * (
                    Q(x["current_thousands"]) / Q(x["prior_thousands"]) - 1
                )
        for model in options:
            matrix = [[0] * 3 for _ in range(3)]
            err = []
            for r in rs:
                p = Q(r[model])
                y = Q(r["actual"])
                matrix[direction(y) + 1][direction(p) + 1] += 1
                err.append(abs(p - y))
            assert len(err) == 7 and all(map(sum, matrix))
            sales.append(
                dict(
                    target=target,
                    method=model,
                    n=len(err),
                    mae=float(mean(err)),
                    rmse=sqrt(mean(e * e for e in err)),
                    hits=sum(matrix[i][i] for i in range(3)),
                    opposite=matrix[2][0] + matrix[0][2],
                    balanced=mean(matrix[i][i] / sum(matrix[i]) for i in range(3)),
                    actual_rows_pred_cols_DFU=" / ".join(
                        " ".join(map(str, row)) for row in matrix
                    ),
                )
            )
    save("sensitivity.csv", sales)


if __name__ == "__main__":
    if sys.argv[1:] == ["--archive"]:
        replay()
    run()
