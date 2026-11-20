# Independent QA plan for F-001–F-004

Scope: local implementation only. Independent QA owner: `/root/independent_qa`.
Requirements: `BACKLOG.md` as read on 20/11/2026. Synthetic fixtures only;
normal pytest isolation must run before application imports.

Final resumed QA owner: `/root/qa_resume`. Independent acceptance passed on
20/11/2026; see `review.md`, `tested-state.json`, the retained 240-case outputs,
actual browser/API parity and registered-derivative recovery evidence. No
application source fixes or deployment actions were performed by QA.

## Acceptance matrix

| Requirement | Independent oracle and checks |
| --- | --- |
| F-001 optional notes | Cash reconciliation with omitted, empty and multiline notes preserves its independently calculated signed adjustment. Reload the store, edit and clear the note, then reconcile account cash and transaction amount/date/identity against the original. |
| F-001 permissions and safety | Read-only users can read history but cannot reconcile or edit notes; anonymous/incorrect-owner attempts are rejected consistently with existing account editing. Text is rendered safely, line breaks survive, account identity/date/change are visible, and local changes never write to external import sources. |
| F-002 inclusive dates | Independently defined dated total/cash observations at both boundaries remain visible. Account and currency filters apply before the same range intersects every series. Reverse ranges reject clearly; clearing restores the original full series; empty ranges have localized no-data copy; raw persisted history is unchanged. |
| F-003 meaningful ratings | Cross product of missing/unknown/known outlook and watch for all three agencies and both locales. Known one/both values remain; unknown values, dangling separators and empty secondary rows disappear; primary rating/unavailable state and evidence dates remain. |
| F-004 measure separation | Company financial/business evidence, security instrument/exposure risks, account/portfolio joint loss, hypothetical stress and empirical historical measures remain separately identified. No unsupported comprehensive score, loss ceiling or calibrated probability is invented. |
| F-004 exposure and pooling | Signed economic positions and actual FX determine money P&L, using positive net equity for uncapped percentages. Same-issuer lots pool, different symbols alone do not prove diversification, supported fund look-through overlaps pool, and all accounts use the same scenario before total worst-loss selection. |
| F-004 funding | Negative cash remains visible in each account despite positive cash elsewhere. Confirmation/timing, currency, interest, repayment, eligible collateral, margin calls and liquidation are evidence-based or explicitly unknown. No fixed debt penalty or invented margin rule. |
| F-004 instruments | Concentrated equity near-total loss, long options, short options, vertical/protective hedges and futures use actual contractual direction/multiplier/payoffs. Premium, marked value, posted margin and notional retain separate meanings. Losses beyond equity remain uncapped where contractually possible. |
| F-004 historical evidence | Dated observations, horizon, window, empirical frequency/count, threshold, terminal-versus-path semantics, confidence/coverage and uncertainty are explicit. Missing/stale/unsupported inputs are unavailable, never zero or a preset score. Historical frequency is not a calibrated forecast probability. |
| F-004 simulations | Baseline and projected total/account/security assessments use the live model with frozen dates/versions. Trades conserve equity before declared fees and preserve source state. Earlier saved simulations keep their original model meaning. |
| F-004 case minimum | At least 200 distinct purposeful economic cases retain raw inputs, independent arithmetic/relationship oracles, actual baseline/projected total/account/security outputs where applicable, units, model/cutoff/assumptions and individual verdict explanations. Random/repeated inputs and a test count alone cannot satisfy this requirement. |
| Cross-feature UI/help | Both locales, desktop/mobile, keyboard/focus, labels, stable numerical field widths, nonblocking loading/retry, useful empty/partial/error states, dd/mm/yyyy dates and affected Help match actual behavior. |

## Gate and evidence rules

Initial phase: requirements-derived plan. App fixes remain with development/UX;
financial methodology remains with finance. The financial contract and public
interfaces must be declared before binding executable assertions to them.

Test evidence must identify the actual tested working-tree state. Browser
fixtures are isolated renders, not authenticated runtime journeys. Final local
sign-off requires all acceptance criteria and required checks to pass; required
unavailable checks and unresolved material defects retain `🛑 Blocked` status.
No deployment is authorized by this plan or by a QA verdict.
