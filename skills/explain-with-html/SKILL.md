---
name: explain-with-html
description: Create visual learning guides for concepts, papers, tools, or repositories, using Starlight for site delivery. Use for substantial explanations and hands-on walkthroughs; respect requested formats and keep simple answers lightweight.
---

# Explain with HTML

Build a source-backed explanation around a concrete example and an observable learning
outcome. Respect the requested delivery format. Use the bundled Starlight workflow for a
new site, reuse an existing collection when available, and answer directly for lightweight
questions. A portable single-file request does not require a Starlight project.

Read only the references needed for the task:

- [Learning design](references/learning-design.md): lesson structure and interaction choices.
- [Repository walkthrough](references/repository-walkthrough.md): trace a real code use case.
- [Hands-on mode](references/hands-on-mode.md): exercises and investigation.
- [Visual patterns](references/visual-patterns.md): diagrams, plots, and explorers.
- [Starlight authoring](references/starlight-authoring.md): scaffold, components, and checks.
- [Skill integrations](references/skill-integrations.md): optional DOT and rich Markdown.

Resolve `scripts/explainer.py` relative to this skill directory. For new sites, run `init`,
then follow the starter setup and validation reference. For an existing site, use its own
commands and conventions; the helper's strict `check` validates the bundled starter contract,
not arbitrary Starlight projects. Adapt starter smoke tests to the authored routes.

Verify claims and examples, exercise interactions and keyboard access, and inspect relevant
routes at phone and desktop widths. Report the artifact path, route when applicable, and
checks actually performed, including any unavailable verification.
