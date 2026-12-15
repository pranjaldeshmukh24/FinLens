"""Verify/restore original financial reports from a local corpus, without downloading."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import sys


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def safe_path(root, relative):
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or rel.parts[:2] != ('data', 'raw'):
        raise ValueError(f'Invalid source path: {relative}')
    p = (root / rel).resolve()
    if not p.is_relative_to((root / 'data/raw').resolve()):
        raise ValueError(f'Source outside corpus: {relative}')
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-root', type=Path, help='Existing project root containing the exact data/raw corpus')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with (root / 'docs/runtime-source-manifest.csv').open(newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 75 or len({r['source_path'] for r in rows}) != 75:
        raise ValueError('Expected 75 unique source documents.')
    with (root / 'docs/runtime-source-catalog.csv').open(newline='', encoding='utf-8-sig') as f:
        catalog = list(csv.DictReader(f))
    if {(r['source_path'], r['sha256']) for r in rows} != {(r['source_path'], r['sha256']) for r in catalog}:
        raise ValueError('Source catalog does not match the exact runtime manifest.')
    ok = 0
    for r in rows:
        rel, expected = r['source_path'], r['sha256']
        if not re.fullmatch(r'[0-9a-f]{64}', expected):
            raise ValueError(f'Invalid digest: {rel}')
        dest = safe_path(root, rel)
        if not dest.exists() and args.from_root:
            src = safe_path(args.from_root.resolve(), rel)
            if src.is_file() and digest(src) == expected:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as out, src.open('rb') as inp:
                    shutil.copyfileobj(inp, out)
        if dest.is_file() and digest(dest) == expected:
            ok += 1
        else:
            print(f'MISSING OR HASH MISMATCH: {rel}')
    print(f'Exact source documents verified: {ok}/{len(rows)}')
    return 0 if ok == len(rows) else 1


if __name__ == '__main__':
    sys.exit(main())
