# Finance check fixed before cycle 3 outcomes

12/12/2026 · Historical interpretation only · No impact on the main decision rule

**Does cash identify which calls to make neutral?** The rule can increase accuracy in a sample rich in neutral results simply by suppressing directional forecasts. To measure that effect, retain every graded target, its actual result and the number of calls changed within each forecast year and original v6 direction. Under uniform random selection of the calls to change inside each group, compute the exact expected number of hits. Repeat in narrower groups defined by year, original v6 direction and four-digit SIC. Compare early and final samples separately.

Given a group with \(n\) directional predictions, \(b\) originally correct, \(z\) neutral outcomes and \(k\) changes to neutral, the expected number correct is \(b + k(z-b)/n\). Retain hits from v6 neutrals unchanged. Example with ten positives, four positive outcomes, five neutral and one negative, changing two calls at random yields an expected 4.2 hits. The realized number must be an integer. Only groups with some retained and some changed calls can distinguish the selection rule from random choice. Count those groups and changes explicitly.

Use the original v6 and cash forecasts and the one reference outcome for each graded row. Do not generate extra economic observations or impute missing labels. This is a descriptive comparison with the same mix of predicted classes. Shared peers, skewed class proportions, repeated issuers, sparse industries and nonrandom selection make a causal or statistical-significance claim inappropriate. No tuning or promotion by this check.
