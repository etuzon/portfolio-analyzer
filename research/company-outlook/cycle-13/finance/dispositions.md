# Interpreting the reviewed claims

These are manually assigned dispositions at the origin, before reading
Cycle 13 historical results. The tests assess fit to a particular use.
They do not certify an issuer's accounting or restate its earnings.

* The broad filing population is the [declared one](plan.md). The exact
  pattern list was written after seeing captions. Every nonempty maturity
  schedule was read. Simple detection searches the first nonempty row
  caption for either year. The interest screen compares captions with a
  small allowlist and flags any unfamiliar, blank or net caption or negative
  sign. Examine all alerts. On unflagged rows review the first 40 interest
  and 32 cash amounts by the planned hashes. These are development checks.
  Keep unselected, missing and unresolved rows separate.
* A schedule row is supported only if it actually describes 01/10/2026
  through 30/09/2027. FY2027 and the final quarter of 2026 are mismatches
  even when the amount coincides. Official concept definitions confirm the
  next **fiscal** year interpretation. The identifier alone is misleading.
  Read BOTH adjacent buckets by hand. For a nonnegative schedule, use the
  remainder as a lower bound and remainder plus FY2027 as an upper bound.
  This post-inspection sensitivity describes only the same schedule.
  Treat known year conflicts separately, never prorate, assume renewal,
  import later balances or confuse total payments with debt principal.
  The balance sheet cash comparison is mechanical only. Recompute the
  three zero-FY2027 cases with positive earlier amounts separately. Verify
  any other supported exact alternate directly from the dated schedule.
* For interest, test the nonnegative nine-month expense charged to earnings
  before interest income, after capitalization. Preserve the accounting
  basis, including fees or accretion recognized explicitly as interest.
  A separate interest income row with a clearly distinct expense and a
  supporting reconciliation can resolve a net caption. Combined finance
  and other costs, interest income, an expense subtotal, expense before
  capitalization, wrong sign and paid cash fail this test. A clearly mixed
  label establishes a scope mismatch, without implying a nonzero dollar
  difference. A bare net line without evidence of what was netted remains
  unresolved. The 65 alert opinions and the missed Caesars adjustment
  appear in [the interest file](interest.psv). The other 39 controls carry
  a standalone charge on the statement. Every alternate is a separate
  sensitivity. No use of the alternate to alter a call.
* Operating cash is the nine-month total including discontinued activity.
  The [cash checks](cash.csv) require all three category totals and the
  before-FX change, or those totals plus FX and the after-FX change,
  preferring the latter where supported. A broader FX tag with a distinct
  scope is retained separately. A split check compares continuing plus
  discontinued with the total when explicit. Zero is used only for an
  explicitly reported zero. Alert when a residual exceeds the sum of
  half-steps. The Thryv discrepancy is discontinued FX of −303,000 USD,
  leaving total operating cash intact. The 32 other reviewed amounts
  agree with the cash statement. Recover the six missing totals only
  by adding explicit continuing and discontinued rows checked in the
  filing. Those six are retrieval cases, never six false negatives.

A positive screen and a mismatch estimate the review yield in the
examined subset. An alert on a supported observation costs analyst time.
An unflagged mismatch is a missed warning. Neither an incomplete check nor
an unselected record supplies a true negative. Single-analyst decisions,
shared issuers and a small sample cannot establish a population error rate.

The initial KVH reading treated the parentheses as an expense. Rechecking
the pretax subtotal before locking decisions contradicted that sign. Keep
the original tagged credit and the conflicting presentation unresolved.
