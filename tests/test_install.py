import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / 'chun-claude'
        self.repo.mkdir()
        # Redirect only the copied installer's config paths; never change HOME or live files.
        self.config = self.root / 'config'
        script = (ROOT / 'install.sh').read_text().replace('$HOME', str(self.config))
        (self.repo / 'install.sh').write_text(script)
        shutil.copytree(ROOT / 'scripts', self.repo / 'scripts')
        self.skill = self.repo / 'skills' / 'alpha'
        self.skill.mkdir(parents=True)
        (self.skill / 'SKILL.md').write_text('---\nname: alpha\ndescription: Test\n---\n')
        (self.repo / 'skills' / 'not-a-skill').mkdir()
        self.links = self.config / '.codex/skills'
        self.links.mkdir(parents=True)
        self.settings = self.config / '.pi/agent/settings.json'
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text(json.dumps({'skills': [], 'other': True}))
        self.git('init', '-q')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True, capture_output=True)

    def run_install(self, repo=None):
        return subprocess.run(['bash', str((repo or self.repo) / 'install.sh')], capture_output=True, text=True)

    def test_repeat_and_prune_owned_only(self):
        stale = self.links / 'old'
        stale.symlink_to(self.repo / 'skills/old')
        unrelated = self.links / 'external'
        unrelated.symlink_to(self.root / 'elsewhere')
        self.assertEqual(self.run_install().returncode, 0)
        self.assertFalse(stale.is_symlink())
        self.assertTrue(unrelated.is_symlink())
        self.assertEqual((self.links / 'alpha').resolve(), self.skill)
        self.assertFalse((self.links / 'not-a-skill').exists())
        backup = Path(str(self.settings) + '.before-chun-claude.bak')
        before = backup.read_bytes()
        self.assertEqual(self.run_install().returncode, 0)
        self.assertEqual(backup.read_bytes(), before)
        self.assertEqual(json.loads(self.settings.read_text())['skills'], [str(self.repo / 'skills')])

    def test_preserve_conflicting_symlink_and_directory(self):
        target = self.links / 'alpha'
        target.symlink_to(self.root / 'missing-other-skill')
        self.assertEqual(self.run_install().returncode, 1)
        self.assertEqual(os.readlink(target), str(self.root / 'missing-other-skill'))
        target.unlink()
        target.mkdir()
        (target / 'keep').write_text('keep')
        self.assertEqual(self.run_install().returncode, 1)
        self.assertEqual((target / 'keep').read_text(), 'keep')

    def test_pi_precise_ownership_and_backup(self):
        entries = ['/old/chun-claude/skills', '/x/.claude/plugins/cache/chun-claude/chun-claude/1.0/skills',
                   '/my/chun-claude-extras/skills', '/my/chun-claude/skills/custom', '/other/skills']
        original = json.dumps({'skills': entries, 'other': {'keep': 1}})
        self.settings.write_text(original)
        self.assertEqual(self.run_install().returncode, 0)
        actual = json.loads(self.settings.read_text())
        self.assertEqual(actual['skills'], entries[2:] + [str(self.repo / 'skills')])
        self.assertEqual(actual['other'], {'keep': 1})
        self.assertEqual(Path(str(self.settings) + '.before-chun-claude.bak').read_text(), original)

    def test_malformed_settings_prevent_mutation(self):
        for content in ['{', '[]', '{"skills":"abc"}', '{"skills":[42]}']:
            with self.subTest(content=content):
                self.settings.write_text(content)
                self.assertNotEqual(self.run_install().returncode, 0)
                self.assertEqual(self.settings.read_text(), content)
                self.assertEqual(list(self.links.iterdir()), [])

    def test_worktree_refused(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-qm', 'fixture')
        checkout = self.root / 'linked'
        self.git('worktree', 'add', '--detach', str(checkout))
        result = self.run_install(checkout)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('refusing to install from linked worktree', result.stderr)
        self.assertEqual(list(self.links.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
