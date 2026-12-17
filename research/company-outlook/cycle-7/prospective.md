# Two tests that can still be wrong

12/12/2026 · Cycle 7 · Local observation only · [Original hypothesis](protocol.md) · [Earlier checks](../cycle-6/reproduction.md#when-results-arrive)

The forecasts for January–September and July–September came from the same third-quarter filing. Both signals were recorded **before** the historical grades. We chose to carry their disagreement into a separate Q2 2027 follow-up **after** seeing those grades. This is an exploratory comparison of fixed predictions. It cannot validate or change the annual model.

## FY2026

The original 95 calls and separately screened 50 calls retain their own annual terms through 06/03/2028. All are pending at recording. The cycle 7 [first panel](shadow-original.csv) and [second panel](shadow-screened.csv) include every original call. A blank interim signal means there is no comparable forecast. The new comparisons cover only 29 and 31 calls respectively. Never replace a peer, fill a blank with neutral or pool the panels. Review the [ownership evidence](finance/identity.md), including the five Helix groups even if the original automated checks eventually supply an annual grade. The original grade file stays unchanged. An accounting acquirer can report a different business under the same CIK.

After new filings on a later date, execute each panel's [original check and the cycle 5 and 6 comparisons](../cycle-6/reproduction.md#when-results-arrive). Then read each completed snapshot as follows.

```bash
./.venv/bin/python -B research/company-outlook/cycle-7/follow.py --annual original
./.venv/bin/python -B research/company-outlook/cycle-7/follow.py --annual screened
```

The comparison reproduces the original grading and checks every stored result and previous receipt. It reports changes in coverage on the same target and peer group. No dated snapshot existed when this was recorded. Repeated snapshots are inspections of the same calls. Missing, conflicting or late outcomes get no grade.

## April–June 2027

Use **only** the already fixed [29 original](q2-original.csv) and [31 screened](q2-screened.csv) forecasts with both signals. Settle against the first 10-Q after 30/06/2027 through **30/09/2027** inclusive, separately from FY2026, from either existing guidance panel, and from live validation. Use the company and every original peer, including peers without their own eligible call. No eligibility changes based on later results.

1. Review SEC submissions for each CIK and official announcements through the observed date. Check economic identity, control or accounting-acquirer changes, original form, fiscal calendar and consolidated USD sales and profit. Preserve accession, filing date, retrieval time, source URL, hash and unresolved issues in a dated folder. Do not splice a successor or revised comparative onto an older company. Report any material conflict separately, including the mechanical comparison and whether it is interpretable. Do not publish an unverified case as a verified result.
2. Use the original Q2 report’s **standalone** 01/04/2027–30/06/2027 and 01/04/2026–30/06/2026 sales and 2027 net income. Follow the [same eligibility, formula and outcome limits](protocol.md). No first-half amount or inferred missing value. Keep a pending record until evidence arrives. At the deadline keep any unavailable or incompatible group ungraded. If the first original fails, do not select a later report.
3. Use the checks below to verify the locks today and, when due, archive public SEC files and calculate preliminary comparisons. Collection refuses to run before 01/07/2027. It records new evidence separately in `.runtime/f011-cycle7/followups/<panel>/<UTC>/`. Authentication and app history are outside this workflow. An unavailable source stops collection. Retry in a fresh snapshot. The calculation includes the raw filing references and flags subsequent event codes for manual review. Check the originals even when the index shows no flag. The archive uses current SEC metadata, which can change. Retain the first comparable result for each member and investigate differences between snapshots. No schedule is enabled.

```bash
./.venv/bin/python -B research/company-outlook/cycle-7/follow.py
# Only after 30/06/2027
./.venv/bin/python -B research/company-outlook/cycle-7/follow.py --quarter original
./.venv/bin/python -B research/company-outlook/cycle-7/follow.py --quarter screened
```

**Decision rule.** The candidate for this new follow-up is the standalone third quarter. Require more correct calls than the first nine months, v6, annual persistence and always neutral in **both** panels, no additional severe reversals versus the nine months, and positive 95% lower bounds for the paired gain against the nine months after resampling issuers and shared-company groups separately. Use the historical 5,000 draws and seed 1102. Missing tests prevent passing. There are only ten disagreements in the first group and four in the second. Treat even a pass as a reason to investigate. There is no application promotion, annual validation credit or stock-return claim.

## Settlement correction on 12/12/2026

The [original registration](registration/follow.utc) preceded a synthetic settlement test. In that test the summary omitted the industry and forecast year needed for the paired resampling. The [corrected observation script](follow.py) supplies both fields and checks both sets of calls against the original registration before using them. All original CIKs, forecasts, periods, cutoffs, peer sets and decision rules are unchanged. The [second receipt](follow.utc) dates this technical correction. Use the script in the main cycle folder. The registration subfolder is an archival copy.
