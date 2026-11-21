# Registered account loan contract

Frozen 21/11/2026 before implementation. Local records do not execute lender or
broker payments. Loans inherit account currency. Register independent loans:
negative cash already reduces equity and must not duplicate the same liability.

Existing balance records principal and explicit unpaid interest at its balance
date without cash credit. New disbursement credits principal once and creates
equal debt. Proceeds already included in opening cash use existing-balance mode.

## Accrual, payment and schedule

Interest is `principal × annual_rate × elapsed_days / 365`, including leap years.
Intervals are `[previous_date,event_date)` in Asia/Jerusalem calendar days; apply
payment/rate changes after accrual through the previous day. Later intervals
use remaining principal and new rate. Unpaid interest never earns interest or
becomes principal. Internal rates are decimal annual fractions; forms show
percentages. This declared convention need not match every lender. No inferred
fees, penalties, capitalization or special day-count terms.

Keep decimal precision until payment; round posted cash/interest/principal to
currency minor units, not daily or at each rate change. Total payment settles
unpaid accrued interest first, then principal. Cap cash debit at payoff and
never create negative principal. Annual cost estimate is current principal
times current rate, excluding future schedule/rate changes.

Optional installments include interest. Weekly adds seven days; monthly,
quarterly and yearly preserve the original day with month-end clamping:
31 January → last day of February → 31 March. No inferred holiday adjustment.
Do not post future payments early; catch up due dates chronologically after
outages. Payment, allocation and cash ledger entries commit atomically and
idempotently under concurrent workers/retries. Stable logical installment
identity must avoid duplicate payments across schedule revisions.

Preserve immutable events, prior terms, effective dates, actor, timestamps and
ledger links. Prospective edits do not rewrite prior payments/accrual; corrections
need auditable reversal/replacement. Paused/cancelled schedules remain distinct
from completed payments. Low cash warns but does not silently skip local
automatic booking; negative cash can represent additional borrowing, without
establishing overdraft permission or confirming lender receipt. Underpayment
leaves unpaid interest separate and principal unchanged.

## Raw money examples

Principal 10,000 at 12% from 01/01/2026 to 01/02/2026 accrues
`10000 × .12 × 31 / 365 = 101.917808…`. Payment 1,000 allocates interest 101.92,
principal 898.08, remaining principal 9,101.92. With rate 6% effective 16/01/2026,
interest is `10000 × (.12 × 15 + .06 × 16) / 365 = 75.616438…`: interest 75.62,
principal 924.38, remaining 9,075.62. Payment 5 against interest 101.92 leaves
principal 10,000 and interest 96.92; later interest still uses principal 10,000.
A request 12,000 against principal 10,000 plus interest 101.92 debits only 10,101.92.

## Financial integration

Native `account.loan_summary` has
`as_of,currency,loan_count,total_loan_count,principal,accrued_interest,total_due,annual_interest_estimate,complete`.
No unpaid loans means balance zero and annual interest not applicable; failed
reads stay unknown. Loan ledger entries retain event links/source tags:
disbursement/principal repayment are financing, not investor contributions,
dividends or investment expense. Interest is expense.

NAV is assets plus cash minus principal and unpaid accrued interest, on the same
date/FX basis. Disbursement and repayment principal do not produce profit/loss;
paying accrued interest does not recognize cost twice. Generated account history
uses dated loan balances; literal imported statements remain literal. Frozen
risk observations stay unchanged. Missing loan coverage must not fabricate old
returns. See [financial risk scope](financial-risk-assessment-v1.md).

Contexts containing account `loan_summary` use their captured Jerusalem ledger
date consistently in dashboard assessments, planning and simulation. Legacy
contexts without loan summaries retain their original observation-date
interpretation; replaying them does not apply a new calendar convention.
