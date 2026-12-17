"""One explicit, reviewed campaign boundary at a time. No automatic restart."""
from pathlib import Path
from hashlib import sha256

from agents import Problem

ROOT = Path(__file__).resolve().parent / "campaign"
LEDGER = ROOT.parents[1] / "ledger.csv"
BASE = "ac9a64393ecbd3b036907da3306a84b9f12d6936233469f7dc468305ca3e2d9a"
LEDGER_SHA = "35ba5e44b279fef97aeeed047bb00d4932bdb92794c061cfd72a1f7999bf6dba"


def protocol(cycle):
    expected = (ROOT / f"{cycle}.sha256").read_text().splitlines()
    texts = []
    for name in (f"{cycle}.md", "scope.md"):
        data = (ROOT / name).read_bytes()
        if f"{sha256(data).hexdigest()}  campaign/{name}" not in expected:
            raise Problem("integrity")
        texts.append(data.decode())
    return texts[1] + "\n" + texts[0]


def supplement(cycle):
    name = f"{cycle}-data.md"
    path = ROOT / name
    manifest = path.with_suffix(".sha256")
    if not path.is_file() or not manifest.is_file():
        raise Problem("campaign_evidence")
    data = path.read_bytes()
    if manifest.read_text().strip() != f"{sha256(data).hexdigest()}  campaign/{name}":
        raise Problem("integrity")
    return "\n" + data.decode()


def prepare(state, cycle):
    if type(cycle) is not int or cycle not in (28, 29, 30) or cycle != state["cycle"]:
        raise Problem("invalid_state")
    history = state["history"]
    if (state["status"] != "paused" or state["active"] or state["stop_requested"]
            or state.get("backlog_pending") or state["steering"]
            or [h["cycle"] for h in history] != list(range(23, cycle))
            or history[4]["archive_sha256"] != BASE):
        raise Problem("invalid_state")
    if cycle > 28 and not renewed(state):
        last = history[-1]
        if (state["reason"] != "cycle_limit" or last["status"] != "passed"
                or last.get("campaign") != "28-30" or last["director"]["action"]
                not in ("continue", "redirect", "abandon")):
            raise Problem("campaign_paused")
    if (state["settings"]["model"], state["settings"]["effort"]) != ("gpt-6.3-astra", "max"):
        raise Problem("invalid_settings")
    if sha256(LEDGER.read_bytes()).hexdigest() != LEDGER_SHA:
        raise Problem("integrity")
    if renewed(state):
        return preflight(state, cycle)
    return protocol(cycle) + (supplement(cycle) if cycle > 28 else ""), None


RENEWAL = "29-30"
ANCHOR = "5f20d327744714121f5ae25bc3f0ab57792a18f708b5e1c9725d9874e53ca207"
GATES = {30: "cd528f3b8e59451be53fc1d1f8478ae2eef6d67f32f9fa0f30bbe484227cb483",
         29: "b642880974f783c85e5f3fee9c5bf738db9123086cac767890296c3c8244b333"}


def renewed(state):
    history = state["history"]
    return len(history) >= 6 and history[5]["archive_sha256"] == ANCHOR


def budget(state, result=None):
    """Derived from archived attempts. Retries never consume or restore a slot."""
    previous = state["history"][6:]
    progress = [h["progress"] for h in previous]
    if result is not None:
        progress.append(result["progress"])
    stalled = 0
    for gain in progress:
        stalled = 0 if gain else stalled + 1
    return dict(limit=2, used=len(progress), remaining=2-len(progress),
                stagnation=stalled, opening_stagnation=6)


def preflight(state, cycle):
    import json
    last = state["history"][-1]
    opening = cycle == 29
    if (state["reason"] != ("stagnation" if opening else "cycle_limit")
            or last["reason"] != state["reason"] or last["status"] != "passed"
            or last.get("campaign") != ("28-30" if opening else RENEWAL)
            or last["director"]["action"] not in ("continue", "redirect", "abandon")
            or (opening and state["stagnation"] != 6)
            or (not opening and last.get("budget") != budget(state))):
        raise Problem("campaign_paused")
    folder = ROOT / "renewal"
    path = folder / f"{cycle}-gate.json"
    if cycle not in GATES or not path.is_file():
        raise Problem("campaign_evidence")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != GATES[cycle]:
        raise Problem("integrity")
    gate = json.loads(raw)
    question = folder / "29.md" if opening else ROOT / "30.md"
    prompt = "\n".join(p.read_text() for p in
                       (folder / "scope.md", question, folder / f"{cycle}-support.txt"))
    if (gate["cycle"] != cycle or gate["previous"] != last["archive_sha256"]
            or gate["protocol_sha256"] != sha256(prompt.encode()).hexdigest()
            or (gate["model"], gate["effort"], gate["web"]) != ("gpt-6.3-astra","high",0)
            or gate["decision"]["action"] != ("audit" if opening else "test")):
        raise Problem("campaign_paused")
    if opening:
        # No predictive comparisons. The archive schema still requires a gap row.
        prompt = prompt.replace("comparisons=[]", "one unavailable B comparison row with matched='0'")
    else:
        prompt += supplement(cycle)
    return prompt, gate
