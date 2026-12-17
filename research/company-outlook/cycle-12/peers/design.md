# P1 implementation details before rerunning predictions

Limit the review to Q3 2026 originals for these panels. Include every name from their original groups, including registered alternates. Compare each target with **every other** selected issuer under its SIC. All names come from the pre-existing candidate files. This is an enriched local candidate pool, not the whole listed market. It tests the following preselected economic contrasts.

- LGI Homes and NVR compare home sales with varying land and lending exposure.
- Southwest and JetBlue compare scheduled service with charter, leasing and loyalty economics.
- Jones Soda, MaxLinear and Choice Hotels probe ingredient sourcing, optical networking and lodging ownership differences.
- SPS Commerce, Workiva and Twilio contrast subscriptions and network usage.
- Biodesix, Caris and Natera compare testing, payer and indication mix with project or scanner-based revenue.

Relevance is a separate code for a shared product or customer problem (D), adjacent demand, supplier or operating channel (R), no specific link established (N), or unclear (U). D does not require the products to be substitutes. A or B is the stricter economic comparability decision. These are analyst judgments, not a validated reference standard. Original industry assignments, candidate membership and source companies are visible, later results are unavailable. Labels with rank order must be locked before computing sensitivity.

For all experimental methods use k = 1, 2, 3, inspect k=2 first. Select exactly k or issue no direction. The unchanged original has only k=2. Other methods:

1. Re-rank by absolute natural log ratio of full-year 2025 sales, with SIC held fixed.
2. Automated distance adds absolute gap in net PP&E / assets at 30/09/2026 expressed as a fraction. Equal numeric units are an untrained stress choice. Use the standard PP&E tag, then the combined finance-lease tag when separately unavailable. Exclude operating-lease specific substitutes, investment real estate and segment-only amounts. If any member lacks this ratio the entire SIC reverts to sales-only distance to avoid favouring missing candidates. Retain a separate complete-data sensitivity with no fallback. Resolve exact numerical ties by lower CIK, record them.
3. Expert order is the documented economic order, accepting A then B. Strict requires A. Hybrid sorts first by A then B and within grade by automated distance then CIK.

Q3 growth = 100 × (sales / prior-year quarter sales − 1). Margin = 100 × NetIncomeLoss / sales. For each, subtract the peer median. If both differences exceed 1 and 0.5 percentage points respectively, predict positive. If both fall below −1 and −0.5, predict negative. Otherwise predict neutral. The boundary tolerance is 1e−10 point. For example 110/100 and 11/110 give growth and margin of 10% each. A peer median of 8% and 9% gives +2 and +1 points, hence positive. Require positive USD sales, full quarter, matched quarter comparator and signed profit from the same accession. Check the frozen original direction and gaps before reporting alternatives. Forecast sign is never a selection criterion. Preserve each original future quarter, deadline and exact two outcome peers. Alternative predictions are research diagnostics only. Report overlapping method calls as descriptive counts, never as independent trials.
