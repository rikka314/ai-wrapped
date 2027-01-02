"""Import private ChatGPT JSON, a folder, or an official export ZIP.

Browser snapshots are {chats:[{id,title,messages:[{role,time,text}]}],
memories:["..."]}. Use an ISO time with offset, a reliable YYYY-MM-DD, or
null. A day-only record has date but no time. Memories are context snapshots,
not dated chat events. The command prints counts only; input stays untouched.
"""

import argparse
import collections
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import datetime, date, timezone
from zipfile import ZipFile, BadZipFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CHAT_FILE = re.compile(r'(?:conversations?|chatgpt[-_]export)(?:[-_ ]?\d+)?\.json', re.I)
MEM_FILE = re.compile(r'(?:(?:user|saved|chatgpt)[-_ ])?(?:memories|memory(?:[-_]summary)?)(?:[-_ ]?\d+)?\.json', re.I)
CAPTURE_FILE = re.compile(r'browser(?:[-_][a-zA-Z0-9_-]+)?\.json', re.I)
MEM_KEYS = ('memories', 'saved_memories', 'memory', 'memory_summary', 'user_memories')


def recognized(name):
    return any(r.fullmatch(name) for r in (CHAT_FILE, MEM_FILE, CAPTURE_FILE))


def streams(path):
    """Read just relevant JSON members, never extracting paths or following links."""
    if path.is_dir():
        candidates = sorted((f for f in path.rglob('*.json') if recognized(f.name)
                             and f.is_file() and not f.is_symlink()),
                            key=lambda f: (bool(CAPTURE_FILE.fullmatch(f.name)), str(f)))
        for f in candidates:
            with f.open(encoding='utf-8-sig') as stream:
                yield f.name, stream
    elif path.suffix.lower() == '.zip':
        with ZipFile(path) as archive:
            for info in sorted(archive.infolist(),
                               key=lambda x: bool(CAPTURE_FILE.fullmatch(Path(x.filename).name))):
                name = Path(info.filename).name
                if info.is_dir() or not recognized(name):
                    continue
                with archive.open(info) as raw, io.TextIOWrapper(raw, encoding='utf-8-sig') as stream:
                    yield name, stream
    elif path.suffix.lower() == '.json':
        with path.open(encoding='utf-8-sig') as stream:
            yield path.name, stream
    else:
        raise ValueError('expected a JSON file, export directory or ZIP')


def items(stream):
    """Stream a top-level array in bounded chunks, one conversation at a time."""
    decoder = json.JSONDecoder()
    buf = ''
    pos = 0

    def available():
        nonlocal buf, pos
        while True:
            while pos < len(buf) and buf[pos].isspace():
                pos += 1
            if pos < len(buf):
                return True
            pos, buf = 0, stream.read(131072)
            if not buf:
                return False

    if not available():
        raise ValueError('empty JSON file')
    if buf[pos] != '[':
        yield json.loads(buf[pos:] + stream.read())
        return
    pos += 1
    first = True
    while available():
        if buf[pos] == ']':
            pos += 1
            if available():
                raise ValueError('unexpected data after array')
            return
        if not first:
            if buf[pos] != ',':
                raise ValueError('missing comma in array')
            pos += 1
            if not available():
                break
        first = False
        # An incomplete large chat may span multiple chunks. Grow geometrically.
        while True:
            try:
                value, pos = decoder.raw_decode(buf, pos)
                break
            except json.JSONDecodeError:
                extra = stream.read(max(131072, len(buf) - pos))
                if not extra:
                    raise
                buf, pos = buf[pos:] + extra, 0
        yield value
    raise ValueError('incomplete JSON array')


def timestamp(raw, tz):
    """Return (aware instant or None, reliable date or None). Never invent midnight."""
    if raw is None or raw == '':
        return None, None
    if isinstance(raw, str):
        raw = raw.strip()
        if re.fullmatch(r'\d{4}-\d\d-\d\d', raw):
            return None, date.fromisoformat(raw)
        if re.fullmatch(r'-?\d+(?:\.\d+)?', raw):
            raw = float(raw)
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        t = datetime.fromtimestamp(raw / 1000 if abs(raw) >= 1e11 else raw, timezone.utc)
    else:
        t = datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
        if t.tzinfo is None:
            t = t.replace(tzinfo=tz)
    t = t.astimezone(tz)
    return t, t.date()


def digest(*parts):
    payload = json.dumps(parts, ensure_ascii=False, separators=(',', ':')).encode()
    return hashlib.sha256(payload).hexdigest()[:32]


def visible_branch(chat, stats):
    """Follow current_node backwards so alternatives and edits are not counted twice."""
    nodes = chat.get('mapping')
    if not isinstance(nodes, dict) or not nodes:
        stats['empty_mapping'] += 1
        return
    node = chat.get('current_node')
    if node not in nodes:
        # Legacy exports may contain one simple chain. Do not guess among alternatives.
        parents = {v.get('parent') for v in nodes.values() if isinstance(v, dict)}
        tips = [key for key in nodes if key not in parents]
        if len(tips) != 1:
            stats['ambiguous_branch_skipped'] += 1
            return
        node = tips[0]
        stats['unique_branch_inferred'] += 1
    branch = []
    seen = set()
    while node is not None:
        if node in seen or not isinstance(nodes.get(node), dict):
            stats['broken_branch_skipped'] += 1
            return
        seen.add(node)
        entry = nodes[node]
        msg = entry.get('message')
        if isinstance(msg, dict):
            branch.append((node, msg))
        node = entry.get('parent')
    yield from reversed(branch)


def visible_text(msg):
    meta = msg.get('metadata') or {}
    if (meta.get('is_visually_hidden_from_conversation') or
            meta.get('is_user_system_message') or msg.get('recipient') not in (None, 'all') or
            msg.get('channel') in ('analysis', 'commentary', 'tool')):
        return ''
    content = msg.get('content') or {}
    if not isinstance(content, dict) or content.get('content_type') not in (None, 'text', 'multimodal_text'):
        return ''
    parts = content.get('parts') or []
    if not isinstance(parts, list):
        return ''
    return '\n'.join(x for x in parts if isinstance(x, str)).strip()


def entries(value, memory_file=False):
    """Emit tagged (kind, origin, object) values from known containers only."""
    if memory_file:
        if isinstance(value, dict) and any(k in value for k in MEM_KEYS):
            for k in MEM_KEYS:
                if k in value:
                    for item in value[k] if isinstance(value[k], list) else [value[k]]:
                        yield 'memory', 'export', item
        else:
            yield 'memory', 'export', value
    elif isinstance(value, dict):
        if 'mapping' in value:
            yield 'chat', 'export', value
        elif 'messages' in value:
            yield 'chat', 'browser', value
        else:
            for c in value.get('conversations', []):
                yield 'chat', 'export', c
            for c in value.get('chats', []):
                yield 'chat', 'browser', c
            for key in MEM_KEYS:
                if key in value:
                    for item in value[key] if isinstance(value[key], list) else [value[key]]:
                        yield 'memory', ('export' if 'conversations' in value else 'browser'), item


def chat_rows(obj, origin, device, year, tz, until, stats):
    if not isinstance(obj, dict):
        stats['invalid_chat'] += 1
        return
    cid = obj.get('conversation_id') or obj.get('id')
    if not cid:
        stats['missing_conversation_id'] += 1
        cid = 'anonymous-' + digest(obj)
    cid = str(cid)
    title = obj.get('title') if isinstance(obj.get('title'), str) else ''
    export = origin == 'export'
    messages = visible_branch(obj, stats) if export else ((None, m) for m in obj.get('messages', []))
    seen = collections.Counter()
    position = 0
    for node, m in messages:
        if not isinstance(m, dict):
            stats['invalid_message'] += 1
            continue
        role = (m.get('author') or {}).get('role') if export else m.get('role')
        if role not in ('user', 'assistant'):
            stats['non_chat_role'] += 1
            continue
        text = visible_text(m) if export else m.get('text')
        if not isinstance(text, str) or not text.strip():
            stats['hidden_or_nontext'] += 1
            continue
        position += 1
        text = text.strip()
        raw = m.get('create_time') if export else m.get('time') or m.get('date')
        try:
            dt, day = timestamp(raw, tz)
        except (ValueError, TypeError, OverflowError, OSError):
            stats['bad_timestamp'] += 1
            dt, day = None, None
        if (day and day.year != year) or (until and (
                (dt and dt >= until) or (not dt and day and (day > until.date() or (day == until.date() and until.time() == datetime.min.time()))))):
            stats['outside_period'] += 1
            continue
        mid = m.get('id') or node
        if not mid:
            # Keep repeated "OK" in separate turns, and make a re-import idempotent.
            base = digest(cid, role, text, str(dt or day))
            seen[base] += 1
            mid = f'capture-{base}-{seen[base]}'
        row = dict(source='chatgpt', device=device, origin=origin, conversation=cid,
                   id=str(mid), title=title, role=role, text=text, visible_index=position,
                   time=dt.isoformat() if dt else None,
                   precision='timestamp' if dt else 'day' if day else 'unknown')
        if day:
            row['date'] = day.isoformat()
        yield row


def memory_row(m, origin, device):
    if isinstance(m, dict):
        m = next((m.get(k) for k in ('text', 'memory', 'content', 'summary', 'value')
                  if isinstance(m.get(k), str)), None)
    if isinstance(m, str) and m.strip():
        return dict(source='chatgpt_memory', device=device, origin=origin, conversation='memory',
                    id='memory-' + digest(m.strip()), role='memory', text=m.strip(), time=None,
                    precision='unknown')


def ingest(path, out, year, device='ChatGPT', zone='Asia/Shanghai', until=None, browser=None):
    path, out = Path(path), Path(out)
    tz = ZoneInfo(zone)
    if until is not None:
        until, _ = timestamp(until, tz)
        if not until:
            raise ValueError('provide a time as well as a date for --until')
    if out.suffix.lower() != '.jsonl' or path.resolve() == out.resolve():
        raise ValueError('choose a separate .jsonl output file')
    stats = collections.Counter()
    seen = set()
    chats = set()
    exports = set()

    def inputs():
        yield from streams(path)
        if browser:
            yield from streams(Path(browser))

    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(dir=out.parent, mode='w', encoding='utf-8', delete=False)
    try:
        with tmp:
            for name, stream in inputs():
                stats['files'] += 1
                for item in items(stream):
                    for kind, origin, obj in entries(item, bool(MEM_FILE.fullmatch(name))):
                        if kind == 'memory':
                            memory = memory_row(obj, origin, device)
                            if not memory:
                                stats['unreadable_memory'] += 1
                                continue
                            rows = (memory,)
                        else:
                            stats['chats_scanned'] += 1
                            rows = chat_rows(obj, origin, device, year, tz, until, stats)
                        for r in rows:
                            if r['role'] != 'memory' and r['origin'] == 'browser' and r['conversation'] in exports:
                                # Browser snippets lack canonical IDs. Prefer the export for entire
                                # overlapping conversations, even when the snippet text is shorter.
                                stats['browser_overlap_skipped'] += 1
                                continue
                            if r['origin'] == 'export' and r['role'] != 'memory':
                                exports.add(r['conversation'])
                            key = (r['source'], r['conversation'], r['id'])
                            if key in seen:
                                stats['duplicate'] += 1
                                continue
                            seen.add(key)
                            if r['role'] != 'memory':
                                chats.add(r['conversation'])
                                stats[r['precision']] += 1
                            stats[r['role']] += 1
                            tmp.write(json.dumps(r, ensure_ascii=False) + '\n')
        if not seen:
            raise ValueError('no usable rows, output unchanged. Counters: ' + json.dumps(stats))
        os.replace(tmp.name, out)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    stats['chats_kept'] = len(chats)
    return dict(stats)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--year', type=int, required=True)
    p.add_argument('--device', default='ChatGPT')
    p.add_argument('--browser', type=Path,
                   help='additional captures. Export takes precedence for overlapping conversation IDs; '
                        'refresh the export if more turns have since been added.')
    p.add_argument('--zone', '--tz', default='Asia/Shanghai', help='IANA time zone, default Asia/Shanghai')
    p.add_argument('--until', help='exclusive ISO timestamp, e.g. 2026-12-31T12:00:00+08:00')
    args = p.parse_args()
    try:
        counts = ingest(args.path, args.out, args.year, args.device, args.zone, args.until, args.browser)
    except (ValueError, OSError, BadZipFile, ZoneInfoNotFoundError, RuntimeError) as err:
        p.error(str(err))
    print(json.dumps(counts, sort_keys=True))


if __name__ == '__main__':
    main()
