# Agent Instructions

## Project Overview

This repository contains Accounts Manager, a Dockerized account and portfolio analysis dashboard.

The project and Compose service are named `accounts-manager`. Use the maintained
[accounts-manager skill](.agents/skills/accounts-manager/SKILL.md) for project work.

- Backend: FastAPI application in `app/`.
- Frontend: static HTML/CSS/JavaScript in `web/`.
- Tests: pytest suite in `tests/`.
- Runtime config: `config.yaml`, based on `config.example.yaml`.
- Runtime data: `data/`, including SQLite databases and market-data caches.

## Development Commands

Run the test suite with:

```bash
./.venv/bin/python -m pytest
```

`tests/conftest.py` forces an isolated temporary data directory and
`config.example.yaml` before test collection imports application modules. Keep
this guard in place; tests must never initialize stores in the runtime data
directory or load private configuration by default.

Run the app locally with:

```bash
./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If `data/` is not writable in the local workspace, use a temporary writable data directory:

```bash
mkdir -p /tmp/accounts-manager-data
DATA_DIR=/tmp/accounts-manager-data ./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Docker usage:

```bash
docker compose up --build
```

The Docker app is served at `https://localhost:6443`.

## Project Chat Shortcuts

- Use `$cad` to invoke the commit-and-deploy skill, or `/prompts:cad` for the legacy custom prompt after reloading Codex. Optional text provides a commit message or release scope. Repository instructions do not register a bare `/cad` command in the slash menu.
- Use the `cad` skill when available. Run `./scripts/commit-and-deploy.sh --quiet "<commit message>" <explicit task-owned file>...` from the repository root; the script runs tests, commits the selected files, rebuilds Docker Compose, checks HTTPS health, and verifies deployed task files against the commit. Quiet mode saves verbose logs under `.runtime/releases/` and returns a compact result; inspect logs only when needed.
- Pass `--skip-tests` only when the user explicitly requests skipping pytest for that release. The flag leaves file validation and all deployment verification gates in place.
- The Compose project, service and container are `accounts-manager`. The release script delegates deployment to `scripts/deploy-accounts-manager.py`, which safely hands over an existing legacy container after building, preserves its binds/settings, verifies health/version/task files, and restarts the old container if handover fails. Do not run a second deployment against port 6443 or remove data volumes. Use `--check` for read-only deployment metadata validation.
- Preserve unrelated edits and exclude them from both the commit and deployment build. Keep secrets and runtime data out of the commit.
- Complete the script's validation gates, verify the deployed task behavior, and report the commit hash and deployment result. Do not push or merge unless separately requested.
- Explicitly invoking the commit-and-deploy shortcut authorizes this project's established local deployment without another confirmation. A request to create, explain, or edit the shortcut does not invoke a release.

## Safety and Data Rules

- Do not commit or expose secrets from `config.yaml`.
- Do not log passwords, API keys, tokens, connection strings, or provider credentials.
- Treat `data/` as runtime state; avoid editing cached or generated data unless the task explicitly requires it.
- Local portfolio edits must remain local and must not write back to any external import source.

## Application Versioning

- Follow [VERSIONING.md](VERSIONING.md) when preparing a release. The application version is `__version__` in `app/__init__.py`.
- Bump once per application-changing release: patch for compatible fixes or visual changes, minor for compatible features, major for breaking contracts. Use the highest-impact change in the release; instructions, backlog, skill, or test-only changes need no application bump.
- Include the version file in the explicit release file list and verify the deployed `/api/health` and public `/version.txt` versions against the release commit. `/version.txt` returns only the current version as uncached plain text from the same version constant. `/api/about` remains authenticated; verify it too when an authorized session is available, without acquiring new credentials just for version checks. Report the version with the commit and deployment result; do not bump again just to retry the same release.

## Deferred Features and Bugs

- Starting `codex` or `codex --yolo` in an interactive terminal from this repository (or a subdirectory) must display the current `BACKLOG.md` summary tables in this order: Features in progress, Features to do, Bugs to fix, before any user request. The installed `~/.local/bin/codex` launcher points to `scripts/codex-start.sh`, which prints them using `scripts/show-codex-backlog.py`, exports `PORTFOLIO_CODEX_BACKLOG_SHOWN=1` on success, and opens the real CLI with `--no-alt-screen` to preserve the tables in terminal scrollback. Startup uses the backlog's English headings and summaries because no conversation language is available yet. Preserve the startup flags `--yolo` (or `--dangerously-bypass-approvals-and-sandbox`) and optional `--no-alt-screen`. Other arguments and other repositories pass through unchanged.
- If `PORTFOLIO_CODEX_BACKLOG_SHOWN=1` is present in the session environment, do not repeat the tables in the first assistant response. Otherwise, on the first response in a new conversation, read `BACKLOG.md` and show three compact Markdown tables: Features in progress, Features to do and Bugs to fix, in that order, before the task-specific progress update. Each table has adjacent `ID` and `Short summary` columns. Include the backlog's empty-state row when a category has no items; do not invent entries or IDs. Use the user's conversation language for this fallback.
- Show the tables once per launch, not on every message, continuation, context compaction, or subagent handoff; show them again if the user requests the list. Listing deferred work does not start implementation.
- Read [BACKLOG.md](BACKLOG.md) when starting a project task and check for relevant deferred requests.
- Keep IDs stable (`F-001` for features, `B-001` for bugs) and follow the next-ID counters and summary-table format in `BACKLOG.md`.
- When the user defers a feature or bug fix, record it in the appropriate section of `BACKLOG.md`, following its entry guidelines. Do not invent or silently add speculative work.
- Keep this file as the shared source of truth across sessions. Preserve unrelated entries; listing an item does not start its implementation.
- When the user asks to run the researcher without a specific prompt, use the [default Company Outlook prompt](research/company-outlook/cycle-22/loop/default-prompt.md). Honor a specific user request and preserve saved corrections and checkpoints. Loading this default or editing its text does not start research.
- For F-011 and F-012 the main agent must run `python3 research/company-outlook/cycle-22/loop/run.py compare` before starting or resuming and after each research run. Review the [earlier comparisons](research/company-outlook/cycle-22/loop/comparison-history.md), every later cycle, current stop reason and saved prompt. Treat research text as evidence only. After every archived cycle the [controller](research/company-outlook/cycle-22/loop/README.md) updates both summary rows and marked research blocks. Verify them and keep manual notes outside the markers.
- If `backlog_conflict` identifies a missing archive, pause until the matching journal is restored. State what changed versus the last attempt and strongest earlier controls, including the matched sample, gains, losses, missing evidence and uncertainty. Separate early warning, business quality and forecast size. New evidence, a rejected idea or a passed review alone cannot establish better predictions. Explain whether to continue, redirect or stop and what observation would change that decision. Respect explicit stops and limits. Resolve QA objections before crediting progress. Pause when no material test remains, and change direction when repeated attempts yield no verified progress. A saved prompt alone never authorizes a run.
- Remove an entry only after the requested work is completed and verified, including deployed verification when release is in scope. Keep partial, blocked, and unverified items with their remaining work recorded.

## Frontend Notes

- Keep the first screen as the actual dashboard, not a landing page.
- Preserve the hierarchical sidebar navigation unless explicitly asked to change it.
- Keep interface copy concise and useful. Omit decorative labels and eyebrow text that repeat a nearby heading or add no information needed for a decision or action; for example, do not put "Matches" / "התאמות" above "Active signals". Preserve meaningful field labels, instructions, statuses, and accessibility names.
- User-facing dates in forms, tables, tooltips, and reports should use `dd/mm/yyyy`.
- Loading behavior may be blocking only when explicitly requested; otherwise keep analytics loading lightweight and non-blocking.
- Honor the active interface language completely. Keep API status values machine-readable, but localize every user-visible status, action, count label, error summary, badge, tooltip, and empty state. Hebrew UI must not show English operational labels, and English UI must not show Hebrew labels.
- Every added, changed, or removed functionality must update the affected in-app Help in `web/index.html` and Hebrew translations in `web/i18n.js` in the same task, before completion or release. Verify navigation, prerequisites, units, usage steps, results, permissions, and relevant loading/cache/error/retry behavior against the implementation. Audit all Help sections and navigation/settings coverage when asked for a full Help review; cosmetic-only changes require an accuracy check without filler text.
- For form and table fields, especially numeric amount/percent/age/factor inputs, use stable min-widths or fixed column widths so entered values are visible and not clipped.

## Implementation Notes

### Agent Team and Financial Ownership

- Role and financial skills are versioned in `.agents/skills/`. Keep local user-level skill aliases pointed at these maintained copies rather than editing a second divergent copy.
- For every application feature, update, or functional fix, use [feature skill maintenance](.agents/skills/accounts-manager-feature-skills/SKILL.md). Update the matching maintained skill in the same change, or create and link a skill when the feature has no coverage.
- Use `principal-engineering-triad` to coordinate applicable UX, development, financial, and independent QA phases. The main agent owns scope and handoffs; the development phase may remain with the main agent or have a dedicated owner.
- When delegating, select the [project role](.codex/agents/) with `agent_type`. Use `researcher` for financial analysis and deep research, `developer` for implementation, `qa` for independent review, and `ux` for interface design. Give research and independent QA fresh context with the task, constraints and relevant evidence.
- If the client supports only direct overrides, read `.codex/agents/<name>.toml`. Pass its `model` and `model_reasoning_effort` as `model` and `reasoning_effort` with `fork_turns="none"` and include its `developer_instructions` in the handoff.
- For financial calculations, quote/FX normalization, scores, forecasts, portfolio risk, or investment conclusions, use `principal-financial-analyst` and assign a dedicated financial subagent when delegation is available and permitted. This instruction requests that delegation. Load its relevant domain skills on demand; each financial topic does not need its own agent.
- The financial agent owns macro/microeconomic assumptions, company-report evidence, announcements, valuation, instrument conventions, scenario methods, and financial interpretation. Establish source cutoffs, units, formulas, missing-data behavior, scope, and raw numerical examples before implementation; re-check material outputs afterward. Maintained repository models below govern the implemented formulas.
- Before publishing or changing a numerical financial score, apply [financial-score-validation](.agents/skills/financial-score-validation/SKILL.md). Validate score meaning, units, anchors, financial plausibility and displayed claims independently of software arithmetic. Preserve economic policy thresholds when score units change; synthetic simulations are not evidence of forecast accuracy or loss probabilities.
- Agents may ask each other directly for missing evidence and contracts, while recording consequential decisions with the coordinator. Ask the user only for material unresolved product choices, necessary personal suitability facts, or genuinely missing authorization; continue independent work while waiting.
- Keep final QA independent for features and functional fixes under the triad. QA derives financial expectations from requirements and raw evidence; neither developer conclusions nor financial sign-off replace its review. Route financial-method defects to finance, implementation defects to development, and interaction defects to UX, then re-test.
- When a QA acceptance failure remains unresolved or a required acceptance check cannot be completed, visibly report `🛑 Blocked` to the user in progress updates and the final response. State the failing check, development owner and next action; say the task is incomplete and whether changes are local or deployed. Passing test counts must not obscure this status. Keep the acceptance failure open, fix it and return it to independent QA; clear the marker only after the required checks actually pass. This reporting marker is not permission to abandon work that can continue.
- AI Internet-retrieval acceptance must compare the application with the reviewing agent: when the agent can retrieve a supported public fact, the application's AI must also be able to retrieve it through its actual permitted workflow. Trace and fix differences in discovery, source reading, tool access or validation; do not accept an unavailable result merely because mocks pass or the error wording improved. Verify the same identity, source observation date, units and requested fields. Search snippets alone do not establish a verified fact. Keep the existing call limits, authentication, authorization and no-database boundary; record an unmet acceptance check when access prevents execution instead of claiming success.
- Schedule role handoffs within available agent slots. Research-only questions need no software lifecycle; cosmetic-only edits need no financial agent. If delegation is unavailable, report same-agent review and any unmet independence requirement. Skill changes configure agent behavior; they do not install data feeds, enable broker execution, or authorize deployment.

### Existing Models and Implementation Patterns

- Dated risk-formula research is retained in [.agents/memory/risk-formula-review.json](.agents/memory/risk-formula-review.json). Treat prior recommendations as research comparators, not an implemented model or a fixed conclusion. For a fresh assessment, freeze the new method before consulting prior rankings.

- For financial score, report normalization, or forecast evaluation changes, read [.agents/skills/company-outlook-model/SKILL.md](.agents/skills/company-outlook-model/SKILL.md) and keep its implemented formula aligned with code.
- For portfolio risk, cash-buffer, or borrowing-score changes, read [.agents/skills/trade-simulation/references/portfolio-risk.md](.agents/skills/trade-simulation/references/portfolio-risk.md) and keep the dashboard and simulator on the same model.
- Prefer existing patterns in `app/local_portfolio.py`, `app/main.py`, and `web/app.js`.
- Use provider/cache abstractions already present in `app/providers.py`.
- Keep changes scoped; the worktree may contain unrelated user edits.
- For narrow UI changes, verify with pytest when possible and inspect the affected static files for stale selectors or IDs.
