# Accounts Manager Code Review

Use this guide to review a requested diff and to check higher-risk changes before development handoff. Cover the full requested diff. Prioritize the part where a regression would have the greatest impact, then read the affected callers and tests.

1. Confirm the review target and intended behavior. Check the change against the relevant base and identify affected entry points and contracts.
2. Trace the important paths across the affected layers. Check server-side authorization and account ownership, request validation, persisted changes, derived values, cache invalidation and publication, API responses, and UI behavior as applicable. Include existing records, partial failures, retries, and overlapping actions where they can change the outcome.
3. Look for avoidable complexity and scope growth. Check whether a new path duplicates an existing rule, adds broad dependencies, or shifts responsibility or failure handling across a boundary. Compare the changed path with adjacent callers that rely on the same contract.
4. Read the relevant assertions. Check whether they would catch the concrete regression, whether their fixtures represent the affected permissions and state, and what behavior still lacks evidence. Preserve the repository's isolated-test guard and AI data boundary.

For example, when a holdings edit changes a quantity, follow the save from the authorized account and stored position through the portfolio aggregate and previously saved market evidence. Inspect whether an older refresh can republish pre-edit totals. Check that the regression asserts the updated quantity and totals after reload and preserves the saved evidence when relevant.

Lead with actionable defects introduced by the diff. Give each finding a severity, a changed file and line, an affected scenario, and its user or data impact. Record material verification gaps separately. Independent QA owns the behavioral acceptance verdict.

[Google Engineering Practices on navigating a change](https://google.github.io/eng-practices/review/reviewer/navigate.html) · [Google Engineering Practices on review criteria](https://google.github.io/eng-practices/review/reviewer/looking-for.html)
