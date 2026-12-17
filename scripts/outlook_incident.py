"""Offline comparison of two independent administrator inventories on stdin.

This is intentionally unable to acquire evidence, open files or clear an incident.
The fixed report contains no submitted values, paths, exceptions or identifiers.
"""
import json
import re
import sys


GROUPS = (
    "configuration", "data_root", "alerts", "database", "wal", "shm", "rollback_journal",
    "schema", "credit_cards", "macro", "portfolio", "forecasts", "audit", "revision",
    "loans", "authentication", "other_runtime",
)
LIMIT = 8192


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError
    return result


def compare(raw):
    if len(raw) > LIMIT:
        raise ValueError
    record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(record, dict) or record.keys() != {"before", "after"}:
        raise ValueError
    for side in record.values():
        if not isinstance(side, dict) or side.keys() != set(GROUPS):
            raise ValueError
        for value in side.values():
            if value is not None and (not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value)):
                raise ValueError
    results = {}
    for group in GROUPS:
        before, after = record["before"][group], record["after"][group]
        if before is None or after is None:
            results[group] = "NOT VERIFIED"
        else:
            results[group] = "MATCH" if before == after else "DIFFERENCE"
    return results


def main():
    report = {"incident": "REQUIRES HUMAN VERIFICATION"}
    try:
        if sys.argv[1:] == ["--template"]:
            print(json.dumps({side: dict.fromkeys(GROUPS) for side in ("before", "after")}, indent=2))
            return 0
        if sys.argv[1:]:
            raise ValueError
        report["inventory"] = compare(sys.stdin.buffer.read(LIMIT + 1))
    except (ValueError, OSError, RecursionError):
        print(json.dumps({**report, "input": "FAIL"}))
        return 2
    print(json.dumps(report))
    return int(any(value != "MATCH" for value in report["inventory"].values()))


if __name__ == "__main__":
    sys.exit(main())
