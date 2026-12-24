"""Checkpointed local F-014 experiment. Only explicit advisory reviews use Codex."""

import io
import json
import platform
import re
import shlex
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import director
from journal import (
    ACTIVE,
    DEFAULT,
    EXPECTED,
    HOME,
    ROOT,
    SOURCE,
    Problem,
    checkpoint,
    digest,
    encoded,
    inventory,
    now,
    write,
)


def fingerprint(source):
    if not source.is_file():
        raise Problem("missing_data")
    if digest(source) != EXPECTED:
        raise Problem("input_changed")
    paths = [
        HOME / f
        for f in (
            "engine.py",
            "reference.csv",
            "director.py",
            "audit.py",
            "workflow.py",
            "journal.py",
            "run.py",
        )
    ]
    paths += [director.AGENT_SOURCE, *sorted((ROOT / "app").glob("technical_*.py"))]
    return {
        "csv_sha256": EXPECTED,
        "python": platform.python_version(),
        "code": {str(p.relative_to(ROOT)): digest(p) for p in paths},
        "packages": {
            k: version(k) for k in ("numpy", "scipy", "scikit-learn", "holidays", "threadpoolctl", "joblib")
        },
    }


def reproduction_command(j, number):
    args = ["./.venv/bin/python", "research/technical-analysis/run.py"]
    if j.path != DEFAULT.resolve():
        args.extend(["--state-dir", str(j.path)])
    if j.source != SOURCE.resolve():
        args.extend(["--csv", str(j.source)])
    return shlex.join([*args, "reproduce", str(number)])


def report(result):
    def score(v):
        return "—" if v is None else f"{v:.6f}"

    lines = [
        f"# F-014 cycle {result['cycle']} · {result['model']}",
        "",
        f"Audit **{result['audit']}**. Director **{result['action']}** ({result['reason']}).",
        "",
        "Previously examined development data. No live validation or model promotion.",
        "",
        "## Five-session upper alerts",
        "",
        (
            "Brier loss is better when lower. Positive differences favor the candidate. "
            "Intervals resample confirmation quarters together across stocks."
        ),
        "",
    ]
    for mode in ("standard", "guarded"):
        r = director.primary(result["metrics"], mode)
        lines += [
            f"### {mode.title()}",
            "",
            (
                f"{r['matched_gains']} gains in {r['matched']} matched alerts from {r['eligible']} eligible. "
                f"Candidate loss {score(r['v2_brier'])}, calibration error {score(r['v2_ece'])}, "
                f"bias {score(r['v2_bias'])}."
            ),
            "",
        ]
        for c, label in [("v1", "V1"), ("base", "Ticker frequency"), ("origin_model", "Origin only")]:
            k = "gain_vs_" + c
            lines.append(
                f"- {label} loss {score(r[c + '_brier'])}, difference {score(r[k])} "
                f"[{score(r[k + '_lo'])}, {score(r[k + '_hi'])}]"
            )
        lines.append("")
    p = result["prior"]
    if p:
        lines += [
            (
                f"Best prior cycle {p['cycle']} on {p['n']} standard cases, difference "
                f"{score(p['gain'])} [{score(p['lo'])}, {score(p['hi'])}]."
            ),
            "",
        ]
    lines += [
        (
            "A constant 50% probability has loss 0.25. Pooling across stocks can improve noisy ticker "
            "estimates. Only the origin comparison tests the extra value of waiting for confirmation."
        ),
        (
            "The intervals condition on fitted predictions and omit model selection uncertainty. "
            "Corporate actions and dated membership are unavailable."
        ),
        "",
        "## All comparisons",
        "",
        "| Grid | Side | Sessions | Matched | V1 | Ticker | Origin | Candidate | Support |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in result["metrics"]:
        row = [r["run"], r["side"], str(r["sessions"]), str(r["matched"])]
        row.extend(score(r[k + "_brier"]) for k in ("v1", "base", "origin_model", "v2"))
        row.append("adequate" if r["supported"] else "insufficient")
        lines.append("| " + " | ".join(row) + " |")
    return (
        "\n".join(lines)
        + "\n\nReproduce from the repository root with the same campaign directory.\n\n"
        + "`"
        + result["command"]
        + "`\n"
    ).encode()


def load(folder, name):
    return json.loads((folder / name).read_bytes())


def run_cycle(j, state, fd):
    import audit
    import engine

    number = state["active_cycle"]
    previous = state["cycles"]
    identity = fingerprint(j.source)
    with j.locked() as s:
        if s["fingerprint"] is None:
            s["fingerprint"] = identity
            write(j.file, encoded(s))
        elif s["fingerprint"] != identity:
            raise Problem("input_changed")
    prior_files = []
    for old in previous:
        with ZipFile(io.BytesIO(j.archive(old["cycle"], old))) as z:
            prior_files.append((old["cycle"], z.read("model/predictions.csv")))
    folder = j.path / f"cycle-{number}"
    folder.mkdir(exist_ok=True, mode=0o700)
    if folder.is_symlink() or any(p.is_symlink() for p in folder.rglob("*")):
        raise Problem("integrity")

    def stage(name):
        with j.locked() as s:
            if s["state"] not in ACTIVE or s["active_cycle"] != number:
                raise Problem("invalid_state")
            s["stage"] = name
            write(j.file, encoded(s))

    def review(role, data):
        if not state["codex"]:
            return {}
        try:
            return director.advise(role, data, fd)
        except (director.transport.Problem, ValueError, OSError):
            raise Problem("codex_error") from None

    stage("research")
    plan = engine.protocol(number)
    history = [
        {
            "cycle": r["cycle"],
            "model": r["model"],
            "reason": r["reason"],
            "primary": director.primary(r["metrics"]),
        }
        for r in previous
    ]
    brief = {"protocol": plan, "history": history, "policy": director.POLICY}

    def freeze(path):
        write(path / "proposal.json", encoded(dict(**brief, fingerprint=identity, frozen=now())))
        write(path / "review.json", encoded(review("research", brief)))

    research = checkpoint(folder, "research", freeze)
    frozen = load(research, "proposal.json")
    if frozen["fingerprint"] != identity or any(frozen[k] != v for k, v in brief.items()):
        raise Problem("integrity")
    stage("model")
    model = checkpoint(folder, "model", lambda p: engine.run(j.source, p, number))
    if load(model, "protocol.json") != plan:
        raise Problem("integrity")
    metrics = load(model, "metrics.json")
    stage("audit")

    def verify(path):
        try:
            evidence = audit.verify(j.source, model)
        except ValueError as exc:
            code = str(exc) if re.fullmatch("audit_[a-z0-9_]{1,80}", str(exc)) else "audit_error"
            evidence = {"status": "blocked", "error": code}
        write(path / "checks.json", encoded(evidence))

    evidence = load(checkpoint(folder, "audit", verify), "checks.json")
    passed = evidence["status"] == "passed"
    prior = (
        director.compare_prior((model / "predictions.csv").read_bytes(), prior_files, plan["thresholds"])
        if passed
        else None
    )
    aggregate = dict(**brief, metrics=metrics, prior=prior, audit_passed=passed)
    qa = load(
        checkpoint(
            folder,
            "qa",
            lambda p: write(p / "review.json", encoded(review("qa", aggregate) if passed else {})),
        ),
        "review.json",
    )
    passed = passed and not qa.get("veto")
    stage("director")

    def decide(path):
        advice = review("director", aggregate) if passed else {}
        decision = director.decide(
            metrics,
            prior,
            plan["thresholds"],
            state["stagnation"],
            number,
            qa_ok=passed,
            veto=advice.get("veto", False),
        )
        notes = {
            k: r["note"]
            for k, r in (("research", load(research, "review.json")), ("qa", qa), ("director", advice))
            if r
        }
        summary = dict(
            **decision,
            cycle=number,
            model=plan["model"],
            completed=now(),
            metrics=metrics,
            audit="passed" if passed else "blocked",
            prior=prior,
            notes=notes,
            command=reproduction_command(j, number),
        )
        write(path / "review.json", encoded(advice))
        write(path / "summary.json", encoded(summary))
        write(path / "report.md", report(summary))

    summary = load(checkpoint(folder, "decision", decide), "summary.json")
    stage("archive")
    if fingerprint(j.source) != identity:
        raise Problem("input_changed")
    with j.locked() as s:
        j.publish(s, folder, summary)


def work(j, fd):
    while True:
        with j.locked() as state:
            if state["state"] not in ACTIVE:
                return
        try:
            run_cycle(j, state, fd)
        except Exception as exc:  # noqa: BLE001 - preserve a resumable journal on worker failure
            with j.locked() as s:
                reason = (
                    str(exc)
                    if isinstance(exc, Problem)
                    else {"model": "model_error", "audit": "audit_error", "archive": "integrity"}.get(
                        s["stage"], "internal"
                    )
                )
                s.update(state="failed", reason=reason)
                j.save(s)
            return


def reproduce(j, number):
    import audit
    import engine

    with j.locked() as state:
        if fingerprint(j.source) != state["fingerprint"]:
            raise Problem("input_changed")
    with ZipFile(io.BytesIO(j.archive(number))) as archive, TemporaryDirectory() as d:
        folder = Path(d)
        engine.run(j.source, folder, number)
        evidence = audit.verify(j.source, folder)
        expected = json.loads(archive.read("model/seal.json"))
        if inventory(folder) != expected or evidence != json.loads(archive.read("audit/checks.json")):
            raise Problem("integrity")
    return {"cycle": number, "reproduced": True, "files": len(expected), "audit": evidence["status"]}
