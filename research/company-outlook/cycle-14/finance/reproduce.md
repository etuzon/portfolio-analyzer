# Reproducing the financial review

From the repository root, using only local evidence and Python's standard library, run the following commands.

```sh
P="$PWD/.venv/bin/python"
ARCHIVE="$PWD/.runtime/f011-cycle14-finance"
cd research/company-outlook/cycle-14/finance
sha256sum -c design.sha256
"$P" -B analyze.py
"$P" -B audit.py "$ARCHIVE"
sha256sum -c files.sha256
```

The review uses [commercial disclosures](commercial.csv), [two historical examples](israel.csv) and [statement checks](statements.csv) as hand-transcribed input fixtures. Signed numerical changes use reported-minus-comparative convention except for the explicitly favorable reductions. The [design](design.md) and its UTC record predate panel extraction but do not certify isolation. This panel was selected with hindsight. A few discovery results were visible before drafting it. No 2026 or later fiscal outcome is used.

The [source list](sources.csv) records first-release 8-K Exhibit 99.1 filings and Tefron 20-Fs. For P&G, use the fiscal-year total sales-driver row, reported-to-organic reconciliation, next fiscal-year estimate and consolidated fiscal-year income statement. For Kimberly-Clark, use the consolidated 12-month or full-year sales bridge, year-end results, accompanying initial outlook and annual income statement. Annual sales and operating profit, FORCE and inputs are in USD millions. Reported, organic, volume, price, mix, currency, portfolio and guidance are annual percentage figures or contributions in points. Empty figures are unsupported. In the Tefron and Hadera fixtures, annual rows are for years ended 31 December and Q3 rows for 1 July through 30 September. The [review](README.md) links Hadera's two MAYA filings and explains what was accessible. Only the SEC documents have archived bytes.

The [statement receipts](checks.csv) cover the 14 initial example filings. Tefron's two SEC filings and the 18 commercial releases bring the total to 34. SHA-256 digests refer to original HTML after transport decompression. Offline files are named by the source column with suffix `.rel.gz`. The archive is separate from the research folder. An uncompressed folder of the same originals with suffix `.rel` also works. The program performs no downloads. When the archived bytes are unavailable, omitting the final argument still reproduces the numerical checks. It cannot establish original-document integrity. The subsequent illustrative discussion of Preformed's 2023 origin, the acquisition release, interviews and academic papers have linked public sources only. Earlier annual statements remain in the existing research ledgers.

[Analysis](analyze.py) reproduces the 14 calls, 160 comparisons across subsets and controls, and eight example periods. Outputs are created only if missing. If they exist the program compares exact bytes. [Audit](audit.py) reconciles amounts to Cycle 14 and Cycle 13 ledgers, independently rebuilds the three inventory directions, the annual smoothing example and all 193 common business-quality comparisons. It perturbs each next-period record to verify its inputs cannot affect the earlier estimate. With the archive it also verifies all 34 file digests, reads the 18 annual earnings releases and checks the sales, operating profit and sales-driver transcriptions. Input cost commentary, guidance wording, reserve treatment, ownership and scope changes require reading the cited originals. No automated check can validate those judgments.

All reviewed calculations are retrospective statistics. No company was added to the existing panels, no filing was settled and no account or application data were accessed. The review's counters report verification work, without adding test observations.
