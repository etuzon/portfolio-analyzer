# Independent review of the local loop

**Passed on 15/12/2026** for the local controller, CLI and HTTP panel API. Tests
used Python 3.14.4 on Linux, private temporary state and an independently
written fake Codex executable. The fake runner returned synthetic documents
and recorded the role, prompt, model and settings for each process.

| Check | Observed result |
| --- | --- |
| Start and continue | Five simultaneous starts launched one worker. Separate research and review processes used `gpt-6.3-astra` at `max`. Changing model and effort between sessions reached the new processes. |
| Stop | Requests during research, review, strategy or ZIP creation finished the active cycle, saved its review and next prompt, then stopped. Repeating Stop was safe. |
| History and steering | The next cycle received the saved prompt, reviewed model and one pending note. A note sent during saving survived Stop and applied once on Resume. Prior exports stayed byte-identical and their SHA-256 manifests verified. |
| Recovery | Forced worker exits during review and saving required explicit Resume. Completed stages stayed saved. A pending stop survived. Failed review and strategy calls retried only the unfinished stage. |
| Evidence and limits | Rejected reviews and unsupported reports paused with a correction prompt. Invalid dates, duplicate model versions and malformed responses failed. Repeated evidence triggered strategy review. Single-cycle, cycle-count, token, missing-usage and elapsed-time limits paused between cycles. A 61-second hold in review crossed a one-minute limit and still saved the cycle. |
| Local access | Requests missing the token or supplying the wrong origin or host were refused. Stale edits were refused. Stopping the panel left the worker running. Reopening the panel recovered the history and download. |

A second pass covered the stricter agent handoff and repeated the lifecycle,
stop and recovery tests. A synthetic `item.completed` event of type
`web_search` was required for each role that supplied evidence or passed
review. A started event and a message mentioning a search failed that check.
Resume retried the affected role. An empty evidence list and a blocked
review remained reportable with zero searches. A recorded search alone
cannot establish the source or its contents.

The controller rejected malformed Python, decorated or asynchronous
functions, assignments and multiple top-level definitions. A test function
whose default expression would raise an error if evaluated remained inert
in the archive. This checks syntax and handling only. The role hashes in
`run.json` matched the exact bytes of each exported JSON file, including
the strategy report. The charter hash in the cycle and public state matched
the exported `charter.md`.

A final retry test accepted an empty correction on a passing review.
Rejected and blocked reviews needed a correction. When a passing review
had no supporting evidence, the controller paused with a repair prompt.
A stop requested during QA survived three successive failures. Resume
retried only QA. The archive preserved the failure codes `invalid_fields`,
`invalid_json` and `no_web` in order. A synthetic marker from the malformed
response stayed out of the status, retry messages and run record. All
exported hashes still matched after retry.

The initial Stop test during saving exposed a race. Cycle 23 held the write
lock while preparing the ZIP, which delayed Stop until more cycles had begun.
After the controller moved ZIP preparation outside the transaction, the
same forced delay allowed Stop to complete during saving. The archive
recorded the stop request and no cycle 24 process started.

The local page supplies its own request token. Anyone who can open the page
can control this loop. Keep it on a trusted machine. Live sign-in, model
availability, web retrieval, financial accuracy and browser layout were
outside this review. No forecasts, production data or external services
were used.
