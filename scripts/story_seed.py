"""Draft an editable, private story scaffold. It can't publish without human/agent review."""
import sys,json
from pathlib import Path
from analyze import put
from build import vet

def seed(root):
    metrics=json.loads((root/'metrics.json').read_text(encoding='utf-8'))
    sources=metrics['sources']
    main='codex' if sources.get('codex',{}).get('timed') else 'chatgpt'
    d=sources[main if main=='codex' else 'chatgpt/dated']
    selected=json.loads((root/'selection.json').read_text(encoding='utf-8'))
    quotes=[]; bymonth={};used=set()
    for row in sorted((r for rs in selected.values() for r in rs),key=lambda r:r['date']):
        t=row['text']
        if t in used or len(t)>37 or '\n' in t: continue
        try: vet(t)
        except ValueError:continue
        used.add(t)
        record=dict(id=row['id'],quote=t,conversation=row['conversation'])
        month=int(row['date'][5:7])
        if month not in bymonth: bymonth[month]=dict(record,label='待编辑')
        else:quotes.append(record)
    names=('intro','again','idea','sky','last')
    if len(quotes)<5 or not bymonth: raise ValueError('Too few short quotes for this edition. Curate a shorter custom layout.')
    chosen=[quotes[round(i*(len(quotes)-1)/4)] for i in range(5)]
    result={k:'待编辑' for k in ('name','title','subtitle','first_head','first_tag','first_action','months_head','work_head','night_tag','night_head','night_note','badge','ending','wish','letter_title','letter','letter_from','share')}
    result.update(main=main,quotes=dict(zip(names,chosen)),months=list(bymonth.values()),focus=next(iter(bymonth)),
                  echo=next(iter(d['standalone']),''),terms=[list(d['word_hits'][r])[:10] for r in ('user','assistant')],
                  trail=[['待编辑','待编辑']],support=[],topics=[],notes=[['待编辑','待编辑']])
    return result
if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    if out.exists():raise SystemExit('Choose a new draft path.')
    put(out,seed(root))
