---
name: company-outlook-model
description: Review or change the implemented accounts-manager financial comparison score, annual report inputs, frozen forecast evaluation, or validation gate. Use for formula rechecks and financial-model fixes in this repository.
---

# Implemented company outlook model

This documents `report-outlook-v6`. Read the actual code before changing a rule and
keep this reference aligned with it. A financial rule that changes output needs
a new model version. Software regression tests do not establish forecast accuracy.

## Source of truth

- `app/outlook_scoring.py`: model version, weights and saved outcome contract.
- `app/main.py`: `_annual_report_rows`, `_outlook_company`, `_fundamental_score`,
  `_company_outlook_payload`, `_evaluate_prediction`.
- `app/providers.py`: `_sec_annual_facts`, `_fundamentals_from_facts`, parser cache marker.
- `app/local_portfolio.py`: immutable prediction history and `_outlook_validation_gate`.

## Financial data

SEC flow facts require a verified inclusive duration of 335–395 days; annual
filing labels alone do not establish annual duration. Instantaneous balance
sheet facts must match the exact fiscal end. Joined flow periods must also match
their starts exactly. Select only revisions filed by the as-of date.
Normalized SEC snapshots require `sec-periods-v5` (strict calendar dates, annual disclosure chronology and US-GAAP metadata). Older derived snapshots are
rebuilt from retained raw facts. Verify issuer CIK when supplied, including cached
fallbacks. Reject conflicting aliases, submissions and facts before reuse. Check
retained legacy submission identity without expiring it on a cached read. Never
replace usable evidence with an error-only response or empty facts. Withhold
reassigned holdings and peers from current comparisons while preserving saved
evidence. Missing identifiers cannot establish continuity.
Retain USD, the earliest observed eligible annual revenue or earnings disclosure for
that fiscal end, even across competing annual starts, and the latest selected filing separately. A restatement must
never turn an already observed outcome into a prospective test. This first date
is limited by the provider's history and excludes separate press releases.

Long-term debt uses an explicit current-plus-noncurrent total, or matched
current and noncurrent components with the same fiscal date and filing.
Do not add the total to its components or substitute one component for total
debt. Net debt and total debt are not aliases for long-term debt.

Generic annual rows are deduplicated by fiscal end before growth calculations;
the latest eligible filing wins. Historical requests require a filing date;
fiscal end is not proof of public availability. Future fiscal/filing dates and
nonfinite or boolean financial values are excluded. Use full dates. Never infer a
fiscal end from a year or publication date. A current score and rank require
dated filings for the latest and comparison years of every included company.

Annual growth requires consecutive fiscal ends 335–395 days apart and consistent
reported currency when supplied. Growth is `(current-prior)/abs(prior)*100`,
with a strictly positive prior denominator. A loss-to-profit turnaround and
multi-year gap are not ordinary annual growth rates; keep the raw amounts but
leave that comparison unavailable. No silent annualization.

Margins require positive revenue. Free cash flow is operating cash flow minus
absolute capital expenditure. Cash conversion is FCF/net income and requires
positive net income; it is descriptive, not a second cash-quality score.
Current ratio requires nonnegative assets and positive liabilities.

## Score: comparable company finances, 0–100

All companies use **net margin**, with no operating-margin substitution.
Each metric is compared with the same peer median:

| Measurement | Raw weight | Spread | Favorable direction |
|---|---:|---:|---|
| Revenue growth | 12 | 20 percentage points | Higher |
| Net-income growth | 10 | 30 percentage points | Higher |
| Net margin | 10 | 20 percentage points | Higher |
| FCF margin | 5 | 15 percentage points | Higher |
| Long-term debt/revenue | 2 | 30 percentage points | Lower |
| Current ratio | 1 | 0.8 | Higher |
| Annual net-margin change | 5 | 5 percentage points | Higher |

```text
points = round(clamp(weight/2 + (value-median)/spread * weight/2, 0, weight), 1)
# Reverse value and median for debt/revenue.
final = round(sum(points) / 45 * 100, 1)
```

The denominator is always 45. Missing weights are never redistributed.
Use a common metric mask across the target and every usable peer. A final score
requires all 45 weight units and at least two usable comparable peers; otherwise
return `score=null`, `score_status=insufficient`, `direction=inconclusive`.
Do not save a directional prediction for an incomplete analysis. Continue to
show available reports, missing measurements and coverage. Where meaningful,
`score_range` bounds the points under unknown measurements, not likely returns.

A usable peer belongs to the comparable industry cohort, has revenue growth and
net margin, and has a fiscal end within 120 days of the target's. Never fall back
to unrelated industries. Deduplicate issuers by CIK when known, otherwise by
ticker. Conflicting SEC industry codes override a manual group or screener match.
Display each exclusion and identify companies with missing measurements. Use
only eligible peers in the graph and frozen forecast. Reports older than 550 days, or future reports, cannot
support a current score. Banks, insurers, REITs and other financial businesses
need a specialized model; a manual cohort name must not override actual industry
or sector. Show `industry_model_required` and the available reports.

Ranking is informational and uses the same shared metrics, requiring at least
32/45 available weight units. Competition rank is `1 + strictly higher scores`;
display ties explicitly. A rank does not award bonus points.

Industry medians and related-company reports remain context. Peer counts,
history, coverage, related names and relationship labels add **zero** score
points. Industry context uses revenue/profit/margin weights 8/6/5, displayed
separately on a 0–100 scale only with adequate evidence. These relationships
must not be described as measured causal exposure.

Equal complete peer evidence gives 50/100. Scores below 35 are Weak/negative;
35 to below 65 Mixed/neutral; 65 to below 80 Good/positive; 80–100 Strong/positive.
These weights and thresholds are declared deterministic choices, not calibrated
probabilities or demonstrated investment performance.

## Saved forecast outcome

Freeze `peer-revenue-margin-v1` with the baseline, exact peer set, model version,
score and thesis. Its question is whether the **next comparable annual report's
revenue growth and net margin** are both above, below, or mixed versus those
peers. This is a narrower outcome than every driver of the financial score.

- Select the next annual period, 335–395 days after each saved baseline, with
  verified filing date by the horizon and current known date. Do not choose a
  more favorable later year. Peer fiscal ends remain within 120 days of target.
- All saved peers must supply comparable results; a smaller surviving cohort
  cannot replace the frozen group. Missing data/provider errors yield ungraded,
  retryable `inconclusive`, never an absolute-performance fallback.
- Both differences above +1 revenue percentage point and +0.5 margin percentage
  point mean positive. Both below -1 and -0.5 mean negative; other cases, including
  exact tolerance boundaries/equality, mean neutral. Treat differences within
  1e-10 percentage points of a boundary as equal in v6.
- Grade 100 for an exact predicted/actual direction match; otherwise 0. Missing
  evidence receives no grade. The tolerances are predeclared model choices.
- Checking a company updates its pending/retryable forecasts using each frozen
  baseline/horizon; completed history and other companies stay unchanged.

Freeze issuer CIK when known, currency, dates, reported growth and net margin.
Match the outcome to the saved issuer, currency and comparison fiscal end.
Store dated evidence for every observed peer. Retain v5's frozen peer algorithm
and earlier legacy evaluation rules for saved history. Only v6 counts towards
v6 validation.

Market Research → Company Analysis opens on the Company outlook tab each time. Select Company reports for filings and financial statements. Direct links to a company report open the Company reports tab.

## Recent developments

Use **Recent developments** after entering a ticker in Company outlook, from a saved forecast card, or below the stress-loss score in the dashboard's **Risk and outlook** column. **Annual outlook** in that column opens the company’s saved annual forecasts. The recent view works without a forecast or a portfolio position. It loads on demand through read-only `GET /api/company-outlook/recent`. A saved forecast supplies the original peer tickers. Otherwise use the entered peer tickers or discover peers by SEC industry code. Preserve the saved annual score, rank, and evaluation evidence.

Holdings displays two numeric scores out of 100 below the stress-loss score. The annual value is the latest usable saved forecast score with its original band, including legacy bands. An authenticated, read-only annual-score request loads these values together. A holding on TASE looks up the exchange-qualified `.TA` forecast ticker. For other known foreign markets, an unqualified ticker receives no annual score. Recent scores use the stock's market and the existing automatic peer comparison. The recent-result colors mark the existing relative score on the same display cutoffs of 35, 65 and 80. The dashboard requests recent scores one at a time for visible holdings and shares the request for repeated positions or an open recent comparison for the same listing. A neutral dash marks unavailable evidence. Focus the score for its type, band and date, or select it to open the underlying outlook.

### Holdings runs and schedules

**Run outlooks for all holdings** queues a background financial-report run followed by a company-news run. The jobs work on open stock and RSU holdings across accounts, deduplicated by listed symbol and market. Funds and other instruments are excluded. **Outlook schedules and results** shows both runs, per-company outcomes, independent retries, and two disabled-by-default recurring schedules. Admins and Operators start runs and configure schedules. Viewers can inspect progress. A scheduled job rechecks its owner's permission.

The financial-report job checks annual and quarterly reports. Save a new annual forecast only when a verified annual filing has a newer fiscal end and meets the existing scoring requirements. Reuse an existing scored forecast for the same or a later fiscal end. Quarter retrieval stores comparable standalone results for the same SEC industry cohort. The news job refreshes official SEC disclosures and uses the already collected quarterly facts, without fetching new quarterly statements. Result coverage distinguishes saved or reused annual forecasts, available quarterly reports, and unavailable evidence.

Scheduled evidence retains the actual observation dates. A recent score uses the disclosure check date and the newest eligible cached quarter that had been filed by that date. Preserve the previous quarter when a new report is filed after the last news check. Holdings prefers a dated batch result when available. Refresh from Recent developments for an on-demand source check. The separate forecast evaluation schedule continues to check already saved forecasts and their report alarms.

The `recent-disclosures-v2` comparison uses SEC EDGAR filings for supported U.S. listings. The provider reuses recent SEC responses for up to 30 minutes. Keep issuer identity and listing market separate, and expose unavailable source coverage. SEC filings are the news source for this ranking. The app shows available 8-K and 6-K disclosures with filing dates, the earliest event date when available, accession numbers
and original links. The cutoff uses the filing date, independently of the annual
backtest date. This check does not interpret article sentiment or the filing text.
Reuse a scheduled disclosure snapshot only with the current model version and
age 0–29 days. Match issuer and industry to the dated quarterly facts.

- Read the latest available 10-Q quarter ending within 150 days of the observation date. Use only 75–105 day standalone facts, including the same quarter a year earlier within 350–380 days, from the same accession and currency. Compute year-over-year revenue growth and net-margin change from reported figures. U.S. commercial banks with SIC 6021, 6022 or 6029 use net interest income plus noninterest income as operating revenue. This comparison describes changes in reported results and selected disclosures.
- Rank the target and at least two distinct qualifying peer issuers with the same SEC SIC code, quarter ends within 45 days of the target, and accessible disclosure coverage. Retain evidence for unranked members in the view. The 0–100 base is 50 plus `25 × clamp((growth − group median growth) ÷ 20, −1, 1)` plus `25 × clamp((margin change − group median margin change) ÷ 5, −1, 1)`. Growth is in percent and margin change is in percentage points.
- Use the prior 30 calendar dates including the cutoff for official news. Subtract the single largest deduction for an original 8-K: 15 for bankruptcy or receivership (1.03), 10 for accelerated or increased obligations (2.04), or 5 for non-reliance on prior financial statements (4.02). A complete disclosure window without these events has a zero adjustment. Other announcements provide context. Floor the score at 0, round to one decimal, then rank by 1 plus the number of strictly higher scores. This deterministic comparison has no validated investment-return interpretation.
- Deduplicate the accession. Require a complete filing window and valid SEC
  [Form 8-K](https://www.sec.gov/files/form8-k.pdf) item numbers. Damaged
  in-window disclosures or incomplete coverage give a null adjustment and no
  rank for that issuer. Amendments and 6-Ks provide context only. Flag risk
  items on originals and amendments even when the score stays high. Mark only
  the single applicable item on an original. The news adjustment never changes
  an annual forecast.
- Verify NEWT's 30/09/2026 bank operating revenue of 71.785 million USD against 74.937 million USD for 30/09/2025, a decline of about 4.21%, and its net-margin change of about −8.98 percentage points. Check dates, source links and rank eligibility independently. Use synthetic cohorts to test equal scores, news-driven ordering changes, repeated disclosures, unavailable news, and cross-industry exclusions.

## All-company checks and alerts

In Market Research → Company Analysis → Company outlook, use **Check all company reports** in the forecast history to check pending and retryable forecasts across companies. A check on an individual card still covers that company. Completed forecasts stay out of the all-company scan. Both paths use the saved forecast's own baseline, peer group and cutoff. An empty batch, a successful check that finds no newer report, and a failed check have distinct results.

**Automatic report checks** is off by default. An Admin or Operator can save a daily, weekly, or monthly schedule with a timezone and choose whether to show in-app alerts. Saving the schedule sets the next run without starting a check. The application must be running, and the scheduling user's current permissions must still allow evaluation. Viewers can inspect the history, schedule and alerts. Scheduled checks share the manual scan's eligibility and evaluation rules.

With alerts enabled, a scheduled check posts one alert per company and qualifying annual fiscal period. An eligible report can trigger the alert while missing peer evidence still prevents a grade. Dismissal does not make the same period eligible for another alert. Verify two eligible forecasts for one ticker and period, a second ticker with no newer report, and a provider failure in the same batch. Check the result counts and confirm the next scheduled pass does not duplicate the alert.

**Peer ranking** on a forecast card opens the saved ranking and forecast date without retrieving current reports. Current forecasts keep their full ranking and comparable scores in the saved baseline. For earlier forecasts without a saved breakdown, show only the known saved rank for the forecast company and keep the original peers visible. **Recalculate annual ranking** explicitly switches to current annual reports for that group. Show both the saved and recalculated ranks in this view, and count only eligible companies in the recalculated denominator. **Show saved ranking** returns to the original view. **Deep research** uses the selected member as the target and the other group members as peers. It works for companies outside the portfolio and shows current report evidence without saving a forecast.

## Prospective validation

`recorded_at` is server-set and immutable; legacy rows have no verified recording
time. Current-model validation requires scored, frozen prospective predictions
whose baseline filing dates were known on their recorded date. Historical and
batch calibration/holdout labels alone are not independent evidence.

For the company and every frozen peer the first observed annual filing must be
strictly after recording. The selected filing must be known by evaluation and
the horizon. Recompute the direction from the full saved outcome evidence.
Require the exact outcome contract, matching identities and consistent binary grades.
Count each company/actual annual period/outcome contract once, across batches,
baselines and horizons. Earliest frozen observations govern; do not choose a
successful later retry. Legacy grades remain visible separately.

The gate needs at least 30 eligible current-model economic observations, a
direction match rate at least 75%, and a 95% Wilson lower bound at least 75%:

```text
lower = (p + z²/(2n) - z*sqrt(p*(1-p)/n + z²/(4n²))) / (1 + z²/n)
z = 1.959963984540054
```

Expose eligible/excluded counts, current model, point estimate, lower bound and
failed reasons. Show the matched count alongside the always-neutral benchmark
on exactly those eligible cases. The benchmark does not change the gate. This is forward observational validation under a binomial
assumption; market/industry dependence and selection still limit interpretation.
Do not claim stock-return prediction, full-thesis validation or guaranteed gains.

### Forecast accuracy beside an annual prediction

Use the read-only `GET /api/company-outlook/predictions` history snapshot for
both the latest saved analysis and the saved cards. A symbol filter limits
cards only. Use `scorecard.quality_gate.by_horizon[months]` across all saved
companies after applying the global first-forecast and first-outcome rules.
The pooled gate spans all windows. The separate average evaluation grade can
include older models and backtests. Neither replaces the window's match rate.

For annual v6 require the exact saved comparison, consistent model identifiers,
verified numeric and boolean types, and a recognizable cutoff. Each new month
allows 30 days for filing, inclusive of the last date. Recognize older exact
calendar-month windows too, from 3 through 48 months. Never round an arbitrary
interval to fit a group. Historical, legacy, quarterly, unsaved or unverified
comparisons cannot borrow the annual rate. Keep the research panels separate.

Show the predicted direction, model, horizon, all-company scope, eligible hits
over total, and always-neutral hits on the same outcomes. Round both rates
identically. Apply the gate to unrounded figures and display `<75%` when a
value just below target rounds to 75%. Use UTC evaluation dates, displayed as
dd/mm/yyyy. Distinguish pending, withheld (inconclusive) and excluded cases
from graded outcomes. With zero eligible grades show Awaiting results. With
zero hits on eligible outcomes show 0%. Explain small samples, dependence and
the Wilson lower bound without assigning a probability to a company or stock.

Keep the English and Hebrew disclosures, keyboard focus and Help synchronized.
Viewers can read the results. A failed history read must hide stale rates.
Reload forecast history retries the read without saving or checking reports.
Invalidate late responses on sign-out. Verify language switches during slow
checks and deletion, including a failed reload, on desktop and mobile.

### Validation and research dashboard

Open Market Research → Company Analysis → Company outlook → Validation and research.
Keep the [monitor guide](../../../docs/outlook-monitor.md), [release protocol](../../../docs/outlook-custody.md),
`web/company-outlook-monitor.js`, Help and Hebrew copy synchronized.
Use the authenticated, read-only `GET /api/company-outlook/monitor` for the
snapshot. Refreshing it never checks filings or launches research. Keep AI agents
outside application databases and protected evidence.

- Keep the original registration and first terminal evaluation in
  `app/outlook_journal.py`. Visible card deletion or replacement cannot grant a
  second attempt. Imported-only rows are unverified. Use the same first records
  for the native gate and the dashboard. Freeze a prior-year shadow only during
  eligible new issuance with the necessary inputs. Never backfill a challenger.
- Use existing authorized report checks and recover interrupted runs only with
  current authorization. For v6, verify the first filing for every member and
  the comparative sales available then. Separate later revisions and withhold
  uncertain or amendment-only data. Never replace a missing peer.
- Keep the historical digest and allowlist in `scripts/build-outlook-history.py`
  and `app/outlook_monitor.py` aligned after independent review. Preserve the
  exposed historical methods and limitations. Keep warning, two-year quality,
  forecast size, annual and quarterly relative directions separate. Descriptive
  sensitivities in `app/outlook_statistics.py` never qualify a method.
- Startup and 24-hour reviews record advisory evidence only. Keep the stop
  after Cycle 30, stagnation eight, and the independent handoff for 409 + 1,702
  protected calls. The 181-name supplement adds zero independent trials.
  `app/outlook_custody.py` may receive only authorized, signed, anonymous totals
  after the original inclusive UTC deadlines. Preserve every external reader,
  financial check, test family and prior lock. No automatic collection of sealed
  outcomes, model promotion or research restart.
- See the [operating runbook](../../../docs/outlook-readiness/runbook.md) and
  [local review](../../../docs/outlook-readiness/README.md). Keep the first
  registration across ticker-only and later CIK records. Check the 120-day
  alignment at both dates. Withhold co-dated conflicts, amended-only data,
  conflicting issuer or filing identities and incompatible reported accounting
  bases. Explicit interim or nonannual form, period or fp markers invalidate
  annual evidence on targets, frozen peers and growth denominators even if
  the annual feed omits a start date. A conflict in a comparative does not
  contaminate unrelated later years.
  Inbox JSON may vary in formatting. Archive reads require the exact canonical
  envelope and receipt even if a locally rewritten pair still verifies its
  signatures. Reconcile the external inventory after any restore. Never derive
  missing receipts from local data. Check `tests/test_outlook_custody.py`.
- Configure a public organizational contact with `OUTLOOK_SEC_USER_AGENT` for
  the SEC facts and ticker providers before live use. Never put a credential there.
  Reject conflicting ticker-to-CIK mappings and mismatched Company Facts or
  submissions before caching or reusing them. Check stale profile and annual
  fallbacks against the available issuer mapping too. Exercise these paths
  with mock transport in `tests/test_providers_cache.py`. Separate clients
  sharing SEC access require independent identification and aggregate throttling.
  Recheck batch authority between forecasts. A cache hit may reuse packed
  statistics for an unchanged transactional revision until the next future
  event matures. Reverify custody every time. Above 500 shadow rows, the
  wire response carries ordered [live index, prior direction] pairs in
  `links`. For large directional bootstraps group exchangeable clusters by
  all per-origin counts and paired totals. Preserve seeds, draws and families.
- Use the [acceptance package](../../../docs/outlook-acceptance/README.md) for
  the 30 public calendar entries, administrator preflight, opt-in delivery
  mounts and external inventory. Check the four active windows immediately
  and the FY2026 dependencies before 01/01/2027. Run only the no-input
  `python -B -m scripts.outlook_preflight` as an agent outside synthetic tests.
  Never supply operational inputs, run the incident utility on production or
  treat a passing scope check as authority. Follow the [incident procedure](../../../docs/outlook-acceptance/incident.md).
  Keep `tests/test_outlook_incident.py` and `tests/test_outlook_operations.py`
  in the regression set. Guard import paths before loading the application
  with `isolated_runtime.require_pytest_runtime()` in test helpers.
- The [standalone collector](../../../collector/service.py) belongs only in independent custody.
  It cannot publish, grade or change a forecast. See the [activation report](../../../docs/outlook-acceptance/activation.md)
  for blinded orders, schedule pin, immutable storage, timestamping and fenced recovery.
  Use the [readiness dashboard](../../../docs/outlook-acceptance/readiness.html)
  for the public schedule and [operations guide](../../../docs/outlook-acceptance/season-operations.md)
  for the plan check, independent watchdog and fenced recovery. An unanswered
  expectation survives feed eviction, inventory loss, restart and window close.
  Never use a later receipt to clear a time conflict. Restore needs STOP and
  separate time-limited authority. A heartbeat proves neither source coverage
  nor a complete signed inventory. Verify only invented inputs with
  `tests/test_season_*.py` and `tests/test_review_outlook_v5.py`. Never use real orders, credentials, filings or
  backups through an agent. The installed v5 and prepared v6 remain separate.
- Check the [public schedule](../../../docs/outlook-acceptance/validation-24.md)
  with `python3 -I -B -S docs/outlook-acceptance/validate_schedule.py`.
  The [offline continuity diagnostic](../../../docs/outlook-acceptance/continuity.md)
  is for independent operators with an authenticated batch snapshot and a
  separate, expiring control. Agents use only invented fixtures under
  `tests/test_season_continuity.py`. Reused roots keep their original receipt,
  including roots fetched as other feeds’ later pages. Count only complete
  scans before close and preserve historical exceptions across restart.
  Batch sequence and format require exact integers. Even a zero exit leaves
  coverage unverified. Reconcile actual membership and dated receipts externally.
  Size sweeps with peers, older pages, retries and shared quota.

- Always run monitor verification via pytest under `tests/conftest.py`.
  Never import the app or browser fixtures from an unguarded helper.
  Include `tests/test_monitor_*.py` and the opt-in
  `tests/benchmark_outlook_monitor.py` and `tests/benchmark_outlook_recovery.py`
  when reproducing the load and recovery drills.
- Run `tests/test_outlook_monitor.py`, `tests/test_outlook_monitor_ui.py`,
  `tests/test_outlook_custody.py` and existing validation, filing, history and
  scheduler tests with isolated data. Check both languages and keyboard focus.

## F-012 quarterly research

[Cycle 17](../../../research/company-outlook/cycle-17/README.md) tested a
different event, a fall of more than 0.5 percentage points in the company’s
own operating margin. Repeating the trailing change matched 241/508 following
full years versus 255 for Q3 and 274 for the last annual change. Recasting
negative peer forecasts as warnings does not change their original target.
No production or validation credit. Keep the three research questions
separate, preserve all 2,111 pending forecasts and existing thresholds, and
keep the historical Helsinki challenge retired and the unused remainder
unopened. For direct company research use the
[financial field guide](../buffett-davidi-analysis/references/deterioration.md).

[Cycle 16](../../../research/company-outlook/cycle-16/README.md) is an
offline experiment with four horizons. Annual v6 and all existing gates
remain authoritative. Keep all 2,111 pending forecasts, overlaps, controls
and custody dates unchanged. The next wholly future Q1 and both wholly
future full years trailed Q3 alone. The current-year estimate incorporated
nine published months and beat repeating them by one hit in 723. Historical
experiments add zero validation observations. Separate operating deterioration
from relative direction and never load these research calls into the app.

[Cycle 8](../../../research/company-outlook/cycle-8/README.md) kept annual v6
and every live validation threshold intact. The quarterly additions are
research only. On the following Q1, adding both Q3 growth and margin
matched 346 of 744 final results, annual v6 matched 304 and Q3 alone
matched 458. All eight studies' historical outcomes are now known.
Do not infer annual performance from quarterly results or add research
observations to validation. Check comparative sales, business continuity
and [discontinued operations](../../../research/company-outlook/cycle-8/finance/README.md)
in the original statements before interpreting a change of direction.

Preserve the two [Q1 2027 panels](../../../research/company-outlook/cycle-8/prospective.md)
of 29 and 31 calls. Verify offline with
`./.venv/bin/python -B research/company-outlook/cycle-8/follow8.py`.
From 01/04/2027 use `--collect original` and `--collect screened` separately.
Review the first original Q1 filings through 30/06/2027 and use
`--inspect q1` for completed snapshots. Automatic comparisons still need
source review. Run `--inspect q2` and `--inspect annual` only after their
respective F-011 checks below. Missing or conflicting evidence gets no grade.

## F-011 research history

[Cycle 7](../../../research/company-outlook/cycle-7/README.md) retained v6
and all validation thresholds. Treat the seven studies' historical outcomes
as known. The nine-month direction matched 347 of 676 following Q2 results
versus 383 for Q3 alone. Estimating the largely reported year gave the
opposite ranking. No annual group was fully new. Never give quarterly,
implied Q4 or repeated annual comparisons fresh annual validation credit.
Check [accounting identity](../../../research/company-outlook/cycle-7/finance/identity.md)
in original filings. A reverse acquisition can change the business and
prior sales under an unchanged CIK. Verify event metadata against the text.

The [Q2 2027 follow-up](../../../research/company-outlook/cycle-7/prospective.md)
was chosen after historical grading. Preserve the 29 and 31 eligible calls
and their original peers separately. Use the first original 10-Q after
30/06/2027 through 30/09/2027 and review the standalone quarterly amounts.
For FY2026, after the separate original and cycle 5 and 6 checks, run
`./.venv/bin/python -B research/company-outlook/cycle-7/follow.py --annual original`
and the corresponding `--annual screened` check. Leave missing or conflicting
results ungraded. Keep both guidance panels separate from these comparisons.

[Cycle 6](../../../research/company-outlook/cycle-6/README.md) retained v6.
All six historical studies now have known outcomes. Keep the 110 primary
annual results distinct from 204 new targets with previously tested peers.
The research-only `change_persistence` rule changes repetition to neutral
when a company's annual net margin change relative to the median of peer
changes points the other way. On 38 final cases it corrected one repetition
and lost four. Do not count the [separate third quarters](../../../research/company-outlook/cycle-6/interim/README.md)
or the exploratory annual comparisons as new annual validation.

Check acquisitions and changes in control as of the forecast date. Maxim
had already been acquired before all three ungraded final primary calls.
Reconcile lease scope, issuance costs, maturities, and consolidated cash
spending in original statements. For example, [Knight-Swift](../../../research/company-outlook/cycle-6/finance/filings.md)
reported USD 819.150 million of purchases and USD 0.438 million of outlays
on assets held for sale. A generic tag substitution can reverse free cash
flow's sign.

Check [Amazon, eBay and Meta](../../../research/company-outlook/cycle-6/events/forward/README.md)
as a separate group from the three earlier software calls, with the same
31/03/2027 announcement and 30/04/2027 filing deadlines. Check the currency
basis of each guidance range and all four earlier results used to adjust it.
After each original annual refresh described below also compare the matching
[cycle 6 ledger](../../../research/company-outlook/cycle-6/reproduction.md#when-results-arrive)
with `./.venv/bin/python -B research/company-outlook/cycle-6/forward.py --compare original`
or `--compare screened` for the separate 50. A later comparison adds no new
observation. Keep all pending studies outside live history.

[Cycle 5](../../../research/company-outlook/cycle-5/README.md) retained v6.
The research rule `cash_persistence` changes a repeated direction
to neutral when free cash flow margin is on the opposite side of the peer
median. Distinguish this from the earlier `cash` check on v6 itself. Neither
rule changes the application score. On 297 final results the new rule gained
one match over repetition and trailed v6 by seven.

Check the [consolidated cash statement](../../../research/company-outlook/cycle-5/finance/forward.md)
before substituting investment tags. Distinguish physical and software
outlays, segment additions, advances and commitments. Reconcile [debt scope
and shared operations](../../../research/company-outlook/cycle-5/finance/filings.md)
against the notes. Separate principal, carrying amount and current maturities.
Matching sales with different net income can still indicate common control.
Preserve recorded inputs and review affected peers together.

The [cycle 3 review](../../../research/company-outlook/cycle-3/finance/README.md)
found that v6 can use investment income as sales for nonfinancial issuers.
Verify sales scope, including the comparison year and each peer, before
interpreting affected scores. Johnson Outdoors' 30/09/2022 report shows
USD 743.355 million in sales and USD 0.807 million in interest income.
The frozen model remains unchanged.

The [cycle 4 checks](../../../research/company-outlook/cycle-4/finance/economic.md)
also found a bank-income fallback applied to Tucows. For 31/12/2021, net
interest plus other income already containing that interest gave USD 10.426
million versus USD 304.337 million in sales. Check both fiscal years against
the consolidated statement. Separate registrant IDs can also describe the
same operations, as with Restaurant Brands International and its consolidated
partnership. Verify control and economic overlap before interpreting peer
results. The research screens and alternate peer order are not live rules.

Keep the [three quarterly guidance forecasts](../../../research/company-outlook/cycle-4/events/forward/README.md)
separate from annual results. Compare first releases through 31/03/2027
with the original filings through 30/04/2027. Retain the extra week in
Adobe's reported sales comparison. This study has no effect on the score.

Keep the two annual research ledgers recorded on 12/12/2026 separate. Preserve their
CIKs, peers, accessions, eligibility rules and 06/03/2028 deadline. From the
repository root, check on a later day with
`./.venv/bin/python research/company-outlook/cycle-2/followup.py --refresh`
for the [original 95](../../../research/company-outlook/cycle-2/forward-predictions.csv)
and `./.venv/bin/python research/company-outlook/cycle-3/settle.py --refresh`
for the [additional 50](../../../research/company-outlook/cycle-3/prospective.md).
Only the latter requires unambiguous sales at both dates. Both write separate
local research snapshots. Missing or late evidence leaves the group ungraded.
After each refresh, compare the separate [cycle 5 predictions](../../../research/company-outlook/cycle-5/reproduction.md#when-results-arrive)
with the corresponding snapshot using
`./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare original`
for the 95 or
`./.venv/bin/python -B research/company-outlook/cycle-5/shadow.py --compare screened`
for the 50. These comparisons read the original results and add no observations.
Never import research calls or simulations into live history or validation.

## Recheck and release

Use temporary `DATA_DIR` and `CONFIG_PATH=config.example.yaml` before imports.
Relevant regressions include `test_outlook_evidence_v6.py`,
`test_outlook_simulations.py`, `test_company_outlook_recent.py`, `test_outlook_scoring_v5.py`,
`test_sec_financial_periods.py`, `test_outlook_validation.py`, `test_company_outlook_accuracy.py`,
`test_company_report_check_history.py` and the v5 frontend tests. Test raw report
periods/revisions/debt, missing-data masks, equal/endpoint scores, context-only
changes, frozen-cohort outages/retry, legacy preservation, and genuine prospective
validation alongside repeated/calibration/mixed-model exclusions.

Use independent QA before release. Explicit user commit/deploy requests use the
repository's scoped `scripts/commit-and-deploy.sh` workflow.

Primary methodological references: [SEC fact periods and filing data](https://www.sec.gov/search-filings/edgar-application-programming-interfaces),
[CFA financial analysis](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques),
and [CFA chronological backtesting and bias](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/backtesting-and-simulation).
These sources do not endorse the app's declared weights or thresholds.

## Collections and remaining exposure

Keep the relative peer classification separate from any absolute event. Assess signed collections, remaining costs and calendar exposure as research diagnostics outside the implemented scoring formula. See [worked examples and counterexamples](../buffett-davidi-analysis/references/collections.md).

## Testing a recovery

Cycle 20 is historical research only. Three profitable quarters with nondecreasing year-over-year sales and margins removed 18 false alarms and 18 correct US warnings, including Kronos. Earlier-quarter reminders recovered three severe cases at the cost of 51 additional false alarms. Keep these outcomes separate from the native peer contract, scoring weights, pending forecasts and both reliability gates. See [Cycle 20](../../../research/company-outlook/cycle-20/README.md).

See [recovery tests and counterexamples](../buffett-davidi-analysis/references/recovery.md).

## Historical warning triage

Cycle 21 supplies zero prospective observations and changes no production formula. The divergent-peer withdrawal saved 14 false alarms at a cost of 13 US detections, then lost a serious case in Brazil. Red alone detected 13 of 53 serious US events. Count all yellow and red investigations. Keep the original peer-relative horizon, eligibility, sequence, at least 30 distinct eligible observations and both 75% gates, including the unrounded lower 95% Wilson bound. [Study and rejection record](../../../research/company-outlook/cycle-21/README.md).

See [worked cases on warning reviews, funding and ownership](../buffett-davidi-analysis/references/triage.md).

## Evidence after the pressure reminder

Cycle 22 leaves the production formula and original validation sequence unchanged. The 51/53 US serious detections accompanied 286/665 correct decisions overall. No new rule reduced false alarms reliably without sacrificing the required detections. New historical blocks are now exposed and provide zero prospective credit. [Cycle 22 evidence and limitations](../quantitative-research-and-model-validation/references/cycle-22.md).

## Local discovery loop after Cycle 22

Before and after a run, use `python3 research/company-outlook/cycle-22/loop/run.py compare`
for the actual cycle, checkpoint, saved prompt and [cycle comparisons](../../../research/company-outlook/cycle-22/loop/comparison-history.md).
Compare reviewed changes for A, B and C separately against the previous
attempt and the best relevant controls. Include paired counts, tradeoffs
and uncertainty. Missing comparisons stay unknown. Distinguish evidence
from model gains. Explain the next test and its stop condition, or why
to redirect or stop. After every independent review a separate Research
Director (GPT-6.3 Astra High, supplied record only) chooses continue, correct,
redirect, abandon, escalate or stop. Inspect `director.json`, the original QA
verdict and the actual pause reason separately. The Director cannot promote
a model or award progress. Only Correct can advance a rejection, preserving
the exact QA prompt plus Director guidance and requiring a fresh review.
A QA redirect requires a passed review and a Director redirect or abandonment
to proceed automatically. The Director ranks one alternative for each of
A, B and C. A passed, exhausted line can move to the first viable alternative
through Abandon or Redirect. The program Stop decision requires no viable
alternative. Retiring a hypothesis never clears the stagnation count.
Escalation, stops, QA blocks and run limits prevent automatic continuation.
For a separately authorized new question at an archived pause, run
`python3 research/company-outlook/cycle-22/loop/run.py redirect --prompt-file PATH`
after `compare`. Keep the earlier correction and verdict in the archive.
Never use this to replace a pending checkpoint or approve rejected work.
Verify the ranked alternatives, actual pause and `run.json` context against
the question. Test with the isolated controller suite below. Answer an escalation with
a steering note before explicit Resume. Historical archives remain unchanged. Research folders
and older handoffs can lag the controller. After every archived cycle,
including rejected and blocked reviews, the default controller updates the
F-011 and F-012 summaries and marked sections in `BACKLOG.md`. Keep manual
notes outside the markers. Check the startup tables with
`python3 scripts/show-codex-backlog.py`. If `backlog_pending` persists,
check the markers and permissions and run the same controller with
`sync-backlog` to retry without resuming research. If `backlog_conflict`
identifies a missing archive, restore the matching journal before proceeding.
Test journals stay isolated.

Use the [research controller guide](../../../research/company-outlook/cycle-22/loop/README.md) and [charter](../../../research/company-outlook/cycle-22/loop/charter.md) for the separate local operator tool. From the repository root, `python3 research/company-outlook/cycle-22/loop/run.py` opens a loopback server without starting a study. Open the printed HTTP address in a browser on that computer. Both `localhost` and `127.0.0.1` work on the printed port. Use the same hostname throughout a session. Start uses the editable [default research prompt](../../../research/company-outlook/cycle-22/loop/default-prompt.md) when the prompt is omitted or blank. A custom prompt takes precedence. Use the same default when the user asks to run the researcher without supplying a task. Resume preserves saved corrections and unfinished work. Research and QA run in separate Codex sessions. Keep prompts public. The local SQLite journal holds the immutable charter, per-stage checkpoints, steering, versioned proposals, rejections and next prompt. A web action or a passing review cannot certify a financial result.

Use `stop` to finish and save the active cycle before halting. Closing the tab or panel leaves work running. Verify stop during archive creation as well as during model calls. Explicit `resume` retries only an unfinished stage, honoring any saved stop, or begins the next cycle after a completed package. Regression tests run with `python3 -B -m unittest discover -s research/company-outlook/cycle-22/loop/tests` using isolated stubs. Model implementations remain untrusted text. All loop output is discovery with zero prospective credit. Preserve incumbent references, frozen evidence, the native gates and pending forecasts. There is no automatic promotion.

### Director campaign safeguards

The [Cycles 28–30 research campaign](../../../research/company-outlook/cycle-22/loop/README.md#research-director-campaign-for-cycles-2830) is a separate local discovery workflow. Use the numbered campaign command only within the authorized scope and after reviewing the prior archive, available evidence, predeclared comparison and actual pause. Keep the exact archived objections and the cumulative stagnation count. A new reference or a fallback-only decision cannot establish predictive improvement. Require fresh independent QA, a separate Director decision and comparison and backlog verification at each boundary. Resume only an unfinished campaign checkpoint with its original settings and budget. Stop at any mandatory block or after Cycle 30. Review all objectives independently at closure. This workflow grants no release, registration, settlement or access to pending or protected evidence.
