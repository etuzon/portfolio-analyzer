# Independent follow-up for the supplemental questions

**13/12/2026 · Research only.** There is no scheduler and no outcome in this folder. Never use this reader to settle the [409 earlier calls](../cycle-12/history.md) or the [1,702 Cycle 12 calls](../cycle-12/forward/reproduction.md). Their panels, original peers, grades, order of checks and deadlines remain binding. Use separate access rights for selection, outcome custody, financial reconciliation and grading. Keep the development team outside future data. Local timestamps, declared identities and digests alone cannot establish independent custody.

## Which dates matter

| Key | Exact original and role | Collect both publication and dated evidence within these dates inclusive, UTC |
|---|---|---|
| base | 10-K for 31/12/2026, prior-year statement for an entirely future annual comparison | 01/01/2027 through 30/06/2027 |
| q1 | 10-Q for 31/03/2027, compared with 31/03/2026 | 01/04/2027 through 30/06/2027 |
| fy | 10-K for 31/12/2027, compared with 31/12/2026 | 01/01/2028 through 30/06/2028 |

The financial questions are the seven in the [protocol](protocol.md). The FY2026 filing is a prerequisite, never an extra annual outcome. Preserve it for all 181 names even when the older panel did not register FY2026. Q1 2026 is already sealed. Do not use a new comparative or a later amendment to fill a missing first original. The [issuer and panel crosswalk](overlap.csv) has no forecasts. Custodians need only this roster, original source evidence and the observation tool. Never forward a full new Company Facts history to a model developer.

**Result cutoff and follow-up.** Close each observation window at the end of its stated day. Retain each failed or unavailable case with timestamp, receipt and reason. Unknowns remain pending while open and ungraded at close. Human adjudication after close may use only the archived in-window evidence. Publish one descriptive tally per horizon after its deadline, with a joint multiplicity review after both close. This single origin cannot qualify a method, even with perfect results. Independent replications require their own prior registrations, dates and disjoint owners. No interim model selection, pooling into the earlier forecasts or production promotion.

## 1. Acquisition and extraction

Use a restricted folder per issuer. Within it preserve each original acquisition as a separate immutable snapshot. The folder passed below contains subdirectories named by the keys above. Each snapshot needs these bytes.

* `submissions.json` and `facts.json` are the original SEC JSON responses from https://data.sec.gov/submissions/CIK{CIK}.json and https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json for the ten-digit identifier.
* `{accession}.htm` is the exact primary document, saved under the accession with both dashes. Retain filing index, relevant notes, exhibits and acquisition log under separate custody. Verify that each receipt is genuine and covers the earliest available filing.
* `receipt.json` has keys `cik`, `custodian`, `window`, `received_utc` (ISO 8601 including offset), `url` (canonical SEC primary document URL) and `sha256` mapping each of the three original filenames to its lowercase hexadecimal SHA-256. Record the time of completed acquisition. Keep supporting files and their separate digests with the review.

Run offline from this directory with the repository interpreter in `P`. The first command needs only the base packet. For Q1 or FY the tool also prints prior-period support. To keep forecasting data outside custody, give the custodian only observe13.py, extract13.py, files13.py, the pending Q1 2026 statement rows of amounts.csv and the sample and cik columns of population.csv. The independent grader uses the full, sealed directory to repeat the check.

```bash
"$P" -B observe13.py base "$cik" "$folder"
"$P" -B observe13.py q1 "$cik" "$folder"
"$P" -B observe13.py fy "$cik" "$folder"
```

Require exact original period, form, issuer, currency, taxonomy, accession, unit and concept. Order by filing date, UTC acceptance instant, then accession. Both acceptance and receipt must be in the window. Check US Eastern dates too. [EDGAR dissemination](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/determine-status-my-filing) distinguishes transmission from acceptance. The follow-up reader permits same-business-day filing and a late submission filed the next business day, using the [published calendar](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/). Reject impossible dates, missing histories, special closures or unresolved exceptions for manual review. Do not skip an earlier filing in favor of one that parses. This conservative reader cannot authenticate the SEC bytes or infer exceptional re-dating. A valid exception requires independently documented examination before any grading.

## 2. Financial verification without predictions

For each considered horizon, record a separate `review.json` in the q1 or fy subdirectory. Include `cik`, `horizon`, `reviewer`, `reviewed_utc`, `receipts` (array of SHA-256 digests of receipt.json in outcome then base order, outcome alone for Q1), and `decisions` with one entry per indicator. Independently transcribe amounts before reconciling them to the mechanical output. Recheck first publication, documents, statement location, currency, units, attribution, noncontrolling interests, exceptional items, comparative revisions, denominator scope, dates and continuity. Verify each component from notes, including the gross expense after capitalization. A reviewer must identify every source and reconciliation in the note. A program cannot audit this judgment.

Each decision needs `status` and `note`. Use `unavailable`, `unresolved` or `incompatible` when evidence fails. Only `verified` allows scoring. For it supply `checks` with boolean true for every key and `amounts` with unscaled USD decimal strings for each required field. List the exact contract with the following command. A prev_ field is the comparative in the outcome filing. A prior. field refers to the older original.

```bash
"$P" -B -c 'import grade13 as g; print(g.CHECKS); [print(k,sorted(g.fields(k))) for k in g.INDICATORS]'
```

The combined deterioration label requires all three components independently supported. The annual comparison uses a January–December numerator and denominator in both periods. Do not clear a disputed owner amount, net interest, FX balance, mixed-period cash measure or wrong debt bucket because direction appears insensitive to it. Keep revised, alternate and unsupported figures in the notes. Neither a diagnostic change of basis nor independent review alters the as-issued call. Report irreconcilable origin evidence separately and never claim a verified-input result for that case.

## 3. Independent grading only

After the reviewer seals the evidence and the assigned independent grader has checked the actual documents, identities, timestamps and prior locks, run the relevant command.

```bash
"$P" -B grade13.py q1 "$cik" "$folder" --grader "$grader"
"$P" -B grade13.py fy "$cik" "$folder" --grader "$grader"
```

Output is a hash-named event under the ignored .runtime/f011-cycle13-observations directory for the horizon and issuer. Existing grades are never replaced. Additional judgments on a partially graded observation must refer to identical receipts and extracted values. Contradictions stop the operation. File locking serializes additions. Archive events independently, including unresolved reviews, and verify absence of gaps or deletion. A mismatched review, source, period or identity needs investigation. Never rewrite a signed file to make it pass.

Use identical verified outcomes and issuance for each pair of methods. Missing signals have null hits. Count the same issuer and period once regardless of how many methods or indicators reference it. Include all withheld and unavailable cases when reporting coverage. The fixed comparison uses the seasonal rule. As a separate exploratory check, reversal interchanges up/down, keeps flat and interchanges adverse/other for a binary warning. It uses no outcome to generate its value. This check was added **after seeing historical results** and cannot replace the primary comparison. Aggregate under the original [acceptance contract](protocol.md) with industry, issuer, ownership, period, severe-error, missingness and multiple-testing checks. Never convert an individual match into a probability.
