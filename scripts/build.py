"""Generate a self-contained yearbook from selected, checked facts. No raw input in HTML."""
import argparse,base64,html,json,os,re,sys,subprocess
from datetime import date
from pathlib import Path
from string import Template
from analyze import put
import art
import play

ASSETS=Path(__file__).resolve().parent.parent/'assets'
def esc(t):
    return html.escape(str(t),quote=True)
def lines(t):
    return esc(t).replace('\n','<br>')
def num(n):
    return f'{n:,}'
def short(d):
    return d[5:10].replace('-','.')
def source(r):
    return {'codex':r.get('device'),'chatgpt':'ChatGPT','chatgpt_excerpt':'ChatGPT 摘录','chatgpt_memory':'账号记忆','codex_memory':'Codex 记忆'}.get(r['source'],'补充记录')
def vet(t):
    if len(t)>180 or re.search(r'(?i)https?://|[\w.+-]+@[\w.-]+\.|(/Users/|[A-Z]:[\\/])|\b(?:sk-|ghp_|eyJ)\w{10}|\d{10,}|\[redacted\]',t):
        raise ValueError('Do not publish long, identifying or credential-like passages')
    return t
def verified(story,records):
    lookup={r['id']:r for r in records}
    used=set()
    def check(item):
        text=vet(item['quote'])
        r=lookup.get(item['id'])
        if r is None and item.get('conversation'):
            relevant=[rec for rec in records if rec['source']=='chatgpt' and rec['role']=='user'
                      and rec['conversation']==item['conversation'] and text in rec['text']]
            if len(relevant)==1: r=relevant[0]
        if r is None: raise ValueError('Source changed. Reselect or rebind the quote from verified records.')
        if not text.strip() or r['role']!='user' or text not in r['text']:
            raise ValueError('Quote not present in that user message')
        if text in used: raise ValueError('Repeated passage')
        used.add(text)
        return dict(quote=text,day=r.get('date'),time=r.get('time'),source=source(r))
    quotes={k:check(v) for k,v in story['quotes'].items()}
    months={}
    for m in story['months']:
        match=check(m)
        if not match['day']: raise ValueError('Month story lacks a date')
        idx=int(match['day'][5:7])
        if idx in months: raise ValueError('Repeating month')
        months[idx]={**match,'label':vet(m['label'])}
    for key in story.get('support',[]):
        if key not in lookup: raise ValueError('Supporting message is missing')
    return quotes,months

def bars(values):
    peak=max(values) or 1
    return ''.join(f'<i style="--v:{v/peak:.5f}" class="{"peak" if v==peak else ""}"><b></b><small>{i+1:02}</small></i>' for i,v in enumerate(values))

def calendar_strip(d):
    start=date.fromisoformat(d['streak_start'])
    end=date.fromisoformat(d['streak_end'])
    seq=[v for k,v in d['daily'].items() if start<=date.fromisoformat(k)<=end]
    return ''.join(f'<span style="--a:{.37+.63*(v/max(seq))**.5:.2f}"></span>' for v in seq)

def cloud(d,role,terms):
    freq=d['word_hits'][role]
    data=[(t,freq[t]) for t in terms if t in freq]
    if not data: data=list(freq.items())[:10]
    biggest=max([n for _,n in data] or [1])
    return ''.join(f'<span style="--s:{.43+.57*(n/biggest)**.65:.3f}">{esc(t)}<small>{num(n)}</small></span>' for t,n in data)

def seasons(game,label):
    rows=[]
    for quarter in game['quarters']:
        total,leader=quarter['total'],quarter['leader']
        best=max(quarter['topics'],key=lambda topic:topic['count'])
        value=f'{best["share"]}% · {num(best["count"])} / {num(total)} 条' if leader else (
            f'{num(total)} 条均未命中' if total else '没有可统计的发言')
        rows.append(f'<li><i>Q{quarter["quarter"]}</i><span>{esc(leader or "—")}<small>{value}</small></span></li>')
    terms=''.join(f'<p><strong>{esc(name)}</strong>　{esc("、".join(group))}</p>'
                  for name,group in game['method']['topics'].items())
    return f'''<div class="seasons"><b>季度话题冠军　·　{label}</b>
    <ol>{"".join(rows)}</ol>
    <p class="fine">每季用命中某组关键词的消息数，除以该季可归年的个人发言数。多组并列时，各组占比相同。没有命中就留空。</p>
    <details><summary>查看季度词表</summary>{terms}
    <p>去掉网址和围栏代码块后匹配。各组可以重叠，占比只反映这批记录里的提及频率。下面的逐月图使用各自标注的词表。</p></details></div>'''

def game_page(game,label):
    hours=game['clock']['hours']
    peak=max(hours)
    if not peak:
        raise ValueError('Need a verified timestamp for the activity clock')
    winners=[i for i,n in enumerate(hours) if n==peak]
    times='、'.join(f'{i:02}' for i in winners)
    result=f'{times} 时{"并列第一，各" if len(winners)>1 else "最多，"}{num(peak)} 条。'
    if len(winners)==24: result=f'全天每个小时都是 {num(peak)} 条。'
    spokes=[]
    for i,n in enumerate(hours):
        spokes.append(f'''<g transform="rotate({15*i} 150 150)">
          <path d="M150 85V41" class="track"/>
          <path d="M150 85V{85-44*n/peak:.2f}" class="reading {'hot' if n==peak else ''}"/>
          <path d="M150 29V{17 if i%3==0 else 24}" class="tick"/></g>''')
    # Reserve the hour chart for the quiz. Very small samples may have no other facts.
    cards=[card for card in game['boxes'] if card['kind']!='peak']
    if not cards:
        cards=[dict(kind='dates',title='留下文字的日子',value=game['totals']['dates'],unit='天',
                    caption='这些日子里，你至少发来过一条文字消息。')]
    facts=''.join(f'''<article data-fact="{esc(c["kind"])}"><b>{esc(c["title"])}</b>
       <strong>{num(c["value"])}<small>{esc(c["unit"])}</small></strong><p>{esc(c["caption"])}</p></article>''' for c in cards)
    return f'''<div class="split playgrid">
      <div class="question"><div class="kicker">08　 /　{label} · 24 小时竞猜</div><h2>哪一个小时，<br>你发言最多？</h2></div>
      <div class="clock">
        <svg viewBox="0 0 300 300" aria-hidden="true">
          <circle cx="150" cy="150" r="121" fill="none" stroke="currentColor" opacity=".3"/>
          {''.join(spokes)}
          <g text-anchor="middle"><text x="150" y="13">00</text><text x="289" y="155">06</text>
          <text x="150" y="298">12</text><text x="11" y="155">18</text>
          <text x="150" y="151" class="dialtime">{winners[0]:02}:00</text>
          <text x="150" y="176" class="dialnote">{num(peak)} 条</text></g>
          <path id="needle" transform="rotate({15*winners[0]} 150 150)" d="M143 94L150 83L157 94Z"/></svg>
        <input id="hour" aria-label="选择小时" type="range" min="0" max="23" value="12" data-values="{','.join(map(str,hours))}">
      </div>
      <div class="quizbody">
        <div role="status" class="answer"><p class="hint">拖动滑块选一个小时，看看你猜对了没。</p>
        <p class="solution"><b id="verdict"></b>{result}</p></div>
        <div class="actions"><button id="guess">揭晓答案</button><button id="draw" aria-haspopup="dialog">抽回忆盲盒 ✦</button></div>
        <p class="fine">{num(sum(hours))} 条有时刻的发言 · {esc(game['method']['timezone'])}</p>
        <div class="factlist">{facts}</div>
      </div></div>'''

def embedded_card(yr,s):
    """Render the actual artwork before delivery, even for script-blocking mobile viewers."""
    model=dict(year=yr,badge=vet(s['badge']),share=vet(s['share']))
    try:
        r=subprocess.run(['node',str(ASSETS.parent/'scripts/postcard.mjs')],
                 input=json.dumps(model).encode('utf8'),capture_output=True,check=True,timeout=50)
        url=r.stdout.decode('ascii')
        if not re.fullmatch('data:image/png;base64,[A-Za-z0-9+/=]+',url):
            raise ValueError('Invalid card render')
        return url
    except (OSError,subprocess.SubprocessError):
        import static_card
        print('PNG renderer unavailable, embedding a standalone vector postcard.',file=sys.stderr)
        svg=static_card.render(yr,s['badge'],s['share'])
        return 'data:image/svg+xml;base64,'+base64.b64encode(svg.encode('utf-8')).decode('ascii')

def share_page(yr,s,number):
    uri=embedded_card(yr,s)
    badge=esc(vet(s['badge']))
    share=esc(vet(s['share']))
    guide='https://rikka314.github.io/ai-wrapped/ai/'
    repo='https://github.com/rikka314/ai-wrapped'
    return f'''<div class="split sendgrid">
      <div class="sendtitle"><div class="kicker">{number:02}　 /　分享这一年</div><h2>寄一张明信片。</h2>
      <p class="caption">把图片或链接发给自己的 AI，<br>说「也给我做一份年度报告」。</p></div>
      <div class="postcard">
      <img id="shareImage" width="1080" height="1920" src="{uri}" alt="{yr} 年度明信片，{badge}。{share} 把图片发给你的 AI，说「也给我做一份」。"></div>
      <div class="sendactions">
        <div class="actions"><button id="savePNG">保存图片 ↓</button><button id="copyURL" data-url="https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt">复制链接</button></div>
        <p class="fine" id="shareStatus" role="status">长按可保存明信片。完整报告请留给自己。</p>
        <a id="guide" href="{guide}" target="_blank" rel="noopener noreferrer">{guide}</a>
        <a id="repo" href="{repo}" target="_blank" rel="noopener noreferrer">GitHub　/　rikka314/ai-wrapped ↗</a>
      </div></div>'''

def letter_page(yr,s,number):
    """Private correspondence is never supplied to the share renderer."""
    title=esc(vet(s.get('letter_title',f'给 {yr+1} 年底的你')))
    by=esc(vet(s.get('letter_from','AI')))
    body=esc(s['letter'].strip())
    return f'''<div class="mailwrap">
    <div class="mailhead"><span>10　 /　AI 写给你的一封信</span><span>{yr} → {yr+1}</span></div>
    <div class="stationery">
      <button id="unseal" type="button" aria-expanded="false" aria-controls="letterText">
        <span class="envelope"><i class="seal">{art.plane()}</i><b>{title}</b></span>
        <span class="openhint">点击拆信</span>
      </button>
      <article id="letterText" tabindex="-1" aria-labelledby="address">
        <div class="airmark" aria-hidden="true"><span>PAR AVION</span>{art.plane()}</div>
        <h2 id="address">{title}</h2>
        <div class="lettercopy">{body}</div>
        <p class="autograph">{by}</p>
      </article>
    </div>
    <div class="mailtools"><button id="fold">收好这封信</button><button data-jump="{number+1}">分享明信片 ↓</button></div>
    </div>'''


def render(stats,records,s,music):
    if '待编辑' in json.dumps(s,ensure_ascii=False): raise ValueError('Review every placeholder before generating')
    q,months=verified(s,records)
    yr=stats['year']
    sources=stats['sources']
    flag=not all(stats['observed'].values()) or not sources.get('chatgpt/export',{}).get('user')
    main=s.get('main','codex')
    d=sources['chatgpt/dated' if main=='chatgpt' else main]
    label={'codex':'Codex','chatgpt':'ChatGPT'}[main]
    if not d['timed'] or not d['active_days']: raise ValueError('Need dated primary text before building')
    primary='样本版' if flag else '已读记录'
    people=d['user']; day=d['active_days']
    hours=d['hours']; h=hours.index(max(hours))
    mon=d['months']; m=mon.index(max(mon))+1
    game=play.derive(records,stats,main)
    detail=seasons(game,label)
    for item in s.get('topics',[]):
        terms=[vet(term) for term in item['terms'] if term.strip()]
        if not terms: continue
        val=[0]*12
        for r in records:
            if r['source']==main and r['role']=='user' and r.get('date') and any(t.casefold() in r['text'].casefold() for t in terms):
                val[int(r['date'][5:7])-1]+=1
        if max(val):
            topmonth=val.index(max(val))+1
            detail+=f"""<div><b>{esc(vet(item["name"]))}　·　{num(sum(val))} 条</b><p>高点在 {topmonth} 月，{max(val)} 条</p><div class="bars" aria-hidden="true">{bars(val)}</div><p class="fine">{esc(' / '.join(terms))}</p></div>"""
    topicbutton='<button type="button" id="topic" aria-haspopup="dialog">话题轨迹 ↗</button>' if detail else ''

    title=lines(vet(s['title']))
    name=esc(vet(s['name']))
    top=f'''<div class="mast"><span class="logo">{art.svg('0 0 32 32','<path fill="currentColor" d="M1 14L31 3 19 29 13 19 21 12 10 18ZM13 22L14 29 17 25Z"/>')} AI WRAPPED</span><span class="bar"></span>{yr}</div>'''
    quote=lambda k:'「'+esc(q[k]['quote'])+'」'
    def stamp(k):
        row=q[k]
        date_label=short(row['day']) if row['day'] else ''
        return esc(f"{date_label}  /  {row['source']}")
    def date_tag(d):
        return short(d).replace('.',' / ')
    chap=[]
    def section(cls,name,inside):
        n=len(chap)+1
        chap.append((name,f'<section class="page {cls}" id="s{n}" aria-label="{n} · {esc(name)}"><div class="pagebody">{inside}</div></section>'))
    title_html=f'<h1>{title}</h1>'
    sub=f'<p class="caption">{lines(vet(s["subtitle"]))}</p>'
    scene='<div class="sky">'+art.sky()+'</div>'+art.landscape()
    section('cover paper','封面',f'''{scene}<div class="lead"><div class="edition"><span>{name}</span> 的 AI 年度回顾</div>{title_html}{sub}</div>
    <button type="button" class="start" data-jump="2">出发 <span aria-hidden="true">↓</span></button>
    <span class="serial">VOL. {str(yr)[-2:]}　 /　 {primary}</span>''')
    intro=q['intro']; when=esc((intro.get('time') or '')[:16].replace('T','　').replace('-','.'))
    section('find coral','最初一问',f'''<div class="split"><div><div class="kicker">01　 /　{stamp('intro')}</div>
    <h2>{lines(s['first_head'])}</h2><blockquote>{quote('intro')}</blockquote>
    <p class="fine">{when}　{esc(s['first_tag'])}</p>
    <details class="aside"><summary>{esc(s['first_action'])}</summary><p>{quote('again')}</p></details></div>
    <div class="spec">{art.seed()}<small>FIG. 01　 /　意象插图</small></div></div>''')
    facts=''.join(f'<div><strong>{num(v["user"])}</strong><small>{esc(key.split("/",1)[1])}</small></div>' for key,v in sources.items() if key.startswith(main+'/') and key!='chatgpt/dated' and main=='codex')
    if len(facts)>600: facts=''
    section('numbers blue','两端的字句',f'''<div class="split"><div><div class="kicker">02　 /　{label} · 你的文字消息</div>
    <h2 class="display" data-count="{people}">{num(people)}</h2>
    <p class="bigline">写在 {num(d['conversations'] or 0)} 个会话里。</p>
    <div class="pair">{facts}</div></div>
    <div class="figure"><div class="chartitle"><span>每月消息</span><span>单位 · 条</span></div>
    <div class="bars" role="img" aria-label="按月统计，{esc('，'.join(str(v) for v in mon))}">{bars(mon)}</div>
    <label class="slider"><output id="result" for="month">{m} 月　{num(mon[m-1])} 条</output><input id="month" aria-label="查询各月消息数" type="range" min="1" max="12" value="{m}" data-values="{','.join(map(str,mon))}"></label>
    </div></div>''')
    section('rhythm paper','最长的连续记录',f'''<div class="split"><div><div class="kicker">03　 /　{label} · 活跃日历</div>
    <h2>最长的一次，<br>连续 <em>{d['streak']}</em> 天。</h2>
    <p class="caption">这一年，你有 {day} 天在这里写下文字。</p></div>
    <div class="gridfigure"><div class="dates"><b>{date_tag(d['streak_start'])}</b> <i></i> <b>{date_tag(d['streak_end'])}</b></div>
    <div class="streak" style="--cols:{min(12,max(4,round((d['streak']*2)**.5)))}" aria-hidden="true">{calendar_strip(d)}</div>
    <p class="fine">一格一天，方块标出每满一周的那天。</p></div></div>''')
    alt=next(iter(sorted(months)),None)
    if alt is None: raise ValueError('Choose at least one dated monthly event')
    selected=int(s.get('focus',alt))
    selector='';panes='';printyears=''
    for k,row in sorted(months.items()):
        on=k==selected
        selector+=f'<button type="button" data-month="{k}" aria-pressed="{str(on).lower()}"><b>{k:02}</b>{esc(row["label"])}</button>'
        panes+=f"""<div data-memory="{k}" {'' if on else 'hidden'}><p class="kicker">{short(row['day'])}　·　{esc(row['source'])}</p><blockquote>「{esc(row['quote'])}」</blockquote></div>"""
        printyears+=f'<p><b>{k:02}</b>{esc(row["quote"])}</p>'
    section('months paper','逐月翻看',f'''<div class="split"><div><div class="kicker">04　 /　原话选集</div><h2>{lines(s['months_head'])}</h2>
    <div class="tickets">{selector}</div></div><div class="sheet" aria-live="polite">{panes}</div><div class="printmonths">{printyears}</div></div>''')
    cloud_markup=''.join(f'<div class="cloud" data-cloud="{i}" {"hidden" if i else ""}>{cloud(d,r,s["terms"][i])}</div>' for i,r in enumerate(('user','assistant')))
    key=s['echo']
    if not key: key=next(iter(d['word_hits']['user']),None)
    if key is None or not d['word_hits']['user'].get(key): raise ValueError('Use --terms to include a word in the measured vocabulary')
    if d['standalone'].get(key,0)>1:
        echo_copy=f'你有 {num(d["standalone"][key])} 条消息，<br>只写了这{ {1:"一",2:"两",3:"三",4:"四"}.get(len(key),str(len(key))) }个字。'
    else:
        echo_copy=f'你在 {num(d["word_hits"]["user"][key])} 条消息里用过它。'
    section('words paper','你和 AI 的口头禅',f'''<div class="split"><div>
    <div class="kicker">05　 /　{label} · 双向词云</div><h2>「{esc(key)}」</h2><p class="bigline">{echo_copy}</p>
    <div class="switch"><button data-side="0" aria-pressed="true">你说</button><button data-side="1" aria-pressed="false">AI 回</button>{topicbutton}</div>
    </div><div><div class="cloudzone">{cloud_markup}</div><p class="fine">数字表示包含该词的消息条数。</p></div></div>''')
    milestones=''.join(f'<li><b>{esc(t)}</b><span>{esc(v)}</span></li>' for t,v in s['trail'])
    section('work paper','一个想法的去向',f'''<div class="split"><div><div class="kicker">06　 /　{stamp('idea')}</div><h2>{lines(s['work_head'])}</h2>
    <blockquote>{quote('idea')}</blockquote></div><ol class="timeline">{milestones}</ol></div>''')
    section('night ink','抬头以后',f'''<div class="split"><div><div class="kicker">07　 /　{esc(s['night_tag'])}</div>
    <h2>{lines(s['night_head'])}</h2><blockquote>{quote('sky')}</blockquote>
    <p class="reveal">{lines(s['night_note'])}</p></div><button class="look" aria-label="点亮星图，揭开下一段故事" aria-pressed="false">{art.stars()}<span>轻点星光</span></button></div>''')
    section('game blue','时钟竞猜与回忆盲盒',game_page(game,label))
    closing_at=len(chap)
    has_letter=bool(s.get('letter','').strip())
    mail_cta='去收信' if has_letter else '分享明信片'
    section('end paper','写给明年',f'''{scene}<div class="letter"><div class="kicker">09　 /　{stamp('last')}　·　{esc(vet(s['badge']))}</div>
    <h2>{quote('last')}</h2><p>{lines(s['ending'])}</p><p class="signed">{lines(s['wish'])}</p>
    <div class="endnav"><button data-jump="11">{mail_cta} ↓</button><button data-note>数据说明 ↗</button></div></div>''')
    if has_letter:
        section('mail paper','AI 写给你的一封信',letter_page(yr,s,len(chap)+1))
    section('send paper','分享明信片',share_page(yr,s,len(chap)))
    notes=[]
    notes.append(('统计截止',stats['until_exclusive'][:16].replace('T',' ')+' 前，'+stats['timezone']+'。按消息时间归年。缺时间的原文只计入阅读样本。'))
    notes.append((label+' · 文本','你写下 '+num(d['characters']['user'])+' 个非空白字符，含粘贴材料。助手 '+num(d['assistant'])+' 段文字，含 '+num(d['characters']['assistant'])+' 个非空白字符。'))
    notes.append(('发言节奏',f'{h:02} 时段最多，{max(hours)} 条。最长会话含 {d["max_messages"]} 条用户消息。{d["question_marks"]} 条含问号，消息数不等于问题数。'))
    if 'chatgpt' in sources:
        for k,t in [('chatgpt/browser','ChatGPT · 网页'),('chatgpt/export','ChatGPT · 导出'),('chatgpt_excerpt','旧报告 · 独立样本')]:
            if k in sources:
                r=sources[k]
                notes.append((t, (f'{r["conversations"]} 个含用户文字的会话，' if r['conversations'] else '')+f'{num(r["user"])} 条用户文字，{num(r["assistant"])} 条回复。其中 {r["timed"]} 条用户文字有时间。'))
    mem='、'.join(f'{k.split("/")[-1]} {v} 份' for k,v in stats['memories'].items() if k.startswith('codex_memory/'))
    account=sum(v for k,v in stats['memories'].items() if k.startswith('chatgpt_memory/'))
    if account: mem+=('，' if mem else '')+f'ChatGPT {account} 条（含摘要）'
    if mem:notes.append(('记忆快照',mem+'。仅供理解偏好，未计作发言。'))
    notes.append(('去重与清理',f'按来源和消息标识去重。隔离 {len(stats["quarantined_minutes"])} 个批量时间段，共 {num(stats["excluded"].get("bulk_clock",0))} 条。剔除工具调用和已识别的自动文本。'))
    if d['same_day_devices']:
        notes.append(('跨设备',f'{d["same_day_devices"]} 天里，至少两台电脑都有你的 Codex 发言。'))
    notes.extend(s['notes'])
    if not all(stats['observed'].values()):
        notes.append(('缺少的来源','、'.join(k for k,v in stats['observed'].items() if not v)))
    meta=''.join(f'<div><b>{esc(t)}</b><p>{esc(v)}</p></div>' for t,v in notes)
    nav=''.join(f'<button data-jump="{n}"><span>{n:02}</span> {esc(nm)}</button>' for n,(nm,_) in enumerate(chap,1))
    poster=f'''<aside id="poster" aria-label="分享海报">{scene}{top}<div class="posterlead"><h2>{title}</h2><p>{lines(vet(s['share']))}</p></div><div class="postercopy">{yr}　 /　 {esc(vet(s["badge"]))}</div></aside>'''
    sound=''
    if music:
        kind={'.mp3':'mpeg','.m4a':'mp4','.wav':'wav','.ogg':'ogg'}[music.suffix.lower()]
        sound=f'<audio preload="none" loop id="music" src="data:audio/{kind};base64,{base64.b64encode(music.read_bytes()).decode()}"></audio>'
    if selected not in months: raise ValueError('Initial month is unavailable')
    return Template((ASSETS/'book.html').read_text(encoding='utf-8')).substitute(
        title=esc(s['title'].replace('\n',''))+' · '+str(yr),css=(ASSETS/'book.css').read_text(encoding='utf-8'),
        js=(ASSETS/'book.js').read_text(encoding='utf-8'),sections=''.join(v for _,v in chap[:closing_at]),closing=''.join(v for _,v in chap[closing_at:]),brand=top,
        poster=poster,notes=meta,nav=nav,topics=detail,sound=sound,year=yr)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',required=True,type=Path)
    p.add_argument('--story',required=True,type=Path)
    p.add_argument('--music',type=Path)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    load=lambda path:json.loads(path.read_text(encoding='utf-8'))
    stats=load(a.private/'metrics.json')
    content=render(stats,load(a.private/'evidence.json'),load(a.story),a.music)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'Report.html').write_text(content,encoding='utf-8')
    put(a.out/'Metrics.json',stats)

if __name__=='__main__': main()
