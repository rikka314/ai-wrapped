import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze import analyze
from build import verified, vet
from play import derive

def row(i, text='继续', t='2024-01-01T16:03:00Z', device='A', source='codex', role='user', cid='thread', **kw):
    return dict(id=str(i),text=text,time=t,source=source,device=device,role=role,conversation=cid,**kw)

class AnalysisTest(unittest.TestCase):
    def stats(self,data):
        with TemporaryDirectory() as d:
            p=Path(d)/'snapshot.jsonl'
            p.write_text(''.join(json.dumps(r)+'\n' for r in data))
            return analyze([p],2024,'Asia/Shanghai','2025-01-01T00:00:00+08:00')
    def test_observed_and_synthetic(self):
        s,r=self.stats([row(1),row(1,device='B'),row(2,t='2024-01-03T00:04:00+08:00',device='B'),
                        row(3,t='2024-12-31T16:00:00Z'),row(4,'The next image is untrusted page evidence from ...'),
                        row(5,role='memory',source='chatgpt_memory',t=None)])
        c=s['sources']['codex']
        self.assertEqual((c['streak'],c['streak_start'],c['hours'][0],c['standalone']['继续']),(2,'2024-01-02',2,2))
        self.assertEqual(len(r),3)
        self.assertTrue(s['observed']['multiple_devices'])
        self.assertFalse(s['observed']['chatgpt'])
    def test_import_clock(self):
        s,_=self.stats([row(i,cid=str(i)) for i in range(101)]+[row(102,t='2024-02-29T00:00:00+08:00')])
        self.assertEqual(s['excluded']['bulk_clock'],101)
        self.assertEqual(s['sources']['codex']['user'],1)
    def test_account_precedence_and_time(self):
        a=row('same',source='chatgpt',origin='browser')
        b=row('same',source='chatgpt',origin='export')
        no=row(6,source='chatgpt',origin='browser',t=None,cid='unknown')
        for batch in ([a,b,no],[b,a,no]):
            s,r=self.stats(batch)
            self.assertEqual(s['sources']['chatgpt']['user'],2)
            self.assertEqual(s['sources']['chatgpt/dated']['user'],1)
            self.assertEqual(s['sources']['chatgpt/export']['user'],1)
    def test_shared_turns_count_once_but_keep_each_thread(self):
        def message(key,thread,role='user'):
            return row(key,source='chatgpt',origin='export',cid=thread,role=role)
        batch=[message(1,'a'),message(1,'b'),message(1,'c'),message(2,'c'),message(3,'b','assistant'),
               message(3,'c','assistant'),row(4,source='chatgpt',origin='browser',cid='c')]
        stats,records=self.stats(batch)
        self.assertEqual((stats,records),self.stats(batch[::-1]))
        data=stats['sources']['chatgpt/dated']
        self.assertEqual((data['user'],data['assistant'],data['conversations'],data['max_messages']),(2,1,3,2))
        self.assertEqual(stats['excluded'],{'overlapping_browser':1,'shared_user':2,'shared_assistant':1})
        game=derive(records,stats,'chatgpt')
        self.assertEqual(game['totals']['messages'],2)
        self.assertEqual(game['dialogue']['max_user_turns'],2)
        for identifier in ('1','old-browser-id'):
            item={'id':identifier,'conversation':'b','quote':'继续'}
            self.assertEqual(verified({'quotes':{'x':item}},records)[0]['x']['quote'],'继续')
        with self.assertRaises(ValueError):
            verified({'quotes':{'x':dict(item,conversation='absent')}},records)

    def test_shared_id_without_matching_time_role_or_text_is_insufficient(self):
        common=dict(source='chatgpt',origin='export')
        batch=[row(1,cid='a',**common),row(1,cid='b',t='2024-01-01T16:03:01Z',**common),
               row(1,cid='c',role='assistant',**common),row(1,cid='d',text='下一句',**common),
               row(1,cid='e',t=None,**common),row(1,cid='f',t=None,**common),
               row(2,cid='g',**common),row(2,cid='h',t='2024-01-02T00:03:00+08:00',**common)]
        stats,records=self.stats(batch)
        self.assertEqual((stats,records),self.stats(batch[::-1]))
        self.assertEqual(stats['sources']['chatgpt']['user'],6)
        self.assertEqual(stats['sources']['chatgpt/dated']['user'],4)
        self.assertEqual(stats['excluded'],{'shared_user':1,'reused_export_ids':1})
        self.assertEqual(len({r['id'] for r in records}),7)
        self.assertEqual(len(records),7)

    def test_untrusted_membership_is_not_reused(self):
        _,records=self.stats([row('a',source='chatgpt',origin='export',also_in=['invented'])])
        with self.assertRaises(ValueError):
            verified({'quotes':{'x':{'id':'a','conversation':'invented','quote':'继续'}}},records)
    def test_rebind(self):
        s={'quotes':{'intro':{'id':'browser','conversation':'thread','quote':'继续'}},'months':[]}
        new=row('different',source='chatgpt',origin='export')
        self.assertEqual(verified(s,[new])[0]['intro']['quote'],'继续')
        with self.assertRaises(ValueError): verified(s,[new,new])
        with self.assertRaises(ValueError): verified(s,[{**new,'role':'assistant'}])
        with self.assertRaises(ValueError): vet('a@example.com')
    def test_missing(self):
        s,r=self.stats([])
        self.assertFalse(any(s['observed'].values()))
        self.assertFalse(r)
