# Skill test case format

A case is a JSON object. Paths in a saved case are resolved relative to the case file. The
runner writes an equivalent normalized `case.json` with absolute source paths into every
run bundle, so that exact case can be rerun later.

```json
{
  "version": 1,
  "name": "minimal-explainer",
  "skill": {
    "name": "explain-with-html",
    "path": "../../skills/explain-with-html"
  },
  "prompt": "Create an explainer named cache.html for a new programmer.",
  "fixture": "./fixtures/empty-site",
  "codex": {
    "model": null,
    "profile": null,
    "timeout_seconds": 900
  },
  "expectations": {
    "exit_code": 0,
    "artifacts": [
      {
        "glob": "cache.html",
        "kind": "file",
        "min_count": 1,
        "nonempty": true
      }
    ],
    "commands": [
      {
        "name": "syntax check",
        "argv": [
          "python3",
          "-c",
          "from html.parser import HTMLParser; from pathlib import Path; HTMLParser().feed(Path('cache.html').read_text())"
        ],
        "exit_code": 0,
        "timeout_seconds": 60
      }
    ]
  }
}
```

## Fields

- `version` must be `1`.
- `name` is a short case label used in the temporary run-directory prefix.
- `skill.path` identifies the target skill directory. It must contain `SKILL.md`.
- `skill.name` is optional. When present, it must match the `name` in `SKILL.md`.
- `prompt` is the request delivered inside the explicit `$skill-name` invocation.
- `fixture` is optional and must identify a directory. Its contents are copied into the
  isolated workspace. Git metadata is omitted. Absolute symlinks and symlinks escaping the
  fixture are rejected.
- `codex.model` and `codex.profile` are optional overrides. By default the child inherits
  the caller's Codex configuration.
- `codex.timeout_seconds` defaults to `900` and must be positive.
- `expectations.exit_code` defaults to `0`.
- `expectations.artifacts` contains path-glob checks relative to the workspace. `kind` is
  `file`, `directory`, or `any`; `min_count` defaults to `1`; `nonempty` applies to files.
- `expectations.commands` contains local validator commands. `argv` must be a nonempty
  array of strings and is executed directly without a shell from the isolated workspace.
  `exit_code` defaults to `0`, and `timeout_seconds` defaults to `60`.

Unknown fields are rejected so misspellings do not silently weaken a test. Artifact globs
must be relative and may not traverse above the workspace.

## Run bundle

The runner creates a unique directory below the system temporary directory unless
`--runs-dir` is given:

```text
case.json          normalized rerunnable case
prompt.txt         exact wrapped child prompt
command.json       child argv for reproducibility
events.jsonl       Codex JSONL event stream
stderr.log         Codex diagnostics
final.txt          child's final response
artifacts.json     added, modified, and deleted workspace paths
result.json        status, timing, checks, and failure classification
checks/            validator stdout and stderr
workspace/         copied fixture, skill snapshot, and resulting artifacts
```

Runner exit code `0` means the deterministic expectations passed or the run was a dry run.
Exit code `1` means the child timed out, exited unexpectedly, or failed an objective check.
Exit code `2` means the harness or case itself failed. Semantic acceptance always belongs
to the parent agent.
