# Independent QA review

**Ready for the local cycle 5 research record. Keep v6 and leave F-011 open.** The extra cash-flow test corrected 17 errors, lost 16 correct forecasts and remained wrong twice among the 35 graded changes from repetition. It matched seven fewer directions than v6. There is no support here for a model change or for adding research observations to application validation.

12/12/2026 · Local worktree based on `dcd745e` with the existing v6 edits. I checked the [annual](../protocol.md), [accounting](../finance/diagnostic.md), [dependence](../finance/dependence.md) and [guidance](../events/protocol.md) rules against the [model contract](../../../../.agents/skills/company-outlook-model/SKILL.md). I reviewed each study's new historical evidence only after notification that its results were sealed.

## Annual replay

| Check | Evidence |
| --- | --- |
| [Raw archives](sources_check.py) | Rebuilt 61 filing rosters and the 3,375-member 2026 roster. Verified 8,169 issuer archives against 45,284 baseline and outcome records including explicit absences. A separate [rejected response](../rejected.csv) lacked the requested issuer identifier. Three Flora Growth attempts remained unavailable. |
| [Timing and scoring](accounting.py) | Verified five dated receipts in order, the gap between the last early deadline and the first final forecast, the first eligible annual filing or its absence, two years of supported sales, exact balance dates, fiscal alignment, all seven components, both peer orders and the fixed outcome groups. The duplicate screen excluded 33 early and six final attempts. |
| [Eligibility](eligibility.py) | Of 44,437 attempts, 833 yielded forecasts. Of these, 591 had complete comparable results and 242 remained ungraded. Missing debt was the only missing metric in 2,345 final attempts passing the sales screen. The eligibility ceilings grant no scores or grades. |
| [Performance](decisions.py) | Reproduced 5,984 batches, 25 methods per period, 194 matched summaries, class counts, false positives and negatives, severe reversals, subgroup checks, gate decisions and 5,000 paired resamples per grouping by issuer, industry and year. |
| [Financial sensitivities](finance_check.py) | Reproduced the operating-cash comparison, alternate capital spending and matched debt pairs. A separate connectivity check found 48 early and 52 final groups sharing evidence. The largest final group contained 35 grades. |

| Annual results | Calls | Grades | Cash filter | v6 | Repetition | Neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Early | 444 | 294 | 146 | 136 | 137 | 149 |
| Final | 389 | 297 | 116 | 123 | 115 | 139 |

The final gain against repetition was 0.34 percentage points with an issuer interval of −3.19 to +3.75. Against v6 the difference was −2.36 points with an interval of −9.16 to +4.33. Severe reversals fell from 25 for v6 to 13, but balanced accuracy fell from 42.69% to 34.00% and macro F1 from 41.53% to 33.76%. The 2020 and 2023 results breached the five-point limit. There were 45 disagreements with v6 among 92 unresolved final forecasts. Assigning every disagreement against or for the candidate bounds its difference over all 389 calls at −13.37 to +9.77 points.

No graded target and outcome period duplicated a previous grade. The 70 early and 55 final groups without any previously used baseline result accession fell to 10 and 13 when also excluding this cycle's baseline accessions. On the 55 final groups, the cash filter matched 23 and v6 matched 29. Local receipts support consistency and sequence without external timestamp attestation. Prior exposure, shared peers, archive reprocessing and uneven missingness limit generalization. I checked the 2020 inputs against the original [May employment report](https://www.bls.gov/news.release/archives/empsit_06052020.htm) and [June rate decision](https://www.federalreserve.gov/newsevents/pressreleases/monetary20200610a.htm).

### Financial interpretation

[Advanced Emissions Solutions](https://www.sec.gov/Archives/edgar/data/1515156/000151515621000010/ades-20201231.htm) reported USD 5.445 million excluding current maturities of 18.441 million. The matched amounts sum to 23.886 million. [GoodRx](https://www.sec.gov/Archives/edgar/data/1809519/000156459021012614/gdrx-10k_20201231.htm) showed 681.126 million in principal and 666.917 million after discounts and costs. Substituting matched components across each fixed group changed scores from 36.0 to 34.0 and from 34.7 to 35.1 respectively. Those differences illustrate why one cannot treat every alternate amount as a correction.

My initial check assumed that all six negative current debt facts had a noncurrent counterpart. The [four reconciliations](../finance/signed-debt.csv) had one. Spartan Stores and Famous Dave’s did not. I corrected the check and confirmed that both calculations used the direct total in all six cases.

I also reproduced the [Life Time comparison](../finance/filings-inputs.csv). Operating cash of USD 575.117 million less capital spending of 524.535 million left 50.582 million. [The company](https://www.sec.gov/Archives/edgar/data/1869198/000186919825000009/lth-20241231.htm) included sale-leaseback proceeds and land sales to reach 273.580 million. Substituting that amount alone reverses the cash rule’s neutral call to positive. This check left the original prediction unchanged.

[Prior and pending comparisons](prior_reports.py) matched six earlier spending scenarios and the 12 original and three screened calls exposed to competing spending tags. I checked [WEX's advance](https://www.sec.gov/Archives/edgar/data/1309108/000130910826000010/wex-20251231.htm) and [Douglas Dynamics' reconciliation](https://www.sec.gov/Archives/edgar/data/1287213/000143774926005316/plow20251231_10k.htm). The latter's operating cash of USD 74.690 million less 11.133 million in spending gives 63.557 million. These sensitivities leave the sealed ledgers intact.

The exact-amount screen missed common control. I checked the [Cinemark Holdings](https://www.sec.gov/Archives/edgar/data/1385280/000156459021009190/cnk-10k_20201231.htm) and [Clearway Energy](https://www.sec.gov/Archives/edgar/data/1567683/000156768322000006/cwen-20211231.htm) filings. Removing final groups containing both members of either pair leaves 116 cash matches and 123 v6 matches in 289 comparisons. Excluding either entity in any year leaves 108 versus 116 in 275. These post hoc checks preserve the original decision. They cannot establish that every other pair is independent.

## Synthetic and open forecasts

[Exact fractions](controls.py) reproduced v6, repetition and the cash filter on all 2,940 different combinations of raw amounts. They produced 1,960 distinct vectors of seven inputs after deducting investment. The filter changed 96 positive and 96 negative calls to neutral. I checked missing amounts, invalid gaps, numbers immediately around the tolerance and repeated filing values. On the earlier 3,331 calls, free cash flow disagreed with repetition 480 times and v6 pointed in the opposite direction only five times. These counts say nothing about accuracy.

[The original forecasts](pending.py) remain separate and pending. I reproduced their v6 directions, cash differences and new cash-filtered calls from their original USD figures. The new filter differs from repetition on 19 of 95 original and 10 of 50 screened cases. [Simulated snapshots](snapshots.py) with a missing peer and a conflicting sales line retained 92 and 44 grades respectively under the two distinct rules. I rechecked dates, retries, first-filing preservation and damaged snapshots in temporary folders. The checks made no real refresh. Use the original 06/03/2028 deadline.

I also checked the three open quarterly software estimates against 18 archived releases and four strictly earlier settled ratios per issuer. The [tie points](../quarterly-thresholds.csv) against the midpoint are above all three published ranges. Each equals the average of the two estimates because the same positive realized sales denominator would apply to both absolute percentage errors. Preserve Adobe’s extra week, first releases through 31/03/2027 and filings through 30/04/2027. No forecast in these research ledgers counts toward application validation.

## Quarterly evidence

[The independent replay](quarterly.py) matched all 48 semiconductor comparisons and 121 summaries from 51 earnings releases. I verified 91 consolidated USD facts in 71 original filings, extracted real scale and fiscal dates, checked the covers including the Applied Materials indexing discrepancy, and recomputed the four strictly earlier ratios, sales errors, direction and range hits. Correcting the midpoint reduced final mean absolute percentage error from 3.24% to 2.51% but increased it at Applied Materials. That fails the requirement to help all three firms. Management’s original midpoint passed its separate comparison with three simple forecasts. [The overlap check](quarterly_sensitivity.py) matched all 48 document histories and 61 exploratory samples. Shared reports and industry shocks limit independence.

Of 20 additional filings, five updated current-quarter guidance and two supplied new ranges. I checked the [Applied Materials](https://www.investing.com/news/stock-market-news/applied-materials-cuts-fourthquarter-revenue-estimate-2910933) and [Micron](https://www.investing.com/news/stock-market-news/micron-technology-raises-fourthquarter-results-forecast-4182863) Reuters reports against those revisions. They repeat the same ranges. Neither creates another grade. The search cannot exclude updates outside the stated SEC item screen.

## Application checks

The focused regression suite passed 226 tests with 105 deprecation warnings from `datetime.utcnow()`. I checked saved and retryable history, legacy versions, language behavior, original report periods, the banner range suite, and English and Hebrew Help against the prospective validation gate. The minimum is 30 distinct eligible observations, a 75% match rate and a 95% Wilson lower bound of at least 75%. With 30 observations, 27 matches give a 74.38% lower bound and 28 give 78.68%. These are synthetic checks. The coordinator reports the full regression separately. There was no access to live accounts or saved user data.

[Offline Chrome 157](offline.py) passed all 64 combinations of English and Hebrew, early and final, four samples and widths of 320, 390, 768 and 1,440 CSS pixels. I checked keyboard focus, expansion, language switching, selection persistence, RTL, visible counts, bars, table entries, the signed difference against repetition, the 95% interval and the separate quarterly and pending text. Representative mobile and desktop screenshots were legible. I retested the revised introduction and Hebrew result summary. This used emulation, with no physical device or assistive technology review.

## Reproduction

Run from the repository root with assertions enabled. Tested with Python 3.14.4 and NumPy 2.5.4. The report check also uses the project's Chrome test fixture. The original [cycle 3](../../cycle-3/qa/annual.py) and [cycle 4](../../cycle-4/qa/financial.py) QA utilities provide unchanged evidence readers and calculations. The independent historical replay does not import the application or the study's scoring engine. Simulated snapshot checks exercise isolated application routines.

```bash
qa=research/company-outlook/cycle-5/qa
for check in controls pending snapshots accounting decisions eligibility quarterly quarterly_sensitivity finance_check prior_reports offline; do
  ./.venv/bin/python -B "$qa/$check.py" || exit 1
done
./.venv/bin/python -B research/company-outlook/cycle-4/qa/followups.py
./.venv/bin/python -B research/company-outlook/cycle-2/check_followup.py
./.venv/bin/python -B research/company-outlook/cycle-3/check_settlement.py
./.venv/bin/python -B research/company-outlook/cycle-3/qa/recovery.py
./.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_*outlook*.py \
  tests/test_hebrew_localization.py tests/test_company_report_check_history.py \
  tests/test_sec_financial_periods.py tests/test_banner_ranges_independent_qa.py tests/test_hebrew_interface_audit.py
```

For the checks against retained public SEC archives under `.runtime/`, also run the following.

```bash
qa=research/company-outlook/cycle-5/qa
./.venv/bin/python -B "$qa/sources_check.py"
./.venv/bin/python -B "$qa/quarterly.py" --sources
./.venv/bin/python -B "$qa/prior_reports.py" --sources
./.venv/bin/python -B research/company-outlook/cycle-4/qa/followups.py --sources
```
