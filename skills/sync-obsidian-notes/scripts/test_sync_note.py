#!/usr/bin/env python3
"""Exercise the helper only in isolated temporary vaults."""
import json
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import sync_note

HELPER = Path(__file__).with_name('sync_note.py')


class SyncNoteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='obsidian-sync-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.vault = self.root / 'vault with spaces'
        self.vault.mkdir()
        self.source = self.root / 'source.md'
        self.source.write_text('---\ntags: [test]\n---\n# 笔记\n\n[[Related note]]\n', encoding='utf-8')

    def run_sync(self, note='Note.md', apply=False, source=None, stdin=None, vault=None):
        command = [sys.executable, str(HELPER), '--source', str(source or self.source),
                   '--note', note, '--vault', str(vault or self.vault)]
        if apply:
            command.append('--apply')
        env = dict(os.environ, OBSIDIAN_VAULT='', XDG_CONFIG_HOME=str(self.root / 'config'))
        completed = subprocess.run(command, input=stdin, text=True, capture_output=True, env=env)
        return completed.returncode, json.loads(completed.stdout)

    def test_preview_creates_nothing(self):
        code, result = self.run_sync('Folder/Note.md')
        self.assertEqual((code, result['status']), (0, 'would_create'))
        self.assertEqual(list(self.vault.iterdir()), [])

    def test_apply_preserves_bytes_and_repeats_without_change(self):
        code, result = self.run_sync('Folder/笔记.md', True)
        self.assertEqual((code, result['status'], result['verified']), (0, 'created', True))
        target = self.vault / 'Folder/笔记.md'
        self.assertEqual(target.read_bytes(), self.source.read_bytes())
        stamp = target.stat().st_mtime_ns
        code, result = self.run_sync('Folder/笔记.md', True)
        self.assertEqual((code, result['status']), (0, 'unchanged'))
        self.assertEqual(target.stat().st_mtime_ns, stamp)

    def test_conflict_does_not_overwrite(self):
        target = self.vault / 'Note.md'
        target.write_text('Human-authored content', encoding='utf-8')
        for apply in [False, True]:
            code, result = self.run_sync(apply=apply)
            self.assertEqual((code, result['status']), (2, 'conflict'))
            self.assertEqual(target.read_text(), 'Human-authored content')

    def test_unsafe_paths_are_blocked(self):
        for name in ['../escape.md', '/tmp/escape.md', '.obsidian/settings.md',
                     'Folder/../escape.md', 'Folder/.hidden.md', 'note.txt', 'Folder//Note.md', 'Folder\\Note.md']:
            with self.subTest(name=name):
                code, result = self.run_sync(name, True)
                self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertEqual(list(self.vault.iterdir()), [])

    def test_symlink_directory_does_not_escape(self):
        outside = self.root / 'outside'
        outside.mkdir()
        (self.vault / 'Linked').symlink_to(outside, target_is_directory=True)
        code, result = self.run_sync('Linked/Note.md', True)
        self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertEqual(list(outside.iterdir()), [])

    def test_symlink_file_is_not_overwritten(self):
        original = self.root / 'original.md'
        original.write_text('keep', encoding='utf-8')
        (self.vault / 'Note.md').symlink_to(original)
        code, result = self.run_sync(apply=True)
        self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertEqual(original.read_text(), 'keep')

    def test_missing_vault_is_not_created(self):
        missing = self.root / 'missing'
        code, result = self.run_sync(vault=missing, apply=True)
        self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertFalse(missing.exists())

    def test_empty_and_invalid_utf8_are_blocked(self):
        for content in [b'', b'  \n', b'\xff']:
            self.source.write_bytes(content)
            code, result = self.run_sync(apply=True)
            self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertEqual(list(self.vault.iterdir()), [])

    def test_stdin(self):
        code, result = self.run_sync(source='-', stdin='# From chat\n', apply=True)
        self.assertEqual((code, result['status']), (0, 'created'))
        self.assertEqual((self.vault / 'Note.md').read_text(), '# From chat\n')

    def test_existing_directory_is_blocked(self):
        (self.vault / 'Note.md').mkdir()
        code, result = self.run_sync(apply=True)
        self.assertEqual((code, result['status']), (1, 'blocked'))

    def test_new_note_and_folders_are_private(self):
        code, result = self.run_sync('Private/Note.md', True)
        self.assertEqual((code, result['status']), (0, 'created'))
        self.assertEqual(stat.S_IMODE((self.vault / 'Private').stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.vault / 'Private/Note.md').stat().st_mode), 0o600)

    def test_broken_symlink_and_fifo_are_blocked(self):
        target = self.vault / 'Note.md'
        target.symlink_to(self.root / 'absent')
        code, result = self.run_sync(apply=True)
        self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertTrue(target.is_symlink())
        target.unlink()
        os.mkfifo(target)
        code, result = self.run_sync(apply=True)
        self.assertEqual((code, result['status']), (1, 'blocked'))
        self.assertTrue(stat.S_ISFIFO(target.stat().st_mode))

    def test_config_resolution_and_precedence(self):
        config = self.root / 'config/sync-obsidian-notes/config.json'
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({'vault': str(self.vault)}))
        custom = self.root / 'custom.json'
        custom.write_text(json.dumps({'vault': str(self.root / 'custom-vault')}))
        env = {'OBSIDIAN_VAULT': '', 'XDG_CONFIG_HOME': str(self.root / 'config')}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(sync_note.configured_vault(), self.vault)
            self.assertEqual(sync_note.configured_vault(config=custom), self.root / 'custom-vault')
            with mock.patch.dict(os.environ, {'OBSIDIAN_VAULT': str(self.root / 'env-vault')}):
                self.assertEqual(sync_note.configured_vault(config=custom), self.root / 'env-vault')
                self.assertEqual(sync_note.configured_vault(str(self.vault), custom), self.vault)

    def test_missing_and_invalid_configuration_is_blocked(self):
        config = self.root / 'config/sync-obsidian-notes/config.json'
        env = {'OBSIDIAN_VAULT': '', 'XDG_CONFIG_HOME': str(self.root / 'config')}
        with mock.patch.dict(os.environ, env):
            with self.assertRaises(ValueError):
                sync_note.configured_vault()
            self.assertFalse(config.parent.exists())
            config.parent.mkdir(parents=True)
            for text in ['{', '[]', '{}', '{"vault":123}', '{"vault":""}', '{"vault":"relative"}']:
                config.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    sync_note.configured_vault()
        self.assertEqual(list(self.vault.iterdir()), [])

    def test_cli_private_config_and_no_note_body_in_result(self):
        config = self.root / 'private.json'
        config.write_text(json.dumps({'vault': str(self.vault)}))
        before = config.read_bytes()
        command = [sys.executable, str(HELPER), '--source', str(self.source),
                   '--note', 'Note.md', '--config', str(config), '--apply']
        env = dict(os.environ, OBSIDIAN_VAULT='')
        completed = subprocess.run(command, text=True, capture_output=True, env=env)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)['status'], 'created')
        self.assertNotIn('Related note', completed.stdout)
        self.assertEqual(config.read_bytes(), before)
        self.assertEqual((self.vault / 'Note.md').read_bytes(), self.source.read_bytes())

    def test_file_appearing_during_create_is_preserved(self):
        original_open = os.open
        target = self.vault / 'Note.md'
        def racing_open(path, flags, *args, **kwargs):
            if flags & os.O_CREAT:
                target.write_text('Concurrent edit', encoding='utf-8')
            return original_open(path, flags, *args, **kwargs)
        with mock.patch.object(sync_note.os, 'open', side_effect=racing_open):
            result, code = sync_note.sync(str(self.source), 'Note.md', self.vault, True)
        self.assertEqual((code, result['status']), (2, 'conflict'))
        self.assertEqual(target.read_text(), 'Concurrent edit')

    def test_symlink_appearing_during_parent_create_is_blocked(self):
        outside = self.root / 'outside'
        outside.mkdir()
        original_mkdir = os.mkdir
        def racing_mkdir(path, *args, **kwargs):
            if path == 'Parent':
                (self.vault / 'Parent').symlink_to(outside, target_is_directory=True)
                raise FileExistsError()
            return original_mkdir(path, *args, **kwargs)
        with mock.patch.object(sync_note.os, 'mkdir', side_effect=racing_mkdir):
            with self.assertRaises(OSError):
                sync_note.sync(str(self.source), 'Parent/Note.md', self.vault, True)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
