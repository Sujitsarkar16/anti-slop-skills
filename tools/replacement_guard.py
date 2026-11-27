#!/usr/bin/env python3
"""Read-only verification of explicit old-file -> new-file refactor ledgers.

This tool intentionally DOES NOT delete code, infer dynamic references, or
pretend that source-text scanning proves a complete runtime migration.

Usage:
  python tools/replacement_guard.py --repo PATH --ledger ledger.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable

DEFAULT_EXTENSIONS = {
    '.py', '.rs', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs',
    '.json', '.toml', '.yaml', '.yml', '.mdx', '.sh', '.html',
}
IGNORED_DIRS = {
    '.git', '.venv', 'venv', 'node_modules', 'dist', 'build',
    'target', 'coverage', '.next', '.turbo', '__pycache__',
}
MAX_BYTES = 2_000_000  # Avoid huge files and binary artifacts.


def resolved_member(repo: Path, raw: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('path must be a nonempty relative string')
    candidate = Path(raw)
    if candidate.is_absolute():
        raise ValueError(f'absolute path prohibited: {raw}')
    target = (repo / candidate).resolve()
    if not target.is_relative_to(repo):
        raise ValueError(f'path escapes repo: {raw}')
    return target


def source_files(repo: Path, extensions: set[str]) -> Iterable[Path]:
    """Yield files from git inventory where available; otherwise walk the tree."""
    try:
        result = subprocess.run(
            ['git', '-C', str(repo), 'ls-files', '--cached', '--others',
             '--exclude-standard', '-z'],
            check=True, capture_output=True, timeout=20,
        )
        names = [n for n in result.stdout.decode('utf-8', 'replace').split('\0') if n]
        paths = [repo / name for name in names]
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        paths = []
        for current, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
            paths.extend(Path(current) / filename for filename in files)
    seen = set()
    for path in paths:
        if path in seen or path.suffix.lower() not in extensions:
            continue
        seen.add(path)
        if any(part in IGNORED_DIRS for part in path.relative_to(repo).parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        if path.stat().st_size > MAX_BYTES:
            continue
        yield path


def inspect(repo: Path, ledger_file: Path) -> tuple[list[str], list[str]]:
    ledger = json.loads(ledger_file.read_text(encoding='utf-8'))
    replacements = ledger.get('replacements')
    if not isinstance(replacements, list):
        raise ValueError('ledger must contain a list named "replacements"')
    errors: list[str] = []
    warnings: list[str] = []

    for index, item in enumerate(replacements, 1):
        label = f'replacements[{index}]'
        if not isinstance(item, dict):
            errors.append(f'{label}: entry must be an object')
            continue
        action = item.get('action')
        if action not in ('replace', 'retire', 'edit-in-place'):
            errors.append(f'{label}: invalid action {action!r}')
            continue
        if action == 'edit-in-place':
            try:
                path = resolved_member(repo, item.get('path'))
                if not path.is_file():
                    errors.append(f'{label}: edited file missing: {item.get("path")}')
            except (ValueError, TypeError) as ex:
                errors.append(f'{label}: {ex}')
            continue
        try:
            old = resolved_member(repo, item.get('old'))
            new = resolved_member(repo, item.get('new')) if action == 'replace' else None
            if new is not None and new == old:
                errors.append(f'{label}: in-place change must use action edit-in-place')
        except (ValueError, TypeError) as ex:
            errors.append(f'{label}: {ex}')
            continue

        if old.exists():
            errors.append(f'{label}: superseded file still exists: {item["old"]}')
        if new is not None and not new.is_file():
            errors.append(f'{label}: replacement file missing: {item["new"]}')

        markers = item.get('reference_markers', [])
        if not isinstance(markers, list) or not all(
            isinstance(m, str) and m.strip() for m in markers
        ):
            errors.append(f'{label}: reference_markers must be a list of nonempty strings')
            continue
        if not markers:
            warnings.append(f'{label}: no reference markers supplied; dynamic references remain unverified')
            continue

        ext_values = item.get('scan_extensions', sorted(DEFAULT_EXTENSIONS))
        if not isinstance(ext_values, list) or not all(isinstance(e, str) and e.startswith('.') for e in ext_values):
            errors.append(f'{label}: scan_extensions must be list of .ext strings')
            continue
        extensions = set(ext_values)
        occurrences = 0
        for path in source_files(repo, extensions):
            if path.resolve() == ledger_file.resolve():
                continue
            try:
                lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
            except OSError:
                continue
            for line_no, line in enumerate(lines, 1):
                for marker in markers:
                    if marker in line:
                        occurrences += 1
                        errors.append(
                            f'{label}: stale marker {marker!r} in {path.relative_to(repo)}:{line_no}'
                        )
                        if occurrences >= 30:
                            warnings.append(f'{label}: capped stale-marker output at 30 occurrences')
                            break
                if occurrences >= 30:
                    break
            if occurrences >= 30:
                break
        if not occurrences:
            warnings.append(
                f'{label}: literal markers absent; still verify dynamic imports, deployed clients and registrations'
            )
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True, help='target repository root')
    parser.add_argument('--ledger', type=Path, required=True, help='JSON replacement ledger')
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    if not repo.is_dir():
        print(f'ERROR: repository not found: {repo}', file=sys.stderr)
        return 2
    try:
        errors, warnings = inspect(repo, args.ledger.resolve())
    except (OSError, ValueError, json.JSONDecodeError) as ex:
        print(f'ERROR: invalid ledger: {ex}', file=sys.stderr)
        return 2
    for message in errors:
        print(f'ERROR: {message}')
    for message in warnings:
        print(f'NOTE: {message}')
    print(f'Replacement guard: {len(errors)} error(s), {len(warnings)} note(s). Read-only.')
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
