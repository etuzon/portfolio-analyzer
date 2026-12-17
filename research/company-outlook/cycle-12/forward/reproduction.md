# Reproduce and later grade Cycle 12 registrations

[Decisions and population](README.md) · [Frozen design](protocol.md) · [Custody and exclusions](custody.md) · [Calls](forecasts.csv)

## Local replay

Run in the original project with assertions enabled. The registration uses Python 3.14, the earlier research files, Bubblewrap and its system Python. There is no application import or access to account information. All dates in the CSV registration use dd/mm/yyyy. SEC receipt and machine metadata use ISO. All filing amounts are unscaled in the indicated reporting currency and all gaps are percentage points.

The design was locked at [20:17:32 UTC](design.utc), inputs and forecast code at [20:24:35.222959 UTC](membership.utc) and forecasts at [20:24:35.275413 UTC](registration.utc) on 13/12/2026. Each step includes a SHA-256 manifest. Local records establish ordering and enable integrity checks. They cannot provide an external timestamp or prevent deliberately rewriting all files. The reader tools were developed after forecast registration. They exercise no live outcomes.

From the repository root, this block verifies the portable files, reconstructs forecasts through a no-network child process and runs synthetic and integrity checks.

```bash
set -e
P="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-12/forward
sha256sum --quiet -c design.sha256
sha256sum --quiet -c membership.sha256
sha256sum --quiet -c registration.sha256
sha256sum --quiet -c followup.sha256
"$P" -B register12.py
"$P" -B observe12.py
"$P" -B recruitment12.py
"$P" -B -m pytest -p no:cacheprovider -q test_forward12.py
```

To verify source bytes and repeat the selection and statement matching, continue in the same directory. This requires the dated local SEC archives under the project’s ignored `.runtime/`. The files listed in [input receipts](sources.csv), [original reports](documents.csv) and [40-F covers](covers.csv) give public URLs, local paths relative to that root, retrieval UTC and SHA-256 of decompressed bytes. The two roster digests refer to each SEC archive’s sub.txt. The pre-registration collector used the earlier SEC archives plus 652 new submission histories, one Company Facts response, 217 new original documents and six exhibits. Its live modes are closed. No new download is needed. Each replay checks existing outputs byte for byte.

```bash
"$P" -B collect12.py
"$P" -B selection12.py
"$P" -B evidence12.py
sha256sum --quiet -c membership.sha256
"$P" -B register12.py
```

## Observe on demand only

The following is for the **independent future outcome custodian**, outside acquisition, screening and development. No scheduler is installed. Older forecasts have their own [readers and sequence](../../cycle-11/history.md#existing-evaluation-sequence) and [Cycle 11 readers](../../cycle-11/forward/reproduction.md#when-statements-arrive). Do not replace any of them. For each requested new [panel](panels.csv), observe only within its actual inclusive filing window. UTC is used. The example below applies **only** from 01/04/2027 to 30/06/2027.

```bash
panel=new_Q1_2027
"$P" -B observe12.py --collect "$panel"
"$P" -B observe12.py --inspect "$panel"
```

Only the explicit collection command uses the network. It requests each member’s SEC filing history and Company Facts, checks identity and receipt times, extracts the first qualifying original record with exact accession, duration and basis, and stores a timestamped snapshot in `.runtime/f011-cycle12-forward/followups/{panel}/{UTC}/`. Data from other periods in those raw responses must remain with the custodian. The derived fields contain no forecasts or grades. Preserve incomplete snapshots. In the absence of complete.json retry to a new folder within the window. Inspection rechecks digests and reconstructs observations offline. Never join repeated inspections as independent trials. Changes in a filing, missing history, incompatible taxonomy or currency, altered 2026 nine-month values, conflicting support, missing comparative income for a Q4 difference, nonpositive sales or a late filing preclude a mechanical grade. Review first filing order and every material event even when the metadata automated checks find no flag.

## Independently reconcile and grade

Keep the independent statement reviewer blind to predictions. Provide only the observations, original SEC links, membership, input reports, design, period and evidence fields. Use the precise UTC folder name from the preceding step as the shell variable `snapshot`.

```bash
"$P" -B adjudicate12.py "$panel" "$snapshot"
```

The command reconstructs the snapshot and emits worksheet.csv with all amounts blank. The reviewer copies that file to review.csv in the same snapshot folder. Keep a row per CIK and preserve the filing and period keys. For each member, inspect the original statement, notes, management discussion, transaction reports and the dated comparison bases. For 40-F reports inspect the consolidated statement exhibit and its shared contexts. For Q4 inspect both original years and both nine-month columns. Require a reconciled scope and document standalone corroboration or its absence. Resolve amended statements, changes in control, ownership and revenue or earnings classification before acceptance. No retrospective substitution.

* When uniquely supported, supply status `verified`, reviewer, reviewed_utc in ISO with time zone, a review note identifying sources and exact lines, and `yes` for each of the ten [checks](adjudicate12.py). Enter independently transcribed sales, prior_sales and net_income as unscaled amounts in the original reporting currency. A discrepancy stops adjudication.
* Store each member’s supporting evidence in `documents/{CIK}.zip` under the snapshot. Include the original primary filing named `{accession}.htm` using the accession with dashes and, for Q4, `{nine_accession}.htm`. Include all relevant exhibits, working reconciliations, UTC retrieval receipts, source URLs and hashes in that bundle. Supply its SHA-256 as evidence_sha256. The tool checks the outer digest and document names. It cannot authenticate the reviewer, guarantee the documents’ origin or evaluate the accounting judgement.
* Leave other observations `unreviewed`, `unavailable` or `incompatible`. Explain why. Unresolved observations remain pending in the window and ungraded at close. The original pending ledger always remains immutable.

Only after the **separate grader** confirms independent evidence, sources and reviewed amounts, run the following offline.

```bash
"$P" -B adjudicate12.py "$panel" "$snapshot" --grade
```

A new folder under the snapshot's grades/ contains the evidence review, grades, gaps and a SHA-256 receipt. The reader omits previously verified comparisons, rejects conflicts and never fills a missing peer. Keep one grader operation at a time per panel. A blank agreement-only call is an abstention on otherwise eligible US data. Blank unavailable signals or absent outcomes are unsupported. Neither earns a hit. Grade every other eligible forecast for that comparison against the same original outcome. Keep the original evidence and history even if a later review exposes an issue. Apply the predetermined [acceptance and uncertainty criteria](protocol.md#acceptance) externally to verified records, including missing bounds and dependence. There is no promotion step.

## Prepare a future cohort

The [planning utility](recruitment12.py) takes independently pre-screened metadata only. Its default reproduces reserve counts. For a new study use a newly frozen origin, a separate evidence custodian and an independent ownership and financial review. Supply a CSV with columns `cik,sic,owner,taxonomy,currency,permission,business,market,source,annual_sales,period_end,filed,outcome_start`. Use padded identifiers, documented ultimate owner identifiers, exact business and customer market labels, an original HTTPS disclosure link, unscaled positive consolidated annual sales and ISO dates. Require `cleared` for a completed independent review. Verify all owners against historical and active groups separately. The key alone cannot identify common control.

```bash
"$P" -B recruitment12.py --future "$candidate_file" --as-of "$origin"
```

This produces proposals on standard output. It excludes the 592 earlier open identifiers, the new membership and final exclusions, rejects repeated owners and requires filing by the future origin and yet-to-start outcome periods. It never fetches data or records a forecast. Use an independent subsequent design and lock. Retain the unused candidates and attempted exclusions. No live usage or monitoring is enabled.

## Follow-up reader correction on 13/12/2026

After independent QA reproduced two invalid synthetic timestamp acceptances, the reader was changed before any real observation. Require an aware acceptance time after the report end and by the receipt. The historical Q3 component of implied Q4 2026 must have been accepted by the original registration instant. The [first receipt and code](../diagnostics/initial_followup/) remain evidence of the failed control. The new [follow-up manifest](followup.sha256) covers the revised offline reader and tests. No design, membership, prediction, deadline or registration hash changed. The [independent retest](../qa/dates.py) checks the exact microsecond boundary, every filing window and missing members.
