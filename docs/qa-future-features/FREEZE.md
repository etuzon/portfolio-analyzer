# Independent oracle provenance

The QA owner generated `catalog.json` through the standard-library-only
`build_catalog.py` before executing or reading results from `financial-risk.js`.
Arithmetic and expected relationships come from BACKLOG F-004, the approved
financial contract, and raw synthetic inputs. No actual output sets an oracle.

Original freeze (20/11/2026):
`effd8e9e1b55d40e72ea51ac60fd2395345a084087b1c26c5fce49edee5927c2`.
An internal consistency check found six sensitivities accidentally equal to
their baseline. Before inspecting engine results, QA changed only those raw
sensitivity values (sector/country weight, FX, reported debt/liabilities,
filing date), recomputing the same independent formulas. The second freeze was
`41605a60b6c137fcb10edc6399f1c109633e628e12bfa823c2fa0f433b955763`.

The same consistency check subsequently identified two remaining unchanged
baseline/projected bond fixtures. QA replaced duration 1 with 1.5 and rating
AAA with BBB+ in the sensitivity grids. Both had already passed their required
unknown-evidence checks; the change makes every case an economic input change.
The expected unknown-evidence rule and every financial formula stayed unchanged.
The current exact hash is retained in `catalog.sha256`.

Finance subsequently made cash inclusion and account binding explicit through
the newly clarified `margin_in_cash`/`margin_account_id` fields. The ten future
fixtures now explicitly say that posted collateral is already within account
`a` cash, realizing their original fully reconciled-equity assumption. Their
cash, exposure, expected equity, payoff formulas and expected losses did not
change. Separate tests cover unavailable collateral inclusion/account binding.

The original execution adapter incorrectly looked up the projected issuer
`issuer:0` in the concentrated baseline (whose actual issuer is `issuer:alpha`).
QA repaired only that identity lookup; the frozen expected baseline loss 99
did not change. All actual numerical or methodological acceptance failures
remain assigned to the development/financial owners until re-tested.

The catalog's original planning label `financial-risk-v1` is retained in raw
fixtures for provenance. Executed evidence records the implementation's declared
model identifier `financial-risk-assessment-v1`, its SHA-256 and cutoff.

Wire mapping: each raw portfolio's `as_of` is the observation/cutoff of its
synthetic current `price` and signed `market_value`. The adapter therefore writes
that exact date to `price_ranges["1d"].current_date` and the raw mark to `current`.
It does not date provider evidence, carry FX backward or infer a market date
for any historical price. Futures use their separately dated current settlement
in contract evidence; a zero future mark is current unsettled P&L, not price.
