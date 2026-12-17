# Independent QA • 13/12/2026

**Passed for the local research checkpoint.** All 271 prospective records remain pending. The evidence supports retaining annual v6 and studying Q3 separately. It gives no new estimate of forecast accuracy. This review covers the research files and offline report. No production score, validation record or deployment changed.

## Source and eligibility checks

- [Independent reconstruction](oracle.py) starts from the previous forecasts, receipts, SEC responses and stated rules. It imports no study implementation. Nine forecast receipts, both annual snapshots, 1,017 prior research files and 671 project files matched their digests.
- Reconciled all 149 distinct CIKs against SEC submissions, the separate finance retrieval and the 95 new original-panel Company Facts responses. The last acceptance at 01:32:03 UTC on 12/12/2026 preceded the earliest forecast at 18:29:09 UTC. The last filing date was 11/12/2026. No newly eligible original filing was found.
- **Corrected and retested.** The first register could choose an earlier same-day filing by accession number. Ordering by filing date, UTC acceptance and then accession corrected the latest entry for 23 issuers. All 149 now match the archived feeds. No eligibility decision changed.
- Rechecked the annual panels of 95 and 50, the two sets of three sales forecasts and the Q1 and Q2 panels of 29 and 31 each. The original quarterly panel uses 31 issuers, including two peer-only members. The controls cover reporting changes, acquisitions, prior-sales differences and comparable periods. All 66 distribution rows keep unobserved accuracy, errors and intervals empty.
- Ran the four annual readers together on both real snapshots and repeated the [isolated regression](../check_annual9.py). Missing or inconsistent evidence reduced the artificial panels to 91 and 44, with 25 in each paired subset. Corrupting a synthetic snapshot stopped the comparison. Real grades remained zero.

## Independent calculations

[Replay](replay.py) reconstructed connected groups from the frozen peers, checked all 180 matched records and 336 comparisons, and repeated the six hypothetical tests with 5,000 paired draws per grouping. Seven original and nine screened groups limit the independent information available.

| Complete-panel comparison | Original, both intervals clear zero | Screened, both intervals clear zero | Also no increase in severe reversals, original / screened |
|---|---:|---:|---:|
| Q1 both additions over v6 | 19/729 | 19/729 | 18 / 16 |
| Q1 both additions over Q3, selected patterns only | 31/31 | 25/25 | 28 / 18 |
| Q2 Q3 over nine months | 1,198/59,049 | 1/81 | 80 / 1 |

These counts describe arithmetic possibilities. Shared businesses may constrain joint outcomes. No probabilities were assigned. The sole passing screened Q2 pattern requires wins in all four disagreements.

Rebuilt the historical labels from earlier extracts, then checked 48 results by method and sample, 126 paired comparisons, 96 economic group summaries, 136 Q1 reversal records and 24 transition rows. Q3 alone matched 458/744 Q1 and 383/676 Q2 outcomes. Nine months matched 600/723 partly reported annual outcomes. The 668 paired quarters include 57 without an annual result. Of 22 opposite-direction Q1 calls by Q3 alone, three matched Q2, 12 had neutral outcomes and seven remained opposite. Persistent reversals numbered 41 for v6 and 15 for both additions. These are historical diagnostics.

Checked 102 USD amounts across 34 original 10-Q accessions and recalculated 12 example rows. Source checks included [Vulcan’s acquisition comparison](https://www.sec.gov/Archives/edgar/data/1396009/000139600922000017/vmc-20220331x10q.htm), [Albemarle’s pricing and volume changes](https://www.sec.gov/Archives/edgar/data/915913/000091591324000100/alb-20240331.htm) and [Callaway’s discontinued operations](https://www.sec.gov/Archives/edgar/data/837465/000083746526000017/modg-20260331.htm). Reviewed the following quarter for [Callaway](https://www.sec.gov/Archives/edgar/data/837465/000083746526000022/caly-20260630.htm), [Acushnet](https://www.sec.gov/Archives/edgar/data/1672013/000167201326000158/golf-20260630.htm) and [Escalade](https://www.sec.gov/Archives/edgar/data/33488/000143774926024943/esca20260630_10q.htm). Sensitivity examples leave original grades intact.

## Offline report and regression

[Chrome checks](browser.py) passed in English and Hebrew at 320, 390, 768, 1,024 and 1,440 pixels using a temporary profile, the default browser sandbox and no network access for the page. Checked all 271 forecasts and 72 historical views per language and width, including filters, pagination, empty results, keyboard operation, language switching, class errors and uncertainty. Visually inspected desktop and narrow-screen captures. Physical devices and screen readers were outside this check.

The reviewed [report](../report/index.html) had SHA-256 `da57790d5e740e6f45667c95c6bdddcf1f6af1fad65ada1d23a26a250c96d555`. The coordinator’s full regression log recorded 5,947 passes, one opt-in local AI skip and 5,687 warnings.

## Repeat locally

Use the repository root with assertions enabled, the [dated archives](../reproduction.md), the pre-run manifests under `.runtime/f011-cycle9/`, NumPy, websockets and Chrome or Chromium. The archive check is specific to this workspace and date. The scripts below read the study files and keep browser captures in `.runtime/f011-cycle9/qa/`.

```bash
qa=research/company-outlook/cycle-9/qa
./.venv/bin/python -B "$qa/oracle.py"
./.venv/bin/python -B "$qa/replay.py"
./.venv/bin/python -B "$qa/browser.py"
```
