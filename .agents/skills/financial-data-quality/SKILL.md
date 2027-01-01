---
name: financial-data-quality
description: Audit financial source lineage, publication cutoffs, fiscal periods, units, currencies, security identity, corporate actions, and missing data. Use before trusting financial joins, derived metrics, historical research, or provider normalization.
---

# Financial Data Quality

Treat every observation as a dated, sourced claim with a definition. Distinguish
raw data, normalized values, calculated metrics, and cached aggregates.

- Retain issuer/security identity, exchange, source URL/accession, publication and
  observation dates, retrieval time, currency, unit/scale, period start/end, and
  adjustment basis. Ticker text alone is not a stable global ID.
- Enforce cutoffs on publication time, not only fiscal end. Amendments and
  restatements become eligible once public. Preserve original/revised evidence;
  do not overwrite historical knowledge with later corrections.
- Distinguish flow intervals and balance-sheet instants. Verify actual start/end
  dates and fiscal calendars; matching year labels do not prove comparability.
- Before splicing reports, reconcile the overlapping period's sales **and**
  profit, units and economic perimeter. For a segment regrouping, bridge old
  units to the new definition and keep the original basis visible. Separate
  a later restated comparative from the figure available at the origin.
  Specify when an implied fourth quarter cannot be recovered reliably.
- Reconcile debt totals/components, capex signs, basic/diluted shares, reported/
  adjusted earnings, and entity/segment scope. Read definitions before substituting
  superficially similar concepts.
- Convert units exactly once. Currency differs from quote convention: distinguish
  shekels/agorot, bond percent-of-par, accrued interest, and normalized saved quotes.
- Match FX date and purpose; balance-sheet and flow conversions can need different
  conventions. Separate native/investor-currency returns. Unknown FX leaves
  affected totals unavailable.
- Maintain a consistent corporate-action basis for prices, dividends, splits,
  spin-offs, rights, and shares. Never splice raw and adjusted price series.
- Separate market/publication time and retrieval/cache time. State staleness and
  coverage. Missing, zero, unavailable, pending, and invalid are distinct; reject
  nonfinite values and inappropriate boolean numerics.
- Trace source edits/deletes through derived metrics, history, caches, APIs, and
  views. Preserve frozen forecast baselines; rebuilding a cache does not authorize
  rewriting a prediction.
- For asynchronous outputs representing current live source state, verify a
  coherent source revision when capturing inputs and when publishing. Cache invalidation alone does
  not stop pre-edit work from repopulating stale cache after an edit; client
  response guards alone do not protect the next reload. Verify server publication
  and client supersession independently against the actual action sequence.
  An explicitly frozen coherent research/simulation snapshot follows its own
  validity contract; later live refreshes do not retroactively invalidate it.

- Match issuer, fiscal window, form and accession together. Multiple legal
  issuers can share one filing. Reconcile revenue to the statement total
  before calculating a margin, even when the tag agrees across years. A
  component can carry the generic revenue tag. Compare scales in the notes
  and primary statements. Investigate extreme margins before excluding any.
- Check every line of an inventory breakdown against the original comparative.
  An unchanged total can hide reclassified spare parts. Verify both the stock
  and sales denominator. Propagate disclosed rounding when multiplying
  backlog shares. With overlapping ranges, qualify the direction. See
  [dated filing examples](../buffett-davidi-analysis/references/deterioration.md).

Return lineage, accepted/rejected observations with reasons, normalization rules,
and raw fixtures reproducing meaningful joins/missing inputs. Use maintained
repository models where present; do not silently change formulas or apply a newer
model to historical predictions.

Reference: [SEC financial facts and periods](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

## Check cohort identity and presentation changes

A balanced roll-forward can include revenue from current additions. Establish the opening share from the text or bound it from the movements. Never divide a product-only release by an unmatched group liability. Preserve both comparable columns and test whether a reclassification moved sales and expense equally. Keep issuer and fiscal window in accession joins.

See [contract evidence, numerical checks and counterexamples](../buffett-davidi-analysis/references/contract-evidence.md).

## Collections and remaining exposure

Reconcile allowance movements and signed recoveries. Retain net, mixed and gross labels separately and propagate any changed scope to every affected comparator. See [worked examples and counterexamples](../buffett-davidi-analysis/references/collections.md).

## Testing a recovery

Match original document, consolidation, column ID, calendar dates, scale and accounting subtotal. Identical quarter dates can describe a zero placeholder and a populated year-to-date column. Reconcile to the printed report. Enforce eligibility separately for sales, operating profit and net income. A missing subtotal invalidates only measures that require it.

See [recovery tests and counterexamples](../buffett-davidi-analysis/references/recovery.md).

## Stable issuer and customer identity

Reconcile both comparative columns of the same original. At PCBT, FY24 customer B showed $16.129m, while the following annual B comparative was $9.853m. Against $20.598m, cross-report splicing gives +27.71% versus +109.05% within the later presentation. The legal counterparty remains unidentified. For prices check the exit issuer as well as the entry filing. A ticker can pass to an unrelated company after a takeover, as ARIS did.

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Check note columns and economic identity

For [600482](https://pdf.dfcfw.com/pdf/H2_AN202104291488651450_1.pdf#page=120) a separated dash precedes positive operating profit. In yuan, 480,440,689.39 + 191,006,874.07 − 8,679,830.12 = 662,767,733.34 pretax. Tie the tax and following comparative before accepting the sign. Preserve raw extraction, fix the verified value visibly and leave parser abstentions in a separate sensitivity. A code surviving a reverse acquisition does not guarantee comparable operations. [Cycle 22 evidence and limitations](../../../research/company-outlook/cycle-22/reproduction.md).

## Check the item leaving a trailing comparison

Construct trailing revenue and operating income separately before dividing. Inspect the quarter that will leave the calculation. Diodes’ FY 2019 operating expenses included a roughly $24.3m land gain. The September 2020 trailing margin was 13.206% as reported and 11.147% without that gain. The after-tax $19.201m figure is unsuitable for the operating calculation. The original Q3 warning and future grades stay unchanged. Keep acquisition scope aligned when checking guidance. [Cycle 23 worked case and original disclosures](../../../research/company-outlook/cycle-22/loop/results/cycle-23/diodes.md).

## Check the denominator of a cash estimate

Keep the dates of loss recognition, work completed and actual cash payments separate. Spirit’s [FY2021 filing](https://www.sec.gov/Archives/edgar/data/1364885/000162828022002704/spr-20211231.htm) assigns USD 75.7m of 787 forward losses to engineering and rework estimates and USD 77.8m to later schedule changes. Management estimated about 60% of rework cash costs had entered cash flow on only 40–45% of units completed. Neither accounting amount establishes the dollar base for that percentage. Avoid charging reported cash flow again. Preserve a conflict with management’s recollection of the quarter and use the filings for recognition dates. [Cycle 23 reconciliation and dated call](../../../research/company-outlook/cycle-22/loop/results/cycle-23/suppliers.md).

## Public issuer history

For the [fixed historical Apple, Microsoft and Meta sample](../../../docs/public-issuer-reports/README.md),
run `./.venv/bin/python -B scripts/public_issuer_reports.py` with Poppler installed.
Use only issuer-hosted releases. Check each fiscal label, actual quarter end,
release date and three-month GAAP column in USD millions. Reconcile each
available earlier release to the later comparative. Preserve the separate
snapshot on failure and investigate any mismatch before using the data.
Run `tests/test_public_issuer_reports.py` offline. Keep this retrospective
sample separate from protected work orders, validation and application data.
