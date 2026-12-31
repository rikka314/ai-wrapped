"""Synthetic examples for the optional, aggregate-only play layer."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from play import derive

METRICS = dict(year=2024, timezone='Asia/Shanghai', until_exclusive='2024-12-30T11:27:00+08:00')


def row(seq, stamp='2024-04-03T01:55:00+08:00', text='你好', role='user',
        device='one', thread='example-thread', source='codex', day=None):
    return dict(id=str(seq), source=source, conversation=thread, role=role,
                time=stamp, device=device, text=text, date=day)


class PlayTest(unittest.TestCase):
    def test_empty_or_hidden_inputs(self):
        game = derive([row(1, role='memory'), row(2, role='system'),
                       row(3, source='chatgpt_excerpt'), row(4, text='   '),
                       row(5, stamp=None), row(6, stamp='n/a'), row(7, stamp='2024-03-03T00:00:00'),
                       row(8, stamp=METRICS['until_exclusive']), row(9, stamp='2024-12-31T16:00:00Z'),
                       dict(row(10), quarantined=True)], METRICS)
        self.assertEqual(game['totals']['messages'], 0)
        self.assertEqual(game['boxes'], [])
        self.assertIsNone(game['clock']['peak_hour'])
        self.assertIsNone(game['cross']['peak_month'])
        self.assertIsNone(game['dialogue']['shortest_phrase'])
        self.assertEqual([q['leader'] for q in game['quarters']], [None]*4)
        with self.assertRaises(ValueError):
            derive([], METRICS, 'chatgpt_excerpt')

    def test_partial_date_and_timezone(self):
        rows = [row(1, stamp='2023-12-31T16:00:00Z'), row(2, stamp='2024-03-31T21:00:00Z'),
                row(3, stamp=None, day='2024-04-01'), row(4, stamp='2024-02-29T04:59:59+08:00'),
                row(5, stamp='2024-02-29T05:00:00+08:00'), row(6, stamp=None, day='2023-05-01')]
        game = derive(rows, METRICS)
        self.assertEqual(game['totals'], dict(messages=5, dates=3, timed=4, replies=0))
        self.assertEqual(game['clock']['late_count'], 2)
        self.assertEqual(game['clock']['peak_hour'], 5)
        self.assertEqual([q['total'] for q in game['quarters']], [3, 2, 0, 0])
        self.assertEqual(len(game['clock']['hours']), 24)
        self.assertEqual(sum(game['clock']['hours']), 4)

    def test_cross_device_after_dedup(self):
        rows = [row(1, device='phone'), row(1, device='desk')]
        self.assertEqual(derive(rows, METRICS)['cross']['days'], 0)
        for seq, day in enumerate(('2024-02-29','2024-03-01','2024-03-04')):
            for device in ('private-box-A', 'private-box-B', 'private-box-C'):
                rows.append(row(f'{device}-{seq}', stamp=None, day=day, device=device))
        game = derive(rows, METRICS)
        self.assertEqual(game['cross']['days'], 3)
        self.assertEqual(game['cross']['longest_run'], 2)
        self.assertEqual(game['cross']['peak_month'], 3)
        self.assertEqual(game['cross']['months'][:4], [0, 1, 2, 0])
        self.assertNotIn('private-box', json.dumps(game))

    def test_strict_turns(self):
        values = ((0,'user'),(1,'assistant'),(2,'user'),(5,'assistant'),
                  (9,'user'),(10,'assistant'),(11,'assistant'),(12,'user'),
                  (13,'assistant'),(13,'user'),(14,'assistant'))
        rows = [row(i, f'2024-04-10T{h:02}:00:00+08:00', role=r) for i,(h,r) in enumerate(values)]
        rows.append(row(20, '2024-05-10T11:00:00+08:00'))
        game = derive(list(reversed(rows)), METRICS)
        self.assertEqual(game['dialogue']['longest_run'], 2)
        self.assertEqual(game['dialogue']['max_span_days'], 30)
        self.assertEqual(game['dialogue']['max_user_turns'], 6)
        rows.append(row(21, stamp=None, day='2024-04-10'))
        self.assertEqual(derive(rows, METRICS)['dialogue']['longest_run'], 0)

    def test_numeric_but_text_free_output(self):
        private = 'family data 782b8651'
        rows = [row(1, text=private), row(2, text=private), row(3, text='继续'),
                row(4, text='继续'), row(5, text='继续测试'), row(6, text='继续',role='assistant')]
        g = derive(rows, METRICS)
        self.assertEqual(g['dialogue']['shortest_phrase'], '继续')
        self.assertEqual(g['dialogue']['phrase_count'], 2)
        self.assertEqual(g['words']['user'][0], {'term':'继续','count':3})
        self.assertEqual(g['words']['assistant'][0]['count'], 1)
        output = json.dumps(g)
        for secret in (private, 'example-thread', 'conversation', 'user_id'):
            self.assertNotIn(secret, output)
        self.assertEqual(len({b['kind'] for b in g['boxes']}), len(g['boxes']))

    def test_chatgpt_keeps_dated_samples_separate(self):
        rows = [row(1, device='web', source='chatgpt'), row(2, device='backup', source='chatgpt'),
                row(3, stamp=None, source='chatgpt'), row(4, source='codex'),
                row(5, source='chatgpt_memory', role='memory')]
        g = derive(rows, METRICS, 'chatgpt')
        self.assertEqual(g['totals']['messages'], 2)
        self.assertEqual(g['cross']['days'], 0)
        self.assertIsNone(g['cross']['peak_month'])
        self.assertEqual(g['method']['excluded']['undated'], 1)

    def test_overlap_across_topics_but_not_inside(self):
        rows = [row(1, text='代码 代码 脚本 设计'), row(2, text='设计 设计'),
                row(3, text='https://example.com/research'), row(4, text='代码', role='assistant')]
        g = derive(rows, METRICS)
        q = g['quarters'][1]
        count = {v['name']:v for v in q['topics']}
        self.assertEqual(count['视觉与设计']['count'], 2)
        self.assertEqual(count['开发与部署']['count'], 1)
        self.assertEqual(count['研究与实验']['count'], 0)
        self.assertEqual(count['视觉与设计']['share'], 66.7)
        self.assertEqual(q['leader'], '视觉与设计')
        self.assertEqual(q['total'], 3)

    def test_quarter_tie_and_lossless_word_counts(self):
        g = derive([row(1, text='论文 代码'), row(2, text='帮我 帮我 帮我')], METRICS)
        self.assertIn('研究与实验', g['quarters'][1]['leader'])
        self.assertIn('开发与部署', g['quarters'][1]['leader'])
        self.assertEqual(g['clock']['peak_count'], 2)
        self.assertTrue(all(w['count'] == 1 for w in g['words']['user']))


if __name__ == '__main__':
    unittest.main()
