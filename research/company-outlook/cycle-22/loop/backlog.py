"""Publish only controller-owned metadata from committed discovery cycles."""
from datetime import datetime
import os
import re
import stat
from tempfile import NamedTemporaryFile


def conflict(path, history):
    """Return the cycle missing from a restored or unrelated default journal."""
    if not path:
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None  # Ordinary file errors are handled by the pending write retry.
    block = text.partition("<!-- F-011 research start -->")[2].partition("<!-- F-011 research end -->")[0]
    saved = {h["cycle"]: h["archive_sha256"] for h in history}
    for number, digest in re.findall(r"^<!-- archive (\d+) ([0-9a-f]{64}) -->", block, re.M):
        if saved.get(int(number)) != digest:
            return int(number)
    for number in re.findall(r"^- Cycle (\d+) ·", block, re.M):
        if int(number) not in saved:
            return int(number)
    return None


def render(markdown, history):
    lines = markdown.splitlines(keepends=True)
    newline = "\r\n" if "\r\n" in markdown else "\n"
    start = lines.index("## Features in progress" + newline)
    end = lines.index("## Features" + newline, start)
    section = lines[start:end]
    table_end = next(i for i, line in enumerate(section) if line.startswith("### "))

    def unique(prefix):
        index, = (i for i, line in enumerate(section) if line.startswith(prefix))
        return index

    latest = history[-1]
    cycle = latest["cycle"]
    verdict = latest["status"]
    if verdict == "passed":
        advice = {"review_stop": "Review whether to stop", "review_redirect": "Review a new direction",
                  "stagnation": "Review strategy", "no_evidence": "Evidence exhausted"}.get(latest.get("reason"))
        summary = (f"Cycle {cycle} passed QA. {advice} before Cycle {cycle + 1}." if advice else
                   f"Cycle {cycle} passed QA. Next cycle number is {cycle + 1}.")
    else:
        summary = f"QA {verdict} Cycle {cycle}. Address corrections in Cycle {cycle + 1}."
    if latest.get("director"):
        action = latest["director"]["action"]
        label = {"continue": "Continue", "correct": "Correct", "redirect": "Redirect",
                 "abandon": "Retire hypothesis", "escalate": "Decision needed", "stop": "Stop"}[action]
        summary = f"Cycle {cycle} · QA {verdict} · Director recommends {label}."
        pause = {"review_stop": "QA requested a stop", "review_redirect": "QA requested a redirect",
                 "qa_blocked": "QA blocked continuation", "stagnation": "No progress limit reached",
                 "user_stop": "Stopped by user", "no_evidence": "Evidence exhausted",
                 "backlog_conflict": "Journal mismatch", "single_cycle": "Single cycle complete",
                 "cycle_limit": "Cycle limit reached", "token_limit": "Token limit reached",
                 "usage_unknown": "Usage unknown", "time_limit": "Time limit reached",
                 "director_escalate": "Waiting for input", "director_stop": "Stopped by Director"}
        if latest.get("reason") in pause:
            summary += f" Paused · {pause[latest['reason']]}."
    records = []
    for item in reversed(history):
        if type(item["cycle"]) is not int or item["status"] not in ("passed", "rejected", "blocked"):
            raise ValueError("Invalid cycle record")
        date = datetime.fromisoformat(item["finished_at"]).strftime("%d/%m/%Y")
        records.append(f'- Cycle {item["cycle"]} · {date} UTC · QA {item["status"]}.')
        if item.get("director"):
            records.append(f'  Research Director · {item["director"]["action"]}.')
        review = item.get("comparison")
        if review:
            effects = {"improved": "improved", "regressed": "worse", "mixed": "mixed",
                       "unchanged": "unchanged", "not_comparable": "no comparison"}
            labels = [f"{name} {effects[review[key]['effect']]}" +
                      (f" ({review[key]['pairs']} pairs)" if review[key]["pairs"] else "") for key, name in
                      zip("ABC", ("Warnings", "Quality", "Forecasts"))]
            records.append("  QA assessment on the tested sample only. " + " · ".join(labels) + ".")

    for feature, label, detail in (
        ("F-011", "Early warning", [f"**Local research · {summary}**", "", *records]),
        ("F-012", "Q1 follow-up", [f"**Shared research · {summary}** See F-011 for the archive history."]),
    ):
        row = unique(f"| {feature} |")
        heading = unique(f"### {feature} ")
        first = unique(f"<!-- {feature} research start -->")
        last = unique(f"<!-- {feature} research end -->")
        if (row >= table_end or not heading < first < last
                or any(line.startswith("#") for line in section[heading + 1:last])):
            raise ValueError("Misplaced research markers")
        if feature == "F-011":
            # A fresh checkout can have a newer backlog than its private journal.
            # Require continuity even if a different journal catches up by number.
            previous = set(records)
            prior = section[first + 1:last]
            for line in prior:
                if line.startswith("- Cycle ") and line.rstrip() not in previous:
                    raise ValueError("Different cycle history")
                if line.startswith("<!-- archive "):
                    if not any(line.rstrip() == f'<!-- archive {h["cycle"]} {h["archive_sha256"]} -->'
                               for h in history):
                        raise ValueError("Different archive")
            digest = latest["archive_sha256"]
            if not re.fullmatch("[0-9a-f]{64}", digest):
                raise ValueError("Invalid archive fingerprint")
            detail.append(f"<!-- archive {cycle} {digest} -->")
        section[row] = f"| {feature} | {label} · {summary} |{newline}"
        section[first + 1:last] = [line + newline for line in detail]
    return "".join(lines[:start] + section + lines[end:])


def publish(path, history):
    """Keep the old file intact on malformed input, competing edits or write failure."""
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("Expected a regular backlog file")
    original = path.read_bytes()
    updated = render(original.decode("utf-8"), history).encode("utf-8")
    if original == updated:
        return
    with NamedTemporaryFile(dir=path.parent, prefix=".BACKLOG-", delete=False) as out:
        try:
            out.write(updated)
            out.flush()
            os.fchmod(out.fileno(), stat.S_IMODE(before.st_mode))
            os.fsync(out.fileno())
            if not os.path.samestat(before, path.lstat()) or path.read_bytes() != original:
                raise OSError("Backlog changed during update")
            os.replace(out.name, path)
        finally:
            if os.path.exists(out.name):
                os.unlink(out.name)
