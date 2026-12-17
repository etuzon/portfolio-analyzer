# When did the sales adjustment leave the published range?

12/12/2026 · Separate quarterly review · [Original study](../events/README.md)

**The adjustment raised all 24 final forecasts.** Five went above the original range, all at Micron. Of these, two landed closer to actual sales. For the other three, all issued during 2024, sales stayed within management's range and the correction made the error larger. All five above-range sales results also belonged to Micron, but only two coincided with an above-range adjustment. These are post hoc diagnostics. The published range has no assumed confidence level.

I read three pairs of original SEC earnings exhibits. The direct readings below are in USD millions. Errors are absolute differences divided by reported sales.

| Initial release | Range | Midpoint | Adjusted | Next release and sales | Error before → after |
|---|---:|---:|---:|---:|---:|
| [Applied Materials, 13/02/2025](https://www.sec.gov/Archives/edgar/data/6951/000000695125000005/exhibit991q12025earningsre.htm) | 6,700–7,500 | 7,100 | 7,248.051 | [7,100](https://www.sec.gov/Archives/edgar/data/6951/000000695125000017/exhibit991q22025earningsre.htm) | 0.00% → 2.09% |
| [Lam Research, 22/10/2025](https://www.sec.gov/Archives/edgar/data/707549/000070754925000082/lrcx_exhibitx991xq1x2026.htm) | 4,900–5,500 | 5,200 | 5,321.553 | [5,344.791](https://www.sec.gov/Archives/edgar/data/707549/000070754926000006/lrcx_exhibitx991xq2x2026.htm) | 2.71% → 0.43% |
| [Micron, 17/12/2025](https://www.sec.gov/Archives/edgar/data/723125/000072312525000044/a2026q1ex991-pressrelease.htm) | 18,300–19,100 | 18,700 | 19,407.040 | [23,860](https://www.sec.gov/Archives/edgar/data/723125/000072312526000004/a2026q2ex991-pressrelease.htm) | 21.63% → 18.66% |

The [independent calculation](guidance.py) reconciles the 51 release observations and comparative sales with the [original filing extracts](../events/inputs/inline.csv). It checks 48 consecutive quarter pairs, computes each final correction from four strictly earlier midpoint-to-result ratios and verifies the timing and comparisons against five sales estimates. Lam reports in thousands so 5,344,791 converts to 5,344.791 million. Dividing 5,200 by roughly 0.977158 gives the displayed adjusted estimate.

The midpoint beat all three simple methods overall and for each issuer. Adjusting improved mean absolute percentage error from 3.2377% to 2.5090% across the three firms, but raised Applied Materials' error from 1.3898% to 1.4566%. The adjustment failed the per-company condition despite improving 18 of 24 forecasts. Keep the recorded guidance and show any estimated correction separately. These quarterly observations carry zero weight in the annual score.
