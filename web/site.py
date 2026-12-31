"""Build static Pages files. The guide and HTML are readable without JS."""
from pathlib import Path
import sys,html
ROOT = Path(__file__).resolve().parent.parent
WEB=ROOT/'web'
DOCS=ROOT/'docs'
sys.path.insert(0,str(ROOT/'scripts'))
import art
URL='https://rikka314.github.io/ai-wrapped/'
REPO='https://github.com/rikka314/ai-wrapped'
guide=(WEB/'guide.txt').read_text(encoding='utf8').strip()
(DOCS/'prompt.txt').write_text(guide+'\n',encoding='utf8')
(DOCS/'media/mountains.svg').write_text(art.landscape(),encoding='utf8')
short='请读这份指南，用你能看到的我的对话和记忆做个人年报。资料不足就问我要三个片段。'+'https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt'
mark=art.svg('0 0 32 32','<path fill="currentColor" d="M1 14L31 3 19 29 13 19 21 12 10 18ZM13 22L14 29 17 25Z"/>')
git=art.svg('0 0 24 24','<path d="M6 18 18 6M7 6h11v11" fill="none" stroke="currentColor" stroke-width="2"/>','arrow')
copy=art.svg('0 0 24 24','<g fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8" y="8" width="13" height="13" rx="3"/><path d="M16 6V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1"/></g>','icon')
def render(sub,title,description,body):
    base='../' if sub else './'
    nav=f'''<header class="wrap mast"><a href="{base}" class="brand">{mark} AI WRAPPED</a><nav aria-label="网站导航"><a href="{base}#start" class="hide-small">怎么用</a><a href="{base}studio/">排版室</a><a href="{base}share/">分享</a><a class="git" href="{REPO}">GitHub {git}</a></nav></header>'''
    footer=f'''<footer class="wrap"><a class="brand" href="{base}">{mark} AI WRAPPED</a><a href="{base}ai/">AI 指南</a><a href="{base}studio/">排版室</a><a href="{base}share/">分享卡</a><a href="{REPO}">rikka314/ai-wrapped {git}</a></footer>'''
    image=URL+'media/'+('share.png' if sub=='share/' else 'cover.png')
    place=DOCS/sub
    place.mkdir(exist_ok=True)
    content=f'''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1,viewport-fit=cover">
<title>{title}</title><meta name="description" content="{description}">
<meta name="referrer" content="no-referrer"><meta name="theme-color" content="#faf4e5">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' data:; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="canonical" href="{URL}{sub}"><link rel="icon" href="{base}media/mark.svg">
<meta property="og:title" content="{title}"><meta property="og:description" content="{description}"><meta property="og:image" content="{image}"><meta property="og:url" content="{URL}{sub}"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{base}style.css"><script defer src="{base}site.js"></script>
</head><body>{nav}<main>{body}</main>{footer}
<div id="feedback" role="status" aria-live="polite"></div>
<dialog id="manual"><h2>选中后复制</h2><textarea readonly aria-label="待复制内容"></textarea><button class="btn" type="button">完成</button></dialog>
</body></html>'''
    for a,b in {'@sky':art.sky(),'@repo':REPO,'@url':URL,'@copy':copy,'@arrow':git,'@guide':html.escape(guide),'@short':html.escape(short)}.items():
        content=content.replace(a,b)
    (place/'index.html').write_text(content,encoding='utf8')
for sub,template,title,desc in [
    ('','home','AI Wrapped · 这一年，你问了什么？','把一年里与 AI 的对话折成一份可翻阅的年报。发送一条链接，或把一张纸飞机分享卡交给自己的 AI。'),
    ('ai/','ai','AI Wrapped · 给 AI 的年报指南','请按用户意愿，依据用户可用的对话、摘录和记忆写年度回顾。内含年报玩法、分享规则和排版格式。'),
    ('share/','share','AI Wrapped · 寄一张纸飞机','一张可以交给自己 AI 的邀请卡，保存图片或复制链接，生成你的个人对话年报。')]:
    render(sub,title,desc,(WEB/(template+'.html')).read_text(encoding='utf8'))
