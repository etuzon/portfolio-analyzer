"""Record the decision protocol and executable inputs before historical scoring."""
from panel import seal, receipt, verify

if not __debug__:
    raise RuntimeError("Enable Python assertions to run the study")
files = ["protocol.md", "conditions.csv", "sources.py", "panel.py", "calls.py", "study.py",
         "freeze.py", "controls.sha256", "finance/diagnostic.sha256", "events/protocol.sha256"]
files += ["../cycle-2/" + f for f in (
    "collect.py", "roster.py", "excluded-ciks.txt", "early-attempts.csv", "final-attempts.csv",
    "forward-attempts.csv", "forward.sha256", "forward-record.json", "forward-initial-check.csv",
    "labor.csv", "evidence.py", "engine.py", "forecast.py", "evaluate.py", "metrics.py")]
files += ["../../../app/" + f for f in ("main.py", "providers.py", "outlook_scoring.py", "local_portfolio.py")]
seal("protocol.sha256", files)
print("Protocol", receipt("method.utc", "protocol.sha256"))
