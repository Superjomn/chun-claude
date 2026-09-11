---
name: skill-test-runner
description: Run a local Codex skill against a prompt in an isolated workspace, capture evidence, and diagnose or iterate on observed defects. Use for skill forward-testing, not application test suites.
---

# Skill Test Runner

Exercise a target skill through a fresh `codex exec` process, then evaluate the response and
artifacts in the current conversation. A passing harness status covers deterministic checks,
not semantic correctness.

Read [workflow](references/workflow.md) for execution, evidence inspection, and bounded fix
iterations. Read [case format](references/case-format.md) for saved cases or validators.
Resolve `scripts/run_skill_test.py` relative to this skill directory. The runner copies the
target and fixture into a temporary workspace; validator commands run locally with the
parent's permissions, so inspect untrusted manifests before running them.

Report the run-bundle path and distinguish harness failures from skill defects. Fix the
real skill only when requested; never weaken the child sandbox to make a test pass.
