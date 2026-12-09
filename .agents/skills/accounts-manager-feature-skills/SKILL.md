---
name: accounts-manager-feature-skills
description: Keep Accounts Manager's agent-facing feature skills current when developing, updating or fixing application behavior.
---

# Maintain feature skills with the application

For each Accounts Manager feature, update, or functional fix, check the maintained skills in `.agents/skills/` while inspecting the code. Use the existing skill for the affected workflow, or create a focused skill if none covers it. Add a discovery link from the general [Accounts Manager skill](../accounts-manager/SKILL.md) when introducing a new feature skill.

Update that skill as part of the same change. Explain the current behavior and only the implementation facts an AI agent needs to use, maintain or verify it. Capture entry points, data sources, permissions, consequential assumptions, failure and recovery behavior, and a targeted verification example where relevant. For a fix, correct the old contract or add the regression boundary to the affected skill. Remove obsolete instructions and link to existing source or documentation for detail. Keep changes specific to the feature being delivered.

Before completion, compare the edited skill with the actual entry points and observed behavior. Validate new skill metadata with the skill-creator validator if available. Maintain the matching in-app English and Hebrew Help as required by the repository. The skill records application behavior and does not grant access to runtime data, external actions, or deployment.
