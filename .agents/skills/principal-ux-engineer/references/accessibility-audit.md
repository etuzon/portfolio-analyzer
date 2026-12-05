# Accessibility audit

Pick the critical task and the states touched by the change. Cover interactive states such as dialog open and close, invalid input, pending updates, and recovery where they affect task completion. Use representative data and record the surface, language, viewport, browser, and assistive technology used.

1. Run an available automated scanner such as axe against the rendered states in scope. Investigate findings in context and record which states the scan reached.
2. Complete the task using only the keyboard. Watch where focus lands on entry, after an error or redraw, and when a dialog closes. Check that sticky UI leaves focus visible and users can exit any modal or popup using its supported keyboard controls.
3. Replay the critical steps with an available screen reader. Listen for the control name, role, value, and state. Trigger validation and background updates that affect the task and check that their announcements are timely and understandable. Use the browser accessibility tree to diagnose semantics and mark screen-reader behavior as unverified if a screen reader is unavailable.
4. Check the relevant visual behavior at zoom or a narrow viewport. Inspect contrast and visibility in the states users encounter, including focus, errors, and selected states. For dense tables, check that users can reach and operate the scrolling region and still associate values with their headers.

Record each finding with the applicable WCAG 2.2 criterion, steps, observed behavior, user impact, proposed fix, and exact retest. Report automated, keyboard, screen-reader, and visual results separately and state the scope of any conclusion. A conformance claim requires evidence covering its stated scope.

In a transaction dialog, open it from a row action, submit a blank required amount, correct the amount, then dismiss or finish. Check the initial focus, error association and announcement, preserved values, and focus on return.

[WCAG 2.2](https://www.w3.org/TR/WCAG22/) · [W3C accessibility evaluation guidance](https://www.w3.org/WAI/test-evaluate/) · [Cuellar’s Accessibility Audit](https://github.com/cuellarfr/design-skills/blob/main/README.md#accessibility-audit)
