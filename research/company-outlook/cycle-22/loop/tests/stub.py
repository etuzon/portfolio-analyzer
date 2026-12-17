#!/usr/bin/env python3
"""Controlled fake executable. Installed ONLY into a new test directory."""
import json
from pathlib import Path
import sys
import time

folder = Path(__file__).resolve().parent
data = json.load(sys.stdin)
role, cycle = data["role"], data["cycle"]
name = f"{cycle}-{role}"
args = sys.argv
assert args[1] == "exec" and args[-1] == "-"
assert "--ephemeral" in args and "--ignore-user-config" in args
assert args[args.index("-s") + 1] == "read-only"
assert "features.shell_tool=false" in args and "features.unified_exec=false" in args
assert "features.apps=false" in args
if role == "director":
    assert 'web_search="disabled"' in args
    assert 'model_reasoning_effort="high"' in args
    assert args[args.index("-m")+1] == "gpt-6.3-astra"
else:
    assert 'web_search="live"' in args
assert Path.cwd() != folder
assert Path(args[args.index("--output-schema")+1]).is_file()
(folder / (name+".json")).write_text(json.dumps(data))
with (folder / "calls").open("a") as log:
    print(name, args[args.index("-m")+1], file=log)
for _ in range(1000):
    if not (folder / ("hold-"+name)).exists():
        break
    time.sleep(.025)
if (folder / ("fail-"+name)).exists():
    sys.exit(1)
if role == "research":
    ver = str(cycle) if not (folder / "duplicate").exists() else "23"
    doc = "repeat" if (folder / "repeat").exists() else str(cycle)
    output = dict(
        summary="Synthetic <b>evidence</b>", recommendation="Keep the reference",
        rationale="Test", hypothesis="Payment timing",
        evidence=[dict(entity="Example", period="2020", as_of="2020-12-12",
                       published="2020-09-20", retrieved="2023-01-01",
                       url="https://example.com/" + doc, locator="p1", units="USD",
                       raw="100", interpretation="Cash", timing="available")],
        models=[dict(objective="A", name="Review", version=ver,
                     formula="x > 0", parameters="x in USD", example="1 > 0",
                     implementation="def review(x): return x > 0")],
        comparisons=[dict(objective="A", candidate="Review *", reference=control.title(),
                          control=control, population="synthetic", matched="12", exclusions="None",
                          result="One more detection and two more false alarms", limitations="Test")
                     for control in ("combined", "pressure")],
        failed_approaches=["Never assume"], calculations=["1 + 1 = 2"], lessons=["Test lesson"],
        gaps=["Unknown"], next_prompt=f"investigate {cycle+1}", exhausted=(folder/"exhausted").exists())
    if data["context"].get("campaign") == "29-30":
        output["models"] = []
        output["comparisons"] = [dict(output["comparisons"][0], objective="B" if cycle==29 else "C",
                                    control="annual_plus_nine_months" if cycle==29 else "no_change",
                                    matched="0" if cycle==29 else "332")]
    if (folder / "bad-date").exists():
        output["evidence"][0]["published"] = "2021-01-01"
    if (folder / "empty").exists():
        output["evidence"] = []
elif role == "qa":
    assert "draft" in data
    unknown = dict(effect="not_comparable", pairs=0, rows=[], evidence="No paired test")
    comparison = dict(change="Checked a new source", A=unknown, B=unknown, C=unknown,
                      advice="continue", rationale="One further test", stop_when="No dated source remains")
    if data["context"].get("campaign") == "29-30" and cycle == 30:
        comparison["C"] = dict(effect="regressed",pairs=332,rows=[1],evidence="Synthetic loss")
    for option in ("redirect", "stop"):
        if (folder / option).exists():
            comparison["advice"] = option
    if (folder / "mixed").exists():
        comparison["A"] = dict(effect="mixed", pairs=12, rows=[1,2], evidence="One more detection and two more false alarms")
    if (folder / "unsupported").exists():
        comparison["B"] = dict(effect="improved", pairs=12, rows=[1], evidence="Not in the draft")
    output = dict(verdict="rejected" if (folder / "reject").exists() else "passed",
                  comparison=comparison,
                  source_checks=["Test"], calculation_checks=["2"],
                  objections=["Test objection"], conclusion="Revise", new_finding=True,
                  correction_prompt="" if (folder / "empty-correction").exists() else "Correct source")
    if (folder/"blocked").exists():
        output["verdict"] = "blocked"
else:
    assert role == "director" and "review" in data and "draft" in data
    result = data["assessment"]
    action = "correct" if result["status"] != "passed" else "continue"
    if result["status"] == "passed" and result["stagnation"] >= result["stagnation_limit"]:
        action = "redirect"
    if data["draft"]["exhausted"]:
        action = "stop"
    if (folder/"action").exists():
        action = (folder/"action").read_text()
    mechanism = "new cause" if cycle == 23 or action == "redirect" else f"new cause {cycle}"
    prompt = f"Test {mechanism}" if action in ("redirect", "abandon") else f"investigate {cycle+1}"
    if prompt == data["prompt"] and action in ("redirect", "abandon"):
        mechanism = f"new cause {cycle}"
        prompt = f"Test {mechanism}"
    options = [dict(objective=k, mechanism=mechanism if k=="A" else "Other test "+k,
                    viable=action!="stop", rationale="Matched evidence") for k in "ABC"]
    if (folder/"invalid-ranking").exists():
        options[0]["viable"] = False
    output = dict(action=action, rationale="Consider the alternative", next_prompt=prompt,
                  current_line=f"Payment timing {cycle}", alternatives=options,
                  stop_when="No more dates")
    if (folder/"overlong").exists():
        output["next_prompt"] = "x" * 16001
if (folder / "malformed").exists():
    output["command"] = "never"
Path(args[args.index("-o")+1]).write_text(json.dumps(output))
if not (folder / "offline").exists() and (role != "director" or (folder/"leak").exists()):
    print(json.dumps({"type":"item.completed", "item":{"type":"web_search"}}))
if not (folder / "unmetered").exists():
    print(json.dumps({"type":"turn.completed", "usage":{"input_tokens":10,"cached_input_tokens":8,
                                                      "output_tokens":5}}))
