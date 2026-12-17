"""QA correction. Keep mix for explicit net only, add exact gross bridge and pooled tests."""

from files14 import read, save, verify, lock
from factors import stage, pos, Absent, require, sign
from forecast import fit, clip, D, mean, FLIP


def gross(a, b):
    parts = [stage(a, b, k) for k in ("raw", "wip", "finished")]
    require(all(z[2] == "plain" for z in parts), "gross_basis")
    s, t = pos(a, "gross_stock"), pos(b, "gross_stock")
    require(
        sum(z[0] for z in parts) == s and sum(z[1] for z in parts) == t, "gross_total"
    )
    return 100 * (parts[-1][1] / t - parts[-1][0] / s)


EXTRA = ["mix_gross", "mix_all"]


def run():
    verify("calls")
    book = {
        (int(r["year"]), r["cik"]): r for r in read("facts.csv") if r["period"] == "Q3"
    }
    study = {}
    for r in read("factors.csv"):
        y, c = int(r["year"]), r["cik"]
        try:
            g = gross(book[y, c], book[y - 1, c])
            issue = ""
        except Absent as e:
            g = ""
            issue = str(e)
        assert g == "" or not r["mix"]
        study[str(y), c] = dict(
            year=y,
            cik=c,
            mix_gross=g,
            mix_all=r["mix"] if r["mix"] else g,
            reason=issue,
        )
    save("mixes.csv", study.values())
    models = []
    for h in ["q1", "fy"]:
        for k in EXTRA:
            pairs = [
                (clip(study[r["year"], r["cik"]][k]), clip(r["delta"]))
                for r in read("training.csv")
                if r["horizon"] == h
                and r["delta"]
                and study[r["year"], r["cik"]][k] != ""
            ]
            intercept, slope = fit(pairs)
            models.append(
                dict(
                    horizon=h,
                    method=k,
                    n=len(pairs),
                    constant=mean(y for _, y in pairs) if pairs else "",
                    intercept=intercept,
                    slope=slope,
                )
            )
    save("mix_models.csv", models)
    out = []
    for panel in ("own", "peer"):
        for r in read(panel + "_calls.csv"):
            s = study[r["year"], r["cik"]]
            row = {k: r[k] for k in ["year", "cik", "horizon"]}
            for k in EXTRA:
                z = sign(D(s[k])) if s[k] != "" else ""
                row[k] = (
                    z
                    if panel == "own"
                    else (
                        "flat" if z != "flat" and FLIP[z] == r["third"] else r["third"]
                    )
                    if z
                    else ""
                )
                if panel == "peer":
                    row[k + "_pass"] = row[k] or r["third"]
                else:
                    m = next(
                        m
                        for m in models
                        if m["horizon"] == r["horizon"] and m["method"] == k
                    )
                    row["est_" + k] = (
                        m["intercept"] + m["slope"] * clip(s[k])
                        if z and m["slope"] != ""
                        else ""
                    )
            out.append(row)
        save(panel + "_mix.csv", out)
        out = []
    lock(
        "mixes",
        [
            "mixes.py",
            "calls.sha256",
            "mixes.csv",
            "mix_models.csv",
            "peer_mix.csv",
            "own_mix.csv",
        ],
    )


if __name__ == "__main__":
    run()
