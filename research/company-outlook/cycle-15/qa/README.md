# Independent review of Cycle 15

15/12/2026 · [Test plan](plan.md) · [Added skill scope](scope.md) · [Discovery links](routing.md) · [Direct chat exercise](direct.md) · [Run record](checks.txt)

**Local feasibility work and the standalone skill passed review. Keep v6 and the previously registered calls unchanged.** The tests found no independent evidence for a model change. The reader can use the Israeli examples to ask better questions about a business. A historical anecdote, a checked calculation or a simulation contributes zero additional validation observations.

## Correction and source review

**Resolved.** The initial Ham-Let example assigned 113 finished-goods days to 2018. In the [rendered Hebrew disclosure, section 37.2.2](https://mayafiles.tase.co.il/rpdf/1286001-1287000/P1286622-00.pdf#page=41), the sequence is 113 in 2017, **119 in 2018** and **124 in 2019**. The five-day increase replaces an apparent eleven-day increase. I inspected the original PDF visually and checked its digest against the [case record](../israel.md). I then checked the corrected ledger, both language versions and the rebuilt offline report.

The [issuer’s IFRS 16 comparison](https://mayafiles.tase.co.il/rpdf/1286001-1287000/P1286622-00.pdf#page=59) gives 2019 operating cash of $14.713m reported and $11.125m excluding the lease change. Against $3.338m in 2018 the increases are $11.375m and $7.787m respectively. The $3.588m difference matters before attributing an improvement to operations. [Note 6](https://mayafiles.tase.co.il/rpdf/1286001-1287000/P1286622-00.pdf#page=124) gives a separate year-end receivables balance. Its annual cash effect remains unknown. I also reconciled all three stages of stock to [note 7](https://mayafiles.tase.co.il/rpdf/1286001-1287000/P1286622-00.pdf#page=125).

* I checked Davidi’s descriptions of technology and extended observation in [Globes](https://www.globes.co.il/news/article.aspx?did=1000807946), active control in [Ynet](https://www.ynet.co.il/articles/0,7340,L-4935203,00.html) and Ham-Let’s acquisitions in [Calcalist](https://www.calcalist.co.il/local/articles/0,7340,L-3759055,00.html). They establish his stated reasoning. They cannot isolate the effect of his intervention.
* [Gilat’s 2015 filing](https://www.sec.gov/Archives/edgar/data/897322/000117891316004773/zk1618214.htm) places the $393m Peru figure across four projects and about eleven years. Removing a $1.508m charge alone leaves a $42.193m operating loss. The [Israeli control decision](https://www.gov.il/BlobFolder/legalinfo/ormatindustriesltd/he/8891.pdf#page=2) concerns Ormat Industries. In [Ormat Technologies’ 2017 filing](https://www.sec.gov/Archives/edgar/data/1296445/000143774918004850/ora20171231_10k.htm) product and electricity margins moved in opposite directions. Both product backlog amounts included revenue already recognized.
* I checked Buffett’s [ISCAR discussion](https://www.berkshirehathaway.com/letters/2006ltr.pdf#page=4) against [Berkshire’s announcement](https://www.berkshirehathaway.com/news/jul0506.html). The $4bn paid for 80% is consistent with a $5bn transaction valuation. The [textile example](https://www.berkshirehathaway.com/letters/1985.html), [sustaining investment](https://www.berkshirehathaway.com/letters/1986.html) and [restructuring discussion](https://www.berkshirehathaway.com/letters/2016ltr.pdf#page=15) support questions about economics. The precise two-year earnings rule belongs to this research.

## Independent calculations

| Check | Result and limit |
|---|---|
| [Filing capacity](metadata.py) | Recounted 432,185 metadata rows from 61 archived SEC indexes. Across 630 year and pooled rows, consecutive Q3 identifiers fell from 6,368 to 4 after exclusions, annual 10-K from 6,118 to 1 and Israeli-incorporated 20-F from 107 to 10. The annual 2012 origin lacks earlier coverage. No surviving candidate's financial values were used. |
| [Earnings and inventories](inputs.py) | From prior exposed inputs, 30 of 36 earnings comparisons had support. In the 15 main cases only KDP FY2021 added a decline warning, from 160 cents to 140 versus 150 reported. The other added warning, PEP FY2013, lies outside this group. In 781 inventory attempts, 242 had comparable stock, 216 also had matching margin inputs and 32 also had paired obligations. Unknown disclosure stays unknown. |
| [Financial evidence](financial.py) | Verified all 38 Israeli entries, 20 results, both lease bridges, six original earnings releases and the denominators and tax effects. Traced both dated amounts and filing links for all 32 contract rows. Independently read selected disclosures including [Aptiv](https://www.sec.gov/Archives/edgar/data/1521332/000152133224000073/aptv-20240930.htm), [Enphase](https://www.sec.gov/Archives/edgar/data/1463101/000146310123000165/enph-20230930.htm) and [IPG](https://www.sec.gov/Archives/edgar/data/1111928/000111192823000170/ipgp-20230930.htm). The full narrative review of all 32 belongs to [finance](../finance/inventories.md). |
| [Custody](control.py) | Rechecked all 24 fictional fixtures and 183 additional cases covering boundaries, tampering, missing evidence, conflicts and roles. These local checks cannot establish authenticity, beneficial control or actual independent custody. |
| [Preservation](preserve.py) | Compared against the [original fingerprints](before.txt), including prior local changes. The 409 earlier calls and 1,702 in 127 cells remain pending as recorded. The 2,176 supplement calls and 358 gaps overlap existing periods. There was no new live inquiry, grade, database access, monitoring, application change or release. |

### Why 80% power can still leave a close call

I independently located the first integer satisfying each of 21 sizing and 18 decline calculations. I then [recomputed](power.py) 105 designs of 5,000 synthetic studies each, counting ordered pairs sharing years or sectors to rebuild the covariance. Selective retention of 90% of wins, 70% of losses and 80% of ties gives an expected gain near 5.04 points under a true zero gain. Larger biased samples cannot fix this.

As a separate check without random draws, let p = 81/201. The exposed observations included 97 differing labels, 16 with both wrong, leaving 37 wins and 44 losses. In the independent design the number of nonzero differences M is binomial with n trials and probability p. Conditional on M, wins W are binomial with probability (1 + d/p)/2. I summed the exact tails for net hits 2W − M above the assumed known-variance cutoff and then also required a gain of at least 3 points.

| Independent retained pairs at true d = 0.03 | Above positive cutoff | Also meets the 3-point minimum |
|---:|---:|---:|
| 500 | 12.223% | 12.223% |
| 4,254 | 80.212% | 50.118% |
| 5,318 | 88.722% | 50.037% |

These are probabilities for that hypothetical distribution and cutoff alone. The 5,318 row assumes all retained, separate from the simulated 80% retention arm. Real clustering, acquisition overlap and missing outcomes require their own analysis. The original annual gate still requires at least 28 of 30 to clear its Wilson lower bound.

## Reader and direct AI checks

I tested the [standalone report](../report/index.html) in [an isolated offline Chrome profile](browser.py) at 320, 390, 810 and 1,440 pixels. Both languages, all four views, keyboard focus and navigation, expanded details, reference targets, the five Israeli tables and the planner passed. I visually inspected mobile and desktop renders. No screen reader or live application session was exercised.

From outside the repository, I verified the local alias and validator, the four discovery links and all three archived files. The [fictional exercise](direct.md) produces ₪19m cash after all capital spending without counting inventory twice. Sustainable earnings, control benefits and valuation remain unresolved. Future implicit skill selection was not tested.

I checked seven [isolated application regression receipts](../regression.csv) against their actual logs and 330 distinct test files. They record 5,962 passes and one opt-in local AI acceptance skip. These checks are separate from the direct skill exercise.

## Replay in this workspace

Run from the repository root with assertions on. The preserved public archives, Chrome, local aliases, package, regression logs and original worktree are required for the complete review. Later changes can invalidate historical fingerprints. [Reproduction notes](../reproduction.md) cover the main research replay.

```sh
set -e
qa=research/company-outlook/cycle-15/qa
for script in metadata inputs power financial control browser
do
    ./.venv/bin/python -B "$qa/$script.py"
done
./.venv/bin/python -B "$qa/preserve.py" --final
```
