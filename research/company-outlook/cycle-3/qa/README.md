# Independent QA review

12/12/2026 · F-011 cycle 3 · Local research · Working tree based on `dcd745e`

**Keep v6 and keep F-011 open.** The evidence supports this research decision. Cash confirmation improved on v6 by 14 hits in 414 final cases but trailed persistence by seven. No four-digit industry had 30 graded cases. The largest had 29, so the industry regression check remains inconclusive. These are accounting comparisons. They carry no weight in prospective validation.

I derived expectations from the [fixed study plan](../protocol.md), the [model contract](../../../../.agents/skills/company-outlook-model/SKILL.md) and original-accession evidence. I opened the annual data after notification that both sets of forecasts had been frozen. I used separate calculation code with no application imports for the historical checks. The timestamps and hashes record local sequencing. They cannot independently certify what anyone saw before a file was saved.

## Findings

| Check | Independent result |
| --- | --- |
| [Source and timing](archive.py) | Reconstructed the samples from 61 SEC quarterly rosters. Checked exclusions of 132 first-review issuers, all 1,467 issuers attempted in the second review and the five event-study issuers. Matched 11,270 baselines, 1,253 subsequent records including explicit absences, and 534 additional prospective baselines to the source archives. I checked original filings, USD facts, source hashes, first eligible accessions, outcome deadlines and the gap between early and final samples. |
| [Eligibility and grading](annual.py) | Independently computed the seven financial measures, peer ordering, threshold decisions, each candidate and the joint growth and margin outcome. All 1,215 annual calls reconciled. The 545 early and 414 final grades cover 399 issuers in 79 industries. All 256 unavailable outcomes stayed outside the accuracy counts. No duplicate issuer and outcome period entered the comparison. |
| [Comparisons](statistics_check.py) | Matched 2,137 batch summaries, the 24 rules on their covered cases, class counts, false positives and negatives, balanced accuracy, macro F1, reversals and 5,000 paired resamples by each of issuer, industry and year. Repeating last year's direction had 218 hits, cash 211, v6 197 and neutral 192. The issuer interval for cash improvement over v6 was +0.23 to +6.77 percentage points. If all 78 missing final comparisons settled, 16 disagreements could move the all-call gain anywhere from −0.41 to +6.10 points. |
| [Controls and disclosure study](checks.py) | All 1,575 distinct synthetic statements matched my decimal calculations, including both capital-spending signs. Checked hashes and values in 89 archived exhibits and the 85 scheduled Item 2.02 announcements. Rebuilt the 80 quarterly forecasts, settlements strictly before the issue date, errors, classifications, subgroup results, four numeric updates and the exclusion of one update without a revised range. The final midpoint advantage over the strongest simple rule was 0.585 points against a one-point requirement. Correction improved error by 0.713 points but helped only four of five issuers. Both decisions remain negative. |
| [Forward records](ledgers.py) | Matched each original forecast and the new, disjoint [50-call panel](../prospective.md) on its own rules. The original 95 include 14 disagreements between cash and v6. Ten issuers reported distinct total and contract revenue, touching 30 original forecasts. These measures can legitimately differ. The new screen required unambiguous sales and produced 50 calls from 534 attempts in 14 industries, with ten cash disagreements. Both panels remain entirely pending. |
| [Recovery](recovery.py) | After review, the new checker isolated submissions and facts outages and let incomplete first filings gain missing evidence. Four temporary, fully synthetic refreshes graded 40, 46, 50 and 50 cases. A changed comparison value could not replace an earlier fact. The first accession survived a second original filing and an amendment. Completed observations required no new request. Altering either grades or archived observations caused verification to reject the snapshot. The separate study tests also covered late, conflicting and same-day observations. |

## Measurement risk

The implementation can use investment income as a nonfinancial issuer's sales. For example, [Johnson Outdoors’ original 10-K](https://www.sec.gov/Archives/edgar/data/788329/000114036122045097/jout-20220930.htm) reported USD 743.355 million of sales and USD 0.807 million of interest income. The latter entered v6. Recomputing the 30/06/2023 baseline with sales and fixed peers changed 77.3 positive to 47.3 neutral. The historical replay preserves the original model. Its affected scores need separate correction before reliance.

I checked both years of each baseline and outcome for every member. Whole-group exclusion removes 12 early and six final grades. Counting exposures through the alternative peer order as well would remove another nine final comparisons. My [accounting sensitivity checks](ledgers.py) reproduced the [source substitutions and exclusions](../finance/revenue-sensitivity.csv), including the stricter sales screen. On the 408 final grades after direct exclusions, cash matched 206, v6 193 and persistence 215. The issuer interval fell to −0.24 to +6.51 points. On 342 with unambiguous sales, those counts were 176, 165 and 184. Removing problematic groups cannot repair the original selection process. I matched all 959 [annual review records](../annual-review.csv), each member’s sales flags and all 24 [screened comparisons](../review-metrics.csv), including their cluster intervals.

I also reproduced the [random change comparison](../finance/selection.csv) and the [five-company cash and debt calculations](../finance/reconciliation.csv). I spot-checked [lululemon's range](https://www.sec.gov/Archives/edgar/data/1397187/000139718724000040/lulu-20241027xex991.htm) against its [quarterly sales](https://www.sec.gov/Archives/edgar/data/1397187/000139718725000012/lulu-20250202xex991.htm) and [Jabil's revised guidance](https://investors.jabil.com/news/news-details/2023/Jabil-Updates-Fiscal-2024-Outlook/default.aspx) against its [result](https://www.sec.gov/Archives/edgar/data/898293/000119312523294910/d887670dex991.htm). Jabil's advance range for the following quarter recurred at the scheduled announcement. Counting it once is consistent with the protocol.

## Interactive comparison

The [summary](../README.md) and [offline chart](../report/index.html) match the historical data. The initial view removes six groups that used investment income as sales, leaving 408 final comparisons. The original sample restores all 414. In a disposable Chrome 157 profile with networking disabled, I checked **48 combinations** across 320 and 390 CSS pixels with mobile emulation and desktop widths of 768 and 1,440. Each width covered both languages, both periods and all three sales filters. I checked visible bar lengths, counts, percentages, interval signs and positions, classification errors, reversals and the expanded table. Tab and Enter reached the controls and opened the table. Switching language preserved the selected sample, period and open table. Desktop and narrow screenshots showed readable values and correct Hebrew direction. The chart owner’s separate 72-state check passed as well. These were browser checks without physical-device or assistive-technology testing.

## Regression and scope

The focused suite passed all **205** tests with 101 deprecation warnings. It covered dated SEC data, saved history and retry behavior, legacy contracts, validation, English and Hebrew renderings, and localization. I verified the bilingual Help and the live policy of at least 30 prospective observations, at least 75% matched directions and a 95% Wilson lower bound of at least 75%. The unrelated risk-chat browser test hit a page-initialization timeout in the coordinator’s first full run. My independent isolated rerun passed with 45 deprecation warnings. A single rerun cannot establish the cause. The coordinator reports the full-suite result separately.

I used Python 3.14.4 and NumPy 2.5.4. Application tests used isolated fixtures and the example configuration. I did not inspect live user history, modify runtime portfolio data, or change the application. These checks do not establish future accuracy, certify every economic classification, or authorize a release. The next evidence must come from genuinely later filings for the original groups. Neither research panel is a monitoring schedule.

## Reproduction

Run from the repository root with assertions enabled. The first block uses portable inputs and temporary synthetic fixtures.

```bash
qa=research/company-outlook/cycle-3/qa
for check in checks annual statistics_check ledgers recovery; do
  ./.venv/bin/python -B "$qa/$check.py" || exit 1
done
./.venv/bin/python -B "$qa/browser.py"
./.venv/bin/python -B research/company-outlook/cycle-3/report/check.py
./.venv/bin/python -B research/company-outlook/cycle-2/check_followup.py
./.venv/bin/python -B research/company-outlook/cycle-3/check_settlement.py
./.venv/bin/python -m pytest -q tests/test_*outlook*.py tests/test_hebrew_localization.py \
  tests/test_company_report_check_history.py tests/test_sec_financial_periods.py
./.venv/bin/python -m pytest -q \
  tests/test_risk_chat_independent_qa.py::test_actual_authenticated_browser_question_funding_preview_and_explicit_save
```

The second block needs the local public SEC archives in `.runtime/f011-cycle2`, `.runtime/f011-cycle3` and `.runtime/f011-cycle3-events`. The last command reproduces the recording-day check only.

```bash
qa=research/company-outlook/cycle-3/qa
./.venv/bin/python -B "$qa/archive.py"
./.venv/bin/python -B "$qa/checks.py" --archives
./.venv/bin/python -B "$qa/ledgers.py" --archives
./.venv/bin/python -B research/company-outlook/cycle-2/followup.py
```
