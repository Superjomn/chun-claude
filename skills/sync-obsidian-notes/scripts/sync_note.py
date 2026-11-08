#!/usr/bin/env python3
"""Preview or create a Markdown note without overwriting an existing note."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def configured_vault(explicit=None, config=None):
    """Resolve a destination without inspecting the vault or creating config."""
    value = explicit or os.environ.get('OBSIDIAN_VAULT')
    if not value:
        path = Path(config).expanduser() if config else (
            Path(os.environ.get('XDG_CONFIG_HOME') or '~/.config').expanduser()
            / 'sync-obsidian-notes' / 'config.json')
        try:
            settings = json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError as exc:
            raise ValueError('No vault configured. Pass --vault, set OBSIDIAN_VAULT, '
                             'or create a private sync-obsidian-notes/config.json.') from exc
        if not isinstance(settings, dict):
            raise ValueError('The private configuration must be a JSON object.')
        value = settings.get('vault')
    if not isinstance(value, str) or not value.strip():
        raise ValueError('The vault must be a nonempty path string.')
    vault = Path(value).expanduser()
    if not vault.is_absolute():
        raise ValueError('The vault path must be absolute (or begin with ~/).')
    return vault


def digest(data):
    return hashlib.sha256(data).hexdigest()


def note_parts(name):
    relative = Path(name)
    if relative.is_absolute() or not name or '\\' in name:
        raise ValueError('--note must be a vault-relative path with forward slashes.')
    if any(part in ('', '.', '..') or part.startswith('.') for part in name.split('/')):
        raise ValueError('Traversal, hidden paths, and empty path components are not allowed.')
    if any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('Control characters are not allowed in note paths.')
    if relative.suffix.lower() != '.md':
        raise ValueError('The destination must be a .md file.')
    return relative.parts


def read_note(parent_fd, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('The destination is not a regular file.')
        return stream.read()


def sync(source, name, vault, apply=False):
    parts = note_parts(name)
    vault = Path(vault).expanduser().resolve(strict=True)
    if not vault.is_dir():
        raise ValueError('The vault is not a directory.')
    data = sys.stdin.buffer.read() if source == '-' else Path(source).expanduser().read_bytes()
    data.decode('utf-8')
    if not data.strip():
        raise ValueError('Refusing to create an empty note.')
    destination = vault.joinpath(*parts)
    result = {'note': name, 'path': str(destination), 'sha256': digest(data), 'bytes': len(data)}
    # Pin each directory and refuse symlinks instead of re-resolving path strings.
    parent_fd = os.open(str(vault), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        # Check enumeration permission without collecting unrelated note names.
        with os.scandir(parent_fd):
            pass
        for part in parts[:-1]:
            try:
                child_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                   dir_fd=parent_fd)
            except FileNotFoundError:
                if not apply:
                    return dict(result, status='would_create'), 0
                try:
                    os.mkdir(part, mode=0o700, dir_fd=parent_fd)
                except FileExistsError:
                    pass
                child_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                   dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        try:
            existing = read_note(parent_fd, parts[-1])
        except FileNotFoundError:
            existing = None
        if existing is not None:
            if existing == data:
                return dict(result, status='unchanged'), 0
            return dict(result, status='conflict', existing_sha256=digest(existing),
                        error='The destination differs. Nothing was overwritten.'), 2
        if not apply:
            return dict(result, status='would_create'), 0
        try:
            fd = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=parent_fd)
        except FileExistsError:
            return dict(result, status='conflict', error='The destination appeared during '
                        'the operation. Nothing was overwritten.'), 2
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if read_note(parent_fd, parts[-1]) != data:
                raise OSError('Read-back verification failed.')
        except Exception as exc:
            # Preserve partial files rather than risking deletion of concurrent edits.
            raise OSError('The new file may be incomplete. Inspect {} before retrying: {}'
                          .format(destination, exc)) from exc
        return dict(result, status='created', verified=True), 0
    finally:
        os.close(parent_fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, help='UTF-8 Markdown source file, or - for stdin')
    parser.add_argument('--note', required=True, help='Vault-relative .md destination')
    parser.add_argument('--vault', help='Existing vault directory; overrides environment and config')
    parser.add_argument('--config', help='Private JSON config path; used when --vault and OBSIDIAN_VAULT are unset')
    parser.add_argument('--apply', action='store_true', help='Create the note; otherwise preview only')
    args = parser.parse_args()
    try:
        result, code = sync(args.source, args.note, configured_vault(args.vault, args.config), args.apply)
    except (OSError, ValueError, UnicodeError) as exc:
        result, code = {'status': 'blocked', 'error': str(exc)}, 1
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == '__main__':
    sys.exit(main())
