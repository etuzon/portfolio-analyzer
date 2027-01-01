# Public quarterly results

[Download the 21 quarterly records](quarterly.csv) · [Collector](../../scripts/public_issuer_reports.py) · [Offline tests](../../tests/test_public_issuer_reports.py)

**31/12/2026** · Seven quarters each for Apple, Microsoft and Meta, from March 2025 through September 2026. These three examples were selected for public access to financial statements on issuer websites. They use different fiscal calendars. The sample has no link to the protected forecast roster.

### Latest quarter in the sample

Consolidated GAAP income statement amounts in USD millions. Each issuer link opens its statement.

| Issuer | Period | Quarter end | Release date | Revenue | Operating income | Net income |
| --- | --- | --- | --- | ---: | ---: | ---: |
| [Apple](https://www.apple.com/newsroom/pdfs/fy2026q4/FY26_Q4_Consolidated_Financial_Statements.pdf) | FY2026 Q4 | 26/09/2026 | 02/11/2026 | 114,477 | 35,631 | 30,711 |
| [Microsoft](https://www.microsoft.com/en-us/Investor/earnings/FY-2027-Q1/press-release-webcast) | FY2027 Q1 | 30/09/2026 | 28/10/2026 | 92,279 | 45,915 | 36,629 |
| [Meta](https://investor.atmeta.com/investor-news/press-release-details/2026/Meta-Reports-Third-Quarter-2026-Results/) | FY2026 Q3 | 30/09/2026 | 21/10/2026 | 64,601 | 12,988 | 9,860 |

### Reading the export

- Each row uses the three-month column in that quarter’s release. Revenue maps to Apple’s total net sales, Microsoft’s total revenue and Meta’s revenue. Meta calls operating income “income from operations”. Keep GAAP net income even where a release also presents adjusted earnings. The extract excludes annual and year-to-date columns.
- Dates use day/month/year. The quarter end, company fiscal label, issuer release date and UTC retrieval timestamp are distinct. The retrieval timestamp records completion of the statement download. Links and SHA-256 hashes identify the release and statement bytes. Microsoft and Meta publish both in one HTML document. Apple links to a separate PDF.
- Independent review checked all 63 amounts against the downloaded documents. The three corresponding 2025 quarters for each issuer agreed with every comparative in the 2026 releases, covering 27 amounts. No original 2024 releases were collected. The December 2025 quarter has no December 2026 comparison here.
- These are retrospective downloads. They cannot establish a first-publication receipt, restore a missed monitoring interval or validate a forecast. Keep the [January evidence handover](../outlook-acceptance/year-end.md) separate.

### Repeat the download

Run from the project root using the project Python environment with HTTPX and the system Poppler `pdftotext` command.

```bash
./.venv/bin/python -B scripts/public_issuer_reports.py
./.venv/bin/python -B -m pytest -q tests/test_public_issuer_reports.py
```

The first command downloads the same fixed release set on demand. It runs one paced worker per issuer. It prints a new directory under `.runtime/public-issuer-reports/` for the HTML, Apple PDFs and final `quarterly.csv`. It does not update the copy linked above. The second command runs offline.

If a download fails or a document fails a check, the run leaves the source files for review and publishes no CSV. Check the failed issuer’s original release, dates, units and columns before retrying into a fresh directory. The reader expects the positive, comma-grouped amounts in these specific reports. An unexpected format, loss, absent value or changed comparative requires review. Preserve both versions when the source changes.

No credentials, SEC requests, application access, scheduled job, forecast grading or research cycle are involved.
