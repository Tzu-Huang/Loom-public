"""Render the projects index from PROJECT.md metadata (Python standard library)."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
import tempfile
import os
from urllib.parse import quote

STATUSES = {'規劃中', '進行中', '暫停', '已結束', '待確認'}
HEADINGS = ['目標', '現況', '下一步', '關鍵決策', '來源與工作入口', 'Linear 票紀錄']
HEADER = '| 專案 | 狀態 | 摘要 | 最後更新 |'


def metadata(text):
    """Read the deliberately restricted single-line scalar frontmatter format."""
    lines = text.splitlines()
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        raise ValueError('Missing frontmatter')
    end = lines.index('---', 1)
    result = {}
    for line in lines[1:end]:
        if not line.strip() or line.startswith('#'):
            continue
        match = re.fullmatch(r'([a-z_][a-z0-9_]*):\s*(.*)', line)
        if not match or match[1] in result:
            raise ValueError('Invalid or duplicate metadata key: ' + line)
        key, value = match.groups()
        if value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'"):
            if not value.endswith("'"):
                raise ValueError('Unclosed quoted value')
            value = value[1:-1].replace("''", "'")
        elif value.startswith(('|', '>', '[', '{', '&', '*', '!')) or ' #' in value or ': ' in value:
            raise ValueError('Use a quoted single-line scalar: ' + key)
        if not isinstance(value, str) or not value or any(c in value for c in '\r\n'):
            raise ValueError('Expected nonempty single-line value: ' + key)
        result[key] = value
    return result


def valid_date(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError('Expected YYYY-MM-DD: ' + value)
    return value


def cell(value):
    return value.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\\', '&#92;').replace('[', '&#91;').replace(']', '&#93;').replace('`', '&#96;')


def render(root, reviewed):
    folder = root / 'projects'
    index = folder / 'INDEX.md'
    if not index.resolve().is_relative_to(root.resolve()):
        raise ValueError('Index path escapes Loom')
    original = index.read_text(encoding='utf-8-sig')
    index_meta = metadata(original)
    valid_date(index_meta['last_reviewed'])
    paths = sorted(folder.glob('*/PROJECT.md'), key=lambda p: p.parent.name.casefold())
    if not paths:
        raise ValueError('No PROJECT.md files; refusing to clear the index')
    rows = [HEADER, '| --- | --- | --- | --- |']
    for path in paths:
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Project path escapes Loom: ' + str(path))
        text = path.read_text(encoding='utf-8-sig')
        try:
            m = metadata(text)
            for key in ['l0', 'description', 'source_root', 'status', 'last_updated']:
                if key not in m:
                    raise ValueError('Missing field: ' + key)
            if len(m['l0']) > 15 or m['status'] not in STATUSES:
                raise ValueError('Invalid l0 length or status')
            valid_date(m['last_updated'])
            if re.findall(r'^## (.+)$', text, re.M) != HEADINGS:
                raise ValueError('Missing or unordered project sections')
        except (ValueError, KeyError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        name = path.parent.name
        rows.append(f'| [{cell(name)}]({quote(name, safe="")}/PROJECT.md) | {m["status"]} | {cell(m["description"])} | {m["last_updated"]} |')
    table = '\n'.join(rows) + '\n'
    # Own exactly one table; preserve all surrounding human-written content.
    pattern = re.compile(r'^' + re.escape(HEADER) + r'\n(?:\|[^\n]*\n)+', re.M)
    matches = list(pattern.finditer(original))
    if len(matches) != 1:
        raise ValueError('Expected exactly one projects table; index was not changed')
    match = matches[0]
    updated = original[:match.start()] + table + original[match.end():]
    if updated != original:
        updated, count = re.subn(r'^last_reviewed:.*$', 'last_reviewed: ' + reviewed, updated, count=1, flags=re.M)
        if count != 1:
            raise ValueError('Missing index last_reviewed')
    return index, original, updated


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--date', default=date.today().isoformat(), help='Index review date; defaults to local date')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='Read-only; exit 1 if index is stale')
    mode.add_argument('--write', action='store_true', help='Synchronize the index table')
    args = parser.parse_args(argv)
    try:
        valid_date(args.date)
        path, original, updated = render(args.root, args.date)
        if original == updated:
            print('OK: index is synchronized')
            return 0
        if args.check:
            print('STALE: run with --write to synchronize the index')
            return 1
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=path.parent, delete=False) as output:
                temp = Path(output.name)
                output.write(updated)
            os.replace(temp, path)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        print('Updated: ' + str(path))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
