"""Author the yearbook as HTML. Source references stay in this private working copy.

The draft is never executed. Only text and a few named source attributes are
read, then escaped again into an independently verified publication template.
"""
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

from story_seed import COMMON, seed

LABELS = {
    'name':'私人称呼', 'title':'两行年题', 'subtitle':'封面引子',
    'first_head':'开篇题目', 'first_tag':'开篇短句', 'first_action':'展开追问',
    'months_head':'逐月标题','work_head':'项目标题','night_tag':'星图来源',
    'night_head':'星图标题','night_note':'点亮后揭晓','badge':'公开称号','ending':'年度寄语',
    'wish':'明年祝愿','letter_title':'信的标题','letter':'逐字保留段落','letter_from':'署名',
    'share':'明信片上的公开短句','echo':'已统计的关键词',
}
PREFIX = '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"/>
<title>AI Wrapped · 私人编辑稿</title>
<style>body{max-width:40em;margin:auto;padding:2em;color:#092348;background:#faf4e5;font:17px/1.7 system-ui}h1,h2{font-family:serif}p,blockquote,pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#b73216}blockquote{margin:1em;padding-left:1em;border-left:3px solid #ca3819}</style>
</head><body>
'''


def document(story):
    full = story.get('edition','full') == 'full'
    attr = lambda x: escape(str(x),quote=True)
    rows = ['<article data-edition="{}"{}>'.format(
        'full' if full else 'short',
        f' data-source="{attr(story["main"])}" data-focus="{attr(story["focus"])}"' if full else '')]
    def copy(key):
        tag = 'h1' if key=='title' else 'h2' if key.endswith(('_head','_title')) else 'p'
        rows.extend([f'<small>{LABELS[key]}</small>',
                     f'<{tag} data-copy="{key}">{escape(story[key])}</{tag}>'])
    def quote(field,kind,item):
        ref = f'data-id="{attr(item["id"])}"'
        if item.get('conversation'):
            ref += f' data-thread="{attr(item["conversation"])}"'
        rows.append(f'<blockquote {field}="{attr(kind)}" {ref}>{escape(item["quote"])}</blockquote>')
    def pair(field,kind,text):
        rows.append(f'<p {field}="{attr(kind)}">{escape(text)}</p>')
    for key in ('name','title','subtitle'):
        copy(key)
    quote('data-quote','intro',story['quotes']['intro'])
    for key in ('first_head','first_tag'):
        copy(key)
    if full:
        copy('first_action')
        quote('data-quote','again',story['quotes']['again'])
        copy('months_head')
        for item in story['months']:
            quote('data-month',item['label'],item)
            if item.get('reply'):
                quote('data-reply-to',item['id'],item['reply'])
        copy('echo')
        for role,terms in zip(('user','assistant'),story['terms']):
            pair('data-terms',role,'\n'.join(terms))
        for topic in story.get('topics',[]):
            pair('data-topic',topic['name'],'\n'.join(topic['terms']))
        quote('data-quote','idea',story['quotes']['idea'])
        copy('work_head')
        for tag,body in story['trail']:
            pair('data-trail',tag,body)
        copy('night_tag')
    quote('data-quote','sky',story['quotes']['sky'])
    copy('night_head')
    copy('night_note')
    quote('data-quote','last',story['quotes']['last'])
    for key in ('ending','wish','letter_title','letter','letter_from','badge','share'):
        copy(key)
    for tag,body in story['notes']:
        pair('data-note',tag,body)
    for ref in story.get('support',[]):
        rows.append(f'<span data-support="{attr(ref)}"></span>')
    return PREFIX+'\n'.join(rows)+'\n</article></body></html>\n'


def parse(text):
    if len(text)>512000 or '<!' in text.removeprefix('<!doctype html>'):
        raise ValueError('Use only the generated private HTML and plain text')
    try:
        root = ET.fromstring(text.removeprefix('<!doctype html>'))
    except ET.ParseError as err:
        raise ValueError(f'Check the HTML draft at line {err.position[0]}. Escape &, < and > inside text.') from None
    article = root.findall('./body/article')
    if len(article)!=1:
        raise ValueError('Expected one generated HTML article')
    article = article[0]
    mode = article.get('data-edition')
    if mode not in ('full','short'):
        raise ValueError('Unknown edition')
    s = dict(edition=mode, quotes={}, months=[], support=[], notes=[])
    terms = {}
    if mode=='full':
        s.update(main=article.get('data-source'),focus=int(article.get('data-focus','0')),topics=[],trail=[])
        if s['main'] not in ('codex','chatgpt'):
            raise ValueError('Choose a primary source')
    for el in article:
        value = el.text or ''
        a = el.attrib
        if list(el) or el.tag not in ('p','blockquote','h1','h2','span','small'):
            raise ValueError('Use plain text and line breaks in the generated elements')
        if el.tag=='small':
            continue
        if 'data-copy' in a:
            key=a['data-copy']
            if key not in LABELS or key in s:
                raise ValueError('Unknown or repeated copy field')
            s[key]=value
        elif 'data-reply-to' in a:
            if (mode!='full' or el.tag!='blockquote' or not s['months'] or
                    a['data-reply-to']!=s['months'][-1]['id'] or 'reply' in s['months'][-1]):
                raise ValueError('Place one optional reply directly after its monthly question')
            s['months'][-1]['reply']=dict(id=a['data-id'],quote=value,conversation=a.get('data-thread'))
        elif 'data-quote' in a or 'data-month' in a:
            item=dict(id=a['data-id'],quote=value,conversation=a.get('data-thread'))
            if 'data-month' in a:
                s['months'].append(dict(item,label=a['data-month']))
            else:
                key=a['data-quote']
                if key in s['quotes']:
                    raise ValueError('Repeated quote field')
                s['quotes'][key]=item
        elif 'data-terms' in a:
            terms[a['data-terms']]=value.splitlines()
        elif 'data-topic' in a:
            s['topics'].append(dict(name=a['data-topic'], terms=value.splitlines()))
        elif 'data-trail' in a:
            s['trail'].append([a['data-trail'],value])
        elif 'data-note' in a:
            s['notes'].append([a['data-note'],value])
        elif 'data-support' in a:
            s['support'].append(a['data-support'])
        else:
            raise ValueError('Unknown HTML draft element')
    required=set(COMMON)
    quotes={'intro','sky','last'}
    if mode=='full':
        required.update(['first_action','work_head','months_head','night_tag','echo'])
        quotes.update(['again','idea'])
        s['terms']=[terms.get(role,[]) for role in ('user','assistant')]
        if not s['months'] or not s['trail']:
            raise ValueError('Full edition needs monthly and project passages')
    if set(s['quotes'])!=quotes or not required.issubset(s) or (mode=='short' and s['months']):
        raise ValueError('Missing or unexpected passages for this edition')
    return s


def create(root, out=None, edition='auto', source=None):
    story = seed(root,edition,source)
    path = Path(out or root/'draft.html')
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with path.open('x',encoding='utf-8') as f:
        f.write(document(story))
    return story['edition']
