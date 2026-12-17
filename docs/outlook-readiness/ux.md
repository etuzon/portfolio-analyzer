# Company Outlook monitor interaction review

Open **Market Research → Company Analysis → Company outlook → Validation and research**. The primary task is to see the current research decision, assess the strength of the evidence, and trace a model result to a forecast and its dated filings. The monitor uses a read-only snapshot.

| Task | Observable acceptance check |
| --- | --- |
| Assess readiness | Overview puts the Director’s disposition first. Annual v6 validation shows eligible results, accuracy and the unrounded Wilson criterion. Custody status shows sealed counts, released grades and the next window. Empty accuracy displays a dash, while measured zero displays `0%`. |
| Compare models | The ranking states matched cases out of all attempts and shows each model’s exact plotted value. Accuracy bars share a `0–100%` scale. Error bars start at zero and label the displayed bound and units. Open the statistics and paired uncertainty explanations for definitions and limitations. |
| Inspect a result | Select a year bar with Enter to open Forecasts with that year and the matched-results filter active. Change filters without rereading the snapshot. Studies with over 500 distinct companies provide substring search and up to 12 suggestions. Clear filters restores the selected study’s unfiltered list. |
| Trace a discrepancy | Expand a forecast with Enter to see forecasts and outcome, peer gaps or relevant operating figures, available saved v6 rationale, and filing provenance. Historical rows show cohort years. Saved decisions show their recorded times in UTC. Original rationale is quoted in its issued language. |
| Check custody or prior work | Calendar shows the public reporting windows and withholds a failed archive. Research history filters by question or independent verdict and makes an empty match explicit. |
| Recover or leave | Initial loading and refresh are announced. During refresh, open evidence, focused controls and reading position remain in place. A failed read clears results and offers Retry. Return to forecasts restores focus to the launch control. |

## Browser evidence

The Overview and Comparison captures use the authenticated isolated test endpoint with the public calendar, the 2,111 sealed registrations, and exposed comparisons. The isolated saved-forecast history is empty. The two mobile Forecast captures use a separate synthetic case with a score of 72, a missed direction and synthetic filings. A second synthetic fixture exercises the search threshold with 515 companies and the compact shadow payload.

| Width | Overview | Comparison or forecast detail |
| --- | --- | --- |
| 1,440 px | [English](screenshots/overview-en-1440.png) · [Hebrew](screenshots/overview-he-1440.png) | [English comparison](screenshots/comparison-en-1440.png) · [Hebrew comparison](screenshots/comparison-he-1440.png) |
| 820 px | [English](screenshots/overview-en-820.png) · [Hebrew](screenshots/overview-he-820.png) | [English comparison](screenshots/comparison-en-820.png) · [Hebrew comparison](screenshots/comparison-he-820.png) |
| 390 px | [English](screenshots/overview-en-390.png) · [Hebrew](screenshots/overview-he-390.png) | [English synthetic forecast](screenshots/forecast-en-390.png) · [Hebrew synthetic forecast](screenshots/forecast-he-390.png) |

The 15 tests passed on Chrome 159. The fixtures use the actual page and styles with external runtime loading disabled. They check the monitor endpoint wiring, native keyboard activation, RTL layout, chart widths, filters, the calendar, research history, retry, denied access, and sign-out behavior. Long measures and filing details stay within scrollable table regions. The Hebrew Help describes the same controls, units, permissions and recovery steps as the English Help.

Live deployment, physical touch devices, screen-reader output and browser performance beyond the synthetic search sample remain unverified by this UX review.
