# Company Outlook research loop

The [default research prompt](default-prompt.md) continues Company Outlook from the saved state. See the [Cycle 22 decisions](../README.md), the [bilingual report](../report/standalone.html) and the [original Cycle 23 question](seed.md) for historical context. This local tool runs separate Codex sessions for research, independent financial review and the Research Director. It saves each cycle, supplies the next research prompt and can continue until a stop or a limit.

## Open the controls

From the repository root on Linux, with Python 3.11 or later and a signed-in Codex CLI on PATH, run

```sh
python3 research/company-outlook/cycle-22/loop/run.py serve --open
```

Use a browser on the same computer. If a chat link fails, paste the printed HTTP address into the address bar. Both `127.0.0.1` and `localhost` work with the displayed port. Without `--open` the command prints a local address. The bare script also serves the controls. Opening the panel starts no research. The browser has English and Hebrew controls and Help. Prompts, evidence and reports retain their original language. Research output is requested in English.

1. Review the **Starting prompt** and **Settings**. The default is Astra 6.3 (`gpt-6.3-astra`) with Max reasoning. Automatic continuation is on, capped at five cycles per session. Turn it off for one cycle at a time. Settings are available between sessions.
2. Select **Start research**. Command-line availability is checked locally. Account access, limits and connectivity can still fail when the first call runs. Prompts, notes and research context go to Codex with public web access. Use public information only. Model calls may incur charges.
3. Save a **Note for the next cycle** to steer an unstarted cycle. A new saved note replaces the previous one. A reserved cycle keeps its original prompt and note, even after a retry.
4. Select **Stop after current cycle** and wait for **Stop requested**. Research, independent QA, the Director’s decision and the archive finish. Stop takes effect at the next cycle boundary. The stop request persists across closing the tab or server. A stop during ZIP preparation is included in the saved result. Closing a tab or pressing Ctrl+C in the serving terminal alone leaves the detached worker running.
5. Open **Cycle history** for the summary, independent verdict, Director’s decision, new models marked with an asterisk, next prompt, and ZIP. **Resume** uses the saved prompt after a finished cycle. After a failure it retries only the unfinished stage. A previously requested stop remains effective through that retry.

The panel listens only on 127.0.0.1. The page provides a per-process request token. Host and origin checks and the token protect browser requests. Anyone able to open the local page can control the worker. Use a trusted computer, keep the port private and reload the page after restarting the panel. No daemon installation, schedule or connection to the Accounts Manager application is required.

## What a cycle does

| Step | Output |
| --- | --- |
| Prepare | Pin the [research charter](charter.md), prompt, one saved note and prior research context. Keep one worker per journal. |
| Research | Ask a fresh agent for a falsifiable mechanism, contrary evidence, dated originals, raw amounts, calculations, matched comparisons, failures, recommendation and next prompt. Newly proposed model versions include the formula, parameters, example and a Python function as review text. An unchanged model is a valid finding. |
| Independent QA | A separate fresh agent sees the draft and is instructed to reopen sources, reconstruct facts, check timing and challenge the recommendation. Both roles use the chosen model. A passed review can include rejection of the financial hypothesis. A rejection keeps the exact repair prompt. A blocked review prevents automatic continuation. |
| Research Director | After every completed review, a fresh GPT-6.3 Astra High session considers the history, draft, review, repeated experiments, evidence and stagnation count. It uses the supplied record only, with web search disabled. The extra call contributes to session usage. |
| Save | The immutable cycle archive, next prompt, settings and status advance in one SQLite transaction. The next cycle receives the last 20 compact research summaries and the latest reviewed proposal for each objective, if available. All older archives remain exportable. |
| Update the backlog | After each committed cycle, the default journal updates the F-011 and F-012 summaries and marked blocks in the repository's `BACKLOG.md`. F-011 lists the dates and original QA decisions. This includes rejected and blocked reports. |

Keep manual notes outside the research markers. The controller publishes cycle numbers, dates, QA verdicts, Director action labels, reviewed outcome labels and an archive fingerprint. It leaves free-form research text in the journal. Research agents have no file access. A separate `--state-dir` never updates the project backlog.

If a write fails, the saved research and next prompt are safe. The panel shows a warning and `status` reports `backlog_pending`. Check the two summary rows, research markers and repository directory permissions. The next status check retries the update. An older or conflicting journal cannot overwrite the recorded history. Locate the matching journal before continuing. Run `python3 run.py sync-backlog` from this directory to rebuild the entries from saved history without starting research.

## Compare cycles and decide when to stop

Run `python3 run.py compare` here before resuming and after a run. It reports the [first 22 cycles](comparison-history.md), every saved controller review, the active limits on stagnation, pause reason and next prompt without launching models. If the default journal lacks the backlog's recorded archive, `backlog_conflict` identifies that cycle. The comparison withholds the stale prompt and the controller prevents Start and Resume. Restore the matching journal before proceeding.

Each new research, QA and Director session receives the history alongside the latest 20 detailed summaries. Earlier reviews can include marked excerpts. The last Director decision and latest review are supplied in full. Older Director decisions can be excerpted. The controller keeps full comparisons in each archive.

For each new report that passes review, open **Cycle history**. The reviewer describes the change from the previous attempt, compares each objective on matched cases, gives a reason to continue, redirect or stop, and names an observable stopping condition. The reviewer must provide the same positive matched count as the draft for each measured objective. The controller checks counts and structure. Independent review must check the actual sample, arithmetic and interpretation. Older and rejected reports have no accepted assessment of a gain. Keep missing comparisons unknown.

A new finding may rule out a hypothesis without improving any model. Check false alarms, serious misses and timing together for A. Separate operating quality from cash for B and forecast direction from size for C. The Director chooses one action per cycle. Its rationale, next prompt and observable stop condition appear in Cycle history, `compare` and `director.json` in the ZIP. The QA verdict, research progress and actual pause reason remain separate.

| Action | What happens when automatic continuation is on and limits permit |
| --- | --- |
| Continue | Use the Director’s next test after a passed review. |
| Correct | After rejection, send the exact QA repair prompt and separate Director guidance to a fresh researcher. Independent QA reviews the new report. The rejected version remains rejected. |
| Redirect | Change the question after a pass. |
| Abandon | Retire the hypothesis and switch to a different test after a pass. |
| Escalate | Pause for the operator’s decision. Record the answer as a note before resuming. |
| Stop | Pause. Review the conditions for reopening before any explicit Resume. |

Only Correct can advance a rejection. A QA request to redirect requires a Director redirect or abandonment after a pass. A QA block or stop, a user stop, session limits and the stagnation limit always prevent automatic continuation. The default stagnation limit is three consecutive cycles without verified progress, including rejected reports. Changing direction never resets the counter. Resume retries a failed Director call without repeating completed research or review. Earlier archives can lack a Director verdict or ranking. Their original prompts and checksums remain unchanged.

### When a hypothesis runs out of evidence

In new cycles the researcher’s `exhausted` flag describes the current line. The Director ranks one distinct alternative for each of early warning, business quality and forecast size. Each rationale weighs available dated evidence, matched controls, useful differences, cost and a test that could disprove the idea. Viable alternatives appear first. A program Stop requires all three alternatives to be unavailable. A mandatory pause can still leave a viable next test.

After a passed review, Abandon or Redirect can move an exhausted line to the first viable alternative within the current limits. Its full name must appear in the new prompt. A rejected draft keeps its correction. Blocked QA, conflicting history and explicit stops cannot be bypassed by an alternative. Earlier exhausted checkpoints retain the conservative pause. The next cycle receives the ranking and retired names. The controller checks names, order, status and prompt structure. A human reviewer must still judge whether differently named tests are economically distinct. A malformed ranking leaves the Director checkpoint available for retry.

After an **explicitly authorized change of question** at an archived pause, use the local CLI from this directory. `python3 run.py redirect --prompt-file PATH` begins a new session with the supplied public question. Check `compare` first. This is a separate task, never approval of the preceding draft. The command requires a nonblank prompt distinct from the previous question and the saved follow-up, refuses unfinished checkpoints, and retains the old archive, correction, stagnation count and history. The new archive records the prior cycle and fingerprint under `run.json` → `context.operator_redirect`. Ordinary Resume continues to use the saved handoff.

The [separate Cycle 25 replay](results/cycle-25-director.json) demonstrates a live Director decision on the archived record. It did not modify the journal, reopen the cycle or start a new study.

The review cites one-based row numbers in the archived comparisons. A measured warning change requires both Combined and Pressure against a common candidate, population and count. Operating quality uses the annual plus nine-month screen. Forecast size uses no change. Auxiliary results belong in the narrative. Treat the labels as reviewer judgments on the tested sample. Matching metadata alone cannot verify company identities or establish a robust gain.

The controller checks the returned schema, calendar sequence, stated source timing, duplicate model versions, syntax of submitted functions and CLI web activity for evidence-backed reports and passing reviews. It never executes generated code. The reported comparisons, document contents, economic reasoning and model semantics still need reviewer judgment. A web action alone cannot establish that the correct document was read.

Progress requires a passed, non-exhausted report, a reviewer-confirmed finding and a new source fingerprint. Fingerprints use the document address, reported period and publication date. Repeated hypotheses and formulas are recorded. A second source can test an existing hypothesis. Different URLs can refer to the same document. These checks help control repetition and provide no evidence of statistical independence.

### Limits and recovery

- Each Start or Resume begins a new session budget. A cycle can exceed a time or token limit while finishing. Zero disables the corresponding time or token limit. The cycle limit is always positive. With a token limit enabled, missing usage pauses automatic continuation. The displayed count sums CLI input and output for completed stages in this session. Failed attempts may still incur charges.
- The subprocess watchdog is two hours per role. Hard failures, malformed answers and missing web activity fail closed. Check the reported reason, CLI access and network, then use Resume. The archive records failure codes without saving the rejected raw response. A passed review may leave its correction prompt blank. A blocked or rejected review must supply a repair prompt. An interrupted call may need to be repeated. An already committed stage is reused. Settings changes take effect for subsequent calls and each saved call records its actual model.
- The default private journal is `.work/state/loop.sqlite3` beside this guide. Restarting the panel reconnects to the same journal. If the worker disappeared, the next status check reports an interruption. There is no automatic recovery run. Preserve the journal and investigate checksum errors before retrying. Never delete a lock to force a second worker.
- The ZIP includes the charter, active prompt, note, research, evidence, models, comparisons, lessons, separate QA, Director decision, recommendation, next prompt and a SHA-256 manifest. Run `sha256sum -c manifest.sha256` inside an extracted cycle directory to check its contents. Keep proposed code and links under human review.

## Which model to use

| Objective | Retained reference | Limitation |
| --- | --- | --- |
| A · early warning | Cycle 21 Pressure Reminder on Cycle 19 Combined | 51/53 serious US events detected alongside 286/665 correct decisions overall and 332 false alarms. Use for investigation. |
| B · quality | Annual and nine-month operating signs together | 392/506 historical matches, with a 73.63% Wilson lower bound. Owner cash requires separate evidence. |
| C · earnings size | No change | Preserve direction and forecast size as separate tests. |

The fixed references are distinct from the latest reviewed proposals. This loop supports discovery only. Each package records zero eligible prospective observations and no promotion. Historical materials remain exposed. Neither a favorable report nor an agent review can replace independent, pre-frozen evaluation under the original target and sequence. Preserve at least 30 distinct eligible observations, at least 75% accuracy, at least 75% on the unrounded two-sided 95% Wilson lower endpoint and all supplemental safeguards. The loop has no production, trading, settlement, registration, deployment or scheduling action.

## Command line

Use the same state directory for every command. The optional global `--state-dir` argument precedes the command and is intended for isolated testing. Example commands are independent actions.

```sh
cd research/company-outlook/cycle-22/loop
python3 run.py status
python3 run.py settings '{"model":"gpt-6.3-astra","effort":"max","auto_continue":true,"max_cycles":5,"max_minutes":0,"max_tokens":0,"stagnation_limit":3}'
python3 run.py start
python3 run.py steer "Check contract releases against customer inventory at the original cutoff."
python3 run.py stop
python3 run.py export 23 .work/cycle-23.zip
python3 run.py resume
```

For a new journal, `start` uses the default. Clearing the panel's **Starting prompt**, omitting the prompt or supplying an empty or whitespace-only prompt file does the same. Use `start --prompt-file PATH` or edit the field for a custom initial prompt. The prompt is limited to 16,000 characters and the steering note to 4,000. Use an empty note to clear it. Exports refuse to overwrite an existing file.

**Resume** keeps the saved follow-up question, QA correction or unfinished step. On subsequent cycles the default provides background goals unless the run began with a custom prompt. The main agent verifies comparisons, backlog updates and run limits. The Director supplies the next research decision. The researcher works within its public-source permissions. Prompt text does not change model settings or limits.

## Verification

See [independent controller QA](QA.md). Run the following from this directory. Python tests install a temporary fake Codex executable. The UI test intercepts all requests and requires Node, Playwright Core, axe-core and Chrome.

```sh
python3 -B -m unittest discover -s tests -v
node ui/smoke.cjs
```

A separate live compatibility check used the [Apple release of 31/10/2024](https://www.apple.com/newsroom/2024/10/apple-reports-fourth-quarter-results/) and [its financial statements](https://www.apple.com/newsroom/pdfs/fy2024-q4/FY24_Q4_Consolidated_Financial_Statements.pdf). The initial limited report received a rejection despite matching the rounded figure. A second check reconciled quarterly net sales of USD 94,930 million to the release's USD 94.9 billion. The reviewer confirmed the scope, rounding and period. The test harness exited during this second review and the completed reviewer output was checked separately. These were isolated tool checks outside the research journal.

In the final end-to-end check, the detached worker ran Astra 6.3 Max with a separate test journal numbered 0. A stop requested during research survived a review output failure. The first invalid output was discarded before field-level diagnostics existed, so its exact cause is unknown. The retry reused the saved research and returned a valid passed review with a blank correction field. The controller saved 14 files with a 470-character next prompt and stopped after one cycle. The source and review calls recorded two and three completed web actions respectively. The test verified every file digest and assigned zero prospective credit. Cycle 23 stayed idle.

## Research Director campaign for Cycles 28–30

The [scope](campaign/scope.md) covers three separate questions. The [refinancing study](campaign/28.md) tests a necessary condition for detecting both serious misses. The [pricing study](campaign/29.md) requires comparable prices, costs and operating investment before grading. The [operating leverage study](campaign/30.md) measures earnings sensitivity on common historical rows. A skipped test provides no measured effect. The campaign cannot change production or the original forecast panels.

The CLI requires an explicit, authorized cycle number and the matching local journal. From this directory, review `python3 run.py compare`, the protocol, dated evidence availability and the previous decision first. The form `python3 run.py campaign N` reserves just the eligible question, where N is 28, 29 or 30. Each reservation records the previous archive digest, verdict and pause, uses fresh research and independent QA sessions at Astra 6.3 Max, and sends their record to the High Director. The signed-in local CLI uses the existing web and file restrictions. The campaign checks the Cycle 27 archive identity, exposed ledger, numbered question, scope and applicable evidence supplement against their recorded hashes. These local checks detect changes and cannot prove independent custody.

Every campaign archive pauses. Run `compare` again, inspect the export and verify both backlog rows and marked blocks. Only a passed review and a compatible Director decision at the ordinary single-question boundary permit consideration of the next numbered question. Stop, escalation, stagnation, exhaustion without a viable redirect, missing evidence for a required review, conflicting history and budget limits remain binding. No automatic advance and no fourth study. The controller preserves the exact QA correction on rejection. The ordinary Resume action can retry a failed campaign checkpoint with the same budget and model settings. It cannot advance a completed campaign question. A later, separately authorized change of scope uses the ordinary redirect procedure.

For local checks run `python3 -B campaign/audit.py` and compare with [the historical control counts](campaign/controls.txt). The 29 supplement contains conditional outcome references, only usable after the input gate. If Cycle 30 is reached, verify `sha256sum -c campaign/scripts.sha256` before running `campaign/sensitivity.py` with the repository Python and NumPy. It checks field availability before scoring the exposed ledger. Supply the reviewed output as campaign/30-data.md with its digest in campaign/30-data.sha256 in the same format as Cycle 29. Have an independent analyst recompute the aggregate from the ledger. The web-only roles can check illustrations and the supplied record, but cannot read local files. Do not execute agent-generated models.

## Separately authorized Cycles 29–30

The [renewal](campaign/renewal/README.md) starts at the exact Cycle 28 archive and its stagnation pause. It replaces only that campaign's unstarted questions. The first 28 decisions, saved prompts, original pricing proposal and ordinary stop rules remain in place. The added authorization applies once, to these two numbered slots. This is a historical record, with no authority to start another study.

* The pre-test [Director procedure](campaign/renewal/gate.py) receives historical comparisons, the earlier independent review, coverage, benchmark headroom and the proposed design. It uses Astra 6.3 High without web access. A pinned decision binds each approved scope to its preceding archive and protocol. A stop or missing clearance cannot reserve the study. An audit can carry only zero matched pairs. The required unavailable row records that gap. A passed Cycle 30 comparison requires the frozen 332 pairs.
* The campaign command checks the original history, permissions, ledger, model, state and approval before reservation. A checkpoint holds that decision, the opening count and the remaining budget. Each archive uses one slot regardless of result. Resume retries an unfinished stage only. The campaign computes consecutive nonprogress from its own archives while the historical counter continues under its original rule. Neither a new prompt nor a successful discovery replenishes the two slots. See `campaign_budget` in status and compare, `run.json` for the starting state and `cycle.json` for the resulting balance.
* Each cycle still pauses. The second requires a passed review, compatible Director action, ordinary cycle boundary, new preflight and a checked supplement. A user stop, review stop, block, rejection, conflict, incompatible decision or exhausted budget prevents advance. The original charter, validation thresholds and application are unchanged. Fresh independent synthesis and a final Director recommendation are separate from the journal. They cannot open another cycle.

To reproduce the exposed arithmetic from this directory, set `py` to the repository virtual environment's absolute Python path. No model calls are needed.

```sh
python3 -B -m unittest discover -s tests
sha256sum -c campaign/scripts.sha256
sha256sum -c campaign/renewal/30-plan.sha256
sha256sum -c campaign/30-data.sha256
"$py" -B campaign/check_sensitivity.py
"$py" -B campaign/renewal/check_extension.py
"$py" -B campaign/renewal/readiness.py 29
"$py" -B campaign/renewal/readiness.py 30
"$py" -B campaign/renewal/extension.py | cmp - campaign/renewal/30-results.json
python3 -B campaign/renewal/supplement.py | cmp - campaign/30-data.md
```

The readiness command prints the coverage portion of each support file. The Cycle 30 file also contains the frozen diagnostic plan. Local hashes detect edits and cannot certify independent custody. Read the independent review before interpreting a statistical result.
