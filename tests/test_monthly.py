"""Private evidence never leaves the controller. These are artificial examples."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import analyze, build, design


class MonthlyTest(unittest.TestCase):
    def fixtures(self,rows,year=2026):
        with TemporaryDirectory() as folder:
            sample=Path(folder)/'sample.jsonl'
            with sample.open('w',encoding='utf8') as f:
                for n,(source,stamp,role) in enumerate(rows):
                    event=dict(source=source,device='desk',conversation=f'thread-{n}',id=str(n),
                               text='Only a fixture',role=role,origin='browser')
                    event['time' if 'T' in (stamp or '') else 'date']=stamp
                    f.write(json.dumps(event)+'\n')
            return analyze.analyze([sample],year,'Asia/Shanghai',f'{year+1}-01-01T00:00:00+08:00')[0]['sources']

    def test_full_february_requires_leap_day_and_wins_over_a_partial_month(self):
        for year,days,full in [(2026,28,True),(2024,28,False),(2024,29,True)]:
            rows=[(source,f'{year}-{m:02}-{n:02}','user')
                  for source in ('codex','chatgpt')
                  for m,end in [(1,30),(2,days)] for n in range(1,end+1)]
            page=build.monthly_page(self.fixtures(rows,year),'codex',design.bundled())
            self.assertIn('data-full="2"' if full else 'data-full=""',page)
            self.assertEqual(page.count('max="12" value="'+('2' if full else '1')+'"'),2)

    def test_monthly_source_pair_uses_local_calendar_only(self):
        sources=self.fixtures([
            ('codex','2026-01-31T16:05:00Z','user'),('codex','2026-02-01','user'),
            ('codex','2026-02-02','assistant'),('codex',None,'user'),
            ('chatgpt','2026-02-01','user'),('chatgpt','2026-02-02','user'),
            ('chatgpt','2026-02-01','user'),('chatgpt',None,'user'),
            ('chatgpt_memory',None,'memory'),('chatgpt_excerpt','2026-02-01','user')])
        for first in ('chatgpt','codex'):
            parts=design.bundled()
            parts['monthly.html']='<!-- paper -->'+parts['monthly.html']
            text=build.monthly_page(sources,first,parts)
            self.assertEqual(text.count('<!-- paper -->'),2)
            self.assertIn(f'ledger current" id="ledger-{first}"',text)
            self.assertIn('ChatGPT 选读',text)
            self.assertEqual(text.count('type="range"'),2)
            self.assertIn('data-count="2"',text)
            self.assertIn('data-count="3"',text)
            self.assertIn('data-overlap="0,1,0,0,0,0,0,0,0,0,0,0"',text)
            self.assertNotIn('Only a fixture',text)
            self.assertNotIn('thread-',text)

    def test_undated_source_does_not_create_a_tab(self):
        sources=self.fixtures([('codex','2026-01-04','user'),('chatgpt',None,'user'),
                               ('chatgpt','2026-01-04','assistant')])
        page=build.monthly_page(sources,'codex',design.bundled())
        self.assertNotIn('ChatGPT',page)
        self.assertNotIn('sourceTabs',page)
        self.assertNotIn('overlap',page)
        self.assertEqual(page.count('type="range"'),1)
        sources['codex']['months'][6]+=1
        with self.assertRaisesRegex(ValueError,'Monthly counts'):
            build.monthly_page(sources,'codex',design.bundled())

    def test_no_false_overlap_in_adjacent_dates(self):
        sources=self.fixtures([('codex','2026-05-04T15:59:59Z','user'),
                               ('chatgpt','2026-05-04T16:00:01Z','user')])
        page=build.monthly_page(sources,'codex',design.bundled())
        self.assertIn('<strong>0 天</strong>',page)
