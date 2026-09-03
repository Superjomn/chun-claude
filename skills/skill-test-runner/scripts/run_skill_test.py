#!/usr/bin/env python3
"""Run one Codex skill test in an isolated workspace and preserve the evidence."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any, Iterable


CASE_VERSION = 1
DEFAULT_TIMEOUT_SECONDS = 900
DEFAULT_CHECK_TIMEOUT_SECONDS = 60
EXCLUDED_WORKSPACE_PARTS = {".agents", ".git"}
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class HarnessError(RuntimeError):
    """An invalid case or runner setup error."""


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_label(value: str) -> str:
    label = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-.")
    return label[:48] or "case"


def make_run_dir(runs_dir: Path | None, label: str) -> Path:
    parent = runs_dir or (Path(tempfile.gettempdir()) / "skill-test-runner")
    parent = parent.expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-")
    return Path(tempfile.mkdtemp(prefix=f"{stamp}{safe_label(label)}-", dir=parent))


def require_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise HarnessError(f"{label} must be a JSON object")
    return value


def reject_unknown(obj: dict[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(obj) - allowed)
    if unknown:
        raise HarnessError(f"unknown {label} field(s): {', '.join(unknown)}")


def positive_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise HarnessError(f"{label} must be a positive number")
    return float(value)


def integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise HarnessError(f"{label} must be an integer")
    return value


def resolve_case_path(value: Any, base_dir: Path, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise HarnessError(f"{label} must be a nonempty path string")
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()


def declared_skill_name(skill_md: Path) -> str:
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError as exc:
        raise HarnessError(f"cannot read {skill_md}: {exc}") from exc
    if not text.startswith("---"):
        raise HarnessError(f"{skill_md} has no YAML frontmatter")
    closing = text.find("\n---", 3)
    if closing < 0:
        raise HarnessError(f"{skill_md} has unterminated YAML frontmatter")
    frontmatter = text[3:closing]
    match = re.search(r"(?m)^name:\s*['\"]?([^'\"\s]+)['\"]?\s*$", frontmatter)
    if not match:
        raise HarnessError(f"{skill_md} frontmatter has no simple name field")
    name = match.group(1)
    if not SKILL_NAME_RE.fullmatch(name):
        raise HarnessError(f"invalid skill name in {skill_md}: {name!r}")
    return name


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def validate_tree_symlinks(root: Path, label: str) -> None:
    root = root.resolve()
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        for name in [*dirnames, *filenames]:
            candidate = Path(directory) / name
            if not candidate.is_symlink():
                continue
            raw_target = os.readlink(candidate)
            if os.path.isabs(raw_target):
                raise HarnessError(f"{label} contains an absolute symlink: {candidate}")
            resolved = (candidate.parent / raw_target).resolve()
            if not _is_within(resolved, root):
                raise HarnessError(f"{label} symlink escapes its root: {candidate}")


def normalize_artifact_expectation(value: Any, index: int) -> dict[str, Any]:
    item = require_object(value, f"expectations.artifacts[{index}]")
    reject_unknown(item, {"glob", "kind", "min_count", "nonempty"}, f"artifact {index}")
    pattern = item.get("glob")
    if not isinstance(pattern, str) or not pattern.strip():
        raise HarnessError(f"artifact {index} glob must be a nonempty string")
    pattern_path = Path(pattern)
    if pattern_path.is_absolute() or ".." in pattern_path.parts:
        raise HarnessError(f"artifact {index} glob must stay within the workspace")
    kind = item.get("kind", "any")
    if kind not in {"any", "file", "directory"}:
        raise HarnessError(f"artifact {index} kind must be any, file, or directory")
    min_count = integer(item.get("min_count", 1), f"artifact {index} min_count")
    if min_count < 0:
        raise HarnessError(f"artifact {index} min_count must not be negative")
    nonempty = item.get("nonempty", False)
    if not isinstance(nonempty, bool):
        raise HarnessError(f"artifact {index} nonempty must be boolean")
    return {"glob": pattern, "kind": kind, "min_count": min_count, "nonempty": nonempty}


def normalize_command_expectation(value: Any, index: int) -> dict[str, Any]:
    item = require_object(value, f"expectations.commands[{index}]")
    reject_unknown(item, {"name", "argv", "exit_code", "timeout_seconds"}, f"command {index}")
    argv = item.get("argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(arg, str) for arg in argv):
        raise HarnessError(f"command {index} argv must be a nonempty array of strings")
    name = item.get("name", f"command-{index + 1}")
    if not isinstance(name, str) or not name.strip():
        raise HarnessError(f"command {index} name must be a nonempty string")
    return {
        "name": name,
        "argv": argv,
        "exit_code": integer(item.get("exit_code", 0), f"command {index} exit_code"),
        "timeout_seconds": positive_number(
            item.get("timeout_seconds", DEFAULT_CHECK_TIMEOUT_SECONDS),
            f"command {index} timeout_seconds",
        ),
    }


def normalize_case(raw: Any, base_dir: Path) -> dict[str, Any]:
    case = require_object(raw, "case")
    reject_unknown(
        case,
        {"version", "name", "skill", "prompt", "fixture", "codex", "expectations"},
        "case",
    )
    if case.get("version") != CASE_VERSION:
        raise HarnessError(f"case version must be {CASE_VERSION}")
    name = case.get("name")
    if not isinstance(name, str) or not name.strip():
        raise HarnessError("case name must be a nonempty string")
    prompt = case.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise HarnessError("case prompt must be a nonempty string")

    skill = require_object(case.get("skill"), "skill")
    reject_unknown(skill, {"name", "path"}, "skill")
    skill_path = resolve_case_path(skill.get("path"), base_dir, "skill.path")
    skill_md = skill_path / "SKILL.md"
    if not skill_path.is_dir() or not skill_md.is_file():
        raise HarnessError(f"skill path must contain SKILL.md: {skill_path}")
    actual_name = declared_skill_name(skill_md)
    requested_name = skill.get("name")
    if requested_name is not None and requested_name != actual_name:
        raise HarnessError(
            f"skill.name {requested_name!r} does not match SKILL.md name {actual_name!r}"
        )

    fixture_value = case.get("fixture")
    fixture_path: Path | None = None
    if fixture_value is not None:
        fixture_path = resolve_case_path(fixture_value, base_dir, "fixture")
        if not fixture_path.is_dir():
            raise HarnessError(f"fixture must be a directory: {fixture_path}")

    codex = require_object(case.get("codex", {}), "codex")
    reject_unknown(codex, {"model", "profile", "timeout_seconds"}, "codex")
    model = codex.get("model")
    profile = codex.get("profile")
    for value, label in ((model, "codex.model"), (profile, "codex.profile")):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise HarnessError(f"{label} must be null or a nonempty string")
    timeout = positive_number(
        codex.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS), "codex.timeout_seconds"
    )

    expectations = require_object(case.get("expectations", {}), "expectations")
    reject_unknown(expectations, {"exit_code", "artifacts", "commands"}, "expectations")
    artifacts = expectations.get("artifacts", [])
    commands = expectations.get("commands", [])
    if not isinstance(artifacts, list):
        raise HarnessError("expectations.artifacts must be an array")
    if not isinstance(commands, list):
        raise HarnessError("expectations.commands must be an array")

    return {
        "version": CASE_VERSION,
        "name": name,
        "skill": {"name": actual_name, "path": str(skill_path)},
        "prompt": prompt,
        "fixture": str(fixture_path) if fixture_path else None,
        "codex": {"model": model, "profile": profile, "timeout_seconds": timeout},
        "expectations": {
            "exit_code": integer(
                expectations.get("exit_code", 0), "expectations.exit_code"
            ),
            "artifacts": [
                normalize_artifact_expectation(item, i) for i, item in enumerate(artifacts)
            ],
            "commands": [
                normalize_command_expectation(item, i) for i, item in enumerate(commands)
            ],
        },
    }


def copy_fixture(fixture: Path, workspace: Path) -> None:
    validate_tree_symlinks(fixture, "fixture")

    def ignore(directory: str, names: list[str]) -> set[str]:
        del directory
        return {name for name in names if name == ".git"}

    shutil.copytree(fixture, workspace, dirs_exist_ok=True, symlinks=True, ignore=ignore)


def copy_skill_snapshot(source: Path, destination: Path) -> None:
    validate_tree_symlinks(source, "target skill")
    shutil.copytree(source, destination, symlinks=True)
    for path in sorted(destination.rglob("*"), reverse=True):
        mode = path.stat().st_mode
        path.chmod(mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    destination.chmod(
        destination.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
    )


def should_exclude(relative: Path) -> bool:
    return bool(relative.parts) and relative.parts[0] in EXCLUDED_WORKSPACE_PARTS


def snapshot_tree(root: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if should_exclude(relative):
            continue
        key = relative.as_posix()
        if path.is_symlink():
            target = os.readlink(path)
            result[key] = {
                "kind": "symlink",
                "size": len(target.encode("utf-8")),
                "sha256": hashlib.sha256(target.encode("utf-8")).hexdigest(),
                "target": target,
            }
        elif path.is_dir():
            result[key] = {"kind": "directory"}
        elif path.is_file():
            result[key] = {
                "kind": "file",
                "size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
    return result


def diff_snapshots(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    before_keys = set(before)
    after_keys = set(after)
    return {
        "added": [{"path": key, **after[key]} for key in sorted(after_keys - before_keys)],
        "modified": [
            {"path": key, "before": before[key], "after": after[key]}
            for key in sorted(before_keys & after_keys)
            if before[key] != after[key]
        ],
        "deleted": [{"path": key, **before[key]} for key in sorted(before_keys - after_keys)],
    }


def fingerprint_tree(root: Path) -> str:
    encoded = json.dumps(
        snapshot_tree(root), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_prompt(skill_name: str, request: str) -> str:
    return (
        f"Use ${skill_name} to complete the test request below.\n\n"
        f"The target skill under test is installed at .agents/skills/{skill_name}. "
        "Read and follow it completely. Do not modify .agents or the installed skill snapshot. "
        "Work only inside the current workspace and preserve the request's intended output format.\n\n"
        "<test_request>\n"
        f"{request.rstrip()}\n"
        "</test_request>\n"
    )


def build_codex_command(
    binary: str, workspace: Path, final_path: Path, prompt: str, codex: dict[str, Any]
) -> list[str]:
    command = [
        binary,
        "exec",
        "--sandbox",
        "workspace-write",
        "--ephemeral",
        "--json",
        "--color",
        "never",
        "--output-last-message",
        str(final_path),
        "--skip-git-repo-check",
        "-C",
        str(workspace),
    ]
    if codex.get("model"):
        command.extend(["--model", codex["model"]])
    if codex.get("profile"):
        command.extend(["--profile", codex["profile"]])
    command.append(prompt)
    return command


def codex_version(binary: str) -> str | None:
    try:
        completed = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = (completed.stdout or completed.stderr).strip()
    return output or None


def parse_events(path: Path) -> tuple[int, list[dict[str, Any]]]:
    malformed = 0
    events: list[dict[str, Any]] = []
    if not path.exists():
        return malformed, events
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if isinstance(value, dict):
            events.append(value)
        else:
            malformed += 1
    return malformed, events


def artifact_matches(workspace: Path, expectation: dict[str, Any]) -> list[Path]:
    matches: list[Path] = []
    for path in workspace.glob(expectation["glob"]):
        relative = path.relative_to(workspace)
        if should_exclude(relative):
            continue
        kind = expectation["kind"]
        if kind == "file" and not path.is_file():
            continue
        if kind == "directory" and not path.is_dir():
            continue
        matches.append(path)
    return sorted(matches)


def run_artifact_checks(
    workspace: Path, expectations: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    for expectation in expectations:
        matches = artifact_matches(workspace, expectation)
        failures: list[str] = []
        if len(matches) < expectation["min_count"]:
            failures.append(
                f"expected at least {expectation['min_count']} match(es), found {len(matches)}"
            )
        if expectation["nonempty"]:
            empty = [
                str(path.relative_to(workspace))
                for path in matches
                if path.is_file() and path.stat().st_size == 0
            ]
            if empty:
                failures.append("empty file(s): " + ", ".join(empty))
        checks.append(
            {
                "type": "artifact",
                "expectation": expectation,
                "matches": [str(path.relative_to(workspace)) for path in matches],
                "passed": not failures,
                "failures": failures,
            }
        )
    return checks


def run_command_checks(
    workspace: Path, checks_dir: Path, expectations: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    checks_dir.mkdir(parents=True, exist_ok=True)
    for index, expectation in enumerate(expectations, 1):
        stem = f"{index:02d}-{safe_label(expectation['name'])}"
        stdout_path = checks_dir / f"{stem}.stdout.log"
        stderr_path = checks_dir / f"{stem}.stderr.log"
        started = time.monotonic()
        timed_out = False
        exit_code: int | None = None
        error: str | None = None
        try:
            with stdout_path.open("wb") as stdout_handle, stderr_path.open("wb") as stderr_handle:
                completed = subprocess.run(
                    expectation["argv"],
                    cwd=workspace,
                    stdout=stdout_handle,
                    stderr=stderr_handle,
                    timeout=expectation["timeout_seconds"],
                    check=False,
                )
            exit_code = completed.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
        except OSError as exc:
            error = str(exc)
        passed = not timed_out and error is None and exit_code == expectation["exit_code"]
        results.append(
            {
                "type": "command",
                "name": expectation["name"],
                "argv": expectation["argv"],
                "expected_exit_code": expectation["exit_code"],
                "actual_exit_code": exit_code,
                "timed_out": timed_out,
                "error": error,
                "duration_seconds": round(time.monotonic() - started, 3),
                "stdout": str(stdout_path),
                "stderr": str(stderr_path),
                "passed": passed,
            }
        )
    return results


def run_case(
    case: dict[str, Any], run_dir: Path, binary: str, dry_run: bool
) -> tuple[dict[str, Any], int]:
    workspace = run_dir / "workspace"
    workspace.mkdir()
    skill_source = Path(case["skill"]["path"])
    fixture = Path(case["fixture"]) if case["fixture"] else None
    if fixture:
        copy_fixture(fixture, workspace)
    skill_snapshot = workspace / ".agents" / "skills" / case["skill"]["name"]
    skill_snapshot.parent.mkdir(parents=True)
    copy_skill_snapshot(skill_source, skill_snapshot)

    before = snapshot_tree(workspace)
    skill_fingerprint_before = fingerprint_tree(skill_snapshot)
    prompt = build_prompt(case["skill"]["name"], case["prompt"])
    prompt_path = run_dir / "prompt.txt"
    prompt_path.write_text(prompt, encoding="utf-8")
    final_path = run_dir / "final.txt"
    events_path = run_dir / "events.jsonl"
    stderr_path = run_dir / "stderr.log"
    command = build_codex_command(binary, workspace, final_path, prompt, case["codex"])
    write_json(run_dir / "command.json", command)

    base_result: dict[str, Any] = {
        "version": CASE_VERSION,
        "run_directory": str(run_dir),
        "case": case["name"],
        "skill": case["skill"],
        "codex_version": codex_version(binary),
        "command": command,
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if dry_run:
        artifacts = diff_snapshots(before, snapshot_tree(workspace))
        write_json(run_dir / "artifacts.json", artifacts)
        result = {
            **base_result,
            "status": "dry_run",
            "classification": "dry_run",
            "semantic_evaluation": "not_performed",
            "duration_seconds": 0.0,
            "child_exit_code": None,
            "timed_out": False,
            "checks": [],
            "artifacts": str(run_dir / "artifacts.json"),
        }
        return result, 0

    child_started = time.monotonic()
    child_exit_code: int | None = None
    timed_out = False
    launch_error: str | None = None
    try:
        with events_path.open("wb") as stdout_handle, stderr_path.open("wb") as stderr_handle:
            process = subprocess.Popen(
                command,
                cwd=workspace,
                stdout=stdout_handle,
                stderr=stderr_handle,
            )
            try:
                child_exit_code = process.wait(timeout=case["codex"]["timeout_seconds"])
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                child_exit_code = process.wait(timeout=15)
    except OSError as exc:
        launch_error = str(exc)
    duration = round(time.monotonic() - child_started, 3)

    artifacts = diff_snapshots(before, snapshot_tree(workspace))
    write_json(run_dir / "artifacts.json", artifacts)
    skill_fingerprint_after = fingerprint_tree(skill_snapshot)
    skill_snapshot_modified = skill_fingerprint_before != skill_fingerprint_after
    malformed_events, parsed_events = parse_events(events_path)
    final_exists = final_path.is_file() and final_path.stat().st_size > 0

    artifact_checks = run_artifact_checks(
        workspace, case["expectations"]["artifacts"]
    )
    command_checks = run_command_checks(
        workspace, run_dir / "checks", case["expectations"]["commands"]
    )
    exit_check = {
        "type": "child_exit_code",
        "expected": case["expectations"]["exit_code"],
        "actual": child_exit_code,
        "passed": child_exit_code == case["expectations"]["exit_code"],
    }
    checks = [exit_check, *artifact_checks, *command_checks]

    harness_failures: list[str] = []
    if launch_error:
        harness_failures.append(f"could not launch Codex: {launch_error}")
    if malformed_events:
        harness_failures.append(f"events.jsonl has {malformed_events} malformed line(s)")
    if not final_exists:
        harness_failures.append("final.txt is missing or empty")
    if skill_snapshot_modified:
        harness_failures.append("the child modified its target-skill snapshot")

    if launch_error:
        status = "error"
        classification = "harness_error"
        runner_exit = 2
    elif timed_out:
        status = "failed"
        classification = "timeout"
        runner_exit = 1
    elif not exit_check["passed"]:
        status = "failed"
        classification = "execution_error"
        runner_exit = 1
    elif harness_failures:
        status = "error"
        classification = "harness_error"
        runner_exit = 2
    elif not all(check["passed"] for check in checks):
        status = "failed"
        classification = "assertion_failure"
        runner_exit = 1
    else:
        status = "passed"
        classification = "objective_pass"
        runner_exit = 0

    result = {
        **base_result,
        "status": status,
        "classification": classification,
        "semantic_evaluation": "not_performed",
        "duration_seconds": duration,
        "child_exit_code": child_exit_code,
        "timed_out": timed_out,
        "launch_error": launch_error,
        "malformed_event_lines": malformed_events,
        "event_count": len(parsed_events),
        "final_message_exists": final_exists,
        "skill_snapshot_modified": skill_snapshot_modified,
        "harness_failures": harness_failures,
        "checks": checks,
        "artifacts": str(run_dir / "artifacts.json"),
    }
    return result, runner_exit


def raw_case_from_args(args: argparse.Namespace) -> tuple[dict[str, Any], Path]:
    if args.case:
        incompatible = [
            flag
            for flag, value in (
                ("--skill", args.skill),
                ("--prompt", args.prompt),
                ("--prompt-file", args.prompt_file),
                ("--fixture", args.fixture),
            )
            if value is not None
        ]
        if incompatible:
            raise HarnessError(
                "cannot combine --case with " + ", ".join(incompatible)
            )
        case_path = Path(args.case).expanduser().resolve()
        try:
            raw = json.loads(case_path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise HarnessError(f"cannot read case {case_path}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise HarnessError(f"invalid JSON in {case_path}: {exc}") from exc
        raw_case = require_object(raw, "case")
        codex = require_object(raw_case.setdefault("codex", {}), "codex")
        if args.model is not None:
            codex["model"] = args.model
        if args.profile is not None:
            codex["profile"] = args.profile
        if args.timeout is not None:
            codex["timeout_seconds"] = args.timeout
        if args.name is not None:
            raw_case["name"] = args.name
        return raw_case, case_path.parent

    if not args.skill:
        raise HarnessError("--skill is required when --case is not used")
    if bool(args.prompt) == bool(args.prompt_file):
        raise HarnessError("provide exactly one of --prompt or --prompt-file")
    if args.prompt_file:
        prompt_path = Path(args.prompt_file).expanduser().resolve()
        try:
            prompt = prompt_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise HarnessError(f"cannot read prompt file {prompt_path}: {exc}") from exc
    else:
        prompt = args.prompt
    skill_path = Path(args.skill).expanduser().resolve()
    return (
        {
            "version": CASE_VERSION,
            "name": args.name or f"{skill_path.name}-adhoc",
            "skill": {"path": str(skill_path)},
            "prompt": prompt,
            "fixture": str(Path(args.fixture).expanduser().resolve())
            if args.fixture
            else None,
            "codex": {
                "model": args.model,
                "profile": args.profile,
                "timeout_seconds": args.timeout
                if args.timeout is not None
                else DEFAULT_TIMEOUT_SECONDS,
            },
            "expectations": {"exit_code": 0, "artifacts": [], "commands": []},
        },
        Path.cwd(),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    run = subparsers.add_parser("run", help="run one isolated skill test")
    source = run.add_mutually_exclusive_group()
    source.add_argument("--case", help="JSON case manifest")
    source.add_argument("--skill", help="target skill directory")
    prompt = run.add_mutually_exclusive_group()
    prompt.add_argument("--prompt", help="short inline test request")
    prompt.add_argument("--prompt-file", help="file containing the test request")
    run.add_argument("--name", help="case name for an ad hoc run")
    run.add_argument("--fixture", help="fixture directory for an ad hoc run")
    run.add_argument("--model", help="Codex model override")
    run.add_argument("--profile", help="Codex configuration profile override")
    run.add_argument("--timeout", type=float, help="child timeout in seconds")
    run.add_argument("--runs-dir", help="parent directory for retained run bundles")
    run.add_argument("--codex-binary", default="codex", help=argparse.SUPPRESS)
    run.add_argument(
        "--dry-run", action="store_true", help="prepare the bundle without launching Codex"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    label = args.name or (Path(args.case).stem if args.case else "case")
    runs_dir = Path(args.runs_dir) if args.runs_dir else None
    run_dir = make_run_dir(runs_dir, label)
    print(f"run_directory={run_dir}", flush=True)
    try:
        raw, base_dir = raw_case_from_args(args)
        case = normalize_case(raw, base_dir.resolve())
        write_json(run_dir / "case.json", case)
        result, exit_code = run_case(case, run_dir, args.codex_binary, args.dry_run)
    except Exception as exc:
        if not isinstance(exc, HarnessError):
            exc = HarnessError(f"unexpected harness failure: {exc}")
        result = {
            "version": CASE_VERSION,
            "run_directory": str(run_dir),
            "status": "error",
            "classification": "harness_error",
            "semantic_evaluation": "not_performed",
            "error": str(exc),
            "finished_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        write_json(run_dir / "result.json", result)
        print(
            f"status=error classification=harness_error error={exc}", file=sys.stderr
        )
        return 2
    result["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    write_json(run_dir / "result.json", result)
    print(f"status={result['status']} classification={result['classification']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
