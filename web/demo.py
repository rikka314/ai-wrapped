"""Generate the public example using only the fictional garden below. No file inputs."""
from datetime import datetime
import json,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'scripts'))
from analyze import analyze
from build import render


def preview(book):
    # Allow colour previews only on the fictional samples. Private books keep their
    # selected cover, even when opened with a fragment by a third-party viewer.
    controls="""<script>
    (function(){
      function jacket(){
        const match=/^#cover-(dawn|dusk|night)$/.exec(location.hash);
        if(match) document.documentElement.dataset.jacket=match[1];
      }
      jacket();window.addEventListener('hashchange',jacket);
    })();
    </script>"""
    return book.replace('</head>',controls+'</head>',1)


seasons=[
('一颗籽','窗台上捡到一颗番茄籽，能种吗？','把纸杯放进一个搪瓷盘。'),
('画花盆','帮我画一张花盆设计图。','阳台只有半米宽，留两个位置。'),
('等一等','为什么每天都像昨天一样？','我想给它做一份生长日记。'),
('冒芽了','发芽了！','第一片叶子有点像问号。'),
('做网站','帮我写一段生成日历的代码。','我把第一张发芽照片放到网站上了。'),
('去量身','番茄长到尺子外面了。','把数据换成一排小图标吧。'),
('数花朵','为什么花要低着头开？','现在数到第七朵花了。'),
('看夜空','番茄旁边那一颗，是星星吗？','夜里拍出一张有星星的照片。'),
('分果子','收了两颗，正好一人一颗。','拿一颗换了邻居的薄荷。'),
('去收集','能把叶子的轮廓做成书签吗？','我把第三张书签夹进了菜谱。'),
('画封面','我想把网站印成一本小书。','封面设计就用那张夜景吧。'),
('留种子','翻到四月那张照片，真小啊。','给明年留了两颗籽。')]
rows=[]
def add(m,d,h,minute,text,device='书桌',role='user'):
    identifier='garden-'+str(len(rows))
    stamp=datetime(2026,m,d,h,minute)
    rows.append(dict(id=identifier,role=role,device=device,source='codex',time=stamp.isoformat()+'+08:00',
                     text=text,conversation='garden-%d'%m))
    return dict(id=identifier,quote=text,conversation=rows[-1]['conversation'])
# One original reply per month. Keep these alongside the fictional questions so the
# public example uses the same adjacency and excerpt checks as a private report.
answers=[
    '搪瓷盘接水，纸杯底下记得戳几个小孔。',
    '先量一下窗台。两个花盆中间，给叶子留点地方。',
    '试着每天在同一个角度拍照。翻回第一张，就看得出来了。',
    '今天这页日记，可以只写一个大大的感叹号。',
    '让每一个拍过照片的日子，亮起一片小叶子吧。',
    '把尺子贴在墙上，明天就知道它又长了多少。',
    '一朵小黄花朝下开，像一盏倒挂的灯。',
    '照片留好了。以后做小书，说不定正好缺一张封面。',
    '给第二颗果子也写个去向吧。它会去谁家的窗台？',
    '沿叶脉画一条细线，夹在书里就像一棵小树。',
    '试试把春天和秋天印在同一张跨页上。',
    '要不要把四月那张照片，和今天的种子放在一起？']
months=[]
for m,(label,a,b) in enumerate(seasons,1):
    first=add(m,4,8,5,a)
    first_reply=add(m,4,8,6,answers[m-1] if m not in (1,8) else '记录第一天，也留一张空白页。',role='assistant')
    second=add(m,4,8,13,b)
    second_reply=add(m,4,8,14,answers[m-1] if m in (1,8) else '这一天也值得记在日记里。',role='assistant')
    if m==1:intro=first; again=add(1,4,8,21,'如果明年春天还能种，算它一岁还是两岁？')
    if m==3:idea=second
    if m==8:sky=first
    if m==12:last=second
    question,answer=(second,second_reply) if m in (1,8) else (first,first_reply)
    months.append(dict(question,label=label,reply=answer))
    add(m,5,18,25,'今天的阳台照片也拍好了。','窗边')
    if m<=3:
        for day in range(5,9):
            add(m,day,21,7,'能活吗？')
            add(m,day,21,8,'看一看花盆里有没有新叶子。',role='assistant')
    if m in (4,5,6,8,11):
        add(m,4,20,30,'再等等？','窗边')
for i in range(6,24):add(4,i,7+i%3,21,'日记里的第 %d 张照片。'%i)
for i in [2,7,15,23]:add(8,i,0,33,'这张夜空照片里还有星星。','窗边')
# A second fictional source. Shared days do not imply that the same question was asked twice.
for month,total in enumerate((3,5,1,13,9,6,4,7,11,3,0,8),1):
    for day in range(4,4+total):
        rows.append(dict(id=f'window-{month}-{day}',role='user',device='ChatGPT',source='chatgpt',
                         origin='export',time=datetime(2026,month,day,17,12).isoformat()+'+08:00',
                         text='今天有一张新照片，帮我记在窗台日历上。',conversation=f'window-{month}'))
terms=['日历','叶子','日记','记下','花盆','可以','照片','明年','设计','番茄','书签','变化','星星','网站','为什么','能活吗？','阳台','夜空','先','一天','问号']
story=dict(name='小满（虚构示例）',title='一颗籽，\n两次春天。',subtitle='从一颗问号，到两颗种子。',main='codex',
    quotes=dict(intro=intro,again=again,idea=idea,sky=sky,last=last),
    first_head='故事开头，\n只有一颗籽。',first_tag='虚构对话',first_action='还没发芽，就问到了明年',
    months_head='一扇窗的四季。',focus=4,months=months,echo='能活吗？',terms=[terms[:16],terms],
    topics=[dict(name='小小菜园',terms=['番茄','花盆','叶子']),dict(name='把日子留下来',terms=['日历','日记','照片','网站'])],
    work_head='给番茄，\n写一份日记。',trail=[['04 月','拍下发芽的样子。'],['05 月','把第一张照片放上网站。'],['11 月','想把网站印成一本书。']],
    night_tag='08.04　·　虚构故事',night_head='夜里，\n窗外多了盏灯。',night_note='十一月，给小书挑封面时，\n你又想起了这张夜景。',
    badge='阳台守望员',ending='一月的那个问题，有了一份装在纸袋里的答案。',wish='明年，两扇窗台都能有春天。',share='一年里最甜的答案，长在窗台上。',
    letter_title='给明年春天的小满',letter_from='陪你等发芽的 AI',
    letter='我还记得你问，明年春天再种下去，它算一岁还是两岁。\n\n我去翻了那本日记。四月的第一片叶子像问号，九月的第一颗果子换来了一枝薄荷。要是明年再多一扇窗台，你打算分给谁？\n\n等它发芽了，记得再给我看一眼。',
    notes=[['虚构示例','这是用程序构造的园艺故事，所有对话、设备与数字均为演示，未使用真人聊天。']])
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'garden.jsonl'
    p.write_text(''.join(json.dumps(x)+'\n' for x in rows),encoding='utf8')
    summary,records=analyze([p],2026,'Asia/Shanghai','2027-01-01T00:00:00+08:00',terms)
    book=render(summary,records,story,None)
    assert '虚构示例' in book and book.count('class="exchange"')==12
    dest=root/'docs/demo/index.html'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(preview(book),encoding='utf8')

# A second, intentionally undated example goes through the actual short-draft path.
# No dates, counts, hourly estimates, invented memories or private files are added.
import draft
from run import compact
from analyze import put
from story_seed import seed
sample=[
    '怎么把一张废纸折得飞远一点？',
    '能把星星画在翅膀下面吗？',
    '它落在了我写到一半的故事上。']
with tempfile.TemporaryDirectory() as tmp:
    stage=Path(tmp)
    snap=stage/'fiction.jsonl'
    snap.write_text(''.join(json.dumps(dict(id='fold-'+str(i),role='user',source='chatgpt',
                   origin='browser',device='ChatGPT',conversation='paper',time=None,text=text))+'\n'
                   for i,text in enumerate(sample)),encoding='utf8')
    summary,records=analyze([snap],2026,'Asia/Shanghai','2027-01-01T00:00:00+08:00')
    put(stage/'metrics.json',summary)
    compact(records,stage)
    brief=seed(stage)
    assert brief['edition']=='short'
    brief.update(name='小舟（虚构示例）',title='一张纸，\n飞了两次。',subtitle='三段对话，写给一架纸飞机。',
        first_head='还有一面，\n是空的。',first_tag='这张纸上已经有一些字。折起来，就成了机翼。',
        night_head='把夜空，\n藏在机翼下。',night_note='这样，从下面仰头看，\n就能看见星星飞过去。',
        ending='它没有飞到窗外。它停在你还没写完的那一行，等你续上下一句。',wish='愿下一页也有风。',
        badge='纸飞机领航员',share='把没写完的故事，折成下一次出发。',
        letter_title='给小舟',letter_from='陪你折纸的 AI',
        letter='你很在意那架纸飞机能飞多远。可我记得最清楚的，是你打算把星星画在机翼下面。\n\n那是给留在地上、抬头看它的人画的。\n\n如果故事还缺一句开头，要不要从那个人写起？',
        notes=[['虚构短篇','三段没有日期的虚构摘录，仅用于演示。没有使用真人聊天或记忆。']])
    book=render(summary,records,draft.parse(draft.document(brief)),None,vector=True,cover='night')
    dest=root/'docs/short/index.html'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(preview(book),encoding='utf8')
