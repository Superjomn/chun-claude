---
name: skill-test-runner
description: Run a local Codex skill against a specific prompt in an isolated workspace, capture its response and artifacts, and diagnose or iterate on observed skill defects. Use for forward-testing and debugging skills; not for ordinary application test suites.
---

# Skill Test Runner

Exercise the target skill through a fresh `codex exec` process, then evaluate the evidence
in the current conversation. The child run is an executor, not an independent judge: the
current agent retains the development context needed to decide whether the result is right.

## Prepare the case

Resolve the target skill directory and the exact request it should receive. Accept an
optional fixture directory, expected artifact globs, validator commands, model, profile,
and timeout. Infer obvious expectations from the request, but do not invent acceptance
criteria that would hide a semantic defect.

For a reusable case or any case with validators, read
[`references/case-format.md`](references/case-format.md). Treat a case manifest as executable
code because its validator commands run locally; inspect an untrusted manifest before using
it.

## Run it in isolation

Resolve [`scripts/run_skill_test.py`](scripts/run_skill_test.py) relative to this skill's
directory rather than the caller's working directory. For example:

```bash
python3 /absolute/path/to/skill-test-runner/scripts/run_skill_test.py run \
  --skill /absolute/path/to/target-skill \
  --prompt-file /absolute/path/to/request.txt \
  --fixture /absolute/path/to/fixture
```

Use `--case /path/to/case.json` to rerun a saved case. Prefer `--prompt-file` for multiline
requests; `--prompt` is suitable for short requests. The runner snapshots the target under
the isolated workspace's `.agents/skills/`, explicitly invokes `$target-skill`, and saves
the exact normalized case with the result. It does not write to the real target skill or
fixture.

The command makes a networked Codex call. If the environment requires approval for that
call, request it at execution time. Never weaken the child sandbox to bypass a failure.

## Inspect and decide

Always report the printed run-bundle path. Start with `result.json`, `final.txt`, and
`artifacts.json`; inspect `events.jsonl` and `stderr.log` when the run failed or the skill
appears not to have been followed. Inspect or render changed artifacts at the level their
format requires.

Separate these outcomes:

- a harness, authentication, permission, or timeout failure;
- a child execution or objective-check failure;
- a prompt or fixture problem;
- a real defect in the target skill's instructions, scripts, references, or assets;
- an objectively successful run whose semantic result still needs parent review.

Do not call a result correct merely because the runner reports `passed`; that status covers
only deterministic checks.

## Fix only when authorized

If the user asked to fix or iterate, patch the real target skill—not the run snapshot—using
the smallest change supported by the observed evidence. Validate the target skill, then
rerun the saved `case.json` into a fresh bundle and compare the outputs.

Stop after success, after the same failure survives two consecutive revisions, or after
three fix attempts. Report the remaining evidence instead of overfitting a general skill to
one example. Without a fix request, diagnose and recommend changes without editing the
target.
