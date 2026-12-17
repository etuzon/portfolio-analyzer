# Reproduce the prospective research

[Decision and filing examples](README.md) · [Hypotheses and evidence rules](protocol.md) · [Membership](members.csv) · [Frozen calls](forecasts.csv)

## Local sequence

On 13/12/2026 the [design](design.sha256) was recorded at [19:30:30 UTC](design.utc) after counting the earlier recruitment attempts and while refreshing previously registered issuers. That refresh contains no new quarter results. The extended screens and source retrieval followed. Selected names were available to review before computing calls. No common consolidated group was identified. Targeted business and pending-deal warnings supplement the registered screen without changing the sample. The [method and membership](membership.sha256) were locked at [19:37:18.726 UTC](membership.utc). The [forecast output](registration.sha256) followed at [19:37:18.797 UTC](registration.utc). All amounts in the files are USD. Dates in machine-readable SEC records follow ISO conventions. Ratios are unitless. Growth and margin gaps are percentage points. Blank fields remain unavailable. These local checksums and timestamps detect changed bytes and document order. They have no external time authority.

Run this block from the repository root with the existing environment, assertions enabled and Cycles 1–11 present. The first part uses only retained study files. It rechecks the original ledgers, recalculates calls from the member table, summarizes exposure and exercises future reads against synthetic statements.

```bash
set -e
P="$PWD/.venv/bin/python"
cd research/company-outlook/cycle-11/forward
sha256sum --quiet -c design.sha256
sha256sum --quiet -c membership.sha256
sha256sum --quiet -c registration.sha256
"$P" -B ledger11.py
"$P" -B predict11.py
"$P" -B dependence11.py
"$P" -B follow11.py
"$P" -B -m pytest -p no:cacheprovider -q test_follow11.py
```

The nine reader tests include all four panels and both filing-window boundaries. They check acceptance order, amendments, wrong periods, identity, accessions, missing older history, currency, conflicting concepts, zero denominators, false and nonfinite inputs, withheld calls, missing peers, excluded alternate issuers, incomplete evidence and altered snapshots. No live future period result was used.

Run the second block from the same subdirectory after the first block. It needs the dated public archives under the ignored `.runtime/` folders. These are local checks against fixed responses and make no requests. Run on a complete copy. Existing study outputs must match byte for byte.

```bash
set -e
"$P" -B checkpoint11.py
"$P" -B selection11.py
"$P" -B originals11.py
"$P" -B subsequent11.py
sha256sum --quiet -c membership.sha256
sha256sum --quiet -c registration.sha256
```

- The [380 responses](checkpoint.csv) are in `.runtime/f011-cycle11-forward/histories/{CIK}.gz`. The [692 candidates](attempts.csv) come from the [Cycle 10 frame](../../cycle-10/recruit/extension/attempts.csv).
- [Recruitment source digests](sources.csv) cover 656 submission histories and 604 Company Facts responses. Missing country, SIC and transaction exclusions occur before calling the fact reader. New submission responses use `f011-cycle11-forward/submissions/{CIK}.gz`. The earlier submissions use `f011-cycle10-recruit/CIK{CIK}.json.gz`. Facts use `{source}/{CIK}.gz`. Each refers to the decompressed data. The [roster digests](../../cycle-10/recruit/extension/sources.csv) identify the two archived sub.txt extracts for January–June 2026.
- [Original Q3 bodies](originals.csv) and [supplementary agreements](agreements.csv) use `f011-cycle11-forward/statements/{CIK}.gz` and `f011-cycle11-forward/agreements/{accession}.gz`. The inline reader reuses the [Cycle 10 financial parser](../../cycle-10/finance/statements.py). Full SEC documents can also be inspected from the direct links.

## When statements arrive

The [original eight](../../cycle-9/reproduction.md#next-observation-on-demand) and [three Cycle 10 panels](../../cycle-10/reproduction.md#later-checks-on-demand-only) retain their own readers, order, windows, thresholds and finance reviews. The following command applies exclusively to a new Cycle 11 panel. Choose one of `Q1_US` or `Q1_mixed` during 01/04/2027–30/06/2027, or `Q2_US` or `Q2_mixed` during 01/07/2027–30/09/2027. Dates are inclusive. The clock uses UTC.

```bash
d=research/company-outlook/cycle-11/forward
panel=Q1_US
./.venv/bin/python -B "$d/follow11.py" --collect "$panel"
./.venv/bin/python -B "$d/follow11.py" --inspect "$panel"
```

Only the explicit collection command contacts SEC servers. It creates a new timestamped folder under `.runtime/f011-cycle11-forward/followups/{panel}/` with source URLs, response hashes, accession evidence and an unverified comparison. A missing completion receipt means the run is incomplete. Inspection replays completed snapshots and checks hashes locally. Never add repeated snapshots of one case as extra observations.

Read the original filing links in `observed.csv` for the target and both original peers. Check for historical files missing from the recent filing array, reporting continuity, amendments and post-origin events, including the business and merger warnings. Require exact standalone calendar months and a comparative on the same basis. Record manual corroboration separately. A populated `mechanical.csv` is never a verified decision. Keep unsupported comparisons pending until their deadline, then ungraded. Use the [registered paired criteria](protocol.md) only on verified comparisons. Never replace a lost member, backfill with a later report or count an abstention as correct. No automatic schedule is installed.
