# Features in Progress, Deferred Features and Bugs

Keep requests here when the user chooses to do them later. This is the project's
shared list for future work across sessions.

## Features in progress

| ID | Short summary |
| --- | --- |
| F-006 | Verified locally; awaiting an explicit commit-and-deploy request. |

## Features

| ID | Short summary |
| --- | --- |
| — | No deferred features recorded. |

## Bugs

| ID | Short summary |
| --- | --- |
| — | No deferred bugs recorded. |

## Maintaining this list

Next feature ID: `F-007`. Next bug ID: `B-001`.

- Add an item only when the user defers it or asks to put it on this list.
- Assign the next ID from its category and advance that category's next-ID value.
  Never reuse or renumber IDs, including after completed items are removed.
- Keep separate Features in progress, Features and Bugs summary tables with adjacent `ID` and
  `Short summary` columns. Keep each summary brief and put the full requirements
  below the relevant table, under a heading containing the same ID.
- Give each item a clear title, the date added (`dd/mm/yyyy`), a short description,
  and what must be true for it to be done. For bugs, include known reproduction
  steps and expected versus actual behavior. Mark missing details as unknown.
- Replace the empty-table row when adding the first item. Keep unrelated
  items intact and update an existing item instead of creating duplicates.
- Consult relevant items when starting work. Being listed here does not start
  implementation or authorize a release.
- When pausing active work, preserve its ID and record the completed steps,
  current step, remaining checks and local/deployed state under Features in progress.
- Remove an item only after its requested work is completed and verified. If
  deployment is part of that request, verify the deployment before removal.
  Partial, blocked, or unverified work stays on the list with its remaining work.
- Remove both the summary row and its matching details when completing an item.
  Restore the empty-table row when the last item in a section is removed.

## F-006 — AI risk research repair awaiting release

Added: 22/11/2026.

Work resumed on 22/11/2026. The user's earlier stop on commit and deployment
remains in effect; keep changes local until a new explicit release request.
Previous release authorization must not restart the stopped workflow.

- Completed locally: shared bridge queue, independent batch continuation and
  resume, annual/interim/foreign-filing discovery, exact linked-exhibit binding,
  legal-name and heading handling, retained-document section access and parse
  reuse, separate descriptive company facts, honest per-field research states,
  and matching English/Hebrew interface and Help changes.
- Financial review and independent QA passed. Real authenticated model/public
  source runs attempted all 24 open stock identities within each child's
  existing eight-call ceilings. CMDB, CMRE, MNDO and BSM passed the supported-fact
  benchmarks. The corrected Cellcom identity was checked separately and retained
  an explicit source-availability limitation; complete country/FX allocations
  were not invented.
- Resolved the previously failing 240-second acceptance check: its eager-clock
  test fixture used an unset lazy start time. A controlled clock now checks
  planning delay, admission just before expiry and rejection exactly at expiry.
  Independent timer QA passed 164 tests and eight additional probes, including
  retained-window reads, lower limits and unchanged ordinary 5-call/40-second
  provider caps. No application timer change was needed in this continuation.
- User-requested continuation work implemented locally: a browser-persisted
  Live highlighting checkbox for active signals and the Alarms button, steady
  emphasis with reduced motion, keyboard/touch/wheel-scrollable run history,
  and stable reading-row anchoring during background updates. Navigation now
  groups Portfolio Data, Portfolio Analysis and Market Research, followed by
  the existing four groups. Both navigation sources and affected English/Hebrew
  Help and route descriptions are aligned. Independent UI QA's discovered
  reading-anchor failure was fixed and its regression now passes.
- Local validation complete: the clean full suite passed **5147 tests,
  1 skipped** in 721.48 seconds. Independent UI QA passed 55 focused tests,
  including 15 Chromium checks; dedicated navigation UX passed six EN/HE
  desktop, tablet and phone cases. Both locales' affected Help coverage was
  checked, including 277 translated strings.
- The preceding full run finished with **1 failed, 5146 passed, 1 skipped** in
  701.57 seconds because a heatmap Help test used the renamed Portfolio heading
  as its substring boundary. The Dashboard heatmap entry was intact. The test
  boundary was corrected to Portfolio Data; 68 related checks and 75 independent
  QA checks passed before the successful clean full run. Historical failed and
  interrupted logs remain distinct from the final passing result.
- Current step: ready locally; commit, deployment, host-bridge restart and
  deployed verification remain stopped until a new explicit release request.
- Prepared local version: 1.6.0. Changes are uncommitted; the Git index is empty.
  Last recorded production is 1.5.1 at commit `068688d`; this continuation did
  not redeploy it. The release script has not been restarted.
- Evidence: `.runtime/research-audit-20261121/repair-verification.html` and
  `/tmp/accounts-manager-root-cause-audit-20261121/qa-final-local-verdict.json`.
  Interrupted full-suite log:
  `/tmp/accounts-manager-root-cause-audit-20261121/full-local-validation.log`.
- Continuation evidence: `.runtime/research-audit-20261122/`, including final
  full-suite output and independent six-case EN/HE navigation UX screenshots
  and results, `timer-qa-verdict.json`, and `ui-qa/qa-verdict.json` with the
  independent heatmap Help re-check. Independent UI browser regressions are retained in
  `tests/test_signal_attention_frontend.py`. Browser checks use synthetic
  responses and system fallback fonts; they are not a production user journey.
- Remaining after explicit release authorization: use the maintained `cad`
  workflow with an explicit task-owned file list, restart and verify the actual
  host bridge, verify deployed source/assets and version endpoints, and retain
  the distinction between isolated authenticated behavior and a live user
  journey. A prepared installed-artifact About test uses temporary data and
  normal authentication without production credentials.

Done when local validation and the subsequently authorized deployment checks
pass. Remove this entry only after deployed verification.
