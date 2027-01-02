"""All exercises here use fictional, local inputs."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import analyze, build, design, dialogue, draft, run
from story_seed import seed


def turn(mid,role,minute=0,**kw):
    row=dict(id=mid,role=role,date='2026-03-22',time=f'2026-03-22T12:{minute:02}:00+08:00',
             conversation='room',source='chatgpt',origin='export',device='Desk',
             text='窗台的薄荷要浇水吗？' if role=='user' else '先看一看土壤。再决定。')
    return dict(row,**kw)


def excerpt():
    return dict(id='q',quote='薄荷要浇水吗？',conversation='room',label='发芽了',
                reply=dict(id='a',quote='先看一看土壤。',conversation='room'))


class ExchangeTest(unittest.TestCase):
    def setUp(self):
        self.q=turn('q','user')
        self.a=turn('a','assistant',1)
        self.s=dict(quotes={},months=[excerpt()])

    def check(self,rows):
        return build.verified(self.s,rows)[1]

    def test_only_reviewed_excerpts_reach_both_layouts(self):
        m=self.check([self.a,self.q])
        self.assertEqual(m[3]['reply']['time'],self.a['time'])
        parts=design.bundled()
        parts['exchange.html']='<!-- layout -->'+parts['exchange.html']
        body,rest=dialogue.pages(m,3,'<春天>',dict(year=2026,timezone='Asia/Shanghai'),parts)
        self.assertEqual(rest,'')
        self.assertIn('<!-- layout -->',body)
        self.assertEqual(body.count('先看一看土壤。'),2)
        self.assertEqual(body.count('薄荷要浇水吗？'),2)
        self.assertIn('&lt;春天&gt;',body)
        for fragment in ('再决定','窗台的','room','data-thread','data-id=','data-reply-to'):
            self.assertNotIn(fragment,body)

    def test_rejects_invented_and_misassigned_answers(self):
        for answer in [dict(role='user'),dict(source='codex'),dict(origin='browser'),
                       dict(conversation='another'),dict(date='2026-04-01'),
                       dict(time=None),dict(time=self.q['time']),
                       dict(time='2026-03-22T11:59:59+08:00'),dict(text='没有说过的话。'),
                       dict(quarantined=True)]:
            with self.subTest(answer=answer),self.assertRaises(ValueError):
                self.check([self.q,dict(self.a,**answer)])
        for extra in [turn('extra','user',1),turn('extra','assistant',1),
                      turn('extra','assistant',time=None),self.a]:
            with self.assertRaises(ValueError):
                self.check([self.q,self.a,extra])

    def test_skipping_earlier_reply_or_intervening_turn_fails(self):
        with self.assertRaises(ValueError):
            self.check([self.q,turn('other','assistant',1),dict(self.a,time='2026-03-22T12:02:00+08:00')])
        with self.assertRaises(ValueError):
            self.check([dict(self.q,visible_index=1),dict(self.a,visible_index=3)])
        self.check([dict(self.q,visible_index=12),dict(self.a,visible_index=13)])

    def test_shared_user_turn_uses_the_selected_branch(self):
        # The branch has a second reply. Never import it into the original.
        q2=dict(self.q,conversation='other',visible_index=3)
        a2=dict(self.a,conversation='other',id='other-a',visible_index=4)
        records=analyze.merge_shared_turns([self.q,q2,self.a,a2],Counter())
        self.assertIn(3,self.check(records))
        self.s['months'][0]['reply']['id']='other-a'
        with self.assertRaises(ValueError):
            self.check(records)
        self.s['months'][0]['conversation']='other'
        self.s['months'][0]['reply']['conversation']='other'
        self.assertIn(3,self.check(records))

    def test_question_alone_never_synthesizes_a_response(self):
        del self.s['months'][0]['reply']
        self.assertNotIn('reply',self.check([self.q,self.a])[3])

    def test_raw_markup_stays_text_and_credentials_are_rejected(self):
        text='**春天**到了，别忘了 <树> & 花。'
        self.s['months'][0]['reply']['quote']=text
        m=self.check([self.q,dict(self.a,text=text)])
        s,_=dialogue.pages(m,3,'春天',dict(year=2026,timezone='UTC'),design.bundled())
        self.assertIn('春天到了，别忘了 &lt;树&gt; &amp; 花。',s)
        self.assertNotIn('**',s)
        text='see https://example.org/secret'
        self.s['months'][0]['reply']['quote']=text
        with self.assertRaises(ValueError): self.check([self.q,dict(self.a,text=text)])

    def test_draft_round_trip_and_share_separation(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            rows=[]
            for i in range(1,9):
                for role,minute in [('user',2*i),('assistant',2*i+1)]:
                    # The first turn has an unquotable reply. Prefer a later, intact pair.
                    response='https://example.org/q' if i==1 else '留一个小花盆。'
                    rows.append(turn(role+str(i),role,minute,text=f'继续种第 {i} 盆花。' if role=='user' else response))
            snap=root/'input.jsonl'
            snap.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf8')
            stats,records=analyze.analyze([snap],2026,'Asia/Shanghai',None)
            analyze.put(root/'metrics.json',stats)
            analyze.put(root/'evidence.json',records)
            run.compact(records,root)
            story=seed(root)
            self.assertEqual(story['months'][0]['reply']['id'],'assistant2')
            content=draft.document(story)
            self.assertIn('data-reply-to=',content)
            self.assertEqual(draft.parse(content),story)
            self.assertEqual(build.verified(story,records)[1][3]['reply']['speaker'],'ChatGPT')
            with self.assertRaises(ValueError):
                draft.parse(content.replace('data-reply-to="','data-reply-to="changed-'))
            raw=draft.parse(content.replace('待编辑','文字'))
            raw.update(name='小满',share='留一个小花盆。')
            with self.assertRaisesRegex(ValueError,'postcard'): build.review(raw)
            raw['share']='我的小花园。'
            build.review(raw)

    def test_mixed_coverage_and_paginated_static_reading(self):
        item=self.check([self.q,self.a])[3]
        months={i:deepcopy(item) for i in range(1,13)}
        for i,rec in months.items():
            rec['day']=f'2026-{i:02}-10'
        del months[5]['reply']
        body,extra=dialogue.pages(months,1,'四季',dict(year=2026,timezone='UTC'),design.bundled())
        self.assertEqual(body.count('class="exchange"'),12)
        self.assertEqual(extra.count('class="appendix continuation"'),1)
        self.assertEqual((body+extra).count('class="paired"'),12)
        self.assertEqual((body+extra).count('class="turn reply"'),22)
        for n in (7,10,11,12):
            blocks=dialogue._paginate([(i,95) for i in range(n)])
            self.assertEqual([i for block in blocks for i in block],list(range(n)))
            self.assertLessEqual(max(map(len,blocks)),6)
            self.assertGreater(min(map(len,blocks)),1)
