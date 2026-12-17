# First-quarter evidence still to come

Recorded **13/12/2026 at 18:09:28 UTC**, using the information cutoff **12/12/2026**. [Receipt](forecasts.utc) · [Locked files](predictions.sha256) · [Decision criteria](protocol.md)

**All 60 Q1 2027 forecasts are pending.** The two sets share the same design but have different annual eligibility rules. Keep them separate. The 60 companies came from the earlier annual panels and had both a comparable Q3 and a nine-month signal with every original peer. There are 62 issuer IDs including two used only as peers. Missing peers still invalidate a grade. Never substitute the next eligible company.

| Set | Annual panel | New Q1 forecasts | Both differs from v6 | Both differs from Q3 |
|---|---:|---:|---:|---:|
| [Original](q1-original.csv) | 95 | 29 | 6 | 15 |
| [Screened](q1-screened.csv) | 50 | 31 | 6 | 12 |

The combined method makes the same calls as the growth addition across all 29 in the first set. That set cannot distinguish the effect of adding margin to growth by counting matches. These small samples warrant caution even if every changed forecast proves correct.

## Q1 2027

Only the two explicit collection commands below retrieve new SEC information. No scheduler was enabled. Run from the repository root. The default verifies the registered files without a network request.

```bash
study=research/company-outlook/cycle-8
./.venv/bin/python -B "$study/follow8.py"
# From 01/04/2027 as original 10-Qs become available
./.venv/bin/python -B "$study/follow8.py" --collect original
./.venv/bin/python -B "$study/follow8.py" --collect screened
./.venv/bin/python -B "$study/follow8.py" --inspect q1
```

1. Use the first original 10-Q filed after 31/03/2027 through **30/06/2027** inclusive. Require the exact fiscal dates 01/01/2027–31/03/2027 and 01/01/2026–31/03/2026 within that report. Verify each member's identity, filing date, report date, USD sales for both periods and current NetIncomeLoss against the original consolidated statement and notes. Check material changes in control, accounting acquirer, discontinued operations, noncontrolling interests and changes to comparative amounts. Review even without an index flag. See the [source examples](finance/README.md).
2. Collection preserves raw public submissions, Company Facts, source URLs, retrieval times, file hashes, alerts, extracted figures and mechanical comparisons under `.runtime/f012-cycle8/followups/<panel>/<UTC>/`. Incomplete source retrieval stops the run. Retry in a new directory. Inspection checks completed snapshots and reconstructs results from the archived responses. The same calls in later snapshots are repeated inspections. Investigate changes and keep the first comparable observation. No partial or changed reply can authorize replacing a locked forecast.
3. The automated comparison leaves `verified` false. Preserve a separate dated review with links, accessions, amounts and reasons for any conflict. Unconfirmed results remain pending while the window is open. Exclude irreconcilable, missing or late evidence from verified grades at the deadline. Never substitute a later original or amendment. Report the mechanical results separately from verified grades.
4. For each complete panel compare both against v6 and Q3 on identical verified cases. Require more matches, positive paired lower ends by issuer and linked group, and no additional reversals versus either. Use the [same 5,000 resamples](measure8.py) as in the historical test. Missing checks prevent passing. Keep these outside live validation.

## Existing horizons

The additional predictions for the two other horizons were frozen at the same time. They use the same dated methods. They do not change any F-011 prediction, due date or receipt.

- **Q2 2027** · [Original 29](q2-original.csv) and [screened 31](q2-screened.csv). Follow the [cycle 7 observation steps](../cycle-7/prospective.md) through 30/09/2027. Use the original Q2 snapshots. The command below verifies the raw sources and reads each panel separately.
- **FY2026** · [Original subset](annual-original.csv) and [screened subset](annual-screened.csv). Run the [original annual checks and cycles 5–6](../cycle-6/reproduction.md#when-results-arrive) then the [cycle 7 comparisons](../cycle-7/prospective.md) through 06/03/2028. The annual reader verifies the original frozen results before selecting the eligible 29 and 31. Most of the year was already observed. Retain the nine-month estimate as a benchmark.
- Keep the [three software](../cycle-4/events/forward/README.md) and [three holiday-quarter](../cycle-6/events/forward/README.md) sales forecasts outside all of these comparisons, with first announcements through 31/03/2027 and filings through 30/04/2027. Keep management's original guidance midpoint. No additional sales predictions were created here.

```bash
./.venv/bin/python -B research/company-outlook/cycle-8/follow8.py --inspect q2
./.venv/bin/python -B research/company-outlook/cycle-8/follow8.py --inspect annual
```
