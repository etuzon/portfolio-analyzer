"""Join selected bilingual notes to frozen decisions. Keep every decision and source."""

import csv
from archive import HERE, check, records, save


def run():
    with (HERE / "notes.psv").open(newline="") as f:
        notes = list(csv.DictReader(f, delimiter="|"))
    notes_map = {(x["control"], x["cik"].zfill(10)): x for x in notes}
    check(len(notes) == len(notes_map), "duplicate note")
    rows = []
    for row in records(HERE / "decisions.csv"):
        n = notes_map.pop((row["control"], row["cik"]), {})
        if n:
            check(n["note_en"] and n["note_he"], n)
        rows.append(dict(row, note_en=n.get("note_en", ""), note_he=n.get("note_he", "")))
    check(not notes_map, "unlinked note")
    save("review.csv", rows)
    save("notes.csv", [r for r in rows if r["note_en"]])


if __name__ == "__main__":
    run()
