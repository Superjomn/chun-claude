#!/usr/bin/env python3
"""Validate and update this collection's pi registration without touching other entries."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile


def owned_entry(entry, repo_skills):
    if entry == repo_skills:
        return True
    if not isinstance(entry, str):
        return False
    # Known historical checkout and Claude plugin-cache layouts, not substring matches.
    normalized = entry.rstrip('/')
    return bool(re.fullmatch(r'(?:/|~/).*/chun-claude/skills', normalized)
                or re.fullmatch(r'(?:/|~/).*?/\.claude/plugins/cache/chun-claude/chun-claude/[^/]+/skills', normalized))


def update(path, repo, check=False):
    settings = json.loads(path.read_text())
    if not isinstance(settings, dict):
        raise ValueError('settings must be a JSON object')
    entries = settings.get('skills', [])
    if not isinstance(entries, list) or not all(isinstance(s, str) for s in entries):
        raise ValueError('skills must be an array of strings')
    if check:
        return
    repo_skills = str(repo / 'skills')
    kept = [entry for entry in entries if not owned_entry(entry, repo_skills)]
    kept.append(repo_skills)
    if kept == entries:
        print(f'pi: already up to date ({repo_skills})')
        return
    settings['skills'] = kept
    shutil.copyfile(path, str(path) + '.before-chun-claude.bak')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(settings, handle, indent=2)
            handle.write('\n')
        shutil.copymode(path, temporary)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f'pi: updated {path} -> {repo_skills}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('repo', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        update(args.path, args.repo, args.check)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'pi: {exc}; registration not updated\n')
