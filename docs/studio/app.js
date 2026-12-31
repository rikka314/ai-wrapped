(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const sample = {
    year: 2026, title: '小小的山，慢慢地爬', badge: '周末探路员',
    scope: '虚构示例 · 仅取三段虚构对话，数字只描述这些片段。',
    chapters: [
      {label:'春 · 第一次出发', headline:'从家门口的坡开始', text:'“附近有没有一座走半小时就能登顶的山？”\n三月的第一个周六，你穿着旧帆布鞋，去看山顶那棵开白花的树。'},
      {label:'夏 · 计划之外', headline:'雨天也有新路线', text:'路线表上写着“沿山脊向北”，你却在凉亭里躲了整场雨。再打开对话，你问的第一件事，变成了怎么分辨雨燕和家燕。'},
      {label:'秋 · 年度彩蛋', headline:'同一座山，三种走法', text:'第一次只想找到路，第二次记住了鸟的名字。第三次你把路线画在纸上，留给第一次来爬山的朋友。'}
    ],
    wish:'明年，带上那张手绘地图，再去看一次白花。',
    letter:'给周末的探路员：\n\n还记得那次下雨吗？我给你排的路线只写到「沿山脊向北」。后来你在凉亭里，问我怎么分辨雨燕和家燕。那场雨让我们多聊了一会儿鸟。\n\n秋天，你把路画给了第一次上山的朋友。我有点好奇，那张地图上有没有一座小小的凉亭？\n\n等你下次回来讲给我听。\n\n陪你认鸟的 AI',
    share:'熟悉的路，也能走出新的风景。'
  };
  const general = {title:'这一年的对话', badge:'年度探索者', share:'把这一年的对话，折成一架纸飞机。'};
  function validate(condition, message) {
    if (!condition) throw new Error(message);
  }
  function isObject(value) {
    return !!value && typeof value === 'object' && !Array.isArray(value);
  }
  function field(value, name, limit, fallback = '') {
    if (value == null || value === '') return fallback;
    validate(typeof value === 'string' || typeof value === 'number', name + '请使用文字或数字。');
    const s = String(value).trim();
    validate(Array.from(s).length <= limit, name + '请控制在 ' + limit + ' 个字以内。');
    return s || fallback;
  }
  function parse(raw, year) {
    validate(raw.length <= 64000, '年报超过 64,000 个字符，请先精简。');
    const input = raw.replace(/\r\n?/g, '\n').trim();
    validate(input, '请先粘贴年报，或试读虚构示例。');
    // Copying an entire response may include prose before the final JSON block.
    const jsonBlock = Array.from(input.matchAll(/^```json[ \t]*\n([\s\S]+?)\n```[ \t]*$/gim)).pop();
    const fence = jsonBlock || input.match(/^```(?:txt|text|markdown)?[ \t]*\n([\s\S]+?)\n```$/i);
    const s = (fence ? fence[1] : input).trim();
    let data;
    if (jsonBlock || /^(?:\{|\[\s*\{)/.test(s) || /^```json/i.test(input)) {
      try { data = JSON.parse(s); }
      catch { throw new Error('JSON 格式有误。请复制完整的花括号和内容，检查引号、逗号及换行。'); }
      validate(isObject(data) && Array.isArray(data.chapters), '请使用包含 chapters 数组的年报 JSON 对象。');
    } else {
      const blocks = s.split(/\n[ \t]*\n+/).map(t => t.trim()).filter(Boolean);
      const title = blocks.length > 1 && /^# +[^\n]+$/.test(blocks[0]) ? blocks.shift().slice(2).trim() : general.title;
      const chapters = blocks.map((block, i) => {
        const [first, ...rest] = block.split('\n');
        const heading = first.replace(/^#{1,6}\s+/, '').trim();
        const caption = rest.join('\n').trim();
        const asTitle = heading && Array.from(heading).length <= (caption ? 90 : 26);
        return {label:'摘录 ' + String(i+1).padStart(2,'0'), headline:asTitle ? heading : '第 ' + (i+1) + ' 段回忆', text:asTitle ? caption : block};
      });
      data = {title, chapters, scope:'文字摘录 · 仅按粘贴的材料排版，未核验全年覆盖。'};
    }
    year = data.year ?? year;
    validate(['number','string'].includes(typeof year) && /^(19|20|21)\d{2}$/.test(String(year)), '请填写 1900 至 2199 之间的四位年份。');
    validate(data.chapters.length > 0 && data.chapters.length <= 40, '请准备 1 至 40 个章节，普通文字用空行分章。');
    validate(data.letter == null || typeof data.letter === 'string', '请把 letter 写成一整段文字，段落之间用 \\n\\n。');
    return {
      year: Number(year),
      title: field(data.title, '标题', 64, general.title),
      badge: field(data.badge, '年度称号 badge', 14, general.badge),
      scope: field(data.scope, '范围说明', 800, '对话样本 · 仅依据导入内容，全年覆盖情况未知。'),
      chapters: data.chapters.map((item, i) => {
        const n = '第 ' + (i+1) + ' 章';
        validate(isObject(item), n + '请提供 label、headline 和 text。');
        const label = field(item.label, n + '小标题', 70, n);
        const headline = field(item.headline, n + '标题', 90);
        const text = field(item.text, n + '正文', 6000);
        validate(headline || text, n + '缺少标题和正文。');
        return {label:headline ? label : n, headline:headline || label, text};
      }),
      wish: field(data.wish, '给明年的话', 800),
      letter: data.letter?.trim() ? data.letter : '',
      share: field(data.share, '海报短句 share', 32, general.share)
    };
  }

  // Self-contained for the offline file. Only static program text is copied.
  function activateReader() {
    const byId = id => document.getElementById(id);
    const book = byId('book');
    const poster = byId('poster');
    let current = 0;
    function pages() { return book.querySelectorAll('.sheet:not([hidden])'); }
    function update() {
      if (book.hidden) return;
      const all = pages();
      const middle = window.innerHeight * .48;
      current = 0;
      for (let i = 1; i < all.length; i++) {
        if (all[i].getBoundingClientRect().top > middle) break;
        current = i;
      }
      const last = current === all.length-1;
      byId('position').textContent = String(current+1).padStart(2,'0') + ' / ' + String(all.length).padStart(2,'0');
      byId('track').firstElementChild.style.transform = 'scaleX(' + ((current+1)/all.length) + ')';
      byId('prev').disabled = current === 0;
      byId('next').disabled = last;
      byId('jump').textContent = last ? '回到封面' : '分享页';
    }
    function go(index) {
      const page = pages()[index];
      if (!page) return;
      page.focus({preventScroll:true});
      page.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});
    }
    byId('jump').onclick = () => go(current === pages().length-1 ? 0 : pages().length-1);
    byId('next').onclick = () => go(current+1);
    byId('prev').onclick = () => go(current-1);
    addEventListener('keydown', event => {
      if (book.hidden || event.target.matches('input,textarea') || event.metaKey || event.altKey || event.ctrlKey || event.shiftKey) return;
      if (event.key === 'ArrowRight') go(current+1);
      if (event.key === 'ArrowLeft') go(current-1);
    });
    addEventListener('scroll', update, {passive:true});
    addEventListener('resize', update);
    addEventListener('pageshow', update);
    const consent = byId('consent');
    const save = byId('png');
    consent.checked = false;
    save.disabled = true;
    consent.onchange = () => { save.disabled = !consent.checked || poster.hidden; };
    save.onclick = () => {
      if (!consent.checked || poster.hidden) return;
      const link = document.createElement('a');
      link.download = 'AI-Wrapped-' + byId('bookYear').textContent + '.png';
      link.href = poster.src;
      link.click();
      byId('notice').textContent = '如果浏览器没有下载，请长按或右键保存海报。';
    };
    byId('copy').onclick = async () => {
      const text = '请打开 ' + 'https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt' + ' 按 AI Wrapped 模板，用你实际可见的对话和记忆给我做一份 ' +
        byId('bookYear').textContent + ' 年报。说明样本范围，不要推算全年总量。打不开链接请告诉我。';
      const box = byId('copytext');
      try {
        await navigator.clipboard.writeText(text);
        box.hidden = true;
        byId('notice').textContent = '邀请词已复制，不含你的年报内容。';
      } catch {
        box.hidden = false;
        box.value = text;
        box.focus();
        box.select();
        byId('notice').textContent = '请手动复制已选中的邀请词。';
      }
    };
    book.classList.add('interactive');
    update();
    return update;
  }

  function element(tag, className, text) {
    const el = document.createElement(tag);
    el.className = className;
    if (text) el.textContent = text;
    return el;
  }
  const book = $('book');
  const cover = book.querySelector('.cover');
  const wish = book.querySelector('.wish');
  const refresh = activateReader();
  cover.append(document.querySelector('.intro .landscape').cloneNode(true));
  function drawPoster(data) {
    const canvas = document.createElement('canvas');
    validate(window.WrappedShare?.draw, '没有载入海报组件，请确认 share.js 与排版室一起打开后重试。');
    window.WrappedShare.draw(canvas, {year:data.year, badge:data.badge, share:data.share});
    const png = canvas.toDataURL('image/png');
    $('poster').src = png;
    $('poster').hidden = false;
    $('poster').alt = data.year + ' 年度分享海报 · ' + data.badge + ' · ' + data.share;
    $('consent').checked = false;
    $('png').disabled = true;
    $('public-badge').value = data.badge;
    $('public-share').value = data.share;
    $('personalize').open = false;
    $('edit-error').textContent = '';
    $('notice').textContent = '';
  }
  function show(data) {
    drawPoster(data);
    $('bookYear').textContent = data.year;
    $('title').textContent = data.title;
    $('title').classList.toggle('long', Array.from(data.title).length > 14);
    $('scope').textContent = '收录范围　' + data.scope;
    $('badge').textContent = data.badge;
    $('wish').textContent = data.wish;
    wish.hidden = !data.wish;
    $('letter').textContent = data.letter;
    $('letter-page').hidden = !data.letter;
    book.querySelectorAll('.chapter').forEach(node => node.remove());
    data.chapters.forEach((chapter,i) => {
      const page = element('section','sheet chapter');
      page.tabIndex = -1;
      const copy = element('div','story');
      copy.append(element('p','overline',chapter.label));
      copy.append(element('h2',Array.from(chapter.headline).length > 17 ? 'long' : '',chapter.headline));
      if (chapter.text) copy.append(element('p','caption',chapter.text));
      const stamp = element('div','stamp');
      stamp.setAttribute('aria-hidden','true');
      stamp.append(element('b','',String(i+1).padStart(2,'0')));
      page.append(copy,stamp);
      wish.before(page);
    });
    $('copytext').hidden = true;
    $('studio').hidden = true;
    book.hidden = false;
    scrollTo(0,0);
    cover.focus({preventScroll:true});
    refresh();
  }
  function offline() {
    const doc = document.implementation.createHTMLDocument('AI Wrapped · ' + $('bookYear').textContent);
    doc.documentElement.lang = 'zh-CN';
    for (const meta of document.querySelectorAll('meta[charset],meta[name=viewport],meta[name=referrer],meta[http-equiv]')) {
      const copy = meta.cloneNode(true);
      if (meta.httpEquiv) copy.content = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'";
      doc.head.append(copy);
    }
    doc.head.append($('book-style').cloneNode(true));
    const pages = book.cloneNode(true);
    // Only show controls after scripts actually start in the destination viewer.
    pages.classList.remove('interactive');
    pages.querySelector('#editing').remove();
    pages.querySelector('#personalize').remove();
    pages.querySelector('#copytext').textContent = '';
    pages.querySelector('#copytext').hidden = true;
    pages.querySelector('#notice').textContent = '';
    pages.querySelector('#png').disabled = true;
    pages.querySelector('#consent').removeAttribute('checked');
    const script = doc.createElement('script');
    script.textContent = '(' + activateReader.toString() + ')();';
    doc.body.append(pages,script);
    const url = URL.createObjectURL(new Blob(['<!doctype html>\n',doc.documentElement.outerHTML],{type:'text/html;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'AI-Wrapped-' + $('bookYear').textContent + '.html';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  function render(demo) {
    $('error').textContent = '';
    try {
      const source = demo ? JSON.stringify(sample,null,2) : $('source').value;
      if (demo && !$('source').value.trim()) $('source').value = source;
      show(parse(source, $('year').value.trim()));
    } catch (error) {
      $('error').textContent = error.message;
      $('source').focus();
    }
  }
  $('year').value = new Date().getFullYear();
  $('composer').onsubmit = event => { event.preventDefault(); render(false); };
  $('download').onclick = offline;
  $('apply').onclick = () => {
    try {
      drawPoster({
        year: $('bookYear').textContent,
        badge: field($('public-badge').value, '称号', 14, general.badge),
        share: field($('public-share').value, '短句', 32, general.share)
      });
    } catch (error) { $('edit-error').textContent = error.message; }
  };
  $('anonymize').onclick = () => drawPoster({year:$('bookYear').textContent,...general});
  $('back').onclick = () => {
    book.hidden = true;
    $('studio').hidden = false;
    $('source').focus();
    if (location.search.includes('demo')) {
      try { history.replaceState(null, '', location.pathname); } catch { /* file:// */ }
    }
  };
  $('demo').onclick = () => render(true);
  $('reset').onclick = () => {
    $('source').value = '';
    $('error').textContent = '';
    $('year').value = new Date().getFullYear();
    $('poster').removeAttribute('src');
    $('poster').alt = '年度分享海报';
    $('public-badge').value = '';
    $('public-share').value = '';
    book.querySelectorAll('.chapter').forEach(node=>node.remove());
    for (const id of ['bookYear','title','scope','badge','wish','letter','notice']) $(id).textContent = '';
    $('letter-page').hidden = true;
    $('source').focus();
  };
  if (new URLSearchParams(location.search).has('demo')) render(true);
})();
