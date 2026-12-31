#!/usr/bin/env python3
"""Two-stage local workflow. Collect and analyze first, then render approved extracts."""
import argparse
from datetime import datetime
import json, os, subprocess, sys
from pathlib import Path
from zoneinfo import ZoneInfo

import analyze, chatgpt_import, codex_collect

HERE=Path(__file__).resolve().parent
def safe_path(d):
    p=d.expanduser().resolve()
    if p==HERE.parent or HERE.parent in p.parents: raise ValueError('Keep private data and reports outside the installed skill')
    return p

def compact(rows,folder):
    # Shortlist indexes, never an automatic disclosure decision. Full text stays in evidence.json.
    index={}
    for r in rows:
        if r['role']!='user' or not r.get('date'):continue
        text=r['text'].strip()
        if len(text)<4 or len(text)>180:continue
        key=r['date'][:7]+'/'+r['source']+'/'+r['device']
        index.setdefault(key,[]).append(dict(id=r['id'],date=r['date'],text=text,conversation=r.get('conversation')))
    for k,arr in index.items():
        if len(arr)>24: index[k]=[arr[round(i*(len(arr)-1)/23)] for i in range(24)]
    analyze.put(folder/'selection.json',index)

def prep(a):
    os.umask(0o077)
    private=safe_path(a.private)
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
    print(json.dumps(dict(read=stats['observed'],excluded=stats['excluded'],n=len(records),
                          status='observed only — review coverage and select evidence')))
    if a.require_sources and not all(stats['observed'].values()):
        raise SystemExit('Missing source. Staging kept. Complete access or explicitly label preview.')

def make(a):
    os.umask(0o077)
    private=safe_path(a.private)
    out=safe_path(a.out)
    if private==out or private in out.parents or out in private.parents:
        raise ValueError('Keep private and deliverable folders separate')
    cmd=[sys.executable,'-B',str(HERE/'build.py'),'--private',str(private),'--story',str(a.story),'--out',str(out)]
    if a.music: cmd+=['--music',str(a.music)]
    subprocess.run(cmd,check=True)
    if a.html_only:return
    args=['node',str(HERE/'print.mjs'),str(out/'Report.html'),str(out)]
    if a.qa:
        q=safe_path(a.qa)
        if q==out or out in q.parents: raise ValueError('Keep QA captures private')
        args+=['--qa',str(q)]
    subprocess.run(args,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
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
    b=sub.add_parser('make',help='Render the chosen story and export offline artifacts')
    for f in ('private','story','out'):b.add_argument('--'+f,type=Path,required=True)
    b.add_argument('--music',type=Path)
    b.add_argument('--qa',type=Path)
    b.add_argument('--html-only',action='store_true')
    b.set_defaults(fn=make)
    a=p.parse_args()
    a.fn(a)

if __name__=='__main__':main()
