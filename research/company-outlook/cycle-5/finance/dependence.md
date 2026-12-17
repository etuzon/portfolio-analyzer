# Shared peers and uncertainty

Declared 12/12/2026 before reviewing cycle 5 calls or grades. This sensitivity analysis does not change the decision or define a new forecast.

The same company can be a target or a peer in many different years. Two forecasts with different targets may share much of their evidence. For each study phase separately, take the graded calls only. Link two calls whenever any CIK appears in both, in any role and any year. Collapse all chains of links into mutually disjoint groups. Count distinct CIKs, groups, observations and the largest share of observations in one group. Record the group identifier as the smallest CIK in each chain.

For each group retain observation count and paired hit differences of the cash-filtered rule against v6 and against repetition. Compute the overall difference in percentage points with equal weight per observation. Also give its range when omitting each group in turn. If at least two groups exist, resample groups uniformly with replacement, drawing the original number of groups 5,000 times with NumPy default RNG seed 1102 and groups ordered by identifier. For each draw divide total hit difference by total observations drawn and multiply by 100. Report paired 2.5 and 97.5 percentiles.

Resampling whole groups keeps common CIKs together. Shared business cycles, unobserved control relationships, survivor effects and common accounting choices can still induce dependence. A few very large groups can dominate results. These intervals describe the sensitivity of this sample and give no prospective guarantee.
