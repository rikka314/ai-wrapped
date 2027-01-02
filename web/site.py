"""Build a static showcase, verified HTML layout and reproducible Agent Skill ZIP."""
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web'
DOCS=ROOT/'docs'
sys.path.insert(0,str(ROOT/'scripts'))
import art, design, doctor

URL=design.HOME
REPO='https://github.com/rikka314/ai-wrapped'
CALL=(f'请使用 $ai-wrapped 读取 {URL} 的纸飞机 HTML 模板。'
      '将这个网址原样传给 make 的 --cover，采用「晨光」封面。'
      '若未安装或版本不匹配，从该页下载并核验 Skill 包后安装，保留已有修改。'
      '用我已授权的 Codex、ChatGPT 对话与记忆、其他已连接个人设备的记录制作 2026 年度回顾。'
      '标明覆盖范围，按月选读能核实的问答，保留私人信和分享页。只交付离线 Report.html，勿上传个人资料。')
MARK=art.svg('0 0 32 32','<path fill="currentColor" d="M1 14L31 3 19 29 13 19 21 12 10 18ZM13 22L14 29 17 25Z"/>')
ARROW=art.svg('0 0 24 24','<path d="M6 18 18 6M7 6h11v11" fill="none" stroke="currentColor" stroke-width="2"/>','arrow')
COPY=art.svg('0 0 24 24','<g fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8" y="8" width="13" height="13" rx="3"/><path d="M16 6V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1"/></g>','icon')


def bundle():
    stream=BytesIO()
    with zipfile.ZipFile(stream,'w') as archive:
        for name in sorted(doctor.BUNDLE):
            path=ROOT/name
            if path.resolve()!=path or not path.is_file():
                raise ValueError(f'Expected a regular Skill asset: {name}')
            item=zipfile.ZipInfo('ai-wrapped/'+name,(2026,1,1,0,0,0))
            item.create_system=3
            item.external_attr=0o100644 << 16
            archive.writestr(item,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return stream.getvalue()


def covers():
    # These are real sky, plane, mountain and CSS layers from the book.
    sky=art.sky().replace('<div ', '<span ').replace('</div>', '</span>')
    options=[]
    for code,name in design.COVERS.items():
        selected=' checked' if code=='dawn' else ''
        options.append(f'''<div class="cover-option" data-jacket="{code}">
          <input type="radio" id="pick-{code}" name="cover" value="{code}" data-label="{name}"{selected}>
          <label for="pick-{code}">
            <span class="mini-cover" aria-hidden="true"><span class="sky">{sky}</span><span class="hills"></span></span>
            <span class="jacket-name">{name}</span>
          </label>
        </div>''')
    return ''.join(options)


def render(sub,title,description,body,parts,size):
    base='../' if sub else './'
    home=base if sub else ''
    nav=f'''<header><div class="wrap mast"><a href="{base}" class="brand">{MARK} AI WRAPPED</a>
    <nav aria-label="网站导航"><a class="browse" href="{home}#issue">样刊</a><a class="wide" href="{base}share/">分享</a>
    <a class="get" href="{home}#start">获取 Skill <span aria-hidden="true">↓</span></a></nav></div></header>'''
    footer=f'''<footer class="wrap"><a class="brand" href="{base}">{MARK} AI WRAPPED</a>
    <a href="{base}demo/">年报样刊</a><a href="{base}share/">分享邀请卡</a><a href="{REPO}">GitHub {ARROW}</a></footer>'''
    for k,v in {'@sky':art.sky(),'@seed':art.seed(),'@plane':art.plane(),'@repo':REPO,'@url':URL,'@copy':COPY,'@arrow':ARROW,
                '@anchors':''.join(f'<span id="cover-{id}" class="jacket-anchor" aria-hidden="true"></span>' for id in design.COVERS),
                '@covers':covers(),'@revision':design.revision(parts),'@size':str(round(size/1024))}.items():
        body=body.replace(k,v)
    backup='<p class="backup" id="manual-copy" hidden></p>'
    where='<p id="copy-result" role="status"></p>' if not sub else '<p class="note">'
    body=body.replace(where,backup+where)
    target=DOCS/sub
    target.mkdir(exist_ok=True)
    image=URL+'media/'+('share.png' if sub else 'cover.png')+'?v=8'
    meta='' if sub else f'''<meta name="ai-wrapped-request" content="{escape(CALL,quote=True)}">
<link rel="alternate" type="application/zip" href="./ai-wrapped.zip" title="ai-wrapped Agent Skill">'''
    content=f'''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title><meta name="description" content="{description}">
<meta name="referrer" content="no-referrer"><meta name="theme-color" content="#faf4e5">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' data:; script-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="canonical" href="{URL}{sub}"><link rel="icon" href="{base}media/mark.svg">
<meta property="og:title" content="{title}"><meta property="og:description" content="{description}"><meta property="og:image" content="{image}"><meta property="og:url" content="{URL}{sub}"><meta name="twitter:card" content="summary_large_image">
{meta}
<link rel="stylesheet" href="{base}style.css?v=10"><script defer src="{base}site.js?v=10"></script>
</head><body>{nav}<main>{body}</main>{footer}
<div id="feedback" role="status" aria-live="polite"></div>
{design.package(parts) if not sub else ''}
</body></html>'''
    if not sub:
        assert design.extract(content)==parts
        assert len(content.encode('utf8'))<design.LIMIT
    (target/'index.html').write_text(content,encoding='utf8')


def main():
    (DOCS/'media').mkdir(parents=True,exist_ok=True)
    parts=design.bundled()
    stylesheet=(WEB/'site.css').read_text(encoding='utf8')
    for name,colour in design.palette(parts['book.css']).items():
        stylesheet=stylesheet.replace('@'+name,colour)
    (DOCS/'style.css').write_text(stylesheet+parts['covers.css'],encoding='utf8')
    data=bundle()
    (DOCS/'ai-wrapped.zip').write_bytes(data)
    (DOCS/'ai-wrapped.zip.sha256').write_text(sha256(data).hexdigest()+'  ai-wrapped.zip\n',encoding='ascii')
    (DOCS/'site.js').write_bytes((WEB/'site.source.js').read_bytes())
    (DOCS/'media/mountains.svg').write_text(art.landscape(),encoding='utf8')
    (DOCS/'media/mark.svg').write_bytes((ROOT/'assets/mark.svg').read_bytes())
    for sub,template,title,desc in [
        ('','home','AI Wrapped · 这一年，你问了什么？','专为 Agent 设计的年度回顾 Skill。阅读互动样刊，获取纸飞机模板，用 Codex 把你与 AI 的对话做成一份离线年报。'),
        ('share/','share','AI Wrapped · 寄一张纸飞机','保存公共邀请卡，微信扫码打开年报展示页，阅读纸飞机特刊，获取 Agent Skill。')]:
        render(sub,title,desc,(WEB/(template+'.html')).read_text(encoding='utf8'),parts,len(data))
    # Keep previously distributed URLs useful without accepting data or forwarding query strings.
    for folder in ('ai','studio'):
        (DOCS/folder).mkdir(exist_ok=True)
        (DOCS/folder/'index.html').write_text(f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer">
<link rel="canonical" href="{URL}"><meta http-equiv="refresh" content="0;url=../#start">
<title>AI Wrapped · Agent Skill</title></head><body><a href="../#start">前往 AI Wrapped，获取 Agent Skill</a></body></html>
''',encoding='utf8')
    (DOCS/'prompt.txt').write_text('AI Wrapped · Agent Skill\n'+CALL+'\n',encoding='utf8')
    print('Template',design.revision(parts),'· Skill',len(data),'bytes')


if __name__=='__main__':
    main()
