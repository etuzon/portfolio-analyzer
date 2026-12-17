# Independent QA review · 12/12/2026

**Ready for the local cycle 2 research decision. Keep v6.** The margin rule gained eight correct calls on 337 held-out outcomes. It needed at least 11. Its issuer-based 95% gain interval also crossed zero. The evidence supports keeping the current model. F-011 remains open for new filings. All 95 forward comparisons are pending.

I reviewed the working tree based on `dcd745e` using Python 3.14.4 and the [frozen v6 files](protocol.sha256). I derived expectations from the protocol, model contract and public evidence independently of the financial review. The application and research runners supplied observations to check. No live user history, credentials or private configuration entered the review.

## Checks and findings

| Check | Independent result |
| --- | --- |
| Selection and timing | Rebuilt the 50-industry sample and CIK ordering from first-quarter SEC rosters. Excluded all 132 previous issuers in both roles. Matched 8,824 baseline records from 1,467 issuers and 1,312 outcome records, including explicit absences. I checked the archived source digests, original USD facts, filing dates and accession identities. The last early deadline preceded the first final origin. |
| Eligibility and forecasts | Applied the duration and period rules, matched debt components, positive denominators, absolute capital spending, all seven weights, two or three distinct peers, median comparisons and direction thresholds. Matched every attempt and all 1,407 scores and calls, including the alternative groups and individual confirmations. Choosing by size before completeness yielded 161 historical calls. Requiring complete peers first yielded 1,312. |
| Grades and missing evidence | Recomputed 676 early and 337 final labels on the original peers. All 299 ungraded cases remained outside accuracy calculations. No duplicated issuer and outcome period appeared. The 77 ungraded final calls included eight disagreements. They bound the all-call gain at 0 to +3.86 percentage points if every case settled. |
| Comparison and uncertainty | Recomputed the three-class counts, false positives and negatives, reversals, balanced accuracy, macro F1, paired baselines, subgroup tables, 1,123 batch summaries and all historical comparison rows. Repeated the 5,000 paired draws by issuer, industry and year. The final gain was +2.37 points, with issuer limits of −0.31 and +5.22. Both predeclared improvement checks failed. The other final limits passed where testable. |
| Controls and supplementary work | Checked all 1,323 distinct synthetic inputs, including exact margin boundaries. Replayed missing-input and tolerance checks. Matched the original 477 incomplete cohorts and the arithmetic and affected targets for 11 filing reconciliations. Their 39 possible additions received no grades. Matched the two interest diagnostics, both disclosure years, 14 guidance cases and nine summary groups. Same-day realizations were excluded from past guidance corrections. |
| Forward history | All 95 frozen calls remained ungraded against the recording-day archive. A synthetic missing issuer left three comparisons pending. The second refresh retrieved just that issuer. A third retained the original filings and grades. A later amendment, a duplicate timestamp, altered results and invalid observations could not replace frozen evidence. All original forward file hashes were unchanged. |

**Input caveat.** The v6 provider can combine net interest and nonoperating income when standard revenue is missing, even for a nonfinancial company. Omitting this fallback in an independent sensitivity check changed missing-field flags on 11 unscored issuer-years, including iPass in 2018. No eligible forecast, score or grade changed. Preserve the sealed results and review those tags against the original business activity before extending coverage.

## Reproduction and scope

Run the [offline replay](reproduction.md) and, with the two local SEC archives, the independent [source and snapshot checks](qa_check.py).

```bash
./.venv/bin/python research/company-outlook/cycle-2/qa_check.py
./.venv/bin/python -m pytest -q tests/test_outlook_evidence_v6.py tests/test_outlook_validation.py \
  tests/test_company_report_check_history.py tests/test_company_outlook_evaluation_frontend.py \
  tests/test_company_outlook_v5_frontend.py tests/test_hebrew_localization.py \
  tests/test_sec_financial_periods.py tests/test_company_outlook_report_checks_qa.py
```

The focused run passed 158 tests, including saved and legacy results, retry and reload, English and Hebrew rendering, and prospective admission and exclusion rules. I checked the coordinator’s full suite log against test collection. It reported 5,947 passed and one skipped opt-in live AI test for an unrelated risk chat. The active gate still requires 30 distinct prospective observations, 75% accuracy and a 95% Wilson lower bound of at least 75%. Isolated tests exercised application behavior. There was no signed-in production or deployment check.

The hashes establish local file consistency. They cannot independently prove when a reviewer first saw a result. I used the retained SEC files and the pilot’s dated extracts. I did not re-download every exhibit or independently interpret every manually transcribed note. Synthetic checks provide no evidence of forecast accuracy. Historical comparisons and this local research ledger receive zero application validation credit. The next evidence is the first eligible FY2026 filing for each issuer and its frozen peers. A model change still requires fresh results and user approval.
