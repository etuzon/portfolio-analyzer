# Company Outlook · Cycle 19 research prompt

Continue Company Outlook research from Cycle 18. Work autonomously in English. Act as a skeptical financial researcher, forensic accountant, business analyst and long-term investor. Complete the research, implementation and independent verification that can reasonably be performed now. Do not stop at a plan.

**Which public disclosures would have warned us about serious deterioration that production v6 or the latest quarter missed? How much earlier would we have known, how many additional healthy companies would we have flagged, and would acting on that information have improved investment decisions?**

Our long-term objective remains at least 75% reliable prediction accuracy. Keep every existing validation gate. Give particular attention to missed transitions from operating profit to loss. A method can raise accuracy simply by warning less often.

## 1. Establish what must be improved

Review the published results of Cycles 1–18, the [Cycle 17 prompt](../cycle-17/request.md), [Cycle 18 mandate](../cycle-18/request.md), [history](../cycle-18/history.md), [results](../cycle-18/README.md), [financial investigations](../cycle-18/forensics.md), [Israeli cases](../cycle-18/finance/israel.md), [financial review](../cycle-18/finance/review.md), [independent QA](../cycle-18/qa/README.md) and current permanent skills. Reconcile the following figures with the [decision records](../cycle-18/switches.csv) and [database](../cycle-18/evidence.sqlite3) before developing new methods.

| Same 69 historical decisions | Correct | Declines caught out of 21 | Profit-to-loss cases caught out of 8 | False alarms |
|---|---:|---:|---:|---:|
| v6 negative peer outlook | 41 | 3 | 2 | 10 |
| Cycle 17 early warning | 32 | 9 | 5 | 25 |
| Cycle 18 contract warning | 41 | 5 | 3 | 12 |
| Latest quarter | 38 | 12 | 7 | 22 |
| Never warn | 48 | 0 | 0 | 0 |

Cycle 18 issued only 87 calls in 781 attempts. Only 69 had every comparator and an outcome. Relative to v6 it added two detections and two net false alarms. Relative to the latest quarter it gained three detections, lost ten and reduced false alarms by ten net. Investigate those individual disagreements. Explain which correct calls had a plausible causal basis and which may have been coincidences. Prior results are exposed historical evidence. They cannot validate Cycle 19.

Production v6 predicts relative performance against peers. Keep its native evaluation intact. Separately evaluate its stored negative calls as warnings of absolute deterioration. If a genuinely different v6 early-warning output exists, document its definition and evaluate it separately.

## 2. Keep three independent research questions

1. **Financial Early Warning is the priority.** Preserve the primary event of a consolidated operating-margin decline strictly greater than 0.5 percentage points in the next full financial year. Separately evaluate profit turning to loss, substantial operating cash flow deterioration, earnings declines, refinancing difficulty and distress. Preserve existing definitions and report any new exploratory definitions separately.
2. **Business Quality.** Assess sustainable owner earnings, pricing power, competitive advantage, incremental returns on capital, management execution and whether recovery is achievable and financed.
3. **Growth Forecast.** Build company-specific forecasts from units, realized prices, mix, available capacity, commitments, variable costs and fixed costs. Measure errors for organic and reported revenue, operating profit, net income, EPS and margins where supported.

Separate the next quarter, remaining unreported portion of the current year, current full year, next full year and longer horizons. Show exactly which periods were already public. Keep the three models separate.

## 3. Test the underlying economic mechanisms

Start with collections. In Cycle 18 rising bad-debt write-offs gained five net detections for two net extra false alarms on 36 comparisons against the latest quarter. Rising current contract assets gained ten for fifteen on 83. Warranty accruals gained three for one on 31. These small, different samples generated hypotheses. Seek independent evidence that could disprove each one.

| Priority | What to investigate | What could explain a false alarm |
|---|---|---|
| Customer payments | Receivables aging, overdue balances, disputes, changed terms, credit losses, write-offs, factoring and subsequent collections | Growth, seasonality, acquisition effects or losses already recognized |
| Contract profitability | Unbilled work, acceptance rights, unapproved changes, remaining fixed-price costs, cost revisions, warranties and provisions | Ordinary milestones, reimbursable costs or losses already accrued |
| Liquidity | Unrestricted cash, actual drawable credit, covenants, collateral, monthly maturities, interest, leases and binding support | Committed financing or a temporary working-capital peak |
| Customer dependency | Concentration, manufacturing transfers, cancellations, guaranteed volumes, replacement orders and customer-funded inventory | Replacement sales, deliberate exit from low-margin work or temporary timing changes |
| Operating leverage | Price reset dates, input costs, volumes, utilization, mix, inventory aging and fixed costs | Contractual cost recovery, hedging or an already completed shutdown |
| Management and industry | Original guidance, revisions, missed milestones, capital allocation, competitor demand, FX, rates and supply shocks | A common industry shock, an accounting change or a recovery already funded |

For each factor document the mechanism, first observable date, formula, units, affected business, expected timing, missing-data policy and counterexample. Trace the path from a specific disclosure to the amount of future profit or cash at risk. Distinguish exposure still outstanding from damage already in the accounts. Where feasible, calculate what volume, selling price, cost recovery or financing would prevent deterioration. Mark unobservable inputs as unknown.

## 4. Obtain genuinely new evidence

Build a dated roster before looking at outcomes. Prioritize original Israeli and international disclosures across independent company groups, industries and economic periods. Include failures, acquisitions, delistings and recoveries. Preserve unresolved observations and explain attrition. Keep outcome-selected forensic cases separate from performance estimates.

Read original financial statements, notes, auditor reports, agreements, dated announcements, management discussions and guidance. Record direct links, publication and acceptance dates, statement locations, raw amounts and units. Verify consolidated revenue, operating income, scale, fiscal calendar, prior-year comparatives, corporate actions, accounting changes, duplicates and shared accessions. Investigate extremes individually. Apply corrections to all affected models and controls and preserve before-and-after results.

For every major miss and false alarm reconstruct the earliest public clue, what remained uncertain, when ordinary financial measures first warned, when the market could have reacted and how later evidence confirmed or contradicted it. Include healthy companies with the same clue. Give special attention to Israeli industrial and export businesses, workforce disruption, exchange rates, funding and local demand.

Investigate new Warren Buffett and Ishay Davidi/FIMI decisions using original explanations and counterexamples. Cover successes, failures, excessive purchase prices and missed opportunities. Distinguish changes a controlling investor could execute from benefits a minority investor could realistically capture. Neither reputation nor ownership establishes future performance.

## 5. Test whether the new information actually helps

Before grading, freeze a local historical protocol covering hypotheses, dates, eligibility, formulas, thresholds, controls, missing data and verdict criteria. Preserve the prediction file before attaching outcomes. Assign independent QA to hold back genuinely new company groups and time periods. Use the new evaluation sample once after methods are frozen. Disclose prior exposure and any leakage. If a clean independent test is infeasible, report the evidence gap.

Test each factor alone first. Then, where justified, separately test whether a factor could add a warning when v6 or the latest quarter was silent. Show whether it can safely resolve an existing false alarm without suppressing a true warning. Check mathematical duplicates. Avoid arbitrary weights, tuning to 75% and choosing a winner after inspecting evaluation outcomes. Compare transparent methods with simple statistical controls and machine learning only where independent evidence supports it.

Compare v6, v7, Cycles 17 and 18, latest quarter, nine months, previous year, simple historical and sector benchmarks, always warn and never warn. Use identical issuers, dates, horizons and outcomes for each comparison. Show both the common sample and broader paired samples, with issuance and abstentions across the full roster. Never count missing evidence as healthy.

Report correct calls, accuracy, balanced accuracy, precision, recall, missed deterioration, severe misses, false alarms, coverage and uncertainty by industry, economic environment, company group and year. Show newly detected and newly missed cases separately, plus alarms added and removed. Test whether results survive removing dominant groups and years. Evaluate selective high-confidence warnings with their lost coverage. Account for repeated testing and correlated observations.

Measure lead time against the first public deterioration evidence and the benchmark warning as well as the later annual filing. Quantify extra reviews per additional detection and break-even error costs without inventing loss weights. Separately evaluate investment consequences using a predefined feasible action, first tradable price after disclosure, security class, dividends, costs, exits and an appropriate alternative. Report where reliable return evidence is unavailable.

## 6. Verification, learning and deliverables

Use the maintained Accounts Manager and principal engineering triad skills. Assign a dedicated principal financial analyst and a separate independent QA agent. Use buffett-davidi-analysis, company-report-industry-outlook, financial-data-quality, business-economics-and-competition, equity-valuation-and-financial-modeling, fixed-income-and-credit-analysis, quantitative-research-and-model-validation and other relevant financial skills. Require both reviewers to seek reasons to reject the findings. Independently check original evidence, accounting, timestamps, calculations and interpretation. Resolve defects and repeat verification. Software tests alone cannot establish financial reliability.

Produce an interactive English and Hebrew report with a concise executive conclusion, comparisons against v6 and prior warnings, factor contributions, individual predictions, company timelines, Israeli and investor investigations, direct sources, uncertainty, rejected methods and Cycle 20 recommendations. Supply the underlying database, source records, reproducible calculations and independent reviews. Update relevant permanent financial skills with verified lessons and counterexamples for standalone analysis outside Accounts Manager.

End with a clear decision for each tested method. Identify what investors could reasonably use today for further investigation, what remains experimental, what should be rejected and what evidence would change that judgment. If the objective remains unmet, say so plainly.

## 7. Preserve existing work

Work locally in `research/company-outlook/cycle-19/` and the relevant maintained skills. Preserve earlier cycles, production v6, experimental v7, all 2,111 pending forecasts, existing commitments, the minimum of 30 distinct eligible cases, both 75% gates including the Wilson lower bound and all study-specific safeguards. Keep Cycle 17’s Finnish evaluation and Cycle 18’s independent challenges retired. Leave every existing protected or unopened data set untouched. Follow the [existing custody rules](../cycle-13/handoff.md).

Do not commit, push, deploy, modify production, settle pending forecasts, schedule checks or create new prospective registrations without my explicit approval. Preserve unrelated edits. Work autonomously within these boundaries and retain every negative finding.
