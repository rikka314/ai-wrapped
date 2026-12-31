"""Python-only fallback card tests with fictional data."""
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from static_card import render


class StaticCardTests(unittest.TestCase):
    def test_full_art_and_guide(self):
        card = render(2026, '阳台守望员', '今年种了两朵花。')
        root = ET.fromstring(card)
        self.assertTrue(card.startswith('<svg '))
        self.assertEqual(root.attrib['viewBox'], '0 0 1080 1920')
        self.assertEqual((root.attrib['width'], root.attrib['height']), ('1080', '1920'))
        text = ''.join(root.itertext())
        for expected in ('2026', '阳台守望员', '今年种了两朵花。', '微信扫一扫',
                         '制作你的 AI 年报', 'rikka314/ai-wrapped'):
            self.assertIn(expected, text)
        self.assertEqual(text.count('https://'), 1)
        self.assertIn('https://rikka314.github.io/ai-wrapped/', text)
        self.assertNotIn('发给', text)
        self.assertEqual(len(root.findall(".//{*}g[@shape-rendering='crispEdges']")), 1)
        qr = root.find(".//{*}g[@shape-rendering='crispEdges']")
        self.assertGreater(qr.find('{*}path').get('d').count('M'), 100)
        self.assertEqual(render(2025, '另一个人', '另一年。').split('shape-rendering="crispEdges"')[1],
                         card.split('shape-rendering="crispEdges"')[1])

    def test_user_input_remains_text(self):
        card = render('2000<bad/>', '<script>x&y', '"<image href="bad"/>\u202e\0\udfff')
        root = ET.fromstring(card)
        self.assertIn('<script>x&y', ''.join(root.itertext()))
        self.assertNotIn('\u202e', card)
        for node in root.iter():
            self.assertIn(node.tag.split('}')[-1], {'svg', 'g', 'text', 'rect', 'path', 'defs',
                          'linearGradient', 'stop', 'circle', 'clipPath', 'ellipse'})
            self.assertFalse(any('href' in k or k.startswith('on') for k in node.attrib))

    def test_compact_private_and_missing_inputs(self):
        for bad in ('x@example.test', '/Users/example', 'https://example.test', r'C:\tmp',
                    '01234567891', 'sk-secret', 'Ａ＠Ｂ', None, ''):
            card = render(2026, bad, bad)
            self.assertIn('下一站，轮到你。', card)
            self.assertIn('把这一年的对话，折成一架纸飞机。', card)
        card = render(2026, '花'*15, '云'*33)
        self.assertEqual(card.count('花'), 14)
        self.assertEqual(card.count('云'), 32)
