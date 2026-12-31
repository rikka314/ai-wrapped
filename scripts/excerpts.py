"""Read a previous recap's literal ARCHIVE array without executing its HTML.

This is a separate secondary source of *excerpts*, not a chat export.
The year and Asia/Shanghai time zone are supplied by the operator's
knowledge of the earlier report. No conversation IDs can be inferred.
"""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata
from zoneinfo import ZoneInfo

ASSIGNMENT = re.compile(r'\bconst\s+ARCHIVE\s*=\s*')
STAMP = re.compile(r'\d\d-\d\d \d\d:\d\d:\d\d')


def extract(html, year):
    markers = list(ASSIGNMENT.finditer(html))
    if len(markers) != 1:
        raise ValueError('expected a single const ARCHIVE assignment')
    data, _ = json.JSONDecoder().raw_decode(html, markers[0].end())
    if not isinstance(data, list) or not data:
        raise ValueError('ARCHIVE must be a nonempty array')
    tz = ZoneInfo('Asia/Shanghai')
    occurrences = Counter()
    for i, record in enumerate(data, start=1):
        if (not isinstance(record, list) or len(record) < 3 or
                not isinstance(record[0], str) or not STAMP.fullmatch(record[0]) or
                type(record[1]) is not int or record[1] not in (0, 1) or
                not isinstance(record[2], str) or not record[2].strip()):
            raise ValueError(f'unsupported excerpt at row {i}')
        stamp, actor, text = record[:3]
        when = datetime.strptime(f'{year}-{stamp}', '%Y-%m-%d %H:%M:%S').replace(tzinfo=tz)
        role = ('assistant', 'user')[actor]
        text = text.strip()
        key = sha256(json.dumps([when.isoformat(), role, text], ensure_ascii=False).encode()).hexdigest()
        occurrences[key] += 1
        yield dict(source='chatgpt_excerpt', origin='prior_report', device='ChatGPT',
                   conversation=None, id=f'excerpt-{key}-{occurrences[key]}',
                   role=role, text=text, time=when.isoformat(), date=when.date().isoformat(),
                   precision='timestamp')


def normalize(text):
    # Keep case and internal punctuation. Ignore spacing and ellipses in snippets.
    return re.sub(r'[\s…]+', '', unicodedata.normalize('NFKC', text)).rstrip('.')


def overlap(excerpts, direct):
    """Count matching primary records, not pairs. Neither source is modified."""
    stats = Counter()
    index = [(r['role'], normalize(r['text']), int(datetime.fromisoformat(r['time']).timestamp()))
             for r in excerpts]
    for row in direct:
        if row.get('source') != 'chatgpt' or row.get('role') not in ('user', 'assistant'):
            continue
        stats['records_compared'] += 1
        text = normalize(row['text'])
        when = datetime.fromisoformat(row['time']) if row.get('time') else None
        if when and when.tzinfo is None:
            raise ValueError('expected offset-aware timestamps for comparison')
        result = None
        for role, snippet, ts in index:
            if row['role'] != role or not snippet or not text:
                continue
            if when and int(when.timestamp()) != ts:
                continue
            if row.get('date') and not when:
                if datetime.fromtimestamp(ts, ZoneInfo('Asia/Shanghai')).date().isoformat() != row['date']:
                    continue
            if text == snippet:
                result = 'equal'
                break
            if min(len(text), len(snippet)) >= 10 and (text in snippet or snippet in text):
                result = 'substring'
        if result:
            stats[('same_second_' if when else 'potential_') + result] += 1
        else:
            stats['no_match'] += 1
    return dict(stats)


def ingest(path, out, year, compare=None):
    path, out = Path(path), Path(out)
    if (out.suffix.lower() != '.jsonl' or out.resolve() == path.resolve()
            or (compare and out.resolve() == Path(compare).resolve())):
        raise ValueError('choose a separate .jsonl destination')
    rows = list(extract(path.read_text(encoding='utf-8-sig'), year))
    counts = dict(Counter(r['role'] for r in rows))
    counts.update(excerpts=len(rows), months=len({r['date'][:7] for r in rows}),
                  dates=len({r['date'] for r in rows}),
                  user_dates=len({r['date'] for r in rows if r['role'] == 'user'}))
    if compare:
        with Path(compare).open(encoding='utf-8-sig') as stream:
            counts['overlap'] = overlap(rows, (json.loads(line) for line in stream if line.strip()))
    out.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    f = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=out.parent, delete=False)
    try:
        with f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(f.name, out)
    finally:
        Path(f.name).unlink(missing_ok=True)
    return counts


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('html', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--year', required=True, type=int)
    p.add_argument('--compare', type=Path, help='read-only ChatGPT JSONL overlap check')
    args = p.parse_args()
    try:
        print(json.dumps(ingest(args.html, args.out, args.year, args.compare), sort_keys=True))
    except (OSError, ValueError) as err:
        p.error(str(err))
