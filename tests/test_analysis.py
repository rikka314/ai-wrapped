import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze import analyze
from build import verified, vet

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
