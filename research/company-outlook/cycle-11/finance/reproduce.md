# Reproducing the finance review

[Findings](README.md) · [US and peer checks](peers.md) · [International and extra-quarter checks](foreign.md) · [Independent QA](../qa/README.md)

The following commands run from the repository root in the original research workspace with Python 3.14 and the unmodified archives. They read local files and do not call application code, SEC, portfolio services or a live database. Results already present are compared byte-for-byte. The two plans have local SHA-256 and UTC records. Neither plan claims knowledge isolation on exposed US data. All financial investigations of the isolated experiments followed each forecast lock.

```bash
set -e
python_path="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-11/finance
sha256sum -c plan.sha256 supplement.sha256
for source_set in current prior annual
do
  "$python_path" -B extracts.py "$source_set"
done
for check in audit annual overseas trace exposure passages forward kodiak
do
  "$python_path" -B "$check.py"
done
"$python_path" -B overseas.py --quarter
for check in replay foreign quarter
do
  "$python_path" -B "$check.py" --sources
done
```

The study's signed inputs and the earlier Cycle 7, 8 and 10 tables are required. Raw evidence remains under the existing repository-local research caches, including the original Cycle 10 recruitment and finance directories, the per-row US archive listed in [inputs](../inputs.csv), and the Cycle 11 annual, vault, second-vault and finance archives. The new finance cache holds only public documents, indexes and local research aids. A portable arithmetic check can use the extracted evidence with `audit.py`, `annual.py`, `forward.py`, `replay.py`, `foreign.py`, and `quarter.py` without the source switches. Raw statement and digest verification requires the caches. If a signed source is absent the corresponding audit remains incomplete. A later SEC response may differ and must be kept as a separate observation.

[obtain.py](obtain.py) was used with `--all` for public first-correct-period 2025 originals. [overseas.py](overseas.py) used `--collect` for the 16-file foreign sample and `--quarter --collect` for the six standalone statements. The collector options request new documents only when their evidence file is absent. They are unnecessary for local verification.

## Reading the files

* [Current](current-sources.csv), [prior](prior-sources.csv), [annual](annual-sources.csv), [foreign](foreign-sources.csv) and [supplemental](quarter-sources.csv) source files provide direct SEC links. Document IDs and CIKs are strings. Treat the raw date fields as machine-readable source metadata.
* [Members](members.csv) and [groups](groups.csv) join by target CIK. Member order preserves original peers. Quarter fields use Q3. A suffix 9 means first nine months. `income` is the original owner proxy and `profit_loss` is the explicit group proxy. `group_margin` and `strict_third` require explicit amounts. `partial` fields retain the original where absent. `nci_basis`, `preferred` and `unexplained` separate attributions and residuals. `debt` excludes conflicting balances and is limited to supported long-term borrowings, including their current portion. `next_maturity_tag` is a raw amount requiring footnote verification.
* [Bridges](bridges.csv) records every issuer and period including failures. `direct` uses the first as-screened accession. `period` records a recovered correct-period original. `face_net` refers to an unambiguous statement line and `face_parent` to the signed shareholder reconciliation on the statement. `no_filing` retains absence. Positive deltas mean that the newer comparative exceeds the earlier figure. In contrast, member sales additivity deltas equal the first half plus Q3 less nine months. These are different checks.
* Flags identify potential concerns. `comparative` and `missing_prior` retain the earlier screen exactly. `attribution` means unequal group and owner tags. `missing_group` means an explicit total is unavailable. `sale_break` means a bridge over 0.1% in either year. `charges` and `discontinued` rely on reported nonzero concepts. `acquisition` and `disposal` also use cash and disclosure screens. `control` includes potential ownership, pending control or deal language. `fx` is a currency reference. `credit` combines conflicting debt, maturity above cash, current ratio under one or low operating interest cover. `small` is either standalone sales base below USD 1m. `scale` includes extreme member margins or growth and the group sales ratio stress. `conflict` means Q3 and the nine-month direction disagree. A group carries the union of member flags plus the group checks. A missing flag never certifies a clean filing. Text can describe a past event, general risk or hypothetical acquisition.
* The [source reader](extracts.py) contains the exact tags and text screens. The open-only [economic screen](exposure.py) uses its own dictionary. The [US check](replay.py) reconstructs rankings using supplied similarities. [Passage checks](passages.py) verify the text boundaries and opening, with no claim that an extraction is semantically correct. [Forward checks](forward.py) use the development team's dated statement extracts. [Foreign](foreign.py) and [quarter](quarter.py) calculations share only the independent finance functions. [Kodiak](kodiak.py) verifies the transcribed income statement evidence before the counterfactual calculation.
