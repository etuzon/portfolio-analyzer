# Independent QA for Cycle 10

13/12/2026 · [Registration](../protocol.md) · [Financial review](../finance/README.md) · [Offline report](../report/index.html)

**Passed for local research. The quarterly candidate failed its promotion criteria.** Keep annual v6 and its validation rules unchanged. The checks cover retrospective comparisons, the frozen pending calls and a reader exercised with synthetic future statements. No additional prospective result qualified. None of these records supports a new live accuracy or return claim.

## Decision and evidence limits

| Final Q1 comparison | Graded | Acceleration hits | Q3 hits |
| --- | ---: | ---: | ---: |
| All new coverage | 1,293 | 702 | 716 |
| No explicit quarter in registered earlier extracts | 1,010 | 554 | 561 |
| Including checks of earlier supporting documents | 1,009 | 554 | 560 |
| Strict check of retained extracts | 154 | 89 | 91 |
| Also excluding every member of the separate recruitment screen | 7 | 5 | 5 |

[Exposure checks](information.py) covered the 34 prior JSONL files, previous financial and guidance extracts and the recruitment audit. One additional prior comparative is Jazz in the 2023-origin Elanco group. All 154 strict grades used 2025 origins. The other recruitment work had screened 1,184 issuers. Subtracting Q2 and Q3 from nine months recovered at least one matching Q1 amount in 146 of those 154 groups, including both sales and income for all members in 56. Excluding all screened members leaves 12 attempts with seven grades, each with the same call under both methods. No screen proves historical blindness. The aim of 500 genuinely new outcomes remains unmet.

Of 149 changes, 61 corrected a miss, 75 lost a hit and 13 were wrong either way. Accuracy fell 1.08 percentage points. Severe reversals rose from 76 to 77. Balanced accuracy fell from 55.60% to 54.25% and macro F1 from 55.28% to 54.05%. The 59 unresolved disagreements could improve the net result to at most 45/1,753 or 2.57 points. The three-point minimum would still fail. These are accounting comparisons. Do not infer suitability, causal effects or returns.

[Paired checks](metrics.py) recomputed 95 method rows, 296 contrasts, all four interval calculations per contrast, 45 abstention or missing-input rows and 1,210 subgroup rows. Actual and predicted classes were counted separately, with undefined denominators left blank. The [main decision](../limits.csv) matched the independent tests. Whole-cluster resampling used 5,000 draws and seed 1102. The accuracy difference in points spans −2.82 to +0.61 by target, −2.62 to +0.34 by connected group, −2.78 to +0.44 by industry and −2.16 to 0.00 by year. One origin cannot supply a year interval.

[Dependence checks](dependence.py) rebuilt membership with incidence matrices. In the 1,293 grades, 884 targets belonged to 120 connected groups. The largest contained 219 grades. Across 835,278 possible pairs, 3,421 shared a company. Crossed industry and year resampling gave −3.55 to +1.41 points and connected group and year resampling gave −3.70 to +1.39. These post-grade sensitivities remain descriptive. Exactly one model was right on 136/1,293 grades. At that assumed discordance, 80% power and two-sided 5% size require approximately 915 independent complete pairs for a three-point gain or 328 for five points. New groups cover a single economic period and the methods differ only 1, 1 and 6 times in the separate groups of 11, 4 and 62.

## Source, formula and follow-up verification

- [Archive checks](archives.py) verified 1,176 manifest entries, 88 reading digests and the local order of registration, forecasts, early and final receipts. Local hashes supply no external timestamp guarantee. All 1,067 earlier research files and 671 project files in the coordinator's baseline inventories matched. There were no changes to these files during QA.
- Rechecked 149 earlier SEC histories against the original identities and digests. No new qualifying filing appeared. The annual groups of 95 and 50, two sets of three sales calls, Q1 groups of 29 and 31 and Q2 groups of 29 and 31 retain their original deadlines. The 231 issuers in the new groups are distinct from each other and those 149. Their first annual, second-quarter and third-quarter submissions and absence of registered exclusion items were checked against archived records. Shared interests or operations may remain.
- Validated 5,552 Company Facts hashes, 57,287 original roster lookups and 462,897 distinct per-record facts across 58,911 quarterly records. One date mismatch in the inherited Q3 inputs involved [Lydall](https://www.sec.gov/Archives/edgar/data/60977/000162828019012700/ldl-201993010q.htm). The older input uses 29/10/2019 and the dated roster uses 30/10/2019 for the same accession. The fixed input remains unchanged. The separate outcome comparison has no matching facts on the roster filing date and stays ungraded.
- [Independent arithmetic](financial.py) used rational USD calculations on the raw periods. Reconstructed the 21,030 annual-incomplete attempts, 3,826 Q1 selections and 1,457 Q3 diagnostics. Reproduced the new groups from eligible recruitment records, forecasts, controls, thresholds, withheld and missing calls, frozen peers, new grades, supported annual component scores and Cycle 8 additions. The 1,680 old Q1 calls retained 1,381 known grades. All 2,187 synthetic profiles were distinct and matched the oracle.
- [Statement checks](filings.py) verified 595 original SEC documents and 21,938 inline records, including duplicate presentations. They covered 462 prospective group inputs, 88 comparison filings and 45 reports for five historical errors. The [Andersen example](../finance/statements.md) requires manual continuity review. Its Q3 group profit of USD 67.968 million less USD 76.949 million attributable to noncontrolling interests leaves a parent loss of USD 8.981 million. Its older annual income inputs mix reporting bases. Retain the frozen arithmetic. A directional grade still requires comparable evidence.
- Reconstructed 94 previously observed guidance comparisons using only results available before issue, including 91 with complete donor histories. Verified all 18 initial September G.17 readings against archived releases and 690 diagnostic comparison rows. These analyses add no forecast validation credit.
- [Prospective reader checks](reader.py) used synthetic statements in all three groups. Pre-window requests stopped before any network call. Opening and closing dates were inclusive. Earlier amendments, alternative later originals, conflicting sales, unsupported currencies, invalid periods, identity errors, zero denominators, and late filings could not create a verified grade. The companion [snapshot exercise](../check_follow10.py) also rejected partial history and corruption. Valid synthetic observations required manual review. There was no live collection for a future period.

## Report verification

[Browser checks](browser.py) opened the local HTML with network access disabled in an isolated Chrome 157 profile. They reconciled all 7,040 embedded records, 91,696 SEC accession and issuer link mappings and the previous 271 entries. Checked English and Hebrew, language switching, keyboard activation and focus, date formats, search and recovery, cohort and exposure filters, all 11 pending panels, 43 nonempty and two empty candidate tables per language, displayed accuracy bars, primary paired interval values and geometry, and the Andersen warning. Checked each of the four sections at widths 320, 390, 768, 1024 and 1440 CSS pixels. Reviewed desktop and mobile screenshots.

An initial accessibility scan found a skipped heading level in the filing examples. UX repaired the hierarchy. Independent axe scans then passed in both languages on all four sections. Rechecked the added interim exposure filter and the seven grades. The tested report SHA-256 is `045849beef3989581dbe366afa642478c5fed1563e4f17d85da7c0756646530e`. Offline checks validate link structure and archived evidence. They do not establish continuous availability of external URLs or replace assistive technology user testing.

## Local verification commands

Run from the project root with assertions enabled. The archive checks require the retained public SEC and G.17 responses. Browser checks use the local Chrome binary and the earlier local axe-core package. Screenshots and temporary browser files stay under the ignored QA directory. The scripts use Python 3.14.4 with the existing NumPy, SciPy and websockets packages.

```bash
set -e
mkdir -p .runtime/f011-cycle10-qa
export TMPDIR="$PWD/.runtime/f011-cycle10-qa"
d=research/company-outlook/cycle-10
for test in archives financial filings information metrics dependence reader browser
do
    ./.venv/bin/python -B "$d/qa/$test.py"
done
./.venv/bin/python -B "$d/follow10.py"
./.venv/bin/python -B "$d/check_follow10.py"
```

The coordinator's partitioned regression logs showed 5,947 passed and one unrelated, opt-in local AI test skipped. No authenticated application session, private configuration, application database, automatic job, external write or deployment was needed or tested. This sign-off covers the local study and report only.
