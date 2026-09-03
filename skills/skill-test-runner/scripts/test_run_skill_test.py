#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).with_name("run_skill_test.py")
SPEC = importlib.util.spec_from_file_location("run_skill_test", MODULE_PATH)
assert SPEC and SPEC.loader
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


FAKE_CODEX = r'''#!__PYTHON__
import json
import os
from pathlib import Path
import stat
import sys
import time

args = sys.argv[1:]
if args == ["--version"]:
    print("fake-codex 1.0")
    raise SystemExit(0)

workspace = Path(args[args.index("-C") + 1])
final_path = Path(args[args.index("--output-last-message") + 1])
mode = os.environ.get("FAKE_CODEX_MODE", "success")
if mode == "timeout":
    time.sleep(5)
if mode in {"success", "malformed", "missing", "nonzero", "mutate-skill"}:
    (workspace / "created.txt").write_text("generated\n", encoding="utf-8")
    existing = workspace / "existing.txt"
    if existing.exists():
        existing.write_text("changed\n", encoding="utf-8")
    deleted = workspace / "deleted.txt"
    if deleted.exists():
        deleted.unlink()
if mode == "mutate-skill":
    skill_md = next((workspace / ".agents" / "skills").glob("*/SKILL.md"))
    skill_md.chmod(skill_md.stat().st_mode | stat.S_IWUSR)
    skill_md.write_text(skill_md.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
if mode == "malformed":
    print("not-json")
else:
    print(json.dumps({"type": "turn.completed"}))
if mode != "missing":
    final_path.write_text("child final\n", encoding="utf-8")
raise SystemExit(7 if mode == "nonzero" else 0)
'''


class SkillTestRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.skill = self.root / "target-skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text(
            "---\nname: target-skill\ndescription: Test fixture skill.\n---\n\nDo the task.\n",
            encoding="utf-8",
        )
        self.fixture = self.root / "fixture"
        self.fixture.mkdir()
        (self.fixture / "existing.txt").write_text("original\n", encoding="utf-8")
        (self.fixture / "deleted.txt").write_text("remove me\n", encoding="utf-8")
        (self.fixture / ".git").mkdir()
        (self.fixture / ".git" / "ignored").write_text("ignored", encoding="utf-8")
        self.fake_codex = self.root / "fake-codex"
        self.fake_codex.write_text(
            FAKE_CODEX.replace("__PYTHON__", sys.executable), encoding="utf-8"
        )
        self.fake_codex.chmod(self.fake_codex.stat().st_mode | stat.S_IXUSR)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def raw_case(self, **changes: object) -> dict[str, object]:
        case: dict[str, object] = {
            "version": 1,
            "name": "fixture-case",
            "skill": {"path": str(self.skill), "name": "target-skill"},
            "prompt": "Create the requested artifact.",
            "fixture": str(self.fixture),
            "codex": {"timeout_seconds": 2},
            "expectations": {
                "exit_code": 0,
                "artifacts": [
                    {
                        "glob": "created.txt",
                        "kind": "file",
                        "min_count": 1,
                        "nonempty": True,
                    }
                ],
                "commands": [
                    {
                        "name": "content check",
                        "argv": [
                            sys.executable,
                            "-c",
                            "from pathlib import Path; assert Path('created.txt').read_text() == 'generated\\n'",
                        ],
                    }
                ],
            },
        }
        case.update(changes)
        return case

    def normalized_case(self, **changes: object) -> dict[str, object]:
        return runner.normalize_case(self.raw_case(**changes), self.root)

    def execute(self, mode: str = "success", **changes: object):
        case = self.normalized_case(**changes)
        run_dir = runner.make_run_dir(self.root / "runs", mode)
        with mock.patch.dict(os.environ, {"FAKE_CODEX_MODE": mode}):
            result, exit_code = runner.run_case(
                case, run_dir, str(self.fake_codex), dry_run=False
            )
        return run_dir, result, exit_code

    def test_normalizes_relative_paths_and_rejects_name_mismatch(self) -> None:
        manifest_dir = self.root / "cases"
        manifest_dir.mkdir()
        relative = {
            **self.raw_case(),
            "skill": {"path": "../target-skill", "name": "target-skill"},
            "fixture": "../fixture",
        }
        normalized = runner.normalize_case(relative, manifest_dir)
        self.assertEqual(str(self.skill.resolve()), normalized["skill"]["path"])
        relative["skill"]["name"] = "wrong-skill"
        with self.assertRaisesRegex(runner.HarnessError, "does not match"):
            runner.normalize_case(relative, manifest_dir)

    def test_rejects_unknown_fields_and_bad_globs(self) -> None:
        with self.assertRaisesRegex(runner.HarnessError, "unknown case"):
            runner.normalize_case({**self.raw_case(), "typo": True}, self.root)
        raw = self.raw_case()
        raw["expectations"]["artifacts"][0]["glob"] = "../escape.txt"
        with self.assertRaisesRegex(runner.HarnessError, "stay within"):
            runner.normalize_case(raw, self.root)

    def test_prompt_file_and_safe_command_construction(self) -> None:
        prompt_file = self.root / "prompt.txt"
        prompt_file.write_text("Use `ticks`, $money, and spaces.", encoding="utf-8")
        args = runner.build_parser().parse_args(
            [
                "run",
                "--skill",
                str(self.skill),
                "--prompt-file",
                str(prompt_file),
            ]
        )
        raw, base = runner.raw_case_from_args(args)
        case = runner.normalize_case(raw, base)
        command = runner.build_codex_command(
            "codex", self.root / "work", self.root / "final.txt", runner.build_prompt("target-skill", case["prompt"]), case["codex"]
        )
        self.assertIn("Use `ticks`, $money, and spaces.", command[-1])
        self.assertEqual("--profile" in command, False)

    @unittest.skipIf(os.name == "nt", "symlink setup differs on Windows")
    def test_rejects_escaping_fixture_symlink(self) -> None:
        (self.fixture / "escape").symlink_to("../outside")
        with self.assertRaisesRegex(runner.HarnessError, "escapes"):
            runner.copy_fixture(self.fixture, self.root / "copy")

    def test_success_captures_artifacts_and_checks_without_touching_sources(self) -> None:
        source_before = runner.sha256_file(self.skill / "SKILL.md")
        run_dir, result, exit_code = self.execute()
        self.assertEqual(0, exit_code)
        self.assertEqual("objective_pass", result["classification"])
        self.assertEqual("not_performed", result["semantic_evaluation"])
        self.assertTrue(all(check["passed"] for check in result["checks"]))
        self.assertEqual(source_before, runner.sha256_file(self.skill / "SKILL.md"))
        artifacts = json.loads((run_dir / "artifacts.json").read_text(encoding="utf-8"))
        self.assertEqual(["created.txt"], [item["path"] for item in artifacts["added"]])
        self.assertEqual(["deleted.txt"], [item["path"] for item in artifacts["deleted"]])
        self.assertEqual(["existing.txt"], [item["path"] for item in artifacts["modified"]])
        self.assertFalse((run_dir / "workspace" / ".git").exists())
        self.assertNotIn(".agents", json.dumps(artifacts))

    def test_nonzero_child_is_execution_error(self) -> None:
        _, result, exit_code = self.execute("nonzero")
        self.assertEqual(1, exit_code)
        self.assertEqual("execution_error", result["classification"])
        self.assertEqual(7, result["child_exit_code"])

    def test_malformed_or_missing_output_is_harness_error(self) -> None:
        _, malformed, malformed_exit = self.execute("malformed")
        self.assertEqual(2, malformed_exit)
        self.assertEqual("harness_error", malformed["classification"])
        self.assertEqual(1, malformed["malformed_event_lines"])

        _, missing, missing_exit = self.execute("missing")
        self.assertEqual(2, missing_exit)
        self.assertEqual("harness_error", missing["classification"])
        self.assertFalse(missing["final_message_exists"])

    def test_timeout_has_priority_over_missing_final(self) -> None:
        raw = self.raw_case(codex={"timeout_seconds": 0.05})
        case = runner.normalize_case(raw, self.root)
        run_dir = runner.make_run_dir(self.root / "runs", "timeout")
        with mock.patch.dict(os.environ, {"FAKE_CODEX_MODE": "timeout"}):
            result, exit_code = runner.run_case(
                case, run_dir, str(self.fake_codex), dry_run=False
            )
        self.assertEqual(1, exit_code)
        self.assertEqual("timeout", result["classification"])

    def test_failed_artifact_and_validator_checks_are_assertion_failure(self) -> None:
        raw = self.raw_case()
        raw["expectations"]["artifacts"][0]["glob"] = "absent.txt"
        raw["expectations"]["commands"][0]["argv"] = [sys.executable, "-c", "raise SystemExit(3)"]
        case = runner.normalize_case(raw, self.root)
        run_dir = runner.make_run_dir(self.root / "runs", "assertions")
        with mock.patch.dict(os.environ, {"FAKE_CODEX_MODE": "success"}):
            result, exit_code = runner.run_case(
                case, run_dir, str(self.fake_codex), dry_run=False
            )
        self.assertEqual(1, exit_code)
        self.assertEqual("assertion_failure", result["classification"])
        self.assertEqual([True, False, False], [check["passed"] for check in result["checks"]])

    def test_dry_run_never_launches_codex_and_keeps_snapshot_read_only(self) -> None:
        case = self.normalized_case()
        run_dir = runner.make_run_dir(self.root / "runs", "dry")
        with mock.patch.object(runner, "codex_version", return_value=None), mock.patch.object(
            runner.subprocess, "Popen"
        ) as popen:
            result, exit_code = runner.run_case(
                case, run_dir, "missing-codex", dry_run=True
            )
        popen.assert_not_called()
        self.assertEqual(0, exit_code)
        self.assertEqual("dry_run", result["status"])
        snapshot = run_dir / "workspace" / ".agents" / "skills" / "target-skill" / "SKILL.md"
        self.assertEqual(0, snapshot.stat().st_mode & stat.S_IWUSR)

    def test_detects_child_modification_of_skill_snapshot(self) -> None:
        _, result, exit_code = self.execute("mutate-skill")
        self.assertEqual(2, exit_code)
        self.assertEqual("harness_error", result["classification"])
        self.assertTrue(result["skill_snapshot_modified"])


if __name__ == "__main__":
    unittest.main()
