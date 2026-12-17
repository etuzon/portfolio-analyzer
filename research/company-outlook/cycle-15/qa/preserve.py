"""Check the original files and pending rosters. No application import or status queries."""

import csv
import re
import subprocess
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from math import sqrt
from pathlib import Path
from zipfile import ZipFile

assert __debug__, "Checks require Python without optimization"
QA = Path(__file__).resolve().parent
C = QA.parent
P = C.parent
ROOT = P.parents[1]


def rows(f):
    with (C / f).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def digest(data):
    return sha256(data).hexdigest()


def check_manifest(path):
    seen = set()
    for line in path.read_text().splitlines():
        checksum, name = line.split("  ", 1)
        f = (path.parent / name).resolve()
        assert f.is_relative_to(P) and f not in seen and digest(f.read_bytes()) == checksum, name
        seen.add(f)
    return len(seen)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


SKILL = "buffett-davidi-analysis"
ROUTERS = (
    "accounts-manager",
    "principal-financial-analyst",
    "company-report-industry-outlook",
    "business-economics-and-competition",
)
ROUTING = {f".agents/skills/{s}/SKILL.md" for s in ROUTERS}


def fingerprint(*folders):
    files = sorted(git("ls-files", "-co", "--exclude-standard", "-z", "--", *folders).split(b"\0"))
    index = []
    for rel in files:
        if not rel:
            continue
        f = ROOT / rel.decode()
        if f.is_symlink():
            assert rel == b".agents/skills/portfolio-analyzer" and f.readlink() == Path(
                "accounts-manager"
            )
            continue
        if rel.decode().startswith(".agents/skills/" + SKILL + "/"):
            continue
        original = (
            git("show", "HEAD:" + rel.decode()) if rel.decode() in ROUTING else f.read_bytes()
        )
        index.append(digest(original).encode() + b"  " + rel + b"\n")
    return len(index), digest(b"".join(index))


def skill_ready():
    from difflib import unified_diff

    home = Path.home() / ".codex/skills"
    skill = ROOT / ".agents/skills" / SKILL
    assert (home / SKILL).is_symlink() and (home / SKILL).resolve(strict=True) == skill
    for directory in ROUTERS:
        source = ROOT / ".agents/skills" / directory
        assert (home / directory).resolve(strict=True) == source
        f = source / "SKILL.md"
        relative = str(f.relative_to(ROOT))
        diffs = list(
            unified_diff(
                git("show", "HEAD:" + relative).decode().splitlines(),
                f.read_text().splitlines(),
                n=0,
            )
        )[2:]
        assert any("(../" + SKILL + "/SKILL.md)" in line for line in diffs), (relative, diffs)
        assert not any(line.startswith("-") for line in diffs), (relative, diffs)
        assert (source / ("../" + SKILL + "/SKILL.md")).resolve(strict=True) == skill / "SKILL.md"
    validator = home / ".system/skill-creator/scripts/quick_validate.py"
    validation = subprocess.run(
        [sys.executable, "-B", str(validator), str(home / SKILL)],
        cwd=Path("/tmp"),
        check=True,
        capture_output=True,
        text=True,
    )
    print("AI skill from outside the repository:", validation.stdout.strip())
    for f in skill.rglob("*.md"):
        for ref in re.findall(r"\]\(([^)]+)\)", f.read_text()):
            if not ref.startswith(("http://", "https://", "#")):
                assert (f.parent / ref.split("#")[0]).is_file(), ref
    print("Skill links, user alias and four additive routers verified.")
    archive = ROOT / ".runtime/f011-cycle15-package" / (SKILL + ".zip")
    with ZipFile(archive) as z:
        expected = [
            (skill / name) for name in ("SKILL.md", "agents/openai.yaml", "references/israel.md")
        ]
        assert len(z.infolist()) == 3
        assert all(z.read(str(f.relative_to(skill.parent))) == f.read_bytes() for f in expected)
        assert all(item.external_attr >> 16 == 0o100644 for item in z.infolist())
        assert "$" + SKILL in expected[1].read_text()
    print("Verified three skill files in archive", digest(archive.read_bytes()))


def preserved(final):
    assert check_manifest(QA / "plan.sha256") == 3
    head, *lines = (QA / "before.txt").read_text().splitlines()
    checks = {line[66:]: line[:64] for line in lines}
    assert head == git("rev-parse", "HEAD").decode().strip()
    assert fingerprint("app", "web", "tests", "scripts", ".agents") == (688, checks["software"])
    assert fingerprint("research/company-outlook", ":!research/company-outlook/cycle-15") == (
        2090,
        checks["research"],
    )
    print(
        "Unchanged HEAD",
        head,
        "plus 684 software/test/script/skill files outside four permitted routers and 2,090 earlier research files.",
    )
    assert check_manifest(QA / "scope.sha256") == 2
    if final:
        skill_ready()
        count = 0
        for doc in C.rglob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                if not ref.startswith(("http://", "https://", "#")):
                    assert (doc.parent / ref.split("#")[0]).is_file(), (doc.name, ref)
                    count += 1
        print("Local destinations in Cycle 15 Markdown checked:", count)
    backlog = (ROOT / "BACKLOG.md").read_bytes()
    if not final:
        print(
            "Backlog at handoff"
            if digest(backlog) == checks["BACKLOG.md"]
            else "Backlog update detected, use --final."
        )
        return
    lines = backlog.splitlines(keepends=True)
    assert digest(b"".join(lines[:9])) == checks["lines_1_9"]
    assert lines[9].startswith(b"| F-011 |") and lines[10].startswith(b"| F-012 |")
    assert digest(b"".join(lines[11:16])) == checks["lines_12_16"]
    history = [
        i for i, line in enumerate(lines) if line.startswith("**Cycle 14 · 14/12/2026".encode())
    ]
    assert len(history) == 2
    a, b = history
    assert digest(b"".join(lines[a : a + 310])) == checks["lines_36_345"]
    assert digest(b"".join(lines[b:])) == checks["lines_360_602"]
    links = set()
    for block in [lines[16:a], lines[a + 310 : b]]:
        s = b"".join(block).decode()
        assert "Cycle 15" in s and "cycle-15/" in s and not re.search("^##", s, flags=re.MULTILINE)
        for link in re.findall(r"\]\((research/company-outlook/[^)]+)\)", s):
            assert (ROOT / link.split("#")[0]).is_file(), link
            links.add(link)
    print(
        "Backlog edits confined to the two summaries and two Cycle 15 handoffs.",
        len(links),
        "distinct local file links present.",
    )


def pending():
    masks = [
        P / "cycle-12/forward" / (k + ".sha256")
        for k in ("design", "membership", "registration", "followup")
    ]
    masks += [P / "cycle-13" / (k + ".sha256") for k in ("forward", "handoff")]
    print(
        "Original hashes checked across six protocol and registration lists:",
        sum(map(check_manifest, masks)),
    )
    prior = rows(P / "cycle-12/prior_calls.csv")
    counts = {
        "annual-original": 95,
        "annual-screened": 50,
        "guidance-software": 3,
        "guidance-holiday": 3,
        "q1-original": 29,
        "q1-screened": 31,
        "forward": 11,
        "forwardMix": 4,
        "forwardExt": 62,
        "Q1_US": 27,
        "Q1_mixed": 5,
        "q2-original": 29,
        "q2-screened": 31,
        "Q2_US": 26,
        "Q2_mixed": 3,
    }
    assert Counter(r["panel"] for r in prior) == counts
    raw = {}
    q1 = set()
    for r in prior:
        f = P / r["source"]
        assert digest(f.read_bytes()) == r["sha256"]
        if f not in raw:
            raw[f] = dict(enumerate(rows(f), 2))
        s = raw[f].pop(int(r["row"]))
        name = r["panel"].lower()
        due = (
            "06/03/2028"
            if name.startswith("annual")
            else "30/04/2027"
            if name.startswith("guidance")
            else "30/09/2027"
            if name.startswith("q2")
            else "30/06/2027"
        )
        assert r["deadline"] == s.get("by", s.get("deadline", due)) == due
        if "confirm_by" in s:
            assert (s["announce_by"], s["confirm_by"]) == ("2027-03-31", "2027-04-30")
        assert r["announcement"] == ("31/03/2027" if due == "30/04/2027" else "")
        for k in ("cik", "peers", "alternate", "v6", "third"):
            assert r[k] == s.get(k, "")
        assert r["midpoint_m"] == s.get("raw_m", "")
        assert r["status"] == s.get("status", "pending") == "pending"
        if due == "30/06/2027":
            q1.add(r["cik"])
    assert len(raw) == 12 and not any(raw.values()) and len(prior) == 409

    current = rows(P / "cycle-12/forward/forecasts.csv")
    panel = {r["panel"]: r for r in rows(P / "cycle-12/forward/panels.csv")}
    horizons = defaultdict(set)
    by = defaultdict(list)
    for r in current:
        idx = r["panel"]
        by[idx].append(r)
        o = panel[idx]
        assert r["status"] == "pending" and r["as_of"] == "13/12/2026"
        assert len({r["cik"], *r["peers"].split()}) == 1 + len(r["peers"].split()) >= 3
        for k in ("primary", "benchmark"):
            assert o[k] == r[k + "_method"] and r[k] == r[o[k]]
        horizons[r["horizon"]].add(r["cik"])
        term, yr = r["horizon"].split("_")
        cut = {
            "Q1": ("01/04/", "30/06/"),
            "Q2": ("01/07/", "30/09/"),
            "Q3": ("01/10/", "31/12/"),
            "Q4": ("01/01/", "30/06/"),
            "FY": ("01/01/", "30/06/"),
        }[term]
        assert all(r[k] == o[k] for k in ("open", "deadline", "horizon", "cohort"))
        for k, mm in zip(("open", "deadline"), cut):
            assert r[k] == mm + str(int(yr) + int(term in ("Q4", "FY")))
    assert len(by) == len(panel) == 127 and len(current) == sum(map(len, horizons.values())) == 1702
    for id_, group in by.items():
        o = panel[id_]
        assert len(group) == int(o["calls"])
        assert sum(g["primary"] != g["benchmark"] for g in group) == int(o["changes"])
        assert sum(1 + len(g["peers"].split()) for g in group) == int(o["companies"])
    assert len(horizons["Q1_2027"]) == 72
    print(
        "409 rows across 12 original files and 15 comparisons plus 1,702 across 127 cells. All 2,111 pending as recorded."
    )
    aug = rows(P / "cycle-13/forward.csv")
    assert len(aug) == len({(r["cik"], r["horizon"], r["indicator"]) for r in aug}) == 181 * 7 * 2
    assert len({r["cik"] for r in aug}) == 181 and len({r["indicator"] for r in aug}) == 7
    for r in aug:
        if r["horizon"] == "q1":
            assert (
                r["cik"] in q1 | horizons["Q1_2027"]
                and r["open"] == "01/04/2027"
                and r["deadline"] == "30/06/2027"
            )
        else:
            assert r["horizon"] == "fy" and r["cik"] in horizons["FY_2027"]
            assert r["open"] == "01/01/2028" and r["deadline"] == "30/06/2028"
        assert bool(r["call"]) != bool(r["reason"])
    assert sum(bool(r["call"]) for r in aug) == 2176
    print(
        "Overlapping supplement, 181 names and 2,534 slots with 2,176 calls and 358 withholdings. Zero new periods."
    )
    z = 1.959963984540054

    def lower(h):
        return (h + z * z / 2 - z * sqrt(h * (1 - h / 30) + z * z / 4)) / (30 + z * z)

    assert lower(27) < 0.75 < lower(28)
    print(
        f"Wilson lower bound for 27 and 28 matches of 30 respectively {lower(27):.4%} and {lower(28):.4%}."
    )


if __name__ == "__main__":
    preserved("--final" in sys.argv)
    pending()
