# How much evidence would change the decision?

15/12/2026 · [Feasibility design](protocol.md) · [Study sizes](power.csv) · [Declines](declines.csv) · [Simulation results](simulations.csv) · [Custody rehearsal](custody.csv)

**Decision.** Preserve existing forecasts. Under the assumptions below, an isolated favorable historical comparison, 500 reused cases or a larger simulation cannot qualify a change. The first obstacle is the lack of an eligible independent sample with the right inputs. The second is agreement on what improvement would matter economically. Neither is solved by trying more formulas.

## 1. Count reports before asking for private or protected evidence

[The 61 SEC indexes](indexes.csv) span Q3 2011 through Q3 2026. [The SEC describes the datasets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) as structured extracts subject to revision and coverage limitations. We used submission metadata only. The archived downloads, retrieved on 12/12/2026, can include administrative revisions. They cannot certify what an investor could have retrieved on each historical day. We excluded amendments and used filing dates for a preliminary availability check. Exact acceptance, first release, fiscal start, reporting basis and control remain to be verified. No investor was selected using later performance.

For origins 2012–25 require one filer, SIC 0100–5999 or 7000–8999, calendar period end and a later filing by the specified cutoff. Keep the first eligible identifier per origin by filing day and accession. For quarterly reports, 30/09 by 12/12 and 31/03 by 30/06 in the same origin year. For annual reports, previous 31/12 by 30/06 of the origin year. The March sensitivity uses 31/03. Q3 2011 supports the 2012 quarterly comparison. The 2010 annual statements due in early 2011 precede the first archive. Consecutive annual coverage therefore begins in **2013**. The 2012 zero is structural.

| Distinct filers in the historical archive | Before exclusions | After exclusions | Of those, manufacturers at the later date |
|---|---:|---:|---:|
| One Q3 10-Q | 7,035 | 29 | 11 |
| Consecutive Q3 10-Qs | 6,368 | 4 | 2 |
| Same two Q3s and an earlier Q1 in the origin year | 6,319 | 4 | 2 |
| Consecutive December 10-Ks by June | 6,118 | 1 | 1 |
| Consecutive December 10-Ks by March | 5,092 | 1 | 1 |
| Israeli incorporation, one December 20-F | 123 | 15 | 11 |
| Israeli business address, one December 20-F | 143 | 21 | 14 |
| Israeli incorporation, consecutive December 20-Fs | 107 | 10 | 8 |
| Same Israeli incorporation requirement, both by March | 78 | 6 | 5 |

[All screens](screens.csv) · [Each year](by_year.csv) · [Reproduction](capacity.py). The prior screen excludes all Cycle 11 exclusion and population lists, successful Cycle 12 fact receipts, the Cycle 12 reserve, and Cycle 13 fact histories. This is conservative. Even some prior metadata screenings exclude a company. The final screen additionally protects earlier pending issuer, peer and alternate lists, overlapping supplements, Cycle 14 targets and peers, beverage inputs and identified investor examples. The last step does not further reduce these counts. A filing identifier can still represent a subsidiary or a successor. The count is optimistic even within each retained filter. Distinct companies, years, form types and countries cannot be added together here.

The December 10-K screen is only a supporting document check. A first earnings release can precede the annual filing and requires its own original per-share bridge. A 20-F cannot establish a US GAAP earnings bridge or a September 10-Q. Local-only Israeli disclosures, other fiscal calendars and future issuers are outside this screen. Four and one are the remaining identifiers in two particular historical screens, **not** estimates of all potential future companies. We did not read financial amounts of any remaining candidate.

## 2. Define the paired observation

* **EPS, annual year underway.** The baseline A carries forward company-adjusted diluted earnings. The alternative U restores the current signed after-tax productivity or restructuring adjustment only when both immediately adjacent original reconciliations give nonzero amounts of the same sign. Verify share basis and changes in operations. For first comparable reported GAAP diluted EPS Y, benefit is |A − Y| − |U − Y| in US cents per share. Ties remain. Unknown inputs get no issue. An unavailable outcome stays unknown. The [earnings review](finance/README.md) bounds the change for a fixed pair by |A − U|. This bound applies even if individual errors are unbounded.
* **Declines.** A missed decline requires Y below the original reported level G and an estimate at least G. Record warnings on non-declines separately. Compare warnings on the same actual declines. A lower mean absolute error need not reduce misses. For example G = 100, A = 120, U = 100 and Y = 80 give a 20-cent benefit yet both forecasts miss the decline.
* **Following Q1.** The research question concerns the company's own change in operating margin. Against repeating the Q3 change, compare the sign of 100 × (prior September finished goods / prior standalone Q3 sales − current September finished goods / current standalone Q3 sales). Keep the original flat band including ±0.5 percentage points and numerical tolerance, sales and inventory comparability rules, and original statement dates. Each case scores +1 if only the candidate matches, −1 if only the benchmark does, otherwise zero. Different labels can both be wrong. The original 37 wins and 44 losses out of 201 give the illustrative nonzero fraction p = 81/201. The full-year diagnostic and peer-relative questions stay separate.

## 3. Size each review before enrollment

The [paired planning script](planning.py) uses Z = 2.24140 and B = 0.84162 from the normal distribution. This models a two-sided 2.5% test and 80% power against zero. The level plans conservatively for the first Holm comparison across two primary questions at family level 5%. This is approximate planning. For background on discordant pairs and exact alternatives see [NCSS on matched proportions](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/PASS/Tests_for_Two_Correlated_Proportions-McNemar_Test.pdf#page=3).

* For a mean EPS benefit d with paired standard deviation s, use ceil(((Z + B) × s / d)²). A hypothetical 2-cent benefit and 20-cent standard deviation require **951 pairs per review**, or 1,189 attempted pairs at 80% expected retention. Two independent reviews require 2,378 attempts on those assumptions. A cent is not equally important to every company. No minimum benefit has been approved. Blinded variance, split sensitivity, distribution across issuers and the decision cost of missing declines matter.
* For directional gain d expressed as a fraction, the variance is p under zero and p − d² under the assumed effect. Use ceil(((Z × √p + B × √(p − d²)) / d)²). For 3 points at p = 81/201 this is **4,254 independent pairs per review**, 5,318 attempts at 80% expected retention and 10,636 for two separate reviews. At 10% discordance the comparable count drops to 1,054 pairs. At 60% it rises to 6,335. The 2-point sensitivity would fall short of the required effect floor even if the true effect were detected precisely.
* For a 5-point increase in decline detection at p = 25%, the same equation gives **948 actual declines**. Assuming 20% of cases decline and 80% remain usable, allow 5,925 attempts per review. This is a planning sensitivity, with no agreed threshold or extra confirmatory test. A future confirmatory family including this claim needs its own multiplicity plan. All retention calculations are expected counts rounded up. They give no assurance that a realized sample will be sufficient.

## 4. What can fool the test?

[Generator](simulate.py) · [Frozen generator and seed](scenario.sha256) · [105 designs](simulations.csv). Each row summarizes 5,000 hypothetical study draws, seed 150215. The 525,000 simulated studies yield zero real forecasts. A single simulated frequency has Monte Carlo standard error at most 0.71 percentage points assuming independent draws. The table below counts trials crossing a positive cutoff and, separately, clearing the observed 3-point floor as well.

| Q1 design under a hypothetical true 3-point advantage | Rows attempted | Positive result using design variance | Also clears 3 points |
|---|---:|---:|---:|
| Independent | 500 | 12.34% | 12.34% |
| Independent | 4,254 | 79.84% | 49.82% |
| Each issuer duplicated | 4,254 | 47.22% | 47.22% |
| Shared sector and year effects, three years | 4,254 | 19.38% | 19.38% |
| Same sector and year effects, nine years | 4,254 | 29.72% | 29.72% |
| Independent, 80% retained at random | 5,318 | 80.66% | 49.64% |

Each hypothetical issuer belongs to one origin and one of eight sectors. Divide the sample as evenly as possible. Draw one common independent sign per year and sector per study. Conditional signed mean is the true gain divided by the unit scale plus the two signed shocks, zero in independent designs. Each Q1 shock is ±3 points and each EPS shock ±1 cent. Draw nonzero cases with probability p, then assign positive and negative unconditional probabilities (p ± conditional mean)/2 within each cell. For Q1 multiply by 100 for points. For EPS use p = 1 and a fixed magnitude of 20 cents, with a 20-cent null standard deviation and √396 under a 2-cent benefit. One possible pair of earnings outcomes is 80 and 140 for the 120 versus 100 example. At 951 independent EPS pairs the positive rate was 79.28%, falling to 44.38% with shared shocks. These are invented distributions.

For retained group count m, shock h in unscaled units, and counts per origin or sector n, the known null variance of the sum is (p − 2h²)m + h² × (sum of squared origin counts + sum of squared sector counts). Compare the mean with Z times the square root of this variance divided by m. Duplicate rows share the whole issuer result. Pairs of copies round odd attempted totals down, so 951 becomes 950 and 1,189 becomes 1,188 in that arm only. The naive comparator ignores both shared variation and duplication. With a true zero effect at 4,254 Q1 pairs, three shared origins and eight sectors, it flags a positive result **17.78%** of the time versus **1.10%** using the designed variance. These cutoffs approximate a normal test with known assumptions. Actual few-cluster uncertainty can be severe. See [Cameron and Miller, sections VI and V](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015.pdf).

**A larger biased sample can look better.** Retain 90% of wins, 70% of losses and 80% of ties when the true gain is zero. The expected retained gain is 100 × p × (0.90 − 0.70) / (2 × 0.80), about 5.04 points. The simulation at 4,254 pairs gave 4.99 points and the naive positive test passed in 98.96% of draws. The selective arm has no corrected result. The worst column assigns every missing pair a loss for a stress bound only. None of the positive rates incorporates the remaining validation gates, proves predictability or estimates a chance of losing money.

## 5. Custody decision

[The rehearsal](custody.py) checks 24 fictional combinations of review records and dates. Three eligible fixtures test opening, closing and separate study windows. The others must stop or leave evidence unresolved. It exercises linked issuers, a reused parent or peer, altered rules, unequal issuance, conflicting reviews, absent originals, amendments and early joining. These fixture identifiers and timestamps have no relation to the 2,111 pending forecasts.

The checker uses a fixed local digest and supplied review fields. Anyone controlling both the data and digest could change them together. Different strings in role fields cannot prove human independence. It cannot verify original bytes, control relationships, timestamps, signatures, reviewer access or full accession history. No actual independent custodian or sealed outcome set is in place.

Before any later enrollment, a separate selector must retain every attempted issuer, failure and economic relationship and freeze eligibility without reading outcomes. A custodian outside development must attest the call roster, methods, dates, time source and source digests and restrict outcomes. Two financial reviewers reconcile original filings blind to the predictions. A separate grader joins the locked calls after the fixed closing date and records unresolved evidence without substitution. Include failures, acquisitions and exits. Keep both replications disjoint and collect over multiple years. No reserve should be opened until realistic sample capacity, variance, a material-benefit criterion and independent custody can be demonstrated.

All [original research safeguards](../cycle-12/forward/protocol.md#acceptance), [replication requirements](../cycle-14/prospective.md) and [annual application gates](../../../.agents/skills/company-outlook-model/SKILL.md#prospective-validation) remain. The annual application needs 30 eligible outcomes, a match rate of at least 75% and a 95% Wilson lower bound of at least 75%. A company-only test of EPS or operating margin cannot qualify that annual peer forecast.
