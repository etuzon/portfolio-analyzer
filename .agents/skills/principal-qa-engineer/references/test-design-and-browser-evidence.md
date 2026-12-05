# Test Design and Browser Evidence

Choose techniques that expose the material risks identified in the acceptance criteria. Keep expected results grounded in the agreed rules and raw evidence.

| Risk | Technique | Example |
| --- | --- | --- |
| Inputs with shared behavior or a threshold | Group inputs by expected behavior and pick a representative from each group. Exercise the boundary and adjacent representable values for material thresholds. | For an inclusive configured maximum with cent precision, check one cent below, exactly at, and one cent above the maximum. |
| Several conditions determine one outcome | Build a decision table with feasible combinations and an independently derived outcome for each material rule. | For an account edit, combine session state, role, and ownership. Check the documented result and confirm denied edits leave stored values intact. |
| An event changes what should happen next | List the states and events, then test valid and invalid transitions and relevant event orderings. | For a refresh, fail the first request, retry, and deliver a superseded completion after the current one. Assert the displayed result and recovery state. |

For a critical browser journey, use the project's existing browser tooling or an available browser session. Start with isolated test data and an isolated session. Use role and accessible-name locators when supported, and wait for an observable condition such as the expected value, enabled action, or recovery control. This keeps background polling and unrelated requests out of the readiness check. Use a fresh session when testing persisted behavior across sessions is material.

On failure, record the first attempt and relevant browser, viewport, locale, and revision. Capture the smallest useful evidence that can be shared safely, such as a sanitized trace, screenshot, or console excerpt. Browser traces can include authentication headers and private financial data. Prefer test fixtures and verify the artifact is safe before attaching it. Record a retry that passes as flaky and use the failure evidence to investigate timing or isolation.

[ISTQB test design](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf#page=38) · [Playwright best practices](https://playwright.dev/docs/best-practices) · [Playwright load-state guidance](https://playwright.dev/docs/api/class-page#page-wait-for-load-state)
