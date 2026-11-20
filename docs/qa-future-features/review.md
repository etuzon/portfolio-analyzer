# Independent QA review — F-001–F-004

Status: **Ready for local implementation acceptance.** All required independent
acceptance checks passed; no open acceptance defects remain. This is not a
deployment authorization.

QA owner `/root/qa_resume` reviewed requirements independently, maintained
separate tests and evidence, and made no application source fixes.

## Executed evidence

- `catalog.json` has 240 independently derived economic cases, 24 families of
  ten controlled changes, with raw baseline/projected inputs, purposes,
  arithmetic/relationship oracles, units, model/cutoff and assumptions.
  `FREEZE.md` documents the original freeze and fixture/schema corrections.
- `economic-results.json.gz` retains complete baseline/projected total,
  account and security outputs for every case. `economic-summary.json` is a
  readable index. The runner records exact engine/catalog SHA-256 hashes.
  All 240 passed at the last retained execution; these synthetic checks do not
  validate forecast probabilities.
- `tests/test_future_features_independent_qa.py` covers cash-note persistence,
  clearing, conflicts, idempotent replay, permissions/CSRF/wrong account,
  financial-signature stability, real app evidence routes, SEC identity
  pooling, joint losses, unknown/nonpositive equity, dated marks, option/future
  units, hedges/spreads, specialized companies, dated liquidity, economic FX
  and credit-opinion scope. It also compares actual TradeSimulator baseline,
  projected and security assessments with the live calculation wrapper.
- The final focused independent/backend/UI/simulator run passed 334 tests; the
  final additional source-gate wrapper and fresh Python context-integration
  checks also passed. The final independent module passed all 278 tests.
  The coordinator's
  broad regression run reports 4432 passing tests, with subsequent affected
  checks reported separately. `tested-state.json` identifies the local working
  tree; it is not a deployed or committed revision.
- `run_live_browser.py` executed the actual authenticated disposable localhost
  application at 1440px/390px in English/Hebrew. It used native input/mouse
  events for sign-in, cash-note edit/reload/restore and inclusive date filtering,
  reverse-range rejection and clearing. Actual API contexts remained 200 after
  notes and persisted client-state changes. It verified localized financial
  results through native hierarchical navigation, modal bounds,
  keyboard-focusable table regions, conditional option/
  future fields, integer-period validation, missing-network retry for evidence
  and funding, and invalid-date draft/focus preservation. JavaScript error
  arrays were empty. See `live-browser-results.json`, `live-context-states.json`
  and the four `live-financial-*.png` screenshots.
- `verify_live_evidence.py` independently reconciles the actual API/browser
  fixture: cash 9000 + securities 1100 = net equity 10100 ILS, company interest
  coverage 5, current ratio 2, FCF 10000, net debt 10000 and refinancing gap 0.
  `live-api-number-parity.json` retains all four journeys.

The connected Browser plugin selected Chrome but failed before every supported
navigation/CUA/DOM action with an internal timeout-options error. Its documented
troubleshooting was followed. The repository's disposable Chromium harness was
then used against plain loopback HTTP, with no TLS security barrier bypass and
no access to the user's browser profile or production portfolio. Credentials
were read only from the supplied private synthetic-fixture file and never
retained in evidence. Token/password fields are excluded from saved contexts.

## Findings fixed and independently re-tested

1. Small historical samples lost descriptive VaR/ES instead of retaining the
   arithmetic with an insufficient-frequency warning.
2. Insurer/capital-market/consumer-finance reports received industrial ratios.
3. Required option conventions were missing while payoffs were marked supported.
4. Padded SEC IDs split one legal issuer into false diversification.
5. Out-of-order funding responses overwrote the active account.
6. Hebrew financial results displayed the English label `Net equity`.
7. Global table minimum widths caused whole-dialog horizontal overflow.
8. Cash-note annotations invalidated completed financial contexts.
9. Persisted presentation-only client state invalidated those contexts again.
10. Raw registered option quote units disagreed with simulator premium values.
11. A legitimate zero unsettled futures P&L was rejected by the new context.
12. Shared future facts required account-specific values, source provenance and
    actual-position ledger binding. A same-day buy/sell round trip with unchanged
    net quantity invalidates only the affected account; annotation-only edits
    preserve eligibility.
13. Future full sales could leave no current row and falsely resemble a cash-only
    account. Current and legacy display wrappers now withhold the zero-loss claim
    while retaining known cash; unaffected accounts remain usable. Explicit
    captured simulator source flags/revisions prevent later live-state leakage.
  The fresh Python context integration verifies `source_issue_accounts` names
  only the affected account even when its future sale removed the entire row;
  known cash and another account's holding remain readable.
14. Expired or missing-maturity futures cannot establish active current notional;
    a separately evidenced unsettled cash amount remains readable.

## Actual derivative pipeline re-test

- **Registered option units: passed.** Actual LocalPortfolioStore/REST
  serialization of one registered option, multiplier 100 and a dated per-unit
  premium 5 originally gave market value 5 and dashboard equity 1005 against
  simulator equity 1500. The current-only bridge now gives premium value 500,
  equity 1500 and matching simulator baseline/projected/account/security values.
  Per-contract quotes and two-contract positions also pass. The original failure
  remains in `registered-derivative-reproduction.json`; the corrected executable
  result is `registered-derivative-normalized.json`. Recorded cash/cost/realized
  history remains unchanged; unsupported current profit units are unavailable.
- **Zero current futures P&L: passed.** The new financial path accepts known
  account-bound zero unsettled P&L, settlement 100, multiplier 10 and cash 1000:
  equity 1000, underlying notional 1000. The legacy default validator remains
  strict, preserving saved-history meaning.
- **Per-account future facts: passed.** See `per-account-future-oracle.json`
  and the three retained `per-account-future-results-*.json` files. Two accounts
  retain their own P&L/collateral/source dates. Opposing positions pool in a
  common scenario; missing B facts do not borrow A's inputs. Real registry term
  edits invalidate old evidence and reject stale saves without mutating earlier
  frozen inputs.
- **Actual API recovery and display: passed.**
  `run_derivative_rest.py` independently exercised the authenticated application:
  clearing option evidence leaves the financial context readable (HTTP 200),
  with unknown current option/total equity and the other account still known;
  restoring evidence produces option value 500 and account A equity 1500 ILS.
  Account B's future with zero P&L, cash 1000 and explicit external margin 100
  gives equity 1100. The actual dashboard displays total 2600 and account B 1100,
  with a separate collateral tooltip component. Original terms restore total
  2480, and the ledger/cash remain unchanged. See
  `derivative-rest-independent.json` and
  `live-derivative-external-collateral.png`.

Final workflow node: independent local acceptance sign-off. Re-enter QA if
application source changes after the retained tested state. Synthetic coverage
does not establish forecast accuracy or a future loss probability.

This review covers local implementation. No production deployment was performed
or authorized by QA, and no external import source was modified.
