# Three open quarterly forecasts

Recorded **12/12/2026 at 20:14:41 UTC** · [Receipt](record.json) · [Protocol](protocol.md) · [Original calls](forecasts.csv) · [Issuer checks](issuer-checks.md)

**All three are pending.** After the [historical result](../README.md), we recorded the same comparison for three still-open quarters. The guidance was already public. The recording date is later than the original announcements. The three exploratory observations remain separate from both annual panels and carry zero application validation credit. No schedule is running.

| Issuer and original announcement | Fiscal target | Guidance | Midpoint | Adjusted | Repeat growth | Repeat latest quarter | Repeat last year |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Adobe, 09/12/2026](https://www.sec.gov/Archives/edgar/data/796343/000079634326000177/adbeex991q426.htm) | Q1 FY2027 | 7,300–7,350 | 7,325 | **7,453.20** | 7,092.13 | 6,866 | 6,398 |
| [DocuSign, 03/12/2026](https://www.sec.gov/Archives/edgar/data/1261333/000126133326000108/q327ex-991er.htm) | 31/01/2027 | 910–912 | 911 | **921.02** | 917.19 | 896.91 | 836.86 |
| [Zoom, 23/11/2026](https://www.sec.gov/Archives/edgar/data/1585521/000158552126000170/zm-20261031ex991.htm) | 31/01/2027 | 1,293–1,298 | 1,295.50 | **1,311.86** | 1,308.64 | 1,290.64 | 1,246.99 |

Reported revenue in USD millions, rounded here only. The adjusted estimates exceed every upper bound. Each midpoint, adjusted call, last quarter and repeated growth prediction implies year-over-year growth above 1%. Repeating last year predicts flat. Always up serves as the direction-only reference.

The adjustment divides each midpoint by the median of the last four [midpoint-to-result ratios](lagged-errors.csv) settled strictly before that issuer's announcement day. We excluded each result announced that day from this history. The growth estimate multiplies last year's corresponding sales by the latest quarter's sales divided by its year-ago comparable amount. The published [statements](inputs/releases.csv) and [original periodic filings](inputs/periodic.csv) support those inputs. The 17 available current-period reports matched the earnings releases. Adobe's 10-K was pending, so its just-announced fourth-quarter sales come from the earnings exhibit.

Adobe's quarter started 28/11/2026. The company expects **an additional week** to contribute about $520 million to first-quarter sales. That expectation is already in its guidance. We retained reported sales and gave the simple growth benchmark no extra adjustment. A forecast win here could reflect this calendar difference. Keep the fiscal quarter label until the exact end is confirmed. DocuSign and Zoom began the new quarter on 01/11/2026. All three quarters remained open even at the shortest permitted duration. All three attempted issuers qualified. No post-guidance update appeared in the [SEC filing review](inputs/since-release.csv).

## Manual outcome check

1. From the repository root, verify the frozen file hashes and replay the original calls. The second command also checks all 18 [original releases and filing covers](inputs/exhibits.csv) against the retained SEC archive. Use the dated archive because live submission history and Company Facts change. Neither command evaluates new outcomes.

   ```bash
   folder=research/company-outlook/cycle-4/events/forward
   ./.venv/bin/python -B "$folder/record.py"
   ./.venv/bin/python -B "$folder/evidence.py" .runtime/f011-cycle4-events/forward
   ```

2. For each original CIK, check [EDGAR submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and the issuer's releases for the **first** public results for exactly this next fiscal quarter, strictly after recording through **31/03/2027** inclusive. Require 75–105 days from the stored start, inclusive, and a fiscal end 350–380 days after the saved year-ago end. Record issuer, fiscal dates, release date, filing accession, URL, UTC retrieval time and source hash separately. Save a fresh dated research snapshot outside this frozen folder. Preserve the calls and all previous observations. A later guidance revision can be noted separately.
3. Read consolidated reported USD quarter revenue from the earnings statement. Confirm the same amount against the original 10-Q or 10-K by **30/04/2027** inclusive. For a fourth quarter lacking standalone revenue subtract the first nine months from fiscal-year sales using the same fiscal start, concept and currency on the original filings. Check Adobe's preceding annual report and the extra week. Do not replace a missing, conflicting or late report with revised results. Leave a case pending while evidence is outstanding and ungraded if the deadline passes without verification.
4. Convert amounts to USD millions once. Use the stored full-precision forecasts. For positive actual sales compute signed percentage error as `100 × (forecast − actual) / actual` and absolute error as its magnitude. Check inclusion between the saved low and high, inclusive. Compute growth `100 × (actual / year_m − 1)`. Above 1% is up, below −1% is down and both exact boundaries are flat. Compare the stored directions, including always up. Report each case, mean absolute errors, and paired wins versus raw guidance and repeated growth on identical verified observations. Report missing cases separately. Even three successes would be insufficient to establish reliability.
