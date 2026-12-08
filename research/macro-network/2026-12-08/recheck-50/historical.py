"""Replay H01–H25 from the frozen public observations, or verify them with --fetch.

Run from the repository root with ./.venv/bin/python research/macro-network/2026-12-08/recheck-50/historical.py
Only --write creates or updates historical-results.json. --fetch checks the original public files.
"""

import argparse
import hashlib
import io
import json
import math
import re
import subprocess
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from html import unescape
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / "historical-results.json"
WORKBOOK = "https://www.frbsf.org/wp-content/uploads/USMPD.xlsx"
TARGETS = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=2020-11-03&endDate=2026-10-30"
BOARD = "https://www.federalreserve.gov/monetarypolicy/openmarket.htm"
SF_HASH = "2b91297c42cf692dd74f65eabf7ee97f81d452676e23fa02edb222bfa60f0d0a"
NY_HASH = "608e12094142d86b75baf757b6096bae2ffaa49cf55b2c36d10a32fce2ec9d04"
CUTOFF = datetime(2026, 12, 8, 7, 57, tzinfo=UTC)
EASTERN = ZoneInfo("America/New_York")
SHEETS = {"statement": "Statements", "press_conference": "Press Conferences", "combined": "Monetary Events"}

# Run the public JS entry point. It receives the realized policy decision and OIS sign only.
# It never receives a realized Treasury outcome, a hypothetical local shock, or sample frequencies.
REPLAY_JS = r"""
const fs = require("node:fs");
const model = require("./web/scenario-model.js");
const inputs = JSON.parse(fs.readFileSync(0, "utf8"));
const guidanceLabels = {
  up: "One-year expected US policy rates reprice upward",
  down: "One-year expected US policy rates reprice downward",
};
const yieldLabels = {
  up: "Ten-year US Treasury yield rises during the statement window",
  down: "Ten-year US Treasury yield falls during the statement window",
};
const actionWorkflows = {hike: ["increase"], cut: ["decrease"], hold: ["unchanged", "quiet_hold"]};
const priorFor = {hike: "increase", cut: "decrease", hold: "unchanged"};
function replay({decision, direction}) {
  const priors = {increase: 0, decrease: 0, unchanged: 0};
  if (!priorFor[decision]) return {decision_inputs: null, workflows: []};
  priors[priorFor[decision]] = 1;
  const workflows = actionWorkflows[decision].map(id => {
    const defaults = model.defaultSettings();
    const raw = model.calculateScenario(id, defaults);
    const relevant = raw.nodes.filter(n => Object.values(guidanceLabels).includes(n.label)
      && n.horizon === "30-minute statement window");
    const overrides = {};
    if (direction !== "missing") {
      for (const node of relevant) overrides[node.id] = Number(node.label === guidanceLabels[direction]);
    }
    const settings = {...defaults, priors, localTrigger: null, overrides};
    const actual = model.calculateScenario(id, settings);
    const parents = actual.nodes.filter(n => relevant.some(candidate => candidate.id === n.id));
    const edges = [];
    for (const node of actual.nodes) {
      const parent = parents.find(p => p.id === node.parent);
      const yieldDirection = Object.keys(yieldLabels).find(key => yieldLabels[key] === node.label);
      if (!parent || !yieldDirection || node.horizon !== "30-minute statement window") continue;
      const path = model.pathTo(id, node.id, settings);
      edges.push({
        path: path.map(n => n.id), expected_yield_direction: yieldDirection,
        parent_matches_observation: parent.label === guidanceLabels[direction],
        conditional_probability: node.conditional, absolute_probability: node.absolute,
      });
    }
    return {id: actual.id, trigger_probability: actual.triggerProbability,
      observed_guidance_flags: overrides, represented_treasury_edges: edges};
  });
  return {decision_inputs: {fed_priors: priors, local_trigger: null}, workflows};
}
process.stdout.write(JSON.stringify({model_version: model.MODEL_VERSION, replays: inputs.map(replay)}));
"""


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def download(url, expected_digest):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
        data = response.read()
    if digest(data) != expected_digest:
        raise ValueError(f"The public file at {url} has changed since the frozen snapshot.")
    return data


def number(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Unexpected rate observation {value!r}")
    return value


def sheet_rows(worksheet):
    values = iter(worksheet.values)
    header = next(values)
    rows = {}
    for line in values:
        row = dict(zip(header, line))
        day = row["Date"].date()
        if day in rows:
            raise ValueError(f"Duplicate {worksheet.title} date {day}")
        rows[day] = row
    return rows


def verify_board_targets(observations):
    with urlopen(Request(BOARD, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
        html = response.read().decode("utf-8-sig")
    changes = {}
    for year, table in re.findall(r"<h4>(20\d{2})</h4>.*?<tbody>(.*?)</tbody>", html, re.S):
        if int(year) < 2020:
            continue
        for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S):
            cells = [unescape(re.sub("<.*?>", "", cell)).replace("*", "").strip()
                     for cell in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
            effective = datetime.strptime(f"{year} {cells[0]}", "%Y %B %d").date()
            changes[effective] = [float(value) for value in cells[3].split("-")]
    for item in observations:
        for target in item["target_ranges"].values():
            bounds = [target["lower_pct"], target["upper_pct"]]
            if None in bounds:
                continue
            day = date.fromisoformat(target["effective_date"])
            last_change = max(day_changed for day_changed in changes if day_changed <= day)
            if changes[last_change] != bounds:
                raise ValueError(f"The Fed Board and NY Fed target ranges disagree on {day}.")


def extract_public_inputs():
    from openpyxl import load_workbook

    raw = download(WORKBOOK, SF_HASH)
    targets_raw = download(TARGETS, NY_HASH)
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        tables = {key: sheet_rows(book[name]) for key, name in SHEETS.items()}
    finally:
        book.close()
    dates = sorted((day for day, row in tables["statement"].items()
                    if row["Unscheduled"] == 0 and row["date_time"].replace(tzinfo=EASTERN) <= CUTOFF),
                   reverse=True)
    chosen = sorted(dates[::2][:25])
    if len(chosen) != 25 or dates[0] != date(2026, 10, 28):
        raise ValueError("Scheduled event universe differs from the frozen release.")
    frame = [{"date": str(day), "selected": day in chosen, "economic_projections_flag": tables["statement"][day]["SEP"]}
             for day in reversed(dates[:49])]
    targets = {row["effectiveDate"]: row for row in json.loads(targets_raw)["refRates"] if row["type"] == "EFFR"}
    observations = []
    for index, day in enumerate(chosen, 1):
        windows = {}
        for window, table in tables.items():
            row = table.get(day)
            windows[window] = {
                "sheet_row_present": row is not None,
                "timestamp_eastern": row["date_time"].replace(tzinfo=EASTERN).isoformat() if row else None,
                "OIS1Y_pp": number(row.get("OIS1Y")) if row else None,
                "UST10Y_pp": number(row.get("UST10Y")) if row else None,
            }
        target = {}
        for phase, delta in (("before", -1), ("after", 1)):
            obs_date = str(day + timedelta(days=delta))
            row = targets.get(obs_date, {})
            target[phase] = {"effective_date": obs_date, "lower_pct": number(row.get("targetRateFrom")),
                             "upper_pct": number(row.get("targetRateTo"))}
        observations.append({
            "id": f"H{index:02}", "date": str(day), "unscheduled_flag": tables["statement"][day]["Unscheduled"],
            "press_conference_flag": tables["combined"].get(day, {}).get("PC"),
            "economic_projections_flag": tables["statement"][day]["SEP"],
            "board_statement": f"https://www.federalreserve.gov/newsevents/pressreleases/monetary{day:%Y%m%d}a.htm",
            "target_ranges": target, "windows": windows,
        })
    verify_board_targets(observations)
    return observations, frame


def direction(value):
    if value is None:
        return "missing"
    if value > 0:
        return "up"
    return "down" if value < 0 else "flat"


def decision_and_size(ranges):
    before, after = ranges["before"], ranges["after"]
    values = [record[field] for record in (before, after) for field in ("lower_pct", "upper_pct")]
    if None in values:
        return "unknown", None
    low_change, high_change = after["lower_pct"] - before["lower_pct"], after["upper_pct"] - before["upper_pct"]
    if low_change != high_change:
        return "nonparallel_range_change", None
    return {"up": "hike", "down": "cut", "flat": "hold"}[direction(low_change)], 100 * low_change


def compare_sign(expected, actual):
    if expected == "missing":
        return "missing_ois"
    if expected == "flat":
        return "no_ois_direction"
    if actual == "missing":
        return "missing_treasury"
    if actual == "flat":
        return "flat_treasury"
    return "same_direction" if expected == actual else "opposite_direction"


def market_comparisons(raw):
    expected = direction(raw["windows"]["statement"]["OIS1Y_pp"])
    return {window: {"actual_treasury_direction": direction(values["UST10Y_pp"]),
                     "comparison": compare_sign(expected, direction(values["UST10Y_pp"]))}
            for window, values in raw["windows"].items()}


def current_model(rows):
    inputs = [{"decision": row["decision"], "direction": row["statement_ois_direction"]} for row in rows]
    result = subprocess.run(["node", "-e", REPLAY_JS], cwd=ROOT, input=json.dumps(inputs), capture_output=True,
                            text=True, check=True)
    return json.loads(result.stdout)


def frozen_edge(row, actual):
    action, parent = row["decision"], row["statement_ois_direction"]
    path = {("hike", "up"): ["inc_guidance_up", "inc_10y_up"],
            ("cut", "down"): ["dec_guidance_down", "dec_10y_down"]}.get((action, parent))
    if action == "hold":
        reason = "hold_local_state_unknown_and_frozen_hold_workflows_lack_this_US_yield_edge"
    elif action not in ("hike", "cut"):
        reason = "unknown_or_unsupported_target_decision"
    elif parent in ("flat", "missing"):
        reason = "directional_ois_prerequisite_missing_or_flat"
    elif path is None:
        reason = "observed_ois_direction_absent_from_this_frozen_Fed_decision_branch"
    else:
        reason = None
    if path is None:
        return {"eligible": False, "exclusion": reason, "path": None, "comparison": None}
    found = [edge for flow in actual["workflows"] for edge in flow["represented_treasury_edges"]
             if edge["path"] == path and edge["parent_matches_observation"]]
    if len(found) != 1 or found[0]["expected_yield_direction"] != parent:
        raise ValueError(f"{row['inputs']['id']} live JS lacks the exact predeclared directional path {path}")
    return {"eligible": True, "exclusion": None, "path": path, "comparison": row["windows"]["statement"]["comparison"]}


def counts(values):
    return dict(sorted(Counter(values).items()))


def summary(rows, frame):
    exact = [row for row in rows if row["exact_frozen_branch"]["eligible"]]
    windows = {window: counts(row["windows"][window]["comparison"] for row in rows) for window in SHEETS}
    outcomes = {sign: counts(row["windows"]["statement"]["actual_treasury_direction"] for row in rows
                             if row["statement_ois_direction"] == sign)
                for sign in sorted({row["statement_ois_direction"] for row in rows})}
    sensitivity = {}
    for window in ("press_conference", "combined"):
        pairs = [(r["windows"]["statement"]["actual_treasury_direction"], r["windows"][window]["actual_treasury_direction"])
                 for r in rows]
        sensitivity[window] = counts("missing" if "missing" in (a, b) else "one_or_both_flat" if "flat" in (a, b)
                                     else "sign_reversed" if a != b else "sign_kept" for a, b in pairs)
    return {
        "distinct_meetings": len(rows), "decisions": counts(r["decision"] for r in rows),
        "scheduled_selection_frame_sep_flags": {
            group: counts(str(r["economic_projections_flag"]) for r in frame if r["selected"] == selected)
            for group, selected in (("selected", True), ("intervening_unselected", False))},
        "statement_ois_sign_by_decision": {
            action: counts(r["statement_ois_direction"] for r in rows if r["decision"] == action)
            for action in sorted({r["decision"] for r in rows})},
        "original_statement_ois_vs_treasury": windows,
        "statement_cross_tab_rows_ois_columns_treasury": outcomes,
        "unconditional_statement_treasury_directions": counts(r["windows"]["statement"]["actual_treasury_direction"] for r in rows),
        "always_up_same_sample": counts(compare_sign("up", r["windows"]["statement"]["actual_treasury_direction"])
                                        for r in rows if r["statement_ois_direction"] in ("up", "down")),
        "treasury_sign_changes_from_statement": sensitivity,
        "exact_frozen_branch": {"eligible_meetings": len(exact),
                                "outcomes": counts(r["exact_frozen_branch"]["comparison"] for r in exact),
                                "excluded": counts(r["exact_frozen_branch"]["exclusion"] for r in rows
                                                   if not r["exact_frozen_branch"]["eligible"])},
    }


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Read and verify pinned official releases")
    parser.add_argument("--write", action="store_true", help="Write the complete research artifact")
    args = parser.parse_args()
    frozen = json.loads(OUT.read_text()) if OUT.exists() else None
    if args.fetch:
        raw, frame = extract_public_inputs()
        if frozen and (raw != [row["inputs"] for row in frozen["cases"]] or frame != frozen["selection_frame"]):
            raise ValueError("Re-extraction disagrees with frozen dated observations.")
    elif frozen:
        raw = [row["inputs"] for row in frozen["cases"]]
        frame = frozen["selection_frame"]
    else:
        parser.error("Use --fetch --write on the first run.")
    if len(raw) != 25 or len({r["date"] for r in raw}) != 25:
        raise ValueError("The raw input does not contain 25 distinct meetings.")
    rows = []
    for item in raw:
        decision, move = decision_and_size(item["target_ranges"])
        rows.append({"inputs": item, "decision": decision, "target_change_bp": move,
                     "statement_ois_direction": direction(item["windows"]["statement"]["OIS1Y_pp"]),
                     "windows": market_comparisons(item)})
    live = current_model(rows)
    for row, actual in zip(rows, live["replays"], strict=True):
        row["exact_frozen_branch"] = frozen_edge(row, actual)
        row["js_replay"] = actual
    source = {
        "information_cutoff_utc": CUTOFF.isoformat(),
        "first_retrieval_utc": (frozen["sources"]["first_retrieval_utc"] if frozen else datetime.now(UTC).isoformat(timespec="seconds")),
        "sf_fed": {"release": "2026-10-30", "last_statement": "2026-10-28",
                   "description": "https://www.frbsf.org/research-and-insights/data-and-indicators/us-monetary-policy-event-study-database/",
                   "workbook": WORKBOOK, "sha256": SF_HASH,
                   "methodology": "https://doi.org/10.24148/wp2025-30",
                   "OIS1Y": "One-year USD overnight-indexed swap rate (USD1YOIS=). Proxy for market repricing of the average overnight rate over one year. Includes rate risk premia and the current decision.",
                   "UST10Y": "Benchmark nominal 10-year Treasury note yield (US10YT=RR).",
                   "units": "Workbook changes in percentage points. Multiply by 100 for basis points.",
                   "window_offsets_minutes": {"statement_relative_to_release": [-10, 20], "press_relative_to_conference_start": [-10, 60],
                                              "combined": "10 minutes before statement through 60 minutes after press conference begins; statement window on dates without a conference."},
                   "times": "Source event timestamps use US Eastern time."},
        "ny_fed": {"series": "New York Fed reference-rate API daily EFFR record, fields targetRateFrom and targetRateTo (percent).",
                   "documentation": "https://www.newyorkfed.org/markets/reference-rates/effr",
                   "api": TARGETS, "sha256": NY_HASH,
                   "decision_rule": "Compare both target range endpoints in force on the calendar day before the statement and the calendar day after. All sampled endpoints are published business days. A parallel change gives its sign and basis points. The overnight effective rate itself is unused.",
                   "board_target_changes": BOARD,
                   "board_crosscheck": "All 50 observed before/after ranges agree with the most recent Board target-change entry in force on each effective date."},
        "raw_observations_canonical_sha256": digest(canonical(raw)),
        "selection_frame_canonical_sha256": digest(canonical(frame)),
    }
    if frozen and source["raw_observations_canonical_sha256"] != frozen["sources"]["raw_observations_canonical_sha256"]:
        raise ValueError("Frozen public observation digest changed.")
    document = {
        "protocol": "Every second scheduled statement working backward from the latest release, then ordered by date. No outcome filter. Original statement OIS direction held fixed across all three comparisons.",
        "sources": source,
        "js_interpretation": "One-hot Fed decision inputs and binary observed OIS flags are retrospective scenario controls. The JS receives no Treasury outcomes and no Israeli local-shock value. Both hold workflows execute because the particular hold branch cannot be identified. Null child chance stays unestimated. Historical sign agreement is a separate contemporaneous observation.",
        "model": {"version": live["model_version"],
                  "protocol_freeze_scenario_model_sha256": "1297efc11387e105c3d1694c2ac28cedfd49a88382c236eea47c8547b5729c68",
                  "scenario_model_sha256": digest((ROOT / "web/scenario-model.js").read_bytes()),
                  "evidence_catalog_sha256": digest((ROOT / "web/macro-evidence.js").read_bytes())},
        "scope": "All 25 selected meetings had no Summary of Economic Projections (SEP). Every one of the 24 interleaved meetings released projections. The selection frame records dates/flags only for those 24. The sampled outcomes share policy cycles and windows within each meeting. The sign comparison gives neither an identified guidance shock nor prospective performance, calibrated odds or bond returns.",
        "summary": summary(rows, frame), "selection_frame": frame, "cases": rows,
    }
    if args.write:
        OUT.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")
    elif frozen and document != frozen:
        raise ValueError("Replay differs from the saved artifact. Inspect changes before using --write.")
    print(json.dumps(document["summary"], indent=2))


if __name__ == "__main__":
    run()
