"""Create an Agent's private draft from verified user text. Never auto-publish."""
import json

import dialogue
from build import vet

COMMON = ('name','title','subtitle','first_head','first_tag','night_head','night_note',
          'badge','ending','wish','letter_title','letter','letter_from','share')


def candidates(selected):
    used = set()
    rows = (r for group in selected.values() for r in group)
    for row in sorted(rows, key=lambda r: r.get('date') or '~'):
        text = row['text'].strip()
        if text in used or not 2 <= len(text) <= 37 or '\n' in text:
            continue
        try:
            vet(text)
        except ValueError:
            continue
        used.add(text)
        yield (row.get('date'), dict(id=row['id'], quote=text, conversation=row.get('conversation')))


def seed(root, edition='auto', source=None):
    metrics = json.loads((root/'metrics.json').read_text(encoding='utf-8'))
    selected = json.loads((root/'selection.json').read_text(encoding='utf-8'))
    sources = metrics['sources']
    available = list(candidates(selected))
    if len(available) < 3:
        raise ValueError('Need three distinct user passages. Review the original messages for short, safe excerpts or obtain more material.')
    result = {k:'待编辑' for k in COMMON}
    result.update(support=[], notes=[['取材范围','待编辑']])
    stats = {k:sources.get(k+'/dated',sources.get(k,{})) for k in ('codex','chatgpt')}
    main = source or max(stats, key=lambda k:stats[k].get('timed',0))
    d = stats[main]
    # Leave five dated quotes for the main story, even with one message per month.
    dated = [(int(day[5:7]),r) for day,r in available if day]
    enough = len(dated) >= 6 and d.get('timed') and d.get('word_hits',{}).get('user')
    if edition == 'full' and not enough:
        raise ValueError('Full edition needs a timestamp, measured vocabulary and six dated passages. Use --edition short or review the source.')
    if edition == 'short' or not enough:
        chosen = [available[i][1] for i in (0, len(available)//2, -1)]
        result.update(edition='short', quotes=dict(zip(('intro','sky','last'),chosen)), months=[])
        return result
    # Prefer a private candidate with an actual reply in the requested source.
    # Preserve the other dates for the separate narrative excerpts.
    evidence=root/'evidence.json'
    records=json.loads(evidence.read_text(encoding='utf8')) if evidence.is_file() else []
    links=dialogue.adjacent(records)
    main_ids={r['id'] for r in records if r['source']==main and r['role']=='user'}
    def score(candidate):
        key=(candidate['id'],candidate.get('conversation'))
        return (candidate['id'] in main_ids, key in links)
    bymonth, quotes = {}, []
    for month,record in dated:
        if month not in bymonth and len(bymonth)<len(dated)-5:
            bymonth[month]=dict(record,label='待编辑')
        elif month in bymonth and score(record)>score(bymonth[month]):
            other=bymonth[month]
            quotes.append({k:v for k,v in other.items() if k!='label'})
            bymonth[month]=dict(record,label='待编辑')
        else:
            quotes.append(record)
    order={record['id']:i for i,(_,record) in enumerate(dated)}
    quotes.sort(key=lambda r:order[r['id']])
    chosen = [quotes[round(i*(len(quotes)-1)/4)] for i in range(5)]
    result.update({k:'待编辑' for k in ('first_action','months_head','work_head','night_tag')})
    result.update(edition='full',main=main,quotes=dict(zip(('intro','again','idea','sky','last'),chosen)),
                  months=list(bymonth.values()),focus=next(iter(bymonth)),
                  echo=next(iter(d['standalone']),''),terms=[list(d['word_hits'][r])[:10] for r in ('user','assistant')],
                  trail=[['待编辑','待编辑']],topics=[])
    dialogue.suggest(result['months'],links,vet)
    return result
