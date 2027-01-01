"""Derive printable, aggregate-only games from a private, normalized evidence set.

Use via: python3 -B scripts/play.py --private /private/run --out /private/play.json
Add --source chatgpt to use only dated ChatGPT messages instead of Codex.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from analyze import LEXICON, put, words

# Public dictionaries only. No user-provided phrase, conversation or device name
# is ever used as a label, even if it is repeated in a source many times.
TOPICS = {
    '课堂与学习': ('复习', '考试', '作业', '教材', '课程', '讲义', '笔记', '课件', '学科', 'quiz', 'homework'),
    '研究与实验': ('论文', '课题', '研究', '科研', '实验', '导师', '论文集', '数据集', '评测', 'research', 'paper'),
    '开发与部署': ('代码', '脚本', '部署', '报错', '仓库', '调试', '接口', '推送', 'github', 'python', 'debug'),
    '视觉与设计': ('插画', '图像', '图片', '设计', '配色', '海报', '渲染', '动画', '界面', '像素', '美术', '建模', 'design'),
    '生活与消遣': ('旅行', '美食', '购物', '健身', '羽毛球', '音乐', '电影', '游戏', '球赛', '菜谱', '旅游', '机票', '演唱会', '赛车'),
    '求职与升学': ('简历', '实习', '求职', '面试', '保研', '留学', '奖学金', '博士', '硕士', '推荐信', 'internship', 'resume'),
}
CLEAN = re.compile(r'https?://\S+|```.*?```|\[redacted\]', re.S)
PHRASES = set(LEXICON).union(('你好', '好了', '再试试', '继续吧', '好吧', '谢谢', '继续做', '好', '行', '好的', '重试',
                               '收到', '再来', '开始', '可以了', '再试一次', 'OK', 'Yes', 'No', 'Continue', 'Thanks'))
SOURCES = ('codex', 'chatgpt')
PUBLIC_WORDS = tuple(dict.fromkeys(t for t in LEXICON if t not in {'先', '再', '一个', '通过', '目前'}))


def prepare(records, metrics, source):
    """Consume only the cleaned evidence stream, never the raw DBs or memories."""
    if source not in SOURCES:
        raise ValueError('Choose codex or chatgpt')
    zone = ZoneInfo(metrics['timezone'])
    cutoff = datetime.fromisoformat(metrics['until_exclusive'].replace('Z', '+00:00'))
    if cutoff.tzinfo is None:
        raise ValueError('Missing offset in cutoff')
    cutoff = cutoff.astimezone(zone)
    year = metrics['year']
    seen = set()
    rows = []
    skipped = Counter()
    for r in records:
        if r.get('source') != source or r.get('role') not in ('user', 'assistant'):
            continue
        text = r.get('text')
        if not isinstance(text, str) or not text.strip() or r.get('quarantined'):
            continue
        try:
            stamp = None
            if r.get('time'):
                stamp = datetime.fromisoformat(r['time'].replace('Z', '+00:00'))
                if stamp.tzinfo is None:
                    raise ValueError('timestamp without zone')
                stamp = stamp.astimezone(zone)
                day = stamp.date()
            else:
                day = date.fromisoformat(r.get('date', ''))
        except (TypeError, ValueError, AttributeError):
            skipped['undated'] += 1
            continue
        if day.year != year or day > cutoff.date() or (stamp and stamp >= cutoff) or (not stamp and day == cutoff.date() and cutoff.time() == datetime.min.time()):
            skipped['outside'] += 1
            continue
        if r.get('id'):
            key = (r.get('conversation'), r['id'])
            if key in seen:
                skipped['duplicate'] += 1
                continue
            seen.add(key)
        rows.append(dict(day=day, time=stamp, role=r['role'], text=text.strip(),
                         utc=stamp.astimezone(timezone.utc) if stamp else None,
                         thread=r.get('conversation'), device=r.get('device'),
                         also_in=r.get('also_in',[]) if source=='chatgpt' and r.get('origin')=='export' else []))
    return rows, dict(skipped)


def _streak(dates):
    previous = None
    current = best = 0
    for day in sorted(set(dates)):
        current = current + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, current)
        previous = day
    return best


def _conversation(rows, users):
    threads = defaultdict(list)
    dates = defaultdict(list)
    for r in rows:
        for thread in [r['thread'],*r.get('also_in',[])]:
            if not thread:continue
            threads[thread].append(r)
            if r['role'] == 'user':
                dates[thread].append(r['day'])
    best = 0
    max_gap = timedelta(hours=3)
    for thread in threads.values():
        # A day-only message has no order within that day. Leave that day's
        # thread events out of turn timing. Equal timestamps are barriers too.
        unclear = {r['day'] for r in thread if r['utc'] is None}
        stamps = Counter(r['utc'] for r in thread if r['utc'])
        prev = None
        pairs = 0
        for row in sorted((r for r in thread if r['utc']), key=lambda r: r['utc']):
            if stamps[row['utc']] > 1 or row['day'] in unclear:
                prev = None
                pairs = 0
                continue
            if (not prev or prev['role'] == row['role']
                    or row['utc'] - prev['utc'] > max_gap):
                pairs = 0
            elif row['role'] == 'assistant':
                pairs += 1
                best = max(best, pairs)
            prev = row
    phrases = Counter(r['text'] for r in users if r['text'] in PHRASES)
    candidates = [t for t, count in phrases.items() if count >= 2]
    shortest = min(candidates, key=lambda t: (len(t), -phrases[t], t), default=None)
    return dict(longest_run=best, max_user_turns=max(map(len, dates.values()), default=0),
                max_span_days=max(((max(ds)-min(ds)).days for ds in dates.values()), default=0),
                shortest_phrase=shortest, phrase_count=phrases[shortest] if shortest else 0)


def _cross(users, source):
    devices = defaultdict(set)
    # Browser, export and desktop widgets are not separate physical devices.
    if source == 'codex':
        for row in users:
            if row['device']:
                devices[row['day']].add(row['device'])
    days = [d for d, names in devices.items() if len(names) >= 2]
    count = Counter(d.month for d in days)
    months = [count[i+1] for i in range(12)]
    return dict(days=len(days), longest_run=_streak(days), peak_month=months.index(max(months))+1 if days else None,
                months=months, devices=len(set().union(*devices.values())))


def _quarters(users):
    groups = [[] for _ in range(4)]
    for r in users:
        groups[(r['day'].month-1)//3].append(r)
    results = []
    for i, group in enumerate(groups, start=1):
        total = len(group)
        lines = [CLEAN.sub(' ', r['text']).casefold() for r in group]
        topics = []
        for name, terms in TOPICS.items():
            n = sum(any(term in line for term in terms) for line in lines)
            topics.append(dict(name=name, count=n, share=round(n*100/total, 1) if total else None))
        maximum = max(t['count'] for t in topics)
        leaders = [t['name'] for t in topics if t['count'] == maximum and maximum > 0]
        results.append(dict(quarter=i, dates=len({r['day'] for r in group}), total=total,
                            topics=topics, leader=' / '.join(leaders) if leaders else None))
    return results


def _boxes(summary, users):
    """Candidates for a client-side draw without replacement, never raw messages."""
    items = []

    def add(kind, title, value, unit, caption):
        items.append(dict(kind=kind, title=title, value=value, unit=unit, caption=caption))

    clock = summary['clock']
    dialog = summary['dialogue']
    cross = summary['cross']
    if clock['peak_count']:
        add('peak', '最热闹的一格', clock['peak_count'], '条',
            f"已知时间的发言里，{clock['peak_hour']:02} 点这一小时最多。")
    if clock['late_count']:
        add('after_midnight', '零点之后', clock['late_count'], '条', '这些消息发在零点到清晨五点之前。')
    if dialog['longest_run']:
        add('rally', '一来一回', dialog['longest_run'], '轮', '你和 AI 在同一会话里轮流接话，相邻两条间隔不超过三小时。')
    if dialog['max_span_days']:
        add('comeback', '后来，又说起它', dialog['max_span_days'], '天', '同一个会话，首尾两次发言相隔的自然日数。')
    if dialog['phrase_count']:
        add('short', '惜字如金', dialog['phrase_count'], '次',
            f'你整条消息只写了「{dialog["shortest_phrase"]}」。')
    if cross['days']:
        add('relay', '两台电脑的接力', cross['days'], '天', '同一天里，至少两台设备都记下了你的发言。')
    if cross['longest_run'] > 1:
        add('duet', '连日双打', cross['longest_run'], '天', '连续这些天，你每天都在至少两台设备上留下了文字。')
    weekends = sum(r['day'].weekday() >= 5 for r in users)
    if weekends:
        add('weekend', '周末来信', weekends, '条', '这些文字写在星期六或星期日。')
    questions = sum('?' in r['text'] or '？' in r['text'] for r in users)
    if questions:
        add('punctuation', '问号出没', questions, '条', '带问号的消息数。一条消息出现多个问号也只算一次。')
    return items


def derive(records, metrics, source='codex'):
    rows, skipped = prepare(records, metrics, source)
    users = [r for r in rows if r['role'] == 'user']
    timed = [r for r in users if r['time']]
    buckets = Counter(r['time'].hour for r in timed)
    hours = [buckets[i] for i in range(24)]
    popular = max(hours)
    lexemes = {}
    for role in ('user', 'assistant'):
        hits = words([r for r in rows if r['role'] == role], PUBLIC_WORDS)
        lexemes[role] = [dict(term=t, count=n) for t,n in hits.items()][:16]
    result = dict(
        year=metrics['year'], source=source,
        totals=dict(messages=len(users), dates=len({r['day'] for r in users}), timed=len(timed),
                    replies=len(rows)-len(users)),
        clock=dict(hours=hours, peak_hour=hours.index(popular) if popular else None, peak_count=popular,
                   late_count=sum(hours[:5])),
        dialogue=_conversation(rows, users), cross=_cross(users, source), words=lexemes,
        quarters=_quarters(users),
        method=dict(
            basis='observed', timezone=metrics['timezone'], until_exclusive=metrics['until_exclusive'],
            excluded=skipped, topics={k:list(v) for k,v in TOPICS.items()},
            sample='按用户发言日期统计。记忆、未标日期的消息、旧报告摘录均不参与。',
            clock='仅计有时刻的用户消息。并列时显示最早时段。凌晨统计为 00:00 至 04:59。',
            dialogue='同会话严格交替，相邻间隔不超过三小时。同一会话时间相同的消息和时序不清的日期不纳入连续轮数。',
            phrases='只在安全词表中查找整条重复的短句。同样短时优先次数多的。',
            cross='只按 Codex 采集时的设备标签计算。同日多设备不代表同时在线。',
            words='选定词出现在几条消息中。去掉网址和围栏代码块，消息在同一个词下仅计一次。',
            quarters='各季用户消息里命中某组关键词的比例。组间可重叠，频率反映样本，不代表实际投入时间。'
        ))
    result['boxes'] = _boxes(result, users)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--source', choices=SOURCES, default='codex')
    a = p.parse_args()
    inputs = [a.private/'evidence.json', a.private/'metrics.json']
    if a.out.resolve() in {f.resolve() for f in inputs}:
        p.error('Choose a separate path for the aggregate file')
    evidence, metrics = [json.loads(path.read_text(encoding='utf-8')) for path in inputs]
    result = derive(evidence, metrics, a.source)
    put(a.out, result)
    print(json.dumps(dict(source=a.source, totals=result['totals'], boxes=len(result['boxes']))))


if __name__ == '__main__':
    main()
