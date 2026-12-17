# Financial review of cycle 6

12/12/2026 · Historical comparisons and pending research forecasts · USD

**Keep v6 and its thresholds unchanged.** The [proposed rule](diagnostic.md) neutralized five graded prior directions in the final primary sample. It correctly anticipated the loss of both a growth lead and a margin lead once. The other four firms kept both advantages or both disadvantages. The rule therefore lost three correct calls against simple repetition. A gain against v6 by itself gives little reason to adopt it.

## Annual results

I recalculated 453 forecasts from the dated extracts using independent decimal arithmetic and checked all 314 graded outcomes on the same peers. The other 139 remain ungraded. The table shows exact matches. [Case details](calls.csv) · [Breakdowns](diagnosis.csv) · [Method](review.py)

| Panel | Forecasts | Graded | v6 | Repeat | Margin check | Always neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Primary early | 113 | 72 | 42 | 44 | 39 | 30 |
| Primary final | 41 | 38 | 14 | 20 | 17 | 20 |
| Reused peers early | 176 | 110 | 46 | 47 | 42 | 43 |
| Reused peers final | 123 | 94 | 43 | 44 | 44 | 49 |

- Connecting all targets and peers across years leaves only **six groups** for the 38 primary final results. Resampling these groups together gives a gain against v6 of 7.89 percentage points with a 95% interval of −8.33 to +21.62. Relative to repetition the difference is −7.89 points with an interval of −18.92 to 0. These are descriptive intervals from 5,000 paired draws, seed 1102. The [secondary panel](shared-groups.csv) ties repetition and trails always neutral.
- The primary final sample includes 17 grades where one company had more than ten times the sales of another in the comparison. The margin check matched seven, v6 eight. The other 21 produced ten and six matches respectively, while neutral alone matched 13. Size and industry classification cannot establish comparability.
- No two participating issuers shared identical positive baseline sales and fiscal end in either phase. **Ownership changes remain a serious gap.** All three missing final primary grades depend on Maxim. [Maxim](https://www.sec.gov/Archives/edgar/data/743316/000119312521257603/d203144d8k.htm) and [Analog Devices](https://www.sec.gov/Archives/edgar/data/6281/000119312521257596/d218368d8k.htm) both document the acquisition on 26/08/2021, before the 31/12/2021 forecast date. Retain those attempts as missing. A future test should check mergers and continuing reporting obligations at the forecast date for every group member.

## Why three changes in one group matter

At 31/12/2021 the rule changed every call among Pro-Dex, ResMed and Accuray. Two changes lost hits. [Original filing links and values in USD](examples.csv) · [Single-input sensitivities](sensitivities.csv) · [Calculations](examples.py). The following amounts are USD millions. All changes below are diagnostic and leave the dated estimates intact.

- [ResMed's 2021 report](https://www.sec.gov/Archives/edgar/data/943819/000094381921000017/c819-20210630x10k.htm) disclosed a disputed tax reserve of 248.773. Reported income of 474.505 on sales of 3,196.825 left its margin change 1.96 points behind peers. Adding the reserve alone to income would put it 5.82 points ahead. That also moves [Accuray](https://www.sec.gov/Archives/edgar/data/1138723/000156459021044920/aray-10k_20210630.htm) from 3.42 points ahead to 0.47 behind, restoring both prior directions. One tax dispute can drive two apparent reversals in competitiveness. This exercise makes no assumption about recovery of the reserve.
- [Pro-Dex](https://www.sec.gov/Archives/edgar/data/788920/000155335021000795/pdex_10k.htm) supplied the only correct neutralization. [Note 3 in the next report](https://www.sec.gov/Archives/edgar/data/788920/000155335022000745/pdex_10k.htm) corrected its treatment of equity investments, revising 2021 income from 4.450 to 5.821 without changing cash or operating income. Substituting that later amount alone would move the change gap from −1.46 to +2.15 points, the v6 score from 60.0 to 66.0 and both predictions from neutral to positive. This illustrates why backfilling is inadmissible.
- Pro-Dex reported operating cash of −2.078, equipment and improvements of 1.769 and a separate land and building purchase of 6.499. Including that purchase reduces free cash flow margin from −10.12% to −27.21%. The cash component already gives Pro-Dex zero points. Accuray’s relative score rises from 30.2 to 33.3, still negative. Using current and noncurrent notes of 1.236 and 11.535 in place of scheduled principal of 12.835 leaves every score unchanged.

In another group on 31/12/2024, [Cisco](https://www.sec.gov/Archives/edgar/data/858877/000085887724000017/csco-20240727.htm) had 53,803 in sales, over 16,664 times [Foxx's](https://www.sec.gov/Archives/edgar/data/2013807/000121390024090457/ea0214958-10k_foxx.htm) 3.229. Foxx completed a business combination on 26/09/2024. [Its next report](https://www.sec.gov/Archives/edgar/data/2013807/000121390025098953/ea0259395-10k_foxx.htm) cited three new wholesale customers accounting for 76% of sales. Sales reached 65.919 with a 9.020 loss. The result was neutral because growth beat peers while margin trailed. For [Extreme Networks](https://www.sec.gov/Archives/edgar/data/1078271/000095017024098129/extr-20240630.htm), 190.000 of principal less 0.674 and 1.735 of issue costs reconciles to 187.591 of carrying debt. The latter reduces debt to sales from 17.01% to 16.79% with no change in scores.

**Coverage priority.** In the separate [earlier filings audit](filings.md), 154 of 2,345 final debt gaps had a matching lease-inclusive total and both components. Even if all reconciled to a comparable definition, that category alone would enable at most 116 more forecasts on the old screens. The same outlay tag can describe a whole company's investment or one minor purchase. Reconcile all peer definitions before widening coverage. No new grades arise from those estimates.

## Interim evidence

Repeating the latest first quarter matched **72 of 125** final September directions against 55 for repeating the previous September. The gain spans 0.00 to 24.63 points when the [28 connected groups](interim-linked.csv) are resampled. The rule lost 9 to 12 in 2025 and no industry reached 30 grades. Treat this as a lead for further research. The [calculation](interim.py) checks 346 first quarters and prior Septembers plus 290 available September outcomes.

[Diodes' March 2025 report](https://www.sec.gov/Archives/edgar/data/29002/000095017025067170/diod-20250331.htm) shows sales of 332.113 after 301.972 and a 4.437 loss attributable to common stockholders. [September](https://www.sec.gov/Archives/edgar/data/29002/000119312525270081/diod-20250930.htm) shows 392.170 after 350.079 and income of 14.278. These are standalone quarters. The issuer’s earnings before allocating noncontrolling interests were −2.787 and +15.477 respectively. The tagged figures use the common-holder amounts. Growth and margin gaps to [Enphase and Shoals](interim-example.csv) moved from −1.88 and −5.34 points to −8.32 and −8.85. Both calls were negative relative to peers despite the recovery.

The [exploratory annual comparison](../interim/transfer-summary.csv) uses known results. Of 85 final cases, first-quarter direction matched 50 full years and 43 after subtracting Q1. Seasonal repetition matched 44 and 41. For the residual months, the gain of 2.35 points spans −13.27 to +18.67 on 19 linked groups. The residual includes April–June, already elapsed at the forecast date. Across both phases, only 63 of the 164 issuer-period annual extracts repeated Q1 sales and only 62 repeated Q1 income. Direct checks for revisions are incomplete. Scope changes can survive subtraction.

## Guidance and open calls

The [initial arithmetic](guidance.csv) reproduces the sealed cases before the currency review. **Use the [scope-corrected comparisons](nominal.csv).** Five eBay exhibits, including [26/07/2023](https://www.sec.gov/Archives/edgar/data/1065088/000106508823000018/exhibit991erebayq22023.htm), described guidance on an FX-neutral basis. Excluding those and two forecasts dependent on them leaves 43 usable nominal ranges and 41 paired cases.

All 22 final results exceeded their midpoint and 18 exceeded the upper bound. Correcting each midpoint by the median of the last four midpoint-to-actual ratios reduced mean absolute percentage error from 3.02% to 1.20%. Sixteen corrected amounts were outside the company ranges. A fixed pooled correction examined afterward yielded 1.16%. An always-up direction tied. These results cannot establish a transferable issuer advantage.

The [three open fourth-quarter calls](../events/forward/forecasts.csv) still need actual results. [eBay](https://www.sec.gov/Archives/edgar/data/1065088/000106508826000209/exhibit991erebayq32026.htm) includes Depop after acquiring it on 30/07/2026. None of its four calibration quarters included that business. For Meta, first-half sales of 117,111 plus third-quarter sales of 64,601 exactly reconcile to 181,712. The two standalone first-half quarters sum to 117,112. Preserve the filed nine-month amount.

The 95 original and 50 screened FY2026 forecasts remain separate and pending. The margin check changes 16 and seven repetitions respectively. All 4,410 controlled simulations check arithmetic only. No study or pending call receives validation credit.

## Replay

Run from the repository root with assertions enabled. Existing output files must match byte for byte.

```bash
for check in opportunity gaps outlays prior guidance quarterly review recording interim examples; do
    ./.venv/bin/python -B "research/company-outlook/cycle-6/finance/$check.py" || exit 1
done
```

[Retrieval receipts](sources.csv) identify the original public documents and submission histories. With the original local archives present, run `documents.py` to verify their hashes. Add `--archives` to `gaps.py`, `outlays.py`, `prior.py`, `guidance.py`, `quarterly.py`, `interim.py` and `examples.py` for additional source checks. The scripts above make no network calls.
