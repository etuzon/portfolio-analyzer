# Company Outlook · Cycle 13

**Decision on 13/12/2026 · F-011 and F-012 · Research only**

[Interactive English report](report/index.html) · [דוח אינטראקטיבי בעברית](report/index.html?lang=he) · [Design](protocol.md) · [Methods and errors](methods.md) · [Financial review](finance/README.md) · [Peer review](peers/README.md) · [Independent QA](qa/README.md) · [Reproduction](reproduction.md) · [Future custody](handoff.md)

**Pause new forecasting features. Keep the existing forecasts under observation on demand.** The most promising narrow test is the direction of a company's operating margin in the following first quarter. It beat a weak seasonal benchmark. A simple reversal rule collected almost as many hits. The wholly future annual result was worse than repeating the last available annual change. A defensible chance of being right for a particular company remains unknown.

| Previously accessible cases | Hits on the same cases | What the result supports |
|---|---:|---|
| [Annual v6, original peer-relative question](../cycle-12/README.md) | 333/723 (46.1%). Prior year 369. Neutral 351. | Keep the original baseline and both 75% gates. No demonstrated edge. |
| [Q3, original peer-relative question for Q1](split.csv) | 458/744 (61.6%). Nine months 410. Neutral 329. | Keep the registered experiment. Only 76 issuer-disjoint groups in that historical comparison. |
| [Q3, company’s own operating-margin change for Q1](metrics.csv) | 324/636 (50.9%). Previous Q1 232. Earlier modal class 281. [Reversal](reversal.csv) 319. | A five-hit gap with considerable uncertainty. No reliable confidence label. |
| [Q3, company’s own operating-margin change for the next whole year](common.csv) | 195/509 (38.3%). Previous complete year 215. Earlier modal class 202. Reversal 211. | Pause annual extrapolation. Preserve its pending test. |

Each row has its own question and cases. The two operating tests are additions to research. They cannot change an original grade. Reversal was added after seeing the results, as a challenge to the choice of benchmark. It flips the previous matching season's up or down label and keeps stable unchanged. Q1 changes use the same middle value with opposite signs, which can make mechanical repetition particularly weak.

**Is this equivalent to guessing?** There are three directions with unequal frequencies. A coin flip gives an irrelevant comparison. Randomly rearranging the Q3 operating calls among the same 636 outcomes would yield an expected 265.3 hits. For the annual change the equivalent expectation is 204.7 out of 509, above the observed 195. These are descriptive [fixed-frequency reference values](costs.csv). Neither case demonstrates a dependable advantage over good simple alternatives. In Q1, 209 of 636 calls went in the opposite direction. Reversing the last seasonal call produced 222 such errors. The Q3 advantage over reversal was 0.79 percentage points, with a company-by-year sensitivity interval from −11.39 to +12.20 points.

[Independent QA](qa/origins.py) found 97 issuer wins, 96 losses and 124 ties for Q3 against reversal. Omitting the 2024 origin alone turns five extra hits into twelve fewer. The annual direction lost to prior-year repetition in four origins and tied in one.

## What to do next, in order

| Rank and action | Expected benefit | Evidence | Complexity | Risk if used prematurely |
|---|---|---|---|---|
| 1. Preserve annual v6 and all original tests. Pause annual model tuning. | High protection from misleading claims | Existing neutral and persistence baselines beat v6. Annual operating persistence also trails its comparator. | Low | High if interpreted as validated |
| 2. Require original-statement checks, visible limitations and reversible reconciliations in research. | High for correctness | [232 claim reviews](finance/review.csv), debt dates, income versus expense, discontinued cash and a [direction change under one alternative](finance/interest_sensitivity.csv) | High | High if substitutions are automatic |
| 3. Collect eligible first originals under independent custody and keep Q1 and annual tests separate. | High for deciding whether to continue | 2,111 pending, zero new independent outcomes. [Power](power.csv) requires additional origins and independent owners. | High | Low with frozen rules |
| 4. Keep the single Q1 margin question and the original Q3 comparison in research. | Potentially meaningful, still uncertain | Q1 advantage against seasonal repetition falls to five hits against reversal. No prospective replication. | Moderate | High if used for investment decisions |
| 5. Check economic peers manually. Withhold competitive conclusions when too few are comparable. | High for interpretation | [Three of twelve groups](peers/README.md) had two usable peers. Neither reviewer could establish accuracy from those choices. | High | High if outcome groups are changed |
| 6. Defer confidence, selective issuance and numerical evidence scores. Keep F-013 planned. | Could prevent overreliance once independently measured | Calibration is unstable. [Agreement with reversal](abstentions.csv) withheld 185 right answers to avoid 241 errors. | Moderate | High if a selected rate appears as a probability |
| 7. Pause separate cash, acceleration, net, interest, liquidity and warning model development. | Avoid unnecessary fitting | Mixed or sparse evidence. Retain these records for falsification. Do not retire a company class permanently from these results. | Low | High if a subgroup is selected after grading |

Keep unsupported companies in the study denominator. Withhold a financial interpretation if ownership, reporting basis, period, capitalized interest, extraordinary items or peers remain unresolved. Permanent withdrawal on predictive grounds requires the [predefined replicated failure evidence](protocol.md). A score, probability, trading signal, application change or release is outside this research.

## Evidence and next observations

* [SEC follow-up](checkpoint.csv) refreshed 149 distinct filing histories relevant to 145 original annual and six guidance calls. The latest acceptance among those histories was 12/12/2026 at 01:32:03 UTC, before the earliest original registration. The 258 earlier quarterly comparisons and all 1,702 Cycle 12 comparisons were still before their windows. All **2,111** remain pending. There was no new eligible financial result to grade.
* [Locally locked supplement](forward.sha256) at 21:14:52 UTC on 13/12/2026. Six measures and a combined warning at two horizons yielded 2,176 recorded directions and 358 withheld out of 2,534 possible calls. [All 181 targets](overlap.csv) already had both reporting periods represented. Only 153 Q1 and 152 annual operating pairs currently have both the forecast and seasonal control. The independent increment is **zero**. These data cannot satisfy a multi-origin test.
* [Manual custody](handoff.md) starts by retaining **FY2026 originals from 01/01/2027 through 30/06/2027**. Follow Q1 2027 from 01/04/2027 through 30/06/2027 and FY2027 from 01/01/2028 through 30/06/2028. Preserve the original [earlier deadlines](../cycle-12/history.md) and [Cycle 12 windows](../cycle-12/forward/panels.csv) separately, including guidance and implied quarters. No monitoring was enabled.
* The annual model's existing rule stays at 30 eligible current-version results, at least 75% matches and a 95% Wilson lower bound of at least 75%. The new tests also require matched coverage, three points of improvement, positive paired lower bounds, safeguards against severe errors and independent replication. No retrospective analysis clears these requirements. All earlier research, prior application edits, forecast formulas, thresholds and history are preserved.
