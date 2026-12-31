"""Synthetic tests. Never package a user's captures with the skill."""
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from chatgpt_import import ingest, items


def node(key, parent, role='user', parts=None, when='2026-01-01T00:00:00+08:00', **kwargs):
    return {'id': key, 'parent': parent, 'message': {
        'id': 'message-' + key, 'author': {'role': role}, 'create_time': when,
        'content': {'content_type': 'multimodal_text', 'parts': parts or [key]}, **kwargs}}


class ChatGPTImportTests(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.out = self.root / 'result.jsonl'

    def read(self):
        return [json.loads(line) for line in self.out.read_text(encoding='utf-8').splitlines()]

    def put(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding='utf-8-sig')
        return path

    def test_zip_parts_filters_branches_and_roles(self):
        path = self.root / 'export.zip'
        mapping = {
            's': node('s', None, 'system'),
            'old': node('old', 's', when='2025-12-31T15:59:59Z'),
            'good': node('good', 'old', parts=['问题', {'asset_pointer': 'omitted'}],
                         when='2025-12-31T16:00:00Z'),
            'other': node('other', 'old'),
            'hidden': node('hidden', 'good', metadata={'is_visually_hidden_from_conversation': True}),
            'ctx': node('ctx', 'hidden', metadata={'is_user_system_message': True}),
            'tool': node('tool', 'ctx', 'tool'),
            'call': node('call', 'tool', 'assistant', recipient='tool'),
            'answer': node('answer', 'call', 'assistant', when=1767225600000),
            'late': node('late', 'answer', when='2026-12-31T16:00:00Z')
        }
        chat = {'conversation_id': 'one', 'title': 'test', 'mapping': mapping, 'current_node': 'late'}
        with ZipFile(path, 'w') as f:
            for x in (0, 1):
                f.writestr(f'split/conversations-{x:03}.json', json.dumps([chat]))
            f.writestr('memories.json', json.dumps({'memories': [{'content': 'sample'}]}))
            f.writestr('user.json', 'ignored')
            f.writestr('../not-extracted', 'ignored')
        stats = ingest(path, self.out, 2026)
        rows = self.read()
        self.assertEqual([r['text'] for r in rows], ['问题', 'answer', 'sample'])
        self.assertEqual(rows[0]['time'], '2026-01-01T00:00:00+08:00')
        self.assertEqual(rows[1]['time'], '2026-01-01T08:00:00+08:00')
        self.assertEqual(rows[1]['id'], 'message-answer')
        self.assertEqual(rows[2]['source'], 'chatgpt_memory')
        self.assertIsNone(rows[2]['time'])
        self.assertEqual(stats['duplicate'], 2)
        self.assertEqual(stats['chats_kept'], 1)
        self.assertEqual(stats['files'], 3)
        if os.name == 'posix':
            self.assertEqual(self.out.stat().st_mode & 0o777, 0o600)

    def test_visible_snapshots_keep_unknown_time_memory_and_repeated_turns(self):
        chat = {'id': 't1', 'messages': [
            {'role': 'user', 'text': 'one', 'time': '2026-01-10'},
            {'role': 'assistant', 'text': 'two'},
            {'role': 'user', 'text': 'OK', 'time': None},
            {'role': 'user', 'text': 'OK', 'time': None},
            {'role': 'user', 'text': 'after', 'time': '2026-12-31T13:44:00+08:00'},
            {'role': 'assistant', 'text': 'missing', 'time': 'not a timestamp'},
        ]}
        for name in ('browser-a.json', 'browser-b.json'):
            self.put(name, {'chats': [chat], 'memories': ['sample', 'sample']})
        self.put('other.json', {'chats': [{'id': 'ignored'}]})
        counts = ingest(self.root, self.out, 2026, until='2026-12-31T13:43:00+08:00')
        rows = self.read()
        self.assertEqual([r['text'] for r in rows], ['one', 'two', 'OK', 'OK', 'missing', 'sample'])
        self.assertEqual([r['precision'] for r in rows[:2]], ['day', 'unknown'])
        self.assertEqual(rows[0]['date'], '2026-01-10')
        self.assertTrue(all(r['time'] is None for r in rows))
        self.assertNotEqual(rows[2]['id'], rows[3]['id'])
        self.assertEqual(counts['bad_timestamp'], 2)
        self.assertEqual(counts['files'], 2)
        self.assertEqual(counts['memory'], 1)

    def test_legacy_file_ambiguous_and_broken_paths(self):
        path = self.put('conversations.json', [
            {'id': 'b', 'mapping': {'b': node('b', 'missing')}, 'current_node': 'b'},
            {'id': 'loop', 'mapping': {'loop': node('loop', 'loop')}, 'current_node': 'loop'},
            {'id': 'amb', 'mapping': {'a': node('a', None), 'b': node('b', None)}},
            {'id': 'good', 'mapping': {'ok': node('ok', None)}},
        ])
        stats = ingest(path, self.out, 2026)
        self.assertEqual(stats['broken_branch_skipped'], 2)
        self.assertEqual(stats['ambiguous_branch_skipped'], 1)
        self.assertEqual(stats['unique_branch_inferred'], 1)
        self.assertEqual([r['text'] for r in self.read()], ['ok'])

    def test_export_preferred_for_overlapping_captures(self):
        path = self.put('conversations.json', [
            {'id': 'same', 'mapping': {'complete': node('complete', None)}}
        ])
        browser = self.put('capture.json', {
            'chats': [
                {'id': 'same', 'messages': [{'role': 'user', 'text': 'snippet'}]},
                {'id': 'new', 'messages': [{'role': 'user', 'text': 'new'}]},
            ],
            'memories': ['sample']})
        stats = ingest(path, self.out, 2026, browser=browser)
        self.assertEqual(stats['browser_overlap_skipped'], 1)
        self.assertEqual([r['text'] for r in self.read()], ['complete', 'new', 'sample'])

    def test_stream_and_reject_truncated(self):
        arr = [{'text': 'x' * 310000}, {'text': 'y' * 300000}]
        self.assertEqual(list(items(io.StringIO(json.dumps(arr)))), arr)
        for invalid in ('', ' [', '[{},', '[{},]', '[{}{}]', '[{}]oops', '[{"bad":'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                list(items(io.StringIO(invalid)))

    def test_safety_unsupported_input_preserves_previous_output(self):
        self.out.write_text('untouched', encoding='utf-8')
        p = self.put('data.json', {'other': 'unsupported'})
        with self.assertRaises(ValueError):
            ingest(p, self.out, 2026)
        self.assertEqual(self.out.read_text(encoding='utf-8'), 'untouched')
        with self.assertRaises(ValueError):
            ingest(p, p, 2026)


if __name__ == '__main__':
    unittest.main()
