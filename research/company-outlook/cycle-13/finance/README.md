# What the financial statements support

**Review at 13/12/2026.** Keep annual v6 and all 2,111 original forecasts unchanged.
Carry Q1 operating margin forward only as a registered research question. Pause score
development, annual extrapolation and confidence labels. A result about sales,
earnings or cash cannot certify a firm's ability to refinance.

## What changed on reading the filings

The [financial contract](plan.md) and the [manual decision rules](dispositions.md)
record the review sequence. The first 10-Q for 30/09/2026 was matched to the SEC
submissions history, CIK, original accession, publication and file digest for
[572 US-form filers](sources.csv), including peers, 443 earlier and 129 additional.
The cutoff for facts is 12/12/2026. The work used originals archived by 13/12/2026.
[Every extracted fact](ledger.csv) retains its context, displayed precision and
identifier. Dollar columns are unscaled USD, amounts in parentheses on a statement
need a sign check and an empty field means missing. [The worksheet](review.csv)
contains 232 manual judgments on 195 companies with 33 selected bilingual examples.
[The screening file](screen.csv) retains every company and control, including
unreviewed claims. Read [the denominators](yield.csv) with each result.

| Test, selection | Eligible | Examined | Mismatch | Supported | Unresolved |
|---|---:|---:|---:|---:|---:|
| Maturity, alert | 80 | 80 | 79 | 1 | 0 |
| Maturity, clear | 8 | 8 | 7 | 1 | 0 |
| Interest, alert | 65 | 65 | 25 | 21 | 19 |
| Interest, clear | 216 | 40 | 1 | 39 | 0 |
| Operating cash, alert | 1 | 1 | 0 | 1 | 0 |
| Operating cash, clear | 565 | 32 | 0 | 32 | 0 |
| Operating cash, missing total | 6 | 6 | 0 | 6 recoveries | 0 |

“Clear” means the screen issued no alert. Many cash statements lacked sufficient
terms for a full identity. The 484 missing maturity and 291 missing interest tags
were outside manual review. The two clear samples use the preselected hash order.
These targeted checks estimate review yield within each selected set. They cannot
establish a population error rate or measure forecast benefit. The reviewer knew
prior cycle examples. The rules used actual captions during development.

### Debt due within a year

The official [2025](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml)
and [2026](https://xbrl.fasb.org/us-gaap/2026/elts/us-gaap-doc-2026.xml) FASB
documentation for `LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths`
says “maturing in next fiscal year following current fiscal year” and excludes
interim reporting “from current statement of financial position date (rolling
approach)”. The word *rolling* appears in the exclusion. The complete documentation
label has UTF-8 SHA-256
`60b1ced8bffe67557b107650e13783bd83d5258600ab5936d548df7f6ed6592f` in both
versions. [The retrieval ledger](definitions.csv) records each XML digest and time.
The note heading governs what an issuer actually disclosed.

Only two of 88 [reported schedules](schedules.csv) described the requested period
01/10/2026 through 30/09/2027. Eighty-three entries were for 2027 and three were
for the remainder of 2026. These 86 date mismatches concern the proposed use.
They say little by themselves about errors in a company's accounts. A year in
the first row caption caught 79 of the 86, missed seven and falsely flagged
[Idaho Strategic](https://www.sec.gov/Archives/edgar/data/1030192/000165495426009817/idr_10q.htm),
whose $749,368 covered exactly the right twelve months. Read row and column dates.

The balance of 2026 sets a lower bound. Adding all of 2027 sets an upper bound
for the same nonnegative payment schedule. Keep leases, interest, short-term
balances and other qualifications visible. Never spread the annual amount
evenly. Seventeen amounts matched including 15 coinciding zero buckets, five
differed on the disclosed basis, 65 were indeterminate and one had conflicting
dates. The five include [Teads](https://www.sec.gov/Archives/edgar/data/1454938/000145493826000077/tead-20260930.htm)
whose schedule includes short-term balances, [Karat](https://www.sec.gov/Archives/edgar/data/1758021/000175802126000037/krt-20260930.htm)
with final maturity on 01/07/2027, [PayPal](https://www.sec.gov/Archives/edgar/data/1633917/000163391726000088/pypl-20260930.htm)
and [BRC](https://www.sec.gov/Archives/edgar/data/1891101/000189110126000049/brrc-20260930.htm)
whose remainder exceeded the tag, and Fluent below. At
[Planet 13](https://www.sec.gov/Archives/edgar/data/1813452/000143774926036573/plnh20260930_10q.htm)
the schedule and contract summary disagree on the year for $9.75m of cash-secured
debt. Both dates fall inside the window, with $9.9m of restricted cash a separate
consideration. The conservative worksheet leaves the disputed amount open.

Nine of 82 tagged amounts exceeded reported cash, with six cash values unavailable.
Four of those nine still exceeded cash on the lower bound and five became uncertain.
One new exception emerged. [Fluent](https://www.sec.gov/Archives/edgar/data/1460329/000143774926036593/flnt20260930_10q.htm)
showed zero in 2027 yet $32.138m on the receivables facility in the remainder of
2026 against $11.436m cash. Repayment terms on aging receivables, accessible cash,
operating needs, undrawn committed lines, conditions and renewal terms all matter.
This is a reason to read the agreement. A financing gap or default remains unproven.

### Interest pressure

The working numerator is nonoperating interest recognized in earnings after
capitalization and before offsetting interest income. Check the nine-month period
and revenue on the same basis. A screen using captions and signs caught 25
mismatches among 65 alerts, sent 21 supported amounts to review and left 19
unresolved. A bare net label was insufficient. The clear sample missed
[Caesars](https://www.sec.gov/Archives/edgar/data/1590895/000159089526000033/czr-20260930.htm).
In millions, 1,722 less 2 capitalized leaves 1,720 expensed before 8 of interest
income. Of the 26 total mismatches on 105 reviews, 22 had positive tagged figures.
A nonnegative requirement cannot resolve scope.

* [Baxter](https://www.sec.gov/Archives/edgar/data/10456/000162828026068278/bax-20260930.htm)
  showed −$38m of income in the expense field and $229m of expense in the note.
* [Syndax](https://www.sec.gov/Archives/edgar/data/1395937/000119312526443625/sndx-20260930.htm)
  reported $4,000 in other interest alone. Including $35.777m for royalty financing
  and $1.719m for convertibles brings the total to $37.500m.
* [KVH](https://www.sec.gov/Archives/edgar/data/1007587/000100758726000031/kvhi-20260930.htm)
  remains unresolved. In thousands, −1,437 + 1,644 + 6 + 254 = 467 pretax.
  Reading parentheses as a charge would give 455.

After locking the judgments, [matching against the supplement](forward_review.csv)
showed 91 of 181 issuers with interest calls, each repeated for both horizons.
Of 34 reviewed current inputs, nine mismatched, 20 were supported and five were
unresolved. The other 57 are unreviewed. Eight of nine mismatches also had
corroborated prior-year reported amounts. Agreement across filings can preserve
the same scope problem.

[Three two-period sensitivities](interest_sensitivity.csv) leave Riley and
Caesars favorable. [Tri-State](https://www.sec.gov/Archives/edgar/data/1637880/000163788026000052/tris-20260930.htm)
changes from +0.72655 percentage points to −0.23980 after deducting capitalized
interest in both periods. In USD thousands, the adjusted measure is
100 × ((144,278 − 16,951)/1,223,633 − (138,045 − 5,227)/1,247,650).
That is inside the stable band of ±0.25. Both recorded favorable calls remain
intact. These are selected sensitivities, with no estimate of how often directions
would change.

### Operating cash

[Primary checks](cash.csv) matched all three cash categories to an explicit change
before FX or to the movement including FX with an explicit currency effect.
Of 255 complete statements, 253 tied exactly. [EDAP](https://www.sec.gov/Archives/edgar/data/1041934/000110465926123330/edap-20260930x10q.htm)
differed by $1,000 inside a $2,500 rounding allowance. [Thryv](https://www.sec.gov/Archives/edgar/data/1556739/000155673926000052/thry-20260930.htm)
had a $303,000 residual from an omitted discontinued currency effect. Operating cash
was correctly −$37.867m + $77.453m = $39.586m. The remaining 317 lacked a complete
primary identity. All 14 explicit continuing-plus-discontinued sums tied to their
reported totals. Six other missing totals could be recovered from both explicit
components after checking the statements.

An [exploratory follow-up](additional_cash.csv) after the lock used an exchange
effect explicitly including disposal groups and discontinued operations in 98
of the 317. The remaining 219 still lacked a full bridge. Of those 98, 96 tied
directly. The two discrepancies had different explanations.

* [Scientific Industries](https://www.sec.gov/Archives/edgar/data/87802/000165495426009783/scnd_10q.htm)
  disclosed a separate $232,200 discontinued cash inflow. Note 11 identifies the
  entire amount as operating. The comparable total is −$2,475,000 + $232,200 =
  −$2,242,800. Adding $2,710,200 investing, zero financing and −$73,300 FX
  gives the reported increase of $394,100. This missed scope issue lies outside
  the 181. The combined amount would also need a matching revenue denominator.
* [Sylvamo](https://www.sec.gov/Archives/edgar/data/1856485/000185648526000044/syl-20260930.htm)
  disclosed a $6m decrease in cash held for sale. In millions, 92 − 167 + 76 + 0
  gives 1 including that cash, and 1 − (−6) gives the reported 7 outside it.
  Operating cash already includes discontinued activity. The forward cash
  measure was withheld for a separate comparative revision.

Do not fold these two post-inspection explanations into the original 232 reviews.
An identity alone cannot establish category labels or forecast comparability.

## What the comparisons establish

[Exact fraction calculations](challenge.py) independently reproduced the call
directions on 9,926 early, 11,417 later and 2,534 supplementary opportunities
using 10,586 source rows. This includes 2,176 issued supplementary calls.
The [main results](../metrics.csv) and [exploratory reversal](../reversal.csv)
use the same matched outcomes below. Repetition uses the latest available
same-season change, reversal takes the opposite direction and leaves flat
unchanged. Reversal was added after historical inspection. All history was
already exposed. None of this earns validation credit.

| Financial measure | Q1 matched | Q3 hits | Repeat | Reverse | Full year matched | Q3 hits | Repeat | Reverse |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Revenue acceleration | 647 | 364 | 210 | 385 | 504 | 185 | 182 | 263 |
| Operating margin | 636 | 324 | 232 | 319 | 509 | 195 | 215 | 211 |
| Parent net margin, as tagged | 656 | 329 | 224 | 336 | 512 | 196 | 204 | 216 |
| Operating cash margin | 640 | 252 | 206 | 342 | 517 | 182 | 183 | 236 |
| Interest expense burden | 27 | 16 | 12 | 10 | 0 | — | — | — |
| Current ratio | 789 | 413 | 291 | 375 | 668 | 242 | 266 | 288 |
| Broad deterioration | 573 | 329 | 248 | 325 | 448 | 212 | 223 | 225 |

Consecutive Q1 year-on-year changes share a middle amount with opposite signs.
A transitory shock can therefore depress repetition and favor reversing the last
move. Q1 operating margin gained 92 correct calls over repetition but only five
over reversal, with 41 disagreements on unobserved outcomes. Its crossed
company-by-year interval versus reversal spans −11.4 to +12.2 points. The annual
comparison skips the unclosed year. Cash conversion is particularly exposed to
billing, inventory, acquisition and seasonality. Nine months cannot reveal a
standalone third-quarter cash-flow change. Interest's 27 cases are from one
origin. Current ratio measures balance-sheet composition and can rise through
slow-moving inventory.

The [common cases](../common.csv) show 324 correct operating directions against
203 from reusing the peer-relative class on the same 636 Q1 outcomes. However
the separate method made 209 opposite-direction errors versus 141 for that
proxy. If an ordinary error costs one and an opposite error costs three,
[the losses](../costs.csv) become 730 and 715 respectively. That hypothetical
cost is a sensitivity, with no financial loss estimate. The original proxy
answers a different economic question.

For 573 Q1 deterioration comparisons the latest change gave 141 correct warnings,
124 false alarms, 120 misses and 188 correct non-warnings. Reversal gave
155, 142, 106 and 170. On 448 annual cases the latest change gave 87, 125,
111 and 125. On the larger [624 Q1 cases](../confusion.csv) with the original
combined proxy, the separate method caught 155 of 285 adverse changes versus
79, with 137 false alarms versus 86. A firm may still grow during a slowdown.
The binary rule cannot estimate distress probability.

[Splitting the original peer test](../split.csv) is a separate question.
Relative sales growth and net margin got 505 and 554 of the same 744 cases,
versus 325 and 326 using the joint direction for each. Opposite errors also
rose to 164 and 156 versus 85 and 73. The joint class retained 458 correct
on its own outcome. The [blind second readings](second.csv) matched five of
six pair decisions. Diana and Euroseas both use time charters. The second
reading rejected the match because dry bulk and container shipping respond to
different customers and rates. Keep the disagreement and the original group.

## Reproduction

Run from the repository root. Only the last four commands require the original
local SEC archives. The independent calculations verify dates, classifications,
paired point estimates, missing-outcome bounds, the recorded calibration
summaries, the split comparison and error weights. This script does not
regenerate bootstrap draws or establish the meaning of every historical filing.

```bash
P="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-13/finance
sha256sum --quiet -c plan.sha256 second.sha256 controls.sha256 files.sha256
"$P" -B controls.py
"$P" -B assess.py
"$P" -B notes.py
"$P" -B scope_check.py
"$P" -B challenge.py
"$P" -B -m pytest -q -p no:cacheprovider test_finance.py
"$P" -B archive.py
"$P" -B second.py
"$P" -B scope_check.py --originals
"$P" -B forward_check.py
```

For an optional online recheck of the public FASB documents alone, run
`"$P" -B definitions.py --public-taxonomy` in the same shell. Existing CSVs must
match exactly. Human interpretations and their filing links remain available
for independent challenge.
