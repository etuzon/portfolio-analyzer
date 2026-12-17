# Accounts Manager: active formula

The implemented model is `report-outlook-v6`. Its maintained formula, financial
input rules, missing-data behavior, frozen evaluation contract, validation gate
and regression entry points are in the repository skill:

[Company outlook model](/etuzon/projects/ai/accounts-manager/.agents/skills/company-outlook-model/SKILL.md)

Read that source before a recheck or model change and keep it aligned with code.
It is versioned with the implementation. Industry and related-company reports
are context; financial evidence alone supplies the new score. Incomplete or
unsupported evidence remains unscored instead of becoming a directional forecast.

[Archived v4 formula and audit](portfolio-analyzer-formula-v4.md) describes the
v4 methodology and its counterexamples. The 40/100 audit judgment about v4
does not measure forecast accuracy. The v6 score retains v5 weights and bands,
with stricter issuer and filing eligibility. Only distinct, verified v6 prospective
outcomes count toward validation. Retain the v5 frozen peer evaluation for past predictions.
