"""Match and typeset selected exchanges. Only the reviewed excerpts reach the book."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape
from string import Template
import re


def adjacent(records):
    """Match consecutive observed turns, never across threads, branches or source types.

    If a thread has imprecise times we cannot order all its turns, and skip it.
    The same message in a branched ChatGPT export can have different successors.
    """
    threads=defaultdict(list)
    counts=Counter(r['id'] for r in records)
    for r in records:
        if r['source'] not in ('codex','chatgpt') or r['role'] not in ('user','assistant'):
            continue
        cids=[r.get('conversation')]
        if r['source']=='chatgpt' and r.get('origin')=='export':
            cids.extend(r.get('also_in',[]))
        for cid in set(filter(None,cids)):
            threads[r['source'],r.get('origin'),cid].append(r)
    out={}
    def position(turn,cid):
        if cid==turn.get('conversation'):
            return turn.get('visible_index')
        return turn.get('branch_indices',{}).get(cid)

    for (_,_,cid),rows in threads.items():
        if len(rows)<2 or not all(r.get('time') and r.get('date') for r in rows):
            continue
        times=[datetime.fromisoformat(r['time'].replace('Z','+00:00')) for r in rows]
        if any(t.tzinfo is None for t in times):
            continue
        instants=[t.astimezone(timezone.utc) for t in times]
        freq=Counter(instants)
        seq=sorted(zip(instants,rows),key=lambda p:p[0])
        for (t1,q),(t2,a) in zip(seq,seq[1:]):
            if (q['role']!='user' or a['role']!='assistant' or q['date']!=a['date']
                    or counts[q['id']]!=1 or counts[a['id']]!=1 or freq[t1]!=1 or freq[t2]!=1
                    or q.get('quarantined') or a.get('quarantined')):
                continue
            # Imported order and local time must agree. A gap may mean a missing turn.
            before,after=position(q,cid),position(a,cid)
            if before is not None or after is not None:
                if not isinstance(before,int) or not isinstance(after,int) or after!=before+1:
                    continue
            out[q['id'],cid]=(q,a)
    return out


def checked(item,links,vet):
    ref=item['reply']
    cid=item.get('conversation')
    if not cid or ref.get('conversation')!=cid:
        raise ValueError('Use the same verified thread for both parts of a dialogue')
    pair=links.get((item['id'],cid))
    if not pair or pair[1]['id']!=ref['id']:
        raise ValueError('Expected the immediately following, unambiguous reply in this thread')
    q,a=pair
    text=vet(ref['quote'])
    if (not text.strip() or text not in a['text'] or len(text)>84 or len(item['quote'])>64
            or not _text(text).strip() or text.count('\n')>4 or item['quote'].count('\n')>4):
        raise ValueError('Choose a short, exact excerpt from the corresponding reply')
    return dict(quote=text, time=a['time'], speaker='ChatGPT' if q['source']=='chatgpt' else 'Codex')


def suggest(months,links,vet):
    """Draft only. The editor must review each quoted response and remove private content."""
    for item in months:
        thread=item.get('conversation')
        pair=links.get((item['id'],thread))
        if not pair:
            continue
        r=pair[1]
        snippet=re.split(r'(?<=[。！？])|\n',r['text'].strip(),maxsplit=1)[0].strip()
        if not 4<=len(snippet)<=48 or any(x in snippet for x in ('\x00','###','\x60','<','>','[',']')):
            continue
        try:
            vet(snippet)
        except ValueError:
            continue
        item['reply']=dict(id=r['id'],conversation=thread,quote=snippet)


def _text(s):
    # Keep the exact source for validation, then remove only paired Markdown emphasis.
    return escape(re.sub(r'\*\*([^*\n]+)\*\*', r'\1', s)).replace('\n','<br>')


def _turn(name,time,text,kind):
    clock=f'<time>{escape(time[11:16])}</time>' if time else ''
    return (f'<div class="turn {kind}"><div class="speaker"><b>{escape(name)}</b>{clock}</div>'
            f'<blockquote>{_text(text)}</blockquote></div>')


def _paginate(cards):
    """Minimise pages first, then balance the columns of text to avoid orphan months."""
    # A print page has room for six short dialogues plus the running head.
    best=[(0,0,[])]
    for end in range(1,len(cards)+1):
        options=[]
        height=0
        for start in range(end-1,max(-1,end-7),-1):
            height+=cards[start][1]
            if height>618 and start<end-1:
                break
            pages,cost,previous=best[start]
            chunk=[card for card,_ in cards[start:end]]
            options.append((pages+1,cost+height**2,previous+[chunk]))
        best.append(min(options,key=lambda result:result[:2]))
    return best[-1][2]


def pages(months,selected,heading,stats,layout):
    """Return an interactive chapter and any additional static/print pages."""
    slots=[]
    panes=[]
    cards=[]
    labels={v['reply']['speaker'] for v in months.values() if 'reply' in v}
    common=next(iter(labels)) if len(labels)==1 and all('reply' in v for v in months.values()) else 'AI'
    for month,row in sorted(months.items()):
        on=month==selected
        label=escape(row['label'])
        day=escape(row['day'][5:10].replace('-','.'))
        slots.append(f'<button type="button" data-month="{month}" aria-pressed="{str(on).lower()}"><b>{month:02}</b>{label}</button>')
        turns=_turn('你',row['time'],row['quote'],'human')
        reply=row.get('reply')
        if reply:
            turns+=_turn(reply['speaker'],reply['time'],reply['quote'],'reply')
        note='对话摘录' if reply else escape(str(row['source']))+' · 原话'
        panes.append(Template(layout['exchange.html']).substitute(
            month=month,hidden='' if on else ' hidden',day=day,year=stats['year'],
            index=f'{month:02}',note=note,turns=turns))
        card=(f'<article class="paired"><div class="day"><span>{day}</span><b>{label}</b></div>'
              f'<div class="verses">{turns}</div></article>')
        # Leave room for actual line breaks and long exchanges when printing.
        def lines(text):
            return sum(max(1,(len(part)+17)//18) for part in re.split(r'\n+',text.replace('**','')))
        height=max(95,24+18*(lines(row['quote'])+(lines(reply['quote']) if reply else 0)))
        cards.append((card,height))
    blocks=_paginate(cards)
    def sheet(i):
        return (f'<div class="duetfolio"><div class="folio"><span>{stats["year"]}　/　按月选读</span>'
                f'<span>{common}　·　{i+1:02} / {len(blocks):02}</span></div>'
                f'<h2>你和 {common} 的对话</h2>{"".join(blocks[i])}'
                f'<small class="colophon">原文节选　 /　 {escape(stats["timezone"])}　 /　 仅供私人回顾</small></div>')
    rest=''.join(f'<section class="appendix continuation" aria-label="对话摘录续页 {i+1}">{sheet(i)}</section>'
                 for i in range(1,len(blocks)))
    body=(f'<div class="split"><div><div class="kicker">04　 /　你和 {common} 的对话</div>'
          f'<h2>{escape(heading).replace(chr(10),"<br>")}</h2><div class="tickets">{"".join(slots)}</div></div>'
          f'<div class="sheet dialogue" aria-live="polite" aria-atomic="true">{"".join(panes)}</div></div>'
          f'<div class="printmonths">{sheet(0)}</div>')
    return body,rest
