"""End-to-end checks with three fictional quotes and no real account or network."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import analyze, build, design, doctor, draft, run, story_seed


def invoke(*args):
    output=io.StringIO()
    with patch.object(sys,'argv',['run',*map(str,args)]), contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        run.main()
    return output.getvalue()


def write_copy(story):
    story.update(name='小舟',title='一张纸，\n两次起飞。',subtitle='起点在书桌。',first_head='只剩一张纸。',
                 first_tag='桌面上有风。',night_head='飞过夜空。',night_note='你让星星搬了家。',
                 ending='它飞回你的手心。',wish='下次再见。',badge='折纸收藏家',share='飞过冬天，落到春天。',
                 letter_title='写给明年的你',letter='一张很薄的纸。\n\n去看看 & 记下来。',letter_from='AI',
                 notes=[['取材范围','三段摘录，无可靠时刻。']])
    return story


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.archive=self.folder/'browser.json'
        self.staging=self.folder/'private'
        self.out=self.folder/'out'
        self.archive.write_text(json.dumps({
            'chats':[{'id':'fixture-private-thread','title':'private-sample',
                      'messages':[{'role':'user','text':t,'time':None} for t in (
                          '第一张纸可以飞到哪里？','能在翅膀上画星星吗？','纸飞机回到了桌面。')]+
                       [{'role':'assistant','text':'private-unselected-sentinel','time':None}]}],
            'memories':['memory-must-never-be-on-the-postcard']}),encoding='utf8')
        self.prepare=['prepare','--browser',self.archive,'--year','2026','--private',self.staging]
        self.make=['make','--private',self.staging,'--out',self.out,'--html-only']

    def ready(self):
        invoke(*self.prepare)
        path=self.staging/'draft.html'
        story=write_copy(draft.parse(path.read_text(encoding='utf8')))
        path.write_text(draft.document(story),encoding='utf8')
        return story

    def test_html_from_an_undated_sample(self):
        self.assertEqual(self.ready()['edition'],'short')
        cov=json.loads((self.staging/'coverage.json').read_text())
        self.assertEqual(cov['sources']['chatgpt']['timed'],0)
        self.assertEqual(cov['sources']['chatgpt']['user'],3)
        self.assertEqual(cov['gaps'],['codex','codex_memory','multiple_devices'])
        with patch.object(design,'fetch',side_effect=AssertionError('must not fetch')), \
             patch('subprocess.run',side_effect=AssertionError('must not launch browsers')):
            invoke(*self.make,'--template','offline')
        self.assertEqual([p.name for p in self.out.iterdir()],['Report.html'])
        text=(self.out/'Report.html').read_text(encoding='utf8')
        self.assertEqual(text.count('<section class="page '),6)
        self.assertIn('日期不详',text)
        self.assertIn('摘录短篇',text)
        self.assertIn('去看看 &amp; 记下来。',text)
        self.assertIn('data:image/svg+xml;base64,',text)
        self.assertNotIn('id="hour"',text)
        self.assertNotIn('id="month"',text)
        self.assertLess(text.index('id="notes"'),text.index('id="letterText"'))
        self.assertLess(text.index('id="letterText"'),text.index('id="shareImage"'))
        for raw in ('private-unselected-sentinel','fixture-private-thread','memory-must-never-be-on-the-postcard','data-thread=','待编辑'):
            self.assertNotIn(raw,text)

    def test_never_overwrite_or_intermix(self):
        self.ready()
        with self.assertRaises(SystemExit):
            invoke(*self.prepare)
        with self.assertRaises(SystemExit):
            invoke('make','--private',self.staging,'--out',self.staging/'final','--html-only')
        with self.assertRaises(SystemExit):
            invoke('make','--private',self.staging,'--out',self.out,'--qa',self.out/'qa')
        self.out.mkdir()
        (self.out/'old').write_text('untouched')
        with self.assertRaises(SystemExit):
            invoke(*self.make)
        self.assertEqual((self.out/'old').read_text(),'untouched')
        self.assertEqual(len(list(self.out.iterdir())),1)

    def test_source_gate_preserves_private_progress(self):
        with self.assertRaisesRegex(SystemExit,'Missing source'):
            invoke(*self.prepare,'--require-sources')
        self.assertTrue((self.staging/'evidence.json').is_file())
        self.assertTrue((self.staging/'draft.html').is_file())
        self.assertFalse(self.out.exists())

    def test_reject_work_inside_public_trees(self):
        with self.assertRaises(ValueError):
            run.safe_path(ROOT/'docs'/'test')
        (self.folder/'.git').mkdir()
        with self.assertRaises(ValueError):
            run.safe_path(self.folder/'private')

    def test_unreviewed_placeholder_and_made_up_quote(self):
        invoke(*self.prepare)
        with self.assertRaisesRegex(SystemExit,'placeholder'):
            invoke(*self.make,'--template','offline')
        bad=write_copy(story_seed.seed(self.staging))
        bad['quotes']['last']['quote']='从未说过的话'
        (self.staging/'draft.html').write_text(draft.document(bad),encoding='utf8')
        with self.assertRaisesRegex(SystemExit,'Quote not present'):
            invoke(*self.make,'--template','offline')
        self.assertFalse(self.out.exists())

    def test_public_copy_excludes_personal_metadata(self):
        story=self.ready()
        for bad in ('小舟的年报','a@example.test','/home/user/',story['quotes']['intro']['quote'],'短'*33,'hTtPs://example.org/','123456789','测试\u200f隐藏'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                build.review(dict(story,share=bad))
        with self.assertRaisesRegex(ValueError,'letter'):
            build.review(dict(story,letter=''))

    def test_ordinary_html_is_never_injected(self):
        story=self.ready()
        story['letter']='</p><script>unexpected()</script>\n\n< 1 & > 2'
        doc=draft.document(story)
        self.assertEqual(draft.parse(doc)['letter'],story['letter'])
        with self.assertRaises(ValueError):
            draft.parse(doc.replace('<article ', '<article><script>unexpected()</script><nested '))
        with self.assertRaises(ValueError):
            draft.parse('<!DOCTYPE html [<!ENTITY x "text">]>'+doc)
        (self.staging/'draft.html').write_text(doc,encoding='utf8')
        invoke(*self.make,'--template','offline')
        html=(self.out/'Report.html').read_text(encoding='utf8')
        self.assertNotIn('<script>unexpected()',html)
        self.assertIn('&lt;script&gt;unexpected()',html)

    def test_full_draft_uses_available_dated_months(self):
        snap=self.folder/'data.jsonl'
        rows=[dict(role='user',text=f'继续做第{i}件小作品。',source='codex',device='Desk',id=str(i),conversation='fold',
                   time=f'2026-{i+1:02}-05T{i+1:02}:00:00+08:00') for i in range(6)]
        snap.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        invoke('prepare','--year','2026','--until','2027-01-01T00:00:00+08:00','--private',self.staging,'--input',snap)
        story=draft.parse((self.staging/'draft.html').read_text(encoding='utf8'))
        self.assertEqual(story['edition'],'full')
        self.assertEqual(len(story['quotes']),5)
        self.assertEqual(len(story['months']),1)
        invoke('draft','--private',self.staging,'--edition','short','--out',self.folder/'short.html')
        self.assertEqual(draft.parse((self.folder/'short.html').read_text(encoding='utf8'))['edition'],'short')

    def test_genuine_short_passages_from_long_messages(self):
        questions=['它还记得去年的春天吗？','明年种在哪里？','种子需要哪一面朝上？']
        texts=['一段较长的观察记录'*36+'。\n'+q+'\n把照片存下来。' for q in questions]
        self.archive.write_text(json.dumps({'chats':[{'id':'window','title':'test',
            'messages':[{'role':'user','text':t,'time':None} for t in texts]}]}),encoding='utf8')
        self.ready()
        edited=draft.parse((self.staging/'draft.html').read_text(encoding='utf8'))
        chosen={v['quote'] for v in edited['quotes'].values()}
        self.assertEqual(chosen,set(questions))
        invoke(*self.make,'--template','offline')
        result=(self.out/'Report.html').read_text(encoding='utf8')
        for q in questions:
            self.assertIn(q,result)
        self.assertNotIn('观察记录',result)
        for bad in ['long'*200,'word'*1020+'。this question is cut through the middle?',
                    'https://example.org/?query\n秘密是什么？','[redacted]\n不要复述这句。','<script>hello</script>']:
            self.assertIsNone(story_seed.passage(bad))

    def test_official_cover_links_match_the_downloaded_styles(self):
        self.ready()
        public=(ROOT/'docs/index.html').read_text(encoding='utf8')
        self.assertEqual(design.cover_name(design.HOME),'dawn')
        for name,label in design.COVERS.items():
            url=design.HOME+'#cover-'+name
            self.assertIn('id="cover-'+name+'"',public)
            self.assertIn('data-label="'+label+'"',public)
            args=[self.folder/name if a==self.out else a for a in self.make]
            with self.subTest(name=name),patch.object(design,'fetch',return_value=public) as get:
                invoke(*args,'--cover',url,'--template','required')
                get.assert_called_once_with()
                result=(self.folder/name/'Report.html').read_text(encoding='utf8')
                self.assertIn('data-jacket="'+name+'"',result)
                self.assertIn(design.extract(public)['covers.css'],result)
                self.assertNotIn('location.hash',result)
                self.assertNotIn('#cover-',result)
                self.assertIn('href="'+design.HOME+'"',result)
                self.assertEqual(design.cover_name(name),name)
        for bad in ['night#private','https://example.org/#cover-night',design.HOME+'?data=value#cover-night',
                    design.HOME+'#cover-night?private=1','"><style>','../../night','']:
            with self.subTest(url=bad),self.assertRaises(ValueError):
                design.cover_name(bad)

    def test_template_is_actually_retrieved_and_used(self):
        self.ready()
        pages=design.bundled()
        with patch.object(design,'fetch',return_value=design.package(pages)) as get, \
             patch.object(design,'extract',wraps=design.extract) as parse:
            status=invoke(*self.make,'--template','required')
        get.assert_called_once_with()
        parse.assert_called_once()
        self.assertIn(design.HOME,status)
        self.assertIn(design.revision(pages),status)
        text=(self.out/'Report.html').read_text(encoding='utf8')
        self.assertIn(pages['book.css'],text)
        self.assertIn(design.revision(pages),text)

    def test_online_paper_colour_reaches_the_html_but_cannot_introduce_code(self):
        self.ready()
        layout=design.bundled()
        original=layout['book.css']
        layout['book.css']=original.replace('--paper:#faf4e5;', '--paper:#fff7df;')
        self.assertNotEqual(layout['book.css'],original)
        with patch.object(design,'fetch',return_value=design.package(layout)):
            invoke(*self.make,'--template','required')
        html=(self.out/'Report.html').read_text(encoding='utf8')
        self.assertIn('--paper:#fff7df;',html)
        self.assertNotIn('--paper:#faf4e5;',html)
        for value in ('#0a2244','url(https://example.org)','red;display:none'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                layout['book.css']=original.replace('--paper:#faf4e5;', '--paper:'+value+';')
                design.extract(design.package(layout))

    def test_version_mismatch_preserves_trusted_layout(self):
        trusted=design.bundled()
        altered=dict(trusted)
        altered['book.css']+='body{display:none}'
        for payload in ('offline',design.package(altered),design.package(trusted)*2):
            with self.subTest(length=len(payload)),patch.object(design,'fetch',return_value=payload),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(design.load('auto'),trusted)
                with self.assertRaises(ValueError): design.load('required')
        with patch.object(design,'fetch',side_effect=TimeoutError),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(design.load(),trusted)

    def test_asset_and_distribution_contract(self):
        self.assertTrue(doctor.inspect('Asia/Shanghai',True)['html_ready'])
        self.assertFalse(doctor.inspect('nonexistent_zone',True)['html_ready'])
        doc=(ROOT/'docs/index.html').read_text(encoding='utf8')
        self.assertEqual(design.extract(doc),design.bundled())
        for path in ['docs/demo/index.html','docs/short/index.html']:
            self.assertIn(design.revision(design.bundled()),(ROOT/path).read_text(encoding='utf8'))
        data=(ROOT/'docs/ai-wrapped.zip').read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),(ROOT/'docs/ai-wrapped.zip.sha256').read_text().split()[0])
        with ZipFile(io.BytesIO(data)) as bundle:
            self.assertEqual(sorted(bundle.namelist()),sorted('ai-wrapped/'+s for s in doctor.BUNDLE))
            for name in doctor.BUNDLE:
                self.assertEqual(bundle.read('ai-wrapped/'+name),(ROOT/name).read_bytes(),name)

    def test_ambiguous_reference_and_wrong_thread(self):
        record=dict(id='x',conversation='one',source='chatgpt',role='user',text='原来的问题')
        quote=dict(id='x',quote='原来的问题')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            build.verified(dict(quotes=dict(first=quote)),[record,dict(record,conversation='two')])
        with self.assertRaisesRegex(ValueError,'another conversation'):
            build.verified(dict(quotes=dict(first=dict(quote,conversation='two'))),[record])

    def test_midnight_cutoff_and_assistant_only_source(self):
        data=self.folder/'snapshot.jsonl'
        rows=[dict(id=str(i),text='sample',device=device,source=source,role=role,conversation='test',date=day)
              for i,(day,source,device,role) in enumerate([
                  ('2026-01-02','codex','PC','user'),('2026-01-01','codex','Desk','user'),
                  ('2026-01-01','codex','PC','assistant'),('2026-01-01','chatgpt','ChatGPT','assistant')])]
        data.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        stats,_=analyze.analyze([data],2026,'UTC','2026-01-02T00:00:00Z')
        self.assertFalse(stats['observed']['chatgpt'])
        self.assertFalse(stats['observed']['multiple_devices'])
        self.assertEqual(stats['sources']['codex']['user'],1)
        self.assertEqual(stats['excluded']['outside'],1)
