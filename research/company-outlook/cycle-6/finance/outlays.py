"""Inspect one additional investing-flow disclosure on the same dated accessions."""

from sys import argv

from gaps import CASH, FLOW, HERE, TAGS, collect, read, relevant, save


def run():
    key = "PaymentsToAcquireMachineryAndEquipment"
    tags = {r["accession"]: r for r in read(HERE / "tags.csv")}
    cases = [
        r
        for phase in ("early", "final")
        for r in relevant(phase)
        if r["gap"] in (CASH, "")
    ]
    if "--archives" in argv:
        TAGS["machinery"] = FLOW["machinery"] = key
        save(
            "machinery.csv",
            [
                {"accession": r["accession"], "machinery": r["machinery"]}
                for r in collect(cases)
            ],
        )
    machine = {r["accession"]: r["machinery"] for r in read(HERE / "machinery.csv")}
    summary = []
    for r in cases:
        if r["gap"]:
            r.update(tags[r["accession"]])
            r["machinery"] = machine.pop(r["accession"])
    assert not machine
    for phase in ("early", "final"):
        group = [
            r for r in cases if r["phase"] == phase and r["gap"] == CASH and r["ocf"]
        ]
        for state in ("other_only", "machine_only", "both"):
            selected = [
                r
                for r in group
                if (bool(r["other"]), bool(r["machinery"]))
                == (state != "machine_only", state != "other_only")
            ]
            summary.append(
                {
                    "phase": phase,
                    "available": state,
                    "with_ocf": len(selected),
                    "issuers": len({r["cik"] for r in selected}),
                }
            )
    save("additional-outlays.csv", summary)


if __name__ == "__main__":
    run()
