"""Inventory the complete previous research record and read decisions, protocols and exceptions."""

import re

from files13 import ROOT, D, save, sha


def run():
    pinned = {}
    for line in (D / "prior.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        raw = (ROOT / name).read_bytes()
        if digest != sha(raw):
            raise ValueError(name)
        pinned[name] = digest
    out = []
    for name, h in sorted(pinned.items()):
        if not name.endswith(".md"):
            continue
        s = (ROOT / name).read_text()
        passages = [" ".join(p.split()) for p in s.split("\n\n") if p.strip()]
        keys = dict(
            decision=r"decision|reject|continue|retain|do not|recommend|failed|keep",
            limits=r"leak|prior exposure|selection bias|limitations?|control|miss|reversal|ungraded|caution|uncertain",
            register=r"forecast|frozen|cutoff|prospective|window|UTC",
        )
        findings = {
            t: " / ".join(p[:300] for p in passages if re.search(expr, p, re.I))[:1000]
            for t, expr in keys.items()
        }
        out.append(dict(path=name, sha256=h, words=len(s.split()), **findings))
    assert len(out) == 148 and len(pinned) == 1733
    save("reading.csv", out)
    print("Earlier documents", len(out), "words", sum(r["words"] for r in out))


if __name__ == "__main__":
    run()
