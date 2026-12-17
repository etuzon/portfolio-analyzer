"""Embed only verified summary figures in the offline, bilingual report."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PERIODS = ("annual", "fourth", "next")
METHODS = ("nine", "third", "v6", "persistence", "neutral")
CLASSES = ("positive", "neutral", "negative")


def rows(name):
    with (HERE.parent / name).open() as source:
        return list(csv.DictReader(source))


def sample(records, scope, period):
    fields = PERIODS if scope == "matched" else [period]
    return [r for r in records if all(r[key] for key in fields)]


def load():
    def key(r):
        return r["phase"], r["scope"], r["outcome"]

    tables = {key(r): r for r in rows("samples.csv")}
    accuracy = {(*key(r), r["model"]): r for r in rows("sensitivity.csv")}
    effect = {key(r): r for r in rows("comparisons.csv") if r["reference"] == "third"}
    data = {}
    for phase in ("early", "final"):
        records = rows(phase + "-grades.csv")
        for scope in ("matched", "full"):
            for period in PERIODS:
                group = phase, scope, period
                case = sample(records, scope, period)
                count = len(case)
                issuers = len({r["cik"] for r in case})
                assert count == int(tables[group]["graded"])
                assert issuers == int(tables[group]["issuers"])
                info = dict(n=count, total=len(records), issuers=issuers, models={})
                if group == ("final", "full", "next"):
                    info["clear"] = sum(o["clear"] == "1" for o in case)
                for m in METHODS:
                    r = accuracy[*group, m]
                    assert count == int(r["n"])
                    details = {
                        k: json.loads(r[k]) if r[k] else None
                        for k in (
                            "hits",
                            "accuracy",
                            "reversals",
                            "balanced_accuracy",
                            "macro_f1",
                            *(c + suffix for c in CLASSES for suffix in ("_actual", "_fp", "_fn")),
                        )
                    }
                    assert details["hits"] == sum(o[m] == o[period] for o in case)
                    assert details["hits"] / count == details["accuracy"]
                    for c in CLASSES:
                        assert sum(o[period] == c for o in case) == details[c + "_actual"]
                        assert sum(o[m] == c != o[period] for o in case) == details[c + "_fp"]
                        assert sum(o[period] == c != o[m] for o in case) == details[c + "_fn"]
                    info["models"][m] = details
                r = effect[group]
                assert int(r["n"]) == count and int(r["cik_clusters"]) == issuers
                for col in ("corrected", "spoiled", "changed", "gain", "cik_gain_low", "cik_gain_high"):
                    info[col] = json.loads(r[col])
                assert abs(info["gain"] - (info["corrected"] - info["spoiled"]) / count) < 1e-12
                assert info["cik_gain_low"] <= info["gain"] <= info["cik_gain_high"]
                data.setdefault(phase, {}).setdefault(scope, {})[period] = info
    return data


def generate(check):
    if not __debug__:
        raise RuntimeError("Run the generator with Python assertions enabled")
    data = json.dumps(load(), ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    template = (HERE / "template.html").read_text()
    assert template.count("@@RESULTS@@") == 1
    contents = template.replace("@@RESULTS@@", data)
    path = HERE / "index.html"
    if check:
        if path.read_text() != contents:
            raise ValueError("Offline report does not match the study")
    else:
        path.write_text(contents)
    print("Verified the 12 period and sample combinations against the individual grades.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
