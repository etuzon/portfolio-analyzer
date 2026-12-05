# Focused frontend review

Read the changed files and the shared styles, translation keys, or event handlers that govern the affected control. Run the affected interaction in the browser where practical. Match the review to the change and report source findings with file and line when available.

- For interactive controls, verify semantic elements, accessible names, visible focus, and keyboard activation. For a form change, check the label, validation feedback, disabled or pending behavior, and what happens to input after a failed submission.
- For layout or text changes, check at desktop and narrow widths using realistic content. Confirm that shared CSS, font loading, or dynamic rendering leaves controls and values usable.
- For localized or direction-sensitive changes, replay the same interaction in English and Hebrew. Use long account names with Latin text, signed amounts with realistic precision, currency symbols, and project-format dd/mm/yyyy dates where applicable. Check visual reading order, bidirectional isolation around mixed-script content, keyboard order, and clipping. Verify that status, action, and error labels follow the active language and that switching languages preserves any selected value.
- Check affected in-app Help and Hebrew translations against the repository instructions on functionality changes. Apply the repository's display conventions when interpreting external guidance on locale formatting.

Record the exact affected state and outcome. Use the [task-based critique](task-based-design-critique.md) for broader flow problems or the [accessibility audit](accessibility-audit.md) for material accessibility risks revealed by the change.

[Vercel Web Interface Guidelines](https://vercel.com/design/guidelines)
