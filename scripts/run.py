#!/usr/bin/env python3
"""Two-stage local workflow. Collect and analyze first, then render approved extracts."""
import argparse
from datetime import datetime
import json, os, subprocess, sys
from pathlib import Path
from zoneinfo import ZoneInfo

import analyze, chatgpt_import, codex_collect, doctor, design, draft
from story_seed import passage

HERE=Path(__file__).resolve().parent
def safe_path(d):
    p=d.expanduser().resolve()
    if p==HERE.parent or HERE.parent in p.parents: raise ValueError('Keep private data and reports outside the installed skill')
    if any((parent/'.git').exists() for parent in (p,*p.parents)):
        raise ValueError('Keep personal data outside version-controlled folders')
    return p

def independent(first,second):
    if first==second or first in second.parents or second in first.parents:
        raise ValueError('Keep private material, QA and deliverables in separate locations')

def fresh(folder):
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError('Choose a fresh folder. Previous runs are never overwritten.')
    return folder

def compact(rows,folder):
    # Shortlist indexes, never an automatic disclosure decision. Full text stays in evidence.json.
    index={}
    for r in rows:
        if r['role']!='user':continue
        text=passage(r['text'])
        if not text:continue
        key=(r.get('date') or 'undated')[:7]+'/'+r['source']+'/'+r['device']
        index.setdefault(key,[]).append(dict(id=r['id'],date=r.get('date'),text=text,conversation=r.get('conversation')))
    for k,arr in index.items():
        if len(arr)>24: index[k]=[arr[round(i*(len(arr)-1)/23)] for i in range(24)]
    analyze.put(folder/'selection.json',index)

def prep(a):
    os.umask(0o077)
    private=fresh(safe_path(a.private))
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    zone=ZoneInfo(a.tz)
    cutoff=datetime.fromisoformat(a.until.replace('Z','+00:00')) if a.until else min(datetime(a.year+1,1,1,tzinfo=zone),datetime.now(zone))
    if not cutoff.tzinfo: raise ValueError('Provide an ISO instant with an offset')
    sources=list(a.input)
    provenance={}
    if a.local:
        home=(a.home or Path(os.environ.get('CODEX_HOME','~/.codex'))).expanduser()
        rows,provenance['local']=codex_collect.collect(home,a.year,a.local,zone,cutoff)
        path=private/'local.jsonl'
        codex_collect.write_jsonl(rows,path)
        sources.append(path)
    if a.chatgpt or a.browser:
        path=private/'account.jsonl'
        provenance['account']=chatgpt_import.ingest(a.chatgpt or a.browser,path,a.year,zone=a.tz,
                                  until=cutoff.isoformat(),browser=a.browser if a.chatgpt else None)
        sources.append(path)
    if not sources:raise ValueError('No inputs. Specify --local, --input, --chatgpt or --browser.')
    terms=json.loads(a.terms.read_text(encoding='utf-8')) if a.terms else analyze.LEXICON
    stats,records=analyze.analyze(sources,a.year,a.tz,cutoff.isoformat(),terms)
    if not records:raise ValueError('No usable messages. Check source access, year and cutoff.')
    analyze.put(private/'read-status.json',provenance)
    analyze.put(private/'metrics.json',stats)
    analyze.put(private/'evidence.json',records)
    compact(records,private)
    # Summaries only. Distinguish dated utterances from account samples and memory.
    status=coverage(stats)
    analyze.put(private/'coverage.json', status)
    print(json.dumps(dict(read=stats['observed'],excluded=stats['excluded'],n=len(records),
                          status='observed only — review coverage and select evidence')))
    try:
        mode=draft.create(private,edition=a.edition,source=a.source)
        print(f'Private HTML draft: {mode}. Check the original passages, write the copy, then run make.')
    except ValueError as e:
        raise SystemExit(f'Staging kept. {e}') from None
    if a.require_sources and status['gaps']:
        raise SystemExit('Missing source. Staging kept. Complete access or explicitly label preview.')

def coverage(stats):
    checks=stats['observed']
    sources=stats['sources']
    visible={k:dict(user=d['user'],dated=d['dated'],timed=d['timed'],
                    months=[i for i,n in enumerate(d['months'],1) if n])
             for k,d in sources.items() if k not in ('chatgpt/dated','codex/dated')}
    return dict(year=stats['year'],until_exclusive=stats['until_exclusive'],sources=visible,
                memories=stats['memories'],gaps=[k for k,v in checks.items() if not v],
                export_observed=bool(sources.get('chatgpt/export',{}).get('user')),
                basis='observed only')

def new_draft(a):
    os.umask(0o077)
    private=safe_path(a.private)
    path=safe_path(a.out) if a.out else private/'draft.html'
    mode=draft.create(private,path,a.edition,a.source)
    print('Private HTML draft:',mode)

def make(a):
    os.umask(0o077)
    private=safe_path(a.private)
    out=fresh(safe_path(a.out))
    story=safe_path(a.draft or private/'draft.html')
    if story.suffix.lower()!='.html':
        raise ValueError('Use the Agent-edited HTML draft')
    if a.extras and a.html_only:
        raise ValueError('Choose either --extras or --html-only')
    independent(private,out)
    independent(story,out)
    args=['node',str(HERE/'print.mjs'),str(out/'Report.html'),str(out)]
    if a.qa:
        if a.html_only:
            raise ValueError('Browser QA requires full export. Omit --qa with --html-only.')
        q=fresh(safe_path(a.qa))
        independent(q,out)
        args+=['--qa',str(q)]
        if not a.extras:
            args[3]=str(q/'exports')
    import build
    layout=design.load(a.template)
    story_data=draft.parse(story.read_text(encoding='utf8'))
    stats=json.loads((private/'metrics.json').read_text(encoding='utf8'))
    records=json.loads((private/'evidence.json').read_text(encoding='utf8'))
    music=a.music.expanduser().resolve() if a.music else None
    content=build.render(stats,records,story_data,music,vector=a.html_only,layout=layout,cover=a.cover)
    out.mkdir(parents=True,mode=0o700,exist_ok=True)
    with (out/'Report.html').open('x',encoding='utf-8') as f:
        f.write(content)
    if a.metrics:
        analyze.put(out/'Metrics.json',stats)
    print('Created offline Report.html · '+design.COVERS[a.cover],flush=True)
    if not (a.extras or a.qa):
        return
    try:
        subprocess.run(args,check=True)
    except (OSError,subprocess.CalledProcessError):
        raise SystemExit('Export or layout checks failed. Keep this draft private, inspect QA and run doctor. Retry in a new output directory.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    d=sub.add_parser('doctor',help='Check assets, timezone and offline export without reading user data')
    d.add_argument('--tz',default='Asia/Shanghai')
    d.add_argument('--html-only',action='store_true',help='Skip the browser check')
    d.set_defaults(fn=doctor.check)
    c=sub.add_parser('prepare',help='Recompute from authorized sources. Reuse snapshots to add coverage.')
    c.add_argument('--private',type=Path,required=True)
    c.add_argument('--year',type=int,required=True)
    c.add_argument('--local',help='Read local Codex under this neutral device name')
    c.add_argument('--home',type=Path,help='Path to the local .codex directory')
    c.add_argument('--input',type=Path,action='append',default=[],help='Normalized JSONL snapshot (repeatable)')
    c.add_argument('--chatgpt',type=Path,help='Official export ZIP, directory or conversations JSON')
    c.add_argument('--browser',type=Path,help='Captured browser snapshot folder or JSON')
    c.add_argument('--terms',type=Path,help='Optional JSON list of approved literals for both word clouds')
    c.add_argument('--until',help='Exclusive cutoff with UTC offset (defaults to now or year end)')
    c.add_argument('--tz',default='Asia/Shanghai')
    c.add_argument('--require-sources',action='store_true',help='Check both memories, both histories and >1 device. Never certifies completeness.')
    c.set_defaults(fn=prep)
    e=sub.add_parser('draft',help='Prepare an editable HTML draft from an existing private evidence set')
    e.add_argument('--private',type=Path,required=True)
    e.add_argument('--out',type=Path,help='New draft path. Defaults to draft.html in the private directory')
    e.set_defaults(fn=new_draft)
    for cmd in (c,e):
        cmd.add_argument('--edition',choices=['auto','full','short'],default='auto')
        cmd.add_argument('--source',choices=['codex','chatgpt'])
    b=sub.add_parser('make',help='Render the chosen story and export offline artifacts')
    for f in ('private','out'):b.add_argument('--'+f,type=Path,required=True)
    b.add_argument('--draft',type=Path,help='Defaults to private/draft.html')
    b.add_argument('--template',choices=['auto','offline','required'],default='auto',
                   help='Use the verified public layout, bundled copy, or require the public layout')
    b.add_argument('--cover',type=design.cover_name,choices=tuple(design.COVERS),default='dawn',
                   help='A cover name or the exact cover URL copied from the showcase. No custom hosts.')
    b.add_argument('--extras',action='store_true',help='Also deliver a PDF plus cover, private letter and public postcard PNGs')
    b.add_argument('--metrics',action='store_true',help='Include a separate private aggregate file only on request')
    b.add_argument('--music',type=Path)
    b.add_argument('--qa',type=Path)
    b.add_argument('--html-only',action='store_true',help='Force browser-free vector illustration in the offline HTML')
    b.set_defaults(fn=make)
    a=p.parse_args()
    try:
        a.fn(a)
    except (ValueError, OSError, KeyError) as e:
        raise SystemExit(str(e)) from None

if __name__=='__main__':main()
