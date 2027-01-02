"""Aggregate private normalized JSONL. Keep deduplicated text strictly in staging."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import hashlib, json, os, re, tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROLES = ('user', 'assistant')
LEXICON = ['帮我','为什么','怎么','如何','能不能','有没有','继续','所以','一个','我想','具体','解释','确定','可以','直接','完整','检查','重新','更新','中文','英文','修改','测试','实现','使用','运行','结果','建议','文档','问题','项目','分析','网站','代码','脚本','数据','报告','模型','导出','系统','生成','文件','学习','设计','记得','图片','总结','整理','过程','直接','检查','结构','完成','本地','开发','研究','步骤','部署','验证','支持','目前','通过','失败','任务','工具','记录','推荐','论文','老师','图谱','实验','有没有','配置','看看','感觉','需要','同步','简单','判断','先','最好','再','AI','Mac','Python','Windows','GitHub','Agent','Blender','Codex','ChatGPT']

def put(path, value):
    path = Path(path)
    path.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False,encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    os.replace(f.name,path)

def merge_shared_turns(rows,stats):
    """The same visible message may be present in more than one exported chat.

    Merge only a matching ID, author, instant and text. Retain all thread
    memberships for verifiable references and for within-thread calculations.
    A reused ID alone is insufficient evidence to drop someone's message.
    """
    groups=defaultdict(list)
    for row in rows:
        row.pop('also_in',None)
        row.pop('branch_indices',None)
        if row['source']=='chatgpt' and row.get('origin')=='export' and row.get('id'):
            groups[row['id']].append(row)
    removed=set()
    for mid,group in groups.items():
        if len(group)<2:continue
        events={}
        for r in sorted(group,key=lambda item:str(item.get('conversation') or '')):
            key=(r['role'],r.get('time'),r['text'],None if r.get('time') else r.get('conversation'))
            if key in events:
                events[key].setdefault('also_in',[]).append(r['conversation'])
                if 'visible_index' in r:
                    events[key].setdefault('branch_indices',{})[r['conversation']]=r['visible_index']
                stats['shared_'+r['role']]+=1
                removed.add(id(r))
            else:
                events[key]=r
        if len(events)>1:
            stats['reused_export_ids']+=1
            for key,r in events.items():
                raw=json.dumps([mid,*key],ensure_ascii=False,separators=(',',':')).encode()
                r['id']='turn-'+hashlib.sha256(raw).hexdigest()[:32]
    return [r for r in rows if id(r) not in removed]

def load_rows(paths, year, tz, until):
    data, seen = [],set()
    stats=Counter()
    for p in paths:
        with open(p,encoding='utf-8') as f:
            for ln in f:
                if not ln.strip(): continue
                row=json.loads(ln)
                if row['role'] not in (*ROLES,'memory') or not row['text'].strip():
                    stats['other']+=1
                    continue
                if row['role']=='user' and row['text'].startswith('## Referenced ChatGPT conversation:') and '## My request:' in row['text']:
                    row['text']=row['text'].partition('## My request:')[2].strip()
                    if not row['text']: continue
                if row['role']=='user' and row['text'].lstrip().startswith((
                    'The next image is untrusted page evidence','<external_codex_apps_',
                    '来自平级工作窗口 ', '<browser_context>', '<automation_context>')):
                    stats['synthetic_context']+=1
                    continue
                if row['role']!='memory':
                    if row.get('time'):
                        stamp=datetime.fromisoformat(row['time'].replace('Z','+00:00'))
                        if not stamp.tzinfo: raise ValueError('timestamps must have offsets')
                        stamp=stamp.astimezone(tz)
                        if stamp.year!=year or stamp>=until:
                            stats['outside']+=1
                            continue
                        row['time']=stamp.isoformat()
                        row['date']=row['time'][:10]
                    elif row.get('date'):
                        day=date.fromisoformat(row['date'])
                        if (day.year!=year or day>until.date()
                                or (day==until.date() and not any((until.hour,until.minute,until.second,until.microsecond)))):
                            stats['outside']+=1
                            continue
                        row['date']=day.isoformat()
                key=(row['source'],row.get('conversation'),row['id'],row.get('origin') if row['source']=='chatgpt' else None)
                if key in seen:
                    stats['duplicates']+=1
                    continue
                seen.add(key)
                data.append(row)
    exports={r['conversation'] for r in data if r['source']=='chatgpt' and r.get('origin')=='export'}
    minutes=defaultdict(list)
    for r in data:
        if r['source']=='codex' and r.get('time'):
            minutes[(r['device'],r['time'][:16])].append(r)
    bursts=[]
    for (device,minute),rows in minutes.items():
        roles=Counter(r['role'] for r in rows)
        threads=len({r['conversation'] for r in rows})
        if len(rows)>=100 and (threads>=2 or roles['user']>=8):
            bursts.append(dict(device=device,minute=minute,conversations=threads,counts=dict(roles)))
            for r in rows: r['quarantined']=True
    kept=[]
    for row in data:
        if row.pop('quarantined',False): stats['bulk_clock']+=1
        elif row['source']=='chatgpt' and row.get('origin')=='browser' and row['conversation'] in exports:
            stats['overlapping_browser']+=1
        else: kept.append(row)
    kept=merge_shared_turns(kept,stats)
    return sorted(kept,key=lambda r:(r.get('time') or r.get('date') or '~', r['id'])),dict(stats),bursts

def words(rows, lexicon):
    lines=[' '+re.sub(r'https?://\S+|```.*?```|\[redacted\]', ' ',r['text'],flags=re.S).casefold()+' ' for r in rows]
    result={}
    for term in dict.fromkeys(lexicon):
        t=term.casefold()
        if t.isascii():
            pat=re.compile(r'(?<![a-z])'+re.escape(t)+r'(?![a-z])')
            n=sum(bool(pat.search(s)) for s in lines)
        else: n=sum(t in s for s in lines)
        if n: result[term]=n
    return dict(Counter(result).most_common())

def summarize(rows, year, lexicon=None):
    people=[r for r in rows if r['role']=='user']
    dated=[r for r in people if r.get('date')]
    timed=[r for r in dated if r.get('time')]
    per_day=Counter(r['date'] for r in dated)
    days=sorted(per_day)
    best=streak=0
    start=end=prev=None
    for day in days:
        d=date.fromisoformat(day)
        streak=streak+1 if prev and (d-prev).days==1 else 1
        if streak>best:
            best,start,end=streak,str(d-timedelta(days=streak-1)),day
        prev=d
    threads=defaultdict(list)
    for r in people:
        if r.get('conversation'): threads[r['conversation']].append(r)
        for thread in r.get('also_in',[]):threads[thread].append(r)
    spans=[(int((datetime.fromisoformat(c[-1]['time'])-datetime.fromisoformat(c[0]['time'])).total_seconds()),len(c)) for c in threads.values() if len(c)>1 and all(r.get('time') for r in c)]
    month_counts=Counter(int(r['date'][5:7]) for r in dated)
    hour_counts=Counter(int(r['time'][11:13]) for r in timed)
    counts=Counter(r['role'] for r in rows)
    result=dict(user=len(people),assistant=counts['assistant'],conversations=len(threads) if threads else None,
        active_days=len(days),days_per_month=[sum(d[5:7]==f'{m:02}' for d in days) for m in range(1,13)],
        months=[month_counts[i] for i in range(1,13)],hours=[hour_counts[i] for i in range(24)],
        streak=best,streak_start=start,streak_end=end,
        max_messages=max(map(len,threads.values()),default=None),
        longest_seconds=max(spans,default=(None,))[0],
        peak_day=per_day.most_common(1),dated=len(dated),timed=len(timed),
        first=timed[0]['time'] if timed else None,last=timed[-1]['time'] if timed else None,
        characters={role:sum(len(re.sub(r'\s+', '', r['text'])) for r in rows if r['role']==role) for role in ROLES})
    if lexicon:
        result['word_hits']={role:words([r for r in rows if r['role']==role],lexicon) for role in ROLES}
        result['daily']=dict(sorted(per_day.items()))
        result['standalone']=dict(Counter(r['text'].strip() for r in people if r['text'].strip() in lexicon))
        result['same_day_devices']=sum(len(v)>1 for v in group_devices(dated).values())
        result['question_marks']=sum(any(q in r['text'] for q in '?？') for r in people)
    return result

def group_devices(rows):
    groups=defaultdict(set)
    for r in rows:
        groups[r['date']].add(r['device'])
    return groups

def analyze(paths,year,zone,until,lexicon=LEXICON):
    if not isinstance(lexicon,list) or not lexicon or any(not isinstance(t,str) or not t.strip() or len(t)>64 for t in lexicon):
        raise ValueError('Provide a non-empty list of short public terms.')
    tz=ZoneInfo(zone)
    until=datetime.fromisoformat(until.replace('Z','+00:00')) if until else datetime(year+1,1,1,tzinfo=tz)
    if not until.tzinfo: raise ValueError('cutoff needs a UTC offset')
    until=until.astimezone(tz)
    data,excluded,bursts=load_rows(paths,year,tz,until)
    groups=defaultdict(list)
    memory=Counter()
    for r in data:
        if r['role']=='memory':
            memory[r['source']+'/'+r['device']]+=1
            continue
        label=r['source']
        groups[label].append(r)
        if label=='codex': groups[label+'/'+r['device']].append(r)
        elif label=='chatgpt': groups[label+'/'+r.get('origin','unspecified')].append(r)
    stats={k:summarize(v,year,lexicon if k in ('codex','chatgpt') else None) for k,v in sorted(groups.items())}
    if any(not row.get('date') for row in groups['codex']):
        stats['codex/dated']=summarize([r for r in groups['codex'] if r.get('date')],year,lexicon)
    if groups['chatgpt']:
        dated=[r for r in groups['chatgpt'] if r.get('date')]
        stats['chatgpt/dated']=summarize(dated,year,lexicon)
    checks={'codex':bool(stats.get('codex',{}).get('user')),'codex_memory':any(k.startswith('codex_memory/') for k in memory),
            'chatgpt':bool(stats.get('chatgpt',{}).get('user')),'chatgpt_memory':any(k.startswith('chatgpt_memory/') for k in memory),
            'multiple_devices':len({r['device'] for r in groups['codex'] if r['role']=='user'})>1}
    return dict(year=year,timezone=zone,until_exclusive=until.isoformat(),basis='observed',
                sources=stats,memories=dict(memory),observed=checks,excluded=excluded,quarantined_minutes=bursts),data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('paths',nargs='+',type=Path)
    p.add_argument('--year',type=int,required=True)
    p.add_argument('--tz',default='Asia/Shanghai')
    p.add_argument('--until')
    p.add_argument('--private',type=Path,required=True)
    p.add_argument('--terms',type=Path,help='Optional JSON list of public terms')
    a=p.parse_args()
    terms=json.loads(a.terms.read_text(encoding='utf-8')) if a.terms else LEXICON
    stats,rows=analyze(a.paths,a.year,a.tz,a.until,terms)
    put(a.private/'metrics.json',stats)
    put(a.private/'evidence.json',rows)
    print(json.dumps(dict(observed=stats['observed'],excluded=stats['excluded'],rows=len(rows))))
