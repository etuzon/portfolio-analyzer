# Scope of verification

[Results](README.md) · [Controller review](agent/qa.json) · [Model text](agent/models.json) · [Source records](agent/evidence.json) · [Execution metadata](agent/run.json)

## Run record

The research process started at 16:55:51 UTC on 15/12/2026. It completed at 17:31:10. The independent process completed at 17:51:45. The two stages recorded 203 and 118 completed web actions and 21,426,424 and 10,808,423 input-plus-output tokens respectively, including any cached input. These are usage counters for the controller sessions. They neither count unique sources nor determine an invoice. Ancillary research and QA outside those sessions are excluded. The draft lists 42 evidence entries at 40 distinct document URLs, with 29 marked available at the cutoff and 13 retrospective.

The original reviewer upheld the basic accounting and rejected the supplier interpretation and several details. The controller stored the rejection and paused before Cycle 24. The one-cycle cap was temporary and the original five-cycle setting was restored while idle. No new cycle was started. See [the local corrections](corrections.md) and [the proposed next question](handoff.md).

## Independent recheck of the revised local report

**Pass on 15/12/2026.** Two independent reviewers checked the local replacement report and its handoff after the archived rejection. Both concluded that the seven objections were resolved. The original automated verdict remains visible and unchanged.

- The reviewer of the historical calculations separately verified the dated charges, scope of the pension and tax figures, the USD 758.5 million reserve, all 12 funding scenarios and the distinction between the later oral recollection and the filed quarterly information.
- A fresh reviewer reopened the dated Spirit and Boeing calls, issuer disclosures, contracts and filing indexes. The reviewer recalculated the suppliers’ operating margins and thresholds, the 737 settlement, the 787 offsets, the reserve and all twelve liquidity illustrations. The recheck required the 60% cash evidence, the different 40–45% physical completion estimate and the revised next question. This reviewer did not repeat the US replay, share returns or browser tests, which are covered separately below.
- Both reviews support only the revised discovery report. They provide no new validation cases. The actual net rework dollars, subsequent reimbursements and realized 2022 cash effect remain unresolved. The later rounded 737 receipt and the separate pricing schedule do not resolve those questions.

## What was independent

- A fresh research process and a separate review process ran on the same configured Astra 6.3 Max model. Different processes provide separate checks with shared model limitations. The original research and its verdict are preserved verbatim in the [cycle archive](research.zip). The review applies to that draft. The additional historical replay and payment evidence were collected separately.
- A dedicated financial analyst independently recalculated the exposed US timing results and checked the original case evidence. A separate QA reviewer checked 665 graded joins, 495 valid reconstructions, all 216 timing panel rows, 618 issued reviews, the 404 proposal calculations, all 28 summary rows and 12 overlap rows. QA verified the 51 detected serious cases and the three inside the 62 proposed flags. No generated model code was executed.
- Independent review reproduced all four Wilson intervals, paired sensitivity checks, both sets of 16 return calculations and the crossed group and origin resampling results. The sample contains multiple observations per company and shared economic exposures. Five origins give very limited information about regimes. Historical exposure, later reconciliation filters and multiple exploratory checks rule out confirmatory inference.
- A separate UX reviewer built and exercised the offline English and Hebrew pages. Chrome checks covered desktop, narrow screens, RTL, filters, source links and drill-downs. Five automated accessibility scans reported no violations. Independent QA checked the two prediction questions and displayed values in both languages on desktop and mobile. Automated checks cannot certify all assistive technologies.
- The US, investment, supplier and three-case findings received additional checks outside the controller. In the Playtika case one reviewer recomputed Q1 2024 from the original figures supplied after the filing would not open in that review session. For Paramount the reviewer opened 11 of 12 sources across the three cases and used the [FY2023 comparative statement](https://www.sec.gov/Archives/edgar/data/813828/000081382824000007/para-20231231.htm) and preserved FY2022 amounts for the remaining report. Total adjusted operating results, including corporate items, fell 886 million. The three segments alone fell 895 million. The report separates them.
- Supplier price QA checked the original market archives, 265 trading dates, each endpoint, fee levels and five SPY adjustments. Spirit lacked the continuous equity history required by the price protocol. The September 2021 advance note confirmed Q1 payment at rounded precision. No bank statement was available.

No exposed sample was assigned a new validation role. The source and reference files remain separate from the local research journal. The workflow performed no prospective registration, settlement, scheduling, production update, release or trade. The original Cycle 22 manifest covers 224 files. The earlier preservation manifest covers 595. Both were checked independently of these new outputs.

## Reproduction and custody

The portable package includes the original archive, a verbatim copy of its entries under `agent/`, the historical diagnostic tables, source links, analysis scripts and the self-contained interactive report. Open [timing.html](timing.html) directly. Public sources require internet access. Original research, model text, next prompt and source extracts remain in their original language. Some issuer-hosted conference documents are available in indexed copies while their live links may be unavailable. External relative links back to the earlier studies require the local repository.

From the extracted Cycle 23 folder, use standard Python with assertions enabled. This read-only check verifies the file manifest and embedded archive, hashes for the two model calls, controller verdict and key result identities. It does not reopen primary disclosures or evaluate any forecasts.

```sh
python3 -B check.py
sha256sum -c --quiet manifest.sha256
```

For a full calculation replay, work in a scratch copy with the same repository layout and existing historical input captures. The original monetary series require the preserved parquet files and PyArrow. Use the repository environment with NumPy. The scripts below regenerate only the derived files in their working folder. Keep the original folder intact.

```sh
P="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-22/loop/results/cycle-23
sha256sum --quiet -c inputs.sha256
"$P" -B timing.py
"$P" -B returns.py
sha256sum --quiet -c annotation-inputs.sha256
"$P" -B annotation.py
"$P" -B overlap.py
sha256sum --quiet -c sensitivity-inputs.sha256
"$P" -B sensitivity.py
sha256sum --quiet -c air-price-inputs.sha256
PYTHONPATH=../../../../cycle-20/.work/lib "$P" -B air_prices.py
"$P" -B funding.py
"$P" -B comparisons.py
"$P" -B make_timing.py
"$P" -B check.py
```

[Original supplemental scope](scope.md) · [Proposal replay](annotation-plan.md) · [Post-replay sensitivity scope](sensitivity-plan.md) · [Supplier price scope](air-price-plan.md)

The local UTC receipts record the sequence of the supplemental work. They are not external evidence of independence. The two source cases had already been selected with knowledge of subsequent outcomes. The historical US series also contained exposed outcomes. No threshold, coefficient or warning was altered in light of them.
