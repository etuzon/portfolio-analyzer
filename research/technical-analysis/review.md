# F-014 development review · 24/12/2026

**Stop after cycle 3.** The first model cleared the historical baseline criteria. Neither tree model improved enough over the strongest previous confirmation model. The extra value of waiting for a breakout remains unproven. No forecast was enabled.

## Acceptance target set after the run

**FAIL against the requested Brier loss of 0.150000 or lower.** The lowest loss on the five-session upper-alert comparison was 0.248552. Reaching the target requires a further 39.65% reduction in loss. The original progress decisions remain archived. A successful audit verifies the calculations only.

A follow-up check used the gain rate across all tickers' mature training alerts at the start of each test year. On the same 1,757 events this simple forecast scored 0.249179. Boosting improved on it by 0.000627 with a paired 95% quarter-block interval from −0.000672 to +0.001918. The interval includes zero. This comparison was added after the run.

## What the file supports

The local NASDAQ100 historical CSV contained 196,323 rows for 100 tickers from 02/01/2018 to 21/12/2026. The replay accepted 194,664 bars. The five-session grid had 15,334 mature starts. It identified 4,098 upper alerts with 2,160 subsequent gains and 2,553 lower alerts with 1,352 subsequent gains.

The primary comparison used 1,757 upper alerts from 90 tickers over 24 quarters. There were 956 gains (54.4%). Of 2,663 eligible alerts, 906 lacked common support. Thirteen lacked a prior ticker alert and 893 lacked the V1 group history. All three models used identical cases. The ticker baseline scored 0.259490 and V1 scored 0.264590. Lower Brier loss is better.

| Cycle | Model | At confirmation | At origin | Gain over best earlier confirmation model | 95% paired interval for that gain |
|---|---|---:|---:|---:|---:|
| 1 | Logistic regression | 0.249596 | 0.249566 | — | — |
| 2 | Random forest | 0.248901 | 0.249672 | +0.000695 | −0.001052 to +0.002222 |
| 3 | Gradient boosting | 0.248552 | 0.249091 | +0.000349 | −0.000850 to +0.001795 |

- Cycle 1 gained 0.014994 over V1 (0.010137 to 0.020136) and 0.009893 over ticker frequency (0.006486 to 0.014066). It also cleared the guarded test on 1,750 matched alerts. The confirmation inputs scored slightly worse than origin inputs. The difference was −0.000031 (−0.001067 to +0.001225).
- Cycles 2 and 3 each fell short of the 0.002 minimum gain over the strongest earlier candidate. Both intervals include zero. Cycle 3 improved over cycle 2 for 44 of 90 tickers and three of six years. Its gain over the same model at origin was 0.000539 (−0.001134 to +0.002209).
- On 670 matched lower breaks, rebound loss worsened from 0.250377 for logistic regression to 0.252998 for random forest and 0.252274 for boosting. The 20-session and 60-session upper samples had only 150 and zero matched cases. The primary decision excludes secondary results.

## Independent review

The separate audit implementation reconstructed 31,067 event records across 16 cells per cycle, checked 96 folds and verified preprocessing, controls, calibration, losses and uncertainty. It checked 188 logistic fits. Tree estimates were scored and reproduced with the same library. Reviewers did not build a second tree implementation.

An independent QA replay from the CSV agreed on five-session dates, labels, controls and matching in both directions and both samples. Financial review separately reconstructed the paired comparisons and the two-cycle stopping decision. The dashboard and CLI passed pause, resume, archive download and custom-directory replay checks. All three reproducibility commands regenerated eight byte-identical model files per cycle and matching audits. This campaign used the offline Director rules. Optional external Codex calls were disabled.

The favorable comparison with ticker histories may reflect pooling across stocks. A constant 50% estimate scores 0.25. A separate QA check pooling prior mature training alerts across all tickers each January scored 0.249179. This additional check was outside the frozen decision rules. The CSV had already been examined and lacks dated membership, delisting coverage and explicit corporate actions. A future evaluation needs untouched observations and a predeclared pooled control.

## Replay

From the repository root with the original local journal, run the following commands.

```bash
./.venv/bin/python research/technical-analysis/run.py compare
./.venv/bin/python research/technical-analysis/run.py reproduce 1
./.venv/bin/python research/technical-analysis/run.py reproduce 2
./.venv/bin/python research/technical-analysis/run.py reproduce 3
```

See [the operating guide](README.md) for independent directories and dashboard controls.
