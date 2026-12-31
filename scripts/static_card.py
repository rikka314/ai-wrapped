"""Offline vector postcard for Python-only builds. Uses the bundled QR data and art."""
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from unicodedata import normalize

import art

_GUIDE = 'https://rikka314.github.io/ai-wrapped/ai/'
_PRIVATE = re.compile(r'@|https?:|www\.|\d{7}|sk-|[a-z0-9]{23}|[a-z]:[\\/]|/(?:Users|home)/', re.I)
_UNSAFE = re.compile(r'[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff\ufffe\uffff]')


def _label(value, limit, default):
    text = _UNSAFE.sub(' ', value).strip() if isinstance(value, str) else ''
    if not text or _PRIVATE.search(normalize('NFKC', text)):
        return default
    return text[:limit]


def _qr():
    """Read only the shipped JSON literal. No JS execution or network access."""
    src = (Path(__file__).resolve().parents[1] / 'docs/share.js').read_text(encoding='utf-8')
    match = re.search(r'\bconst\s+qr\s*=\s*(\[[01",\s]+\])\s*;', src)
    if not match or _GUIDE not in src:
        raise ValueError('Expected the public guide matrix in docs/share.js')
    matrix = json.loads(match[1])
    n = len(matrix)
    if not 29 <= n <= 185 or any(not isinstance(r, str) or len(r) != n for r in matrix):
        raise ValueError('Invalid QR matrix dimensions')
    # One path segment per horizontal run, with the quiet zone kept intact.
    path = ''.join(f'M{bit.start()} {y}h{len(bit[0])}v1H{bit.start()}Z'
                   for y, row in enumerate(matrix) for bit in re.finditer('1+', row))
    scale = 291 // n
    return (f'<g transform="translate({878 - scale*n//2} {1647 - scale*n//2}) scale({scale})" '
            f'shape-rendering="crispEdges"><rect width="{n}" height="{n}" fill="#fff"/>'
            f'<path fill="#071e3c" d="{path}"/></g>')


def _art(svg):
    """Use the drawing, keeping page CSS and outer sizing out of the card."""
    return svg.split('>', 1)[1].rsplit('</svg>', 1)[0]


def render(year, badge, share):
    """Return a standalone 9:16 SVG containing only the three public fields."""
    year = str(year) if re.fullmatch(r'(?:19|20|21)[0-9]{2}', str(year)) else str(date.today().year)
    badge = _label(badge, 14, '下一站，轮到你。')
    share = _label(share, 32, '把这一年的对话，折成一架纸飞机。')
    serif = 'Songti SC,Source Han Serif SC,Noto Serif CJK SC,SimSun,serif'
    stripes = ''.join(f'<path d="M300 {1040+13*i}h620" stroke-width="{1+i/7:.1f}"/>' for i in range(20))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"
 role="img" aria-label="{year} 年度明信片" font-family="Avenir Next,PingFang SC,Microsoft YaHei,sans-serif" fill="#092343" font-weight="700">
<defs>
 <linearGradient id="cardSky" x2="0" y2="1"><stop stop-color="#f5f1e0"/><stop offset=".45" stop-color="#fff5e5"/><stop offset="1" stop-color="#ffd096"/></linearGradient>
 <linearGradient id="cardSun" x2=".2" y2="1"><stop stop-color="#fd3619"/><stop offset="1" stop-color="#ff9252"/></linearGradient>
 <clipPath id="sunStripe"><circle cx="610" cy="1070" r="302"/></clipPath>
</defs>
<rect width="1080" height="1920" fill="#fff9e9"/>
<rect width="1080" height="1440" fill="url(#cardSky)"/>
<path d="M73 96L134 75 112 129 101 108 118 92 94 105Z"/>
<text x="152" y="117" font-size="40" font-weight="900">AI WRAPPED</text>
<text x="717" y="115" font-size="31">ANNUAL　/　{year}</text>
<path d="M75 165H1005M72 1824H1008" stroke="#092343" stroke-width="2"/>
<text x="72" y="365" font-family="Georgia,serif" font-size="197" font-style="italic" fill="#d83719">{year}</text>
<text x="666" y="351" font-size="49">我的 AI 年报</text>
<text x="65" y="524" font-family="{serif}" font-size="{min(126, 932//len(badge))}" font-weight="900">{escape(badge)}</text>
<text x="77" y="615" font-size="{min(45, 924//len(share))}" font-weight="600">{escape(share)}</text>
<circle cx="610" cy="1070" r="302" fill="url(#cardSun)"/>
<g clip-path="url(#sunStripe)" stroke="#ffe0bb" opacity=".54">{stripes}</g>
<path d="M-16 1130C346 1123 223 812 137 951S511 1125 852 786" fill="none" stroke="#092343" stroke-width="3" stroke-dasharray="12 13"/>
<path d="M240 869Q580 536 1078 800" fill="none" stroke="#1a3455" opacity=".4" stroke-width="2"/>
<path d="M188 745l6 30 22 6-22 6-6 30-6-30-22-6 22-6ZM982 911l5 23 16 4-16 4-5 23-5-23-16-4 16-4Z"/>
<path fill="#fff9e9" d="M533 943l5 25 18 5-18 5-5 25-5-25-18-5 18-5Z"/>
<g transform="translate(649 712) rotate(-8) scale(1.17)">{_art(art.plane())}</g>
<g transform="translate(0 940) scale(.675 1)">{_art(art.landscape())}</g>
<g fill="#fff9e9"><text x="74" y="1388" font-size="31">AIR MAIL</text><text x="841" y="1388" font-size="33">01　/　01</text></g>
<path d="M0 1440H1080" stroke="#8195b0" stroke-dasharray="15 15" stroke-width="3"/>
<text x="68" y="1536" font-size="52" font-weight="800">把这张图发给你的 AI</text>
<text x="65" y="1606" font-size="54" font-weight="900" font-family="{serif}" fill="#d83719">说「也给我做一份」</text>
<g font-size="33" font-weight="500">
 <text x="70" y="1667">用我的对话与记忆，生成我的年度回顾。</text>
 <text x="70" y="1717">附上年度称号、趣味竞猜和分享卡。</text>
 <text x="70" y="1781" textLength="638" lengthAdjust="spacingAndGlyphs" font-weight="600">{_GUIDE}</text>
</g>
{_qr()}
<text x="70" y="1883" font-size="29">GITHUB　 /　 rikka314/ai-wrapped</text>
<text x="957" y="1885" font-size="44">↗</text>
</svg>'''
