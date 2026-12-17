"""Replay independent local research checks. No application imports or live requests."""

from baseline import *
import re
import payload, capacity, challenge, verify as audit, auxiliary, stats, levels, reuse, mechanisms, eps, commercial, supplier, browser


def records():
    paths = set()
    for folder, manifests in [
        (
            C,
            "protocol calls mixes scored analysis generator checks qualityplan qualitycalls quality",
        ),
        (C / "finance", "design files"),
        (C / "earnings", "protocol inputs checksums"),
        (C / "links", "protocol inputs challenge checksums"),
    ]:
        for name in manifests.split():
            paths.update(verify(folder / (name + ".sha256")))
    print(
        "Verified locked research file fingerprints on",
        len(paths),
        "distinct paths across financial and study areas.",
    )
    if "--final" in sys.argv:
        docs = []
        for link in re.findall(r"\]\(([^ )]+)", (B / "BACKLOG.md").read_text()):
            if "cycle-14/" not in link:
                continue
            target = B / link.split("#")[0]
            assert target.exists(), target
            docs.append(target)
        assert {
            C / "README.md",
            C / "prospective.md",
            C / "report/index.html",
            Q / "README.md",
        } <= set(docs)
        print("Verified", len(docs), "Cycle 14 paths from the project backlog.")


def run():
    files()
    old_calls()
    payload.software()
    n = capacity.sec()
    count = capacity.international()
    print(
        "Optimistic ceilings if SEC and international screens do not overlap",
        [n + x for x in count],
    )
    d = audit.verify_all()
    obs = stats.settlements(d)
    stats.annual_text(obs["own", "fy"])
    stats.regression_checks(obs)
    stats.summaries(obs)
    challenge.check(d)
    auxiliary.review()
    levels.evaluate()
    reuse.run()
    mechanisms.run()
    eps.more()
    commercial.commercial()
    supplier.check()
    if "--before-html" not in sys.argv:
        payload.payload()
        browser.tests()
    records()
    files()
    print("All selected QA checks passed.")


if __name__ == "__main__":
    run()
