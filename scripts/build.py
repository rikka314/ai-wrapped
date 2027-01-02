"""Generate a self-contained yearbook from selected, checked facts. No raw input in HTML."""
import base64,calendar,html,json,re,sys,subprocess
from datetime import date
from pathlib import Path
from string import Template
import art
import design
import dialogue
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

IDENTIFYING=re.compile(
    r'(?i)https?://|[\w.+-]+@[\w.-]+\.|/Users/|/home/|[A-Z]:[\\/]|\b(?:sk-|ghp_|eyJ)\w{10}|\d{10,}|\[redacted\]')


def vet(t):
    if len(t)>180 or IDENTIFYING.search(t):
        raise ValueError('Do not publish long, identifying or credential-like passages')
    return t
def verified(story,records):
    lookup={}
    for r in records:
        key=r['id']
        lookup[key]=r if key not in lookup else None
    used=set()
    def in_thread(r,cid):
        return r.get('conversation')==cid or (r['source']=='chatgpt' and r.get('origin')=='export'
                                              and cid in r.get('also_in',[]))
    def check(item):
        text=vet(item['quote'])
        r=lookup.get(item['id'])
        if item['id'] in lookup and r is None:
            raise ValueError('Ambiguous evidence identifier. Resolve the collision before publishing.')
        if r and item.get('conversation') and not in_thread(r,item['conversation']):
            raise ValueError('The evidence belongs to another conversation.')
        if r is None and item.get('conversation'):
            relevant=[rec for rec in records if rec['source']=='chatgpt' and rec['role']=='user'
                      and in_thread(rec,item['conversation']) and text in rec['text']]
            if len(relevant)==1: r=relevant[0]
        if r is None: raise ValueError('Source changed. Reselect or rebind the quote from verified records.')
        if not text.strip() or r['role']!='user' or text not in r['text']:
            raise ValueError('Quote not present in that user message')
        if text in used: raise ValueError('Repeated passage')
        used.add(text)
        return dict(quote=text,day=r.get('date'),time=r.get('time'),source=source(r))
    quotes={k:check(v) for k,v in story['quotes'].items()}
    months={}
    replies=any('reply' in row for row in story.get('months',[]))
    links=dialogue.adjacent(records) if replies else {}
    for m in story.get('months',[]):
        match=check(m)
        if not match['day']: raise ValueError('Month story lacks a date')
        idx=int(match['day'][5:7])
        if idx in months: raise ValueError('Repeating month')
        months[idx]={**match,'label':vet(m['label'])}
        if 'reply' in m:
            months[idx]['reply']=dialogue.checked(m,links,vet)
    for key in story.get('support',[]):
        if not lookup.get(key): raise ValueError('Supporting message is missing or ambiguous')
    return quotes,months

def bars(values):
    peak=max(values) or 1
    return ''.join(f'<i style="--v:{v/peak:.5f}" class="{"peak" if v==peak else "" if v else "zero"}"><b></b><small>{i+1:02}</small></i>' for i,v in enumerate(values))

def monthly_page(sources,main,layout):
    """Display each source's dated user messages and compare only observed calendar days."""
    names={'codex':'Codex','chatgpt':'ChatGPT'}
    data={}
    for key in [main,*[k for k in names if k!=main]]:
        summary=sources.get(key+'/dated',sources.get(key,{}))
        if summary.get('dated'):
            data[key]=summary
    primary=data[main]['months']
    shared=set()
    if len(data)>1:
        shared=data['codex']['daily'].keys() & data['chatgpt']['daily'].keys()
    per_month=[sum(int(day[5:7])==m for day in shared) for m in range(1,13)]
    # Prefer a full shared calendar month, including February in leap years.
    full=[]
    if shared:
        year=int(min(shared)[:4])
        full=[i for i,n in enumerate(per_month,1) if n==calendar.monthrange(year,i)[1]]
    highlight=full or list(range(1,13))
    selected=max(highlight,key=lambda n:(per_month[n-1],primary[n-1]))
    panels=[]
    controls=[]
    for key,d in data.items():
        label=names[key]
        active=key==main
        values=d['months']
        if sum(values)!=d['dated'] or len(values)!=12:
            raise ValueError('Monthly counts must match dated user messages')
        devices=[(v['dated'],name.split('/',1)[1]) for name,v in sources.items()
                 if key=='codex' and name.startswith('codex/') and name!='codex/dated' and v['dated']]
        facts=[(d['active_days'],'活跃天数'),(d['streak'],'最长连续天数')]
        if len(devices)==2 and all(len(device)<=10 for _,device in devices) and sum(v for v,_ in devices)==d['dated']:
            facts=devices
        details=''.join(f'<div><strong>{num(value)}</strong><small>{esc(title)}</small></div>' for value,title in facts)
        caption=(f'写在 {num(d["conversations"])} 个会话里。' if d.get('conversations') else
                 f'分布在 {num(d["active_days"])} 天里。')
        if key=='chatgpt' and d.get('conversations') and d.get('assistant'):
            caption=f'{num(d["conversations"])} 段对话，{num(d["assistant"])} 条回复。'
        if key=='chatgpt' and not sources.get('chatgpt/export',{}).get('dated'):
            label+=' 选读'
        panels.append(Template(layout['monthly.html']).substitute(
            current=' current' if active else '',source=key,label=label,count=d['dated'],total=num(d['dated']),
            caption=caption,facts=details,summary='，'.join(f'{i} 月 {v} 条' for i,v in enumerate(values,1)),
            bars=bars(values),prefix='' if active else 'other-',month=selected,amount=num(values[selected-1]),
            values=','.join(map(str,values))))
        controls.append(f'<button type="button" aria-controls="ledger-{key}" aria-pressed="{str(active).lower()}">{names[key]}</button>')
    if len(panels)==1:
        return panels[0]
    return f'''<div class="ledgers">
      <div class="sourceTabs" role="group" aria-label="切换消息来源">
        <span class="kicker">02　 /　你的文字消息</span>{"".join(controls)}
      </div>
      {"".join(panels)}
      <p class="overlap fine">两边都有发言　<strong>{len(shared)} 天</strong><span data-overlap="{','.join(map(str,per_month))}" data-full="{','.join(map(str,full))}"></span></p>
    </div>'''

def calendar_strip(d):
    start=date.fromisoformat(d['streak_start'])
    end=date.fromisoformat(d['streak_end'])
    seq=[v for k,v in d['daily'].items() if start<=date.fromisoformat(k)<=end]
    return ''.join(f'<span style="--a:{.37+.63*(v/max(seq))**.5:.2f}"></span>' for v in seq)

def cloud(d,role,terms):
    freq=d['word_hits'][role]
    data=[(t,freq[t]) for t in terms if t in freq]
    if not data: data=list(freq.items())[:10]
    if not data: return '<p class="fine">这部分记录里没有命中所选词语。</p>'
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

def embedded_card(yr,s,vector=False):
    """Render the actual artwork before delivery, even for script-blocking mobile viewers."""
    model=dict(year=yr,badge=vet(s['badge']),share=vet(s['share']))
    try:
        if vector: raise OSError('Vector edition')
        r=subprocess.run(['node',str(ASSETS.parent/'scripts/postcard.mjs')],
                 input=json.dumps(model).encode('utf8'),capture_output=True,check=True,timeout=50)
        url=r.stdout.decode('ascii')
        if not re.fullmatch('data:image/png;base64,[A-Za-z0-9+/=]+',url):
            raise ValueError('Invalid card render')
        return url
    except (OSError,subprocess.SubprocessError):
        import static_card
        if not vector: print('PNG renderer unavailable, embedding a standalone vector postcard.',file=sys.stderr)
        svg=static_card.render(yr,s['badge'],s['share'])
        return 'data:image/svg+xml;base64,'+base64.b64encode(svg.encode('utf-8')).decode('ascii')

def share_page(yr,s,number,layout,vector=False):
    uri=embedded_card(yr,s,vector)
    badge=esc(vet(s['badge']))
    share=esc(vet(s['share']))
    guide='https://rikka314.github.io/ai-wrapped/'
    repo='https://github.com/rikka314/ai-wrapped'
    return Template(layout['postcard.html']).substitute(number=f'{number:02}',year=yr,badge=badge,share=share,guide=guide,uri=uri,repo=repo)

def letter_page(yr,s,number,layout):
    """Private correspondence is never supplied to the share renderer."""
    title=esc(vet(s.get('letter_title',f'给 {yr+1} 年底的你')))
    by=esc(vet(s.get('letter_from','AI')))
    body=esc(s['letter'])
    return Template(layout['letter.html']).substitute(number=f'{number-1:02}',year=yr,next_year=yr+1,plane=art.plane(),title=title,body=body,by=by,next_page=number+1)

def review(s):
    """Check required copy and the fields that leave the personal edition."""
    import static_card
    if '待编辑' in json.dumps(s,ensure_ascii=False):
        raise ValueError('Review every placeholder before generating')
    if s.get('edition','full') not in ('short','full'):
        raise ValueError('Use short or full edition')
    for key in ('name','title','subtitle','badge','share','ending','wish','letter_title','letter','letter_from'):
        if not isinstance(s.get(key),str) or not s[key].strip():
            raise ValueError(f'Missing story field: {key}')
    if not s.get('notes'):
        raise ValueError('Add a note describing the actual source and coverage')
    for key,limit in [('badge',14),('share',32)]:
        text=vet(s[key])
        if static_card._label(text,limit,'')!=text:
            raise ValueError(f'Review public {key} for length, control characters or private details')
        if len(s['name'])>=2 and s['name'].casefold() in text.casefold():
            raise ValueError('Do not include the personal name on the public postcard')
        quoted=[r.get('quote','') for r in [*s['quotes'].values(),*s.get('months',[])]]
        quoted.extend(r['reply']['quote'] for r in s.get('months',[]) if 'reply' in r)
        if any(len(q)>=5 and q in text for q in quoted) or (len(text)>=8 and text in s['letter']):
            raise ValueError('Keep private quotes and correspondence off the public postcard')


def render(stats,records,s,music,vector=False,layout=None,cover='dawn'):
    import static_card
    layout=layout or design.bundled()
    cover=design.cover_name(cover)
    review(s)
    brief=s.get('edition')=='short'
    q,months=verified(s,records)
    paired=any('reply' in row for row in months.values())
    shortcut=('<a class="openChats" href="#s5" aria-label="按月翻看对话摘录">翻聊天记录 <span aria-hidden="true">↓</span></a>' if paired else '')
    yr=stats['year']
    sources=stats['sources']
    flag=not all(stats['observed'].values()) or not sources.get('chatgpt/export',{}).get('user')
    primary='摘录短篇'
    detail=''
    if not brief:
        main=s.get('main','codex')
        d=sources.get(main+'/dated',sources.get(main,{}))
        label={'codex':'Codex','chatgpt':'ChatGPT'}[main]
        if not d.get('timed') or not d.get('active_days'): raise ValueError('Need dated primary text before building')
        primary='样本版' if flag else '已读记录'
        day=d['active_days']
        hours=d['hours']; h=hours.index(max(hours))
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
        date_label=short(row['day']) if row['day'] else '日期不详'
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
    section('cover paper','封面',Template(layout['cover.html']).substitute(scene=scene,name=name,heading=title_html,subtitle=sub,volume=str(yr)[-2:],primary=primary,year=yr,shortcut=shortcut))
    intro=q['intro']; when=esc((intro.get('time') or '')[:16].replace('T','　').replace('-','.'))
    if brief:
        section('find coral','当时的一问',f'''<div class="split"><div><div class="kicker">01　 /　{stamp('intro')}</div>
        <h2>{lines(s['first_head'])}</h2><blockquote>{quote('intro')}</blockquote>
        <p class="caption">{lines(s['first_tag'])}</p></div>
        <div class="spec">{art.seed()}<small>FIG. 01　 /　意象插图</small></div></div>''')
    else:
        section('find coral','最初一问',f'''<div class="split"><div><div class="kicker">01　 /　{stamp('intro')}</div>
        <h2>{lines(s['first_head'])}</h2><blockquote>{quote('intro')}</blockquote>
        <p class="fine">{when}　{esc(s['first_tag'])}</p>
        <details class="aside"><summary>{esc(s['first_action'])}</summary><p>{quote('again')}</p></details></div>
        <div class="spec">{art.seed()}<small>FIG. 01　 /　意象插图</small></div></div>''')
        section('numbers blue','每月的消息',monthly_page(sources,main,layout))
        section('rhythm paper','最长的连续记录',f'''<div class="split"><div><div class="kicker">03　 /　{label} · 活跃日历</div>
        <h2>最长的一次，<br>连续 <em>{d['streak']}</em> 天。</h2>
        <p class="caption">这一年，你有 {day} 天在这里写下文字。</p></div>
        <div class="gridfigure"><div class="dates"><b>{date_tag(d['streak_start'])}</b> <i></i> <b>{date_tag(d['streak_end'])}</b></div>
        <div class="streak" style="--cols:{min(12,max(4,round((d['streak']*2)**.5)))}" aria-hidden="true">{calendar_strip(d)}</div>
        <p class="fine">一格一天，方块标出每满一周的那天。</p></div></div>''')
        alt=next(iter(sorted(months)),None)
        if alt is None: raise ValueError('Choose at least one dated monthly event')
        selected=int(s.get('focus',alt))
        if selected not in months: raise ValueError('Initial month is unavailable')
        if paired:
            contents,continuation=dialogue.pages(months,selected,s['months_head'],stats,layout)
            section('months paper','按月读聊天',contents)
            if continuation:
                chapter,html_text=chap[-1]
                chap[-1]=(chapter,html_text+continuation)
        else:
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
    section('night ink','抬头以后',f'''<div class="split"><div><div class="kicker">{len(chap):02}　 /　{stamp('sky') if brief else esc(s['night_tag'])}</div>
    <h2>{lines(s['night_head'])}</h2><blockquote>{quote('sky')}</blockquote>
    <p class="reveal">{lines(s['night_note'])}</p></div><button class="look" aria-label="点亮星图，揭开下一段故事" aria-pressed="false">{art.stars()}<span>轻点星光</span></button></div>''')
    if not brief:
        section('game blue','时钟竞猜与回忆盲盒',game_page(game,label))
    closing_at=len(chap)
    section('end paper','写给明年',f'''{scene}<div class="letter"><div class="kicker">{len(chap):02}　 /　{stamp('last')}　·　{esc(vet(s['badge']))}</div>
    <h2>{quote('last')}</h2><p>{lines(s['ending'])}</p><p class="signed">{lines(s['wish'])}</p>
    <div class="endnav"><button data-jump="{len(chap)+2}">去收信 ↓</button><button data-note>数据说明 ↗</button></div></div>''')
    section('mail paper','AI 写给你的一封信',letter_page(yr,s,len(chap)+1,layout))
    section('send paper','分享明信片',share_page(yr,s,len(chap),layout,vector))
    notes=[]
    notes.append(('统计截止',stats['until_exclusive'][:16].replace('T',' ')+' 前，'+stats['timezone']+'。按消息时间归年。缺时间的原文只计入阅读样本。'))
    if brief:
        notes.append(('摘录短篇','只选取三段可核实的个人原话。未推算全年消息量、连续天数或活跃时段。'))
    else:
        notes.append((label+' · 文本','你写下 '+num(d['characters']['user'])+' 个非空白字符，含粘贴材料。助手 '+num(d['assistant'])+' 段文字，含 '+num(d['characters']['assistant'])+' 个非空白字符。'))
        notes.append(('发言节奏',f'{h:02} 时段最多，{max(hours)} 条。最长会话含 {d["max_messages"]} 条用户消息。{d["question_marks"]} 条含问号，消息数不等于问题数。'))
    if 'chatgpt' in sources or 'chatgpt_excerpt' in sources:
        for k,t in [('chatgpt/browser','ChatGPT · 网页'),('chatgpt/export','ChatGPT · 导出'),('chatgpt_excerpt','旧报告 · 独立样本')]:
            if k in sources:
                r=sources[k]
                notes.append((t, (f'{r["conversations"]} 个含用户文字的会话，' if r['conversations'] else '')+f'{num(r["user"])} 条用户文字，{num(r["assistant"])} 条回复。其中 {r["timed"]} 条用户文字有时间。'))
    mem='、'.join(f'{k.split("/")[-1]} {v} 份' for k,v in stats['memories'].items() if k.startswith('codex_memory/'))
    account=sum(v for k,v in stats['memories'].items() if k.startswith('chatgpt_memory/'))
    if account: mem+=('，' if mem else '')+f'ChatGPT {account} 条（含摘要）'
    if mem:notes.append(('记忆快照',mem+'。仅供理解偏好，未计作发言。'))
    excluded=stats['excluded']
    shared=''
    if excluded.get('shared_user') or excluded.get('shared_assistant'):
        shared=f'跨会话按标识、作者、时刻和文字合并 {num(excluded.get("shared_user",0))} 条重复发言、{num(excluded.get("shared_assistant",0))} 段回复。'
    bulk=(f'隔离 {len(stats["quarantined_minutes"])} 个批量时间段，共 {num(excluded["bulk_clock"])} 条。'
          if excluded.get('bulk_clock') else '')
    notes.append(('去重与清理', (shared or '按来源和消息标识去重。')+bulk+'剔除工具调用和已识别的自动文本。'))
    if not brief and main=='codex' and d['same_day_devices']:
        notes.append(('跨设备',f'{d["same_day_devices"]} 天里，至少两台电脑都有你的 Codex 发言。'))
    notes.extend(s['notes'])
    if not all(stats['observed'].values()):
        labels={'codex':'Codex 对话','chatgpt':'ChatGPT 对话','chatgpt_memory':'ChatGPT 记忆','codex_memory':'Codex 记忆','multiple_devices':'多台电脑的记录'}
        notes.append(('未覆盖的来源','、'.join(labels.get(k,k) for k,v in stats['observed'].items() if not v)))
    meta=''.join(f'<div><b>{esc(t)}</b><p>{esc(v)}</p></div>' for t,v in notes)
    nav=''.join(f'<button data-jump="{n}"><span>{n:02}</span> {esc(nm)}</button>' for n,(nm,_) in enumerate(chap,1))
    poster=f'''<aside id="poster" aria-label="分享海报">{scene}{top}<div class="posterlead"><h2>{title}</h2><p>{lines(vet(s['share']))}</p></div><div class="postercopy">{yr}　 /　 {esc(vet(s["badge"]))}</div></aside>'''
    sound=''
    if music:
        kind={'.mp3':'mpeg','.m4a':'mp4','.wav':'wav','.ogg':'ogg'}[music.suffix.lower()]
        sound=f'<audio preload="none" loop id="music" src="data:audio/{kind};base64,{base64.b64encode(music.read_bytes()).decode()}"></audio>'
    return Template(layout['book.html']).substitute(design_id=design.revision(layout),cover=cover,
        title=esc(s['title'].replace('\n',''))+' · '+str(yr),
        css=layout['book.css']+layout['covers.css']+(layout['exchange.css'] if paired else ''),
        js=(ASSETS/'book.js').read_text(encoding='utf-8'),sections=''.join(v for _,v in chap[:closing_at]),closing=''.join(v for _,v in chap[closing_at:]),brand=top,
        poster=poster,notes=meta,nav=nav,topics=detail,sound=sound,year=yr,scan_panel=static_card.scan_panel(),
        static_topics=f'<noscript><section class="staticTopics"><h2>话题轨迹</h2><div class="method">{detail}</div></section></noscript>' if detail else '',
        edition='short' if brief else 'full')
