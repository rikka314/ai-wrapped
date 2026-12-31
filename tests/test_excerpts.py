"""Tests for the independent, secondary recap format."""
from pathlib import Path
import tempfile
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from excerpts import extract, ingest, overlap


class ExcerptsTests(unittest.TestCase):
    HTML = ('<script>const ARCHIVE = [["01-01 00:00:01",1,"An example …","x",5],'
            '["02-04 11:23:45",0,"second excerpt"]];throw Error();</script>')

    def test_data_only(self):
        rows = list(extract(self.HTML, 2026))
        self.assertEqual([r['role'] for r in rows], ['user', 'assistant'])
        self.assertTrue(all(r['conversation'] is None for r in rows))
        self.assertTrue(all(r['source'] == 'chatgpt_excerpt' for r in rows))
        self.assertEqual(rows[0]['time'], '2026-01-01T00:00:01+08:00')
        self.assertEqual(rows, list(extract(self.HTML, 2026)))

    def test_invalid_data_and_expression(self):
        for bad in ['fn()', '[]', '[["01-01 00:00:01",true,"test"]]',
                    '[["02-29 00:00:01",1,"test"]]', '[1]', '[[]]; const ARCHIVE=[]']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                list(extract('const ARCHIVE=' + bad, 2026))

    def test_compare_is_read_only_and_reports_counts(self):
        with tempfile.TemporaryDirectory() as d:
            source, direct, out = (Path(d) / x for x in ['prior.html', 'direct.jsonl', 'excerpts.jsonl'])
            source.write_text(self.HTML, encoding='utf-8')
            records = [
                dict(source='chatgpt', role='user', time='2025-12-31T16:00:01.345+00:00', text='An example'),
                dict(source='chatgpt', role='assistant', time=None, text='second excerpt plus more'),
                dict(source='chatgpt_memory', role='memory', time=None, text='memory')]
            payload = '\n'.join(json.dumps(r) for r in records)
            direct.write_text(payload, encoding='utf-8')
            stats = ingest(source, out, 2026, direct)
            self.assertEqual(stats['user_dates'], 1)
            self.assertEqual(stats['dates'], 2)
            self.assertEqual(stats['overlap'], {'same_second_equal': 1, 'potential_substring': 1,
                                                'records_compared': 2})
            self.assertEqual(direct.read_text(encoding='utf-8'), payload)
            self.assertEqual(len(out.read_text(encoding='utf-8').splitlines()), 2)
            with self.assertRaises(ValueError):
                ingest(source, direct, 2026, direct)
