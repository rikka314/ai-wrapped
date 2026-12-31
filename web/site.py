"""Build the static site and package the JSON instructions for clipboard use."""
from pathlib import Path
import sys,json
ROOT = Path(__file__).resolve().parent.parent
WEB=ROOT/'web'
DOCS=ROOT/'docs'
sys.path.insert(0,str(ROOT/'scripts'))
import art
URL='https://rikka314.github.io/ai-wrapped/'
REPO='https://github.com/rikka314/ai-wrapped'
guide=(WEB/'guide.txt').read_text(encoding='utf8').strip()
engine=(WEB/'site.source.js').read_text(encoding='utf8')
(DOCS/'site.js').write_text(engine.replace('__GUIDE__',json.dumps(guide,ensure_ascii=False)),encoding='utf8')
# Keep old bookmarks usable without displaying the instructions in a browser.
(DOCS/'prompt.txt').write_text('AI Wrapped · '+URL+'\nJSON 生成说明请见 https://raw.githubusercontent.com/rikka314/ai-wrapped/main/web/guide.txt\n',encoding='utf8')
(DOCS/'media/mountains.svg').write_text(art.landscape(),encoding='utf8')
mark=art.svg('0 0 32 32','<path fill="currentColor" d="M1 14L31 3 19 29 13 19 21 12 10 18ZM13 22L14 29 17 25Z"/>')
git=art.svg('0 0 24 24','<path d="M6 18 18 6M7 6h11v11" fill="none" stroke="currentColor" stroke-width="2"/>','arrow')
copy=art.svg('0 0 24 24','<g fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8" y="8" width="13" height="13" rx="3"/><path d="M16 6V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1"/></g>','icon')
def render(sub,title,description,body):
    base='../' if sub else './'
    nav=f'''<header><div class="wrap mast"><a href="{base}" data-home="{URL}" class="brand">{mark} AI WRAPPED</a><nav aria-label="网站导航"><a href="{base}share/" class="wide">分享</a><a class="import" href="{base}studio/"><span aria-hidden="true">{{ }}</span> 粘贴 JSON</a></nav></div></header>'''
    footer=f'''<footer class="wrap"><a class="brand" href="{base}">{mark} AI WRAPPED</a><a href="{base}studio/">粘贴 JSON</a><a href="{base}share/">分享卡</a><a href="{REPO}">GitHub {git}</a></footer>'''
    image=URL+'media/'+('share.png?v=6' if sub=='share/' else 'cover.png')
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
<link rel="stylesheet" href="{base}style.css?v=7"><script defer src="{base}site.js?v=7"></script>
</head><body>{nav}<main>{body}</main>{footer}
<div id="feedback" role="status" aria-live="polite"></div>
</body></html>'''
    for a,b in {'@flow':(WEB/'ai.html').read_text(encoding='utf8'),'@baseStudio':base+'studio','@sky':art.sky(),'@repo':REPO,'@url':URL,'@copy':copy,'@arrow':git}.items():
        content=content.replace(a,b)
    (place/'index.html').write_text(content,encoding='utf8')
for sub,template,title,desc in [
    ('','home','AI Wrapped · 这一年，你问了什么？','把一年里与 AI 的对话折成一份可翻阅的年报。选择 AI，带回 JSON，在浏览器里生成私人年报。'),
    ('ai/','ai','AI Wrapped · 选择常用的 AI','按平台准备记录，复制指令，把 AI 返回的 JSON 粘贴到年报生成页。'),
    ('share/','share','AI Wrapped · 寄一张纸飞机','把纸飞机邀请卡寄给朋友。微信扫码打开首页，选择 AI，生成自己的年度回顾。')]:
    render(sub,title,desc,(WEB/(template+'.html')).read_text(encoding='utf8'))
