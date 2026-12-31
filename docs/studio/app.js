(() => {
  'use strict';
  // Web servers resolve index.html, local previews need the explicit filename.
  if(location.protocol==='file:'){
    for(const a of document.querySelectorAll('a[href^="."]')){
      if(a.pathname.endsWith('/'))a.pathname+='index.html';
    }
  }
  const $ = id => document.getElementById(id);
  const general = {badge:'年度探索者', share:'把这一年的对话，折成一架纸飞机。'};
  const source = $('source');
  const maxSize = 64000;
  const repairText = [
    '请修正你上一条回复的年报格式。保留原有事实、私人信内容和分享文案，禁止补造数字、身份和经历。',
    '只输出一个能被 JSON.parse 直接解析的对象，无注释、解释、Markdown 或 HTML。键名和字符串用英文双引号，引号和换行按 JSON 转义，末项不要逗号。',
    'year 为四位年份数字，title、scope、badge、wish、letter、share 为非空字符串，分别不超过 30、200、14、100、600、32 字。letter 包含称呼、署名和分段，badge 与 share 只放可公开的文字。',
    'chapters 是 3–7 项的数组，每项包含非空字符串 label、headline、text，分别不超过 14、26、160 字。可选 quiz 对象包含 question、answer 两个非空字符串，分别不超过 50、100 字。提交前自行验证 JSON 和所有字段。',
    '若资料不足，返回 {"status":"need_input","message":"请补充能代表这一年的聊天片段。"}'
  ].join('\n');

  function check(condition, message, repair = true) {
    if (!condition) throw Object.assign(new Error(message), {repair});
  }
  const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  function field(value, name, limit, fallback) {
    if (fallback && !String(value ?? '').trim()) return fallback;
    check(typeof value === 'string' && value.trim(), name + ' 缺失或为空，请让 AI 提供完整文字。');
    check(Array.from(value.trim()).length <= limit, name + ' 请控制在 ' + limit + ' 字以内。');
    return value.trim();
  }

  // Ignore Markdown fences and surrounding commentary. Discard trailing commas
  // only between JSON tokens. Quoted text, including the user's letter, is verbatim.
  function readObject(raw) {
    const text = raw.trim().replace(/\r\n?/g, '\n');
    check(text, '请粘贴 AI 返回的年报 JSON，或选择一个 JSON 文件。', false);
    check(text.length <= maxSize, '内容过长。请只复制年报 JSON，长度不超过 64,000 个字符。', false);
    const blocks = Array.from(text.matchAll(/^`{3}(?:json)?[ \t]*\n([\s\S]*?)\n[ \t]*`{3}[ \t]*$/gim));
    const input = (blocks.length ? blocks[blocks.length-1][1] : text).trim();
    check(!/^\[\s*(?:\{|\]|$)/.test(input), '这里需要年报 JSON 对象。请先将导出的记录交给 AI 整理。');
    const start = input.indexOf('{'), end = input.lastIndexOf('}');
    check(start >= 0, '没有找到年报 JSON。请复制 AI 返回的完整代码。');
    check(end > start, '这段 JSON 看起来被截断了。请检查末尾的右花括号。');
    let clean = '', quote = false, escape = false;
    for (let i = start; i <= end; i++) {
      const c = input[i];
      if (!quote && c === ',') {
        let j = i + 1;
        while (j <= end && /\s/.test(input[j])) j++;
        if (input[j] === '}' || input[j] === ']') continue;
      }
      if (escape) escape = false;
      else if (c === '"') quote = !quote;
      else if (quote && c === '\\') escape = true;
      // A few chat clients turn an escaped line break back into a literal one.
      if (quote && c === '\n') clean += '\\n';
      else if (quote && c === '\t') clean += '\\t';
      else clean += c;
    }
    try { return JSON.parse(clean); }
    catch { check(false, 'JSON 格式不完整。请检查双引号、逗号与换行，或让 AI 修复后重试。'); }
  }

  function parse(raw) {
    const data = readObject(raw);
    check(object(data), '请复制一个完整的 JSON 对象。');
    check(data.status !== 'need_input', 'AI 还需要一些资料。请回到原对话补充这一年的聊天片段，再粘贴新回复。', false);
    check(!('messages' in data || 'mapping' in data || 'conversations' in data),
      '这是聊天记录。请先让 AI 生成用于排版的年报 JSON。', false);
    check(!(data.title === '年报标题' && data.badge === '年度称号' && data.share === '可公开的短句'),
      'AI 原样返回了格式示例。请让它根据实际记录填写各项内容。');
    check(Array.isArray(data.chapters), '缺少章节数组 chapters。请确认复制的是 AI 返回的年报 JSON。');
    check(data.chapters.length > 0 && data.chapters.length <= 40, 'chapters 需要包含 1 至 40 个章节。');
    check(['number','string'].includes(typeof data.year) && /^(19|20|21)\d{2}$/.test(String(data.year)),
      'year 需要是 1900 至 2199 之间的四位年份。');
    let quiz;
    if (data.quiz != null) {
      check(object(data.quiz), 'quiz 需包含问题 question 与答案 answer。');
      quiz = {question:field(data.quiz.question,'问题 quiz.question',100),answer:field(data.quiz.answer,'答案 quiz.answer',250)};
    }
    field(data.letter, '私人信 letter', maxSize);
    return {
      year: Number(data.year),
      title: field(data.title, '标题 title', 64),
      scope: field(data.scope, '范围说明 scope', 800),
      badge: field(data.badge, '年度称号 badge', 14),
      chapters: data.chapters.map((item, i) => {
        const n = '第 ' + (i+1) + ' 章的';
        check(object(item), '请检查第 ' + (i+1) + ' 章，需包含 label、headline 和 text。');
        return {label:field(item.label,n+'小标题 label',70),headline:field(item.headline,n+'标题 headline',90),text:field(item.text,n+'正文 text',6000)};
      }),
      quiz,
      wish: field(data.wish, '给明年的话 wish', 800),
      letter: data.letter,
      share: field(data.share, '海报短句 share', 32)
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
      const text = byId('invite').href;
      const box = byId('copytext');
      try {
        await navigator.clipboard.writeText(text);
        box.hidden = true;
        byId('notice').textContent = '首页网址已复制，可以发给朋友。';
      } catch {
        box.hidden = false;
        box.value = text;
        box.focus();
        box.select();
        byId('notice').textContent = '请长按复制首页网址。';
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
    check(window.WrappedShare?.draw, '未加载海报组件。请保留年报 JSON，刷新页面后重试。', false);
    window.WrappedShare.draw(canvas, {year:data.year, badge:data.badge, share:data.share});
    const png = canvas.toDataURL('image/png');
    $('poster').src = png;
    $('poster').hidden = false;
    $('poster').alt = data.year + ' 年度分享海报 · ' + data.badge + ' · ' + data.share + ' · 展示页网址与二维码均指向 ' + window.WrappedShare.url;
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
    $('quiz-page').hidden = !data.quiz;
    $('question').textContent = data.quiz?.question || '';
    $('answer').textContent = data.quiz?.answer || '';
    $('reveal').open = false;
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
      $('quiz-page').before(page);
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
    pages.querySelector('#reveal').open = false;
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
  function clearError() {
    $('error').textContent = '';
    $('copy-status').textContent = '';
    $('problem').hidden = true;
    source.removeAttribute('aria-invalid');
  }
  function fail(message, repair = false) {
    $('error').textContent = message;
    $('repair').hidden = !repair;
    $('problem').hidden = false;
    source.setAttribute('aria-invalid','true');
    $('error').focus();
  }
  function render() {
    clearError();
    try { show(parse(source.value)); }
    catch (error) { fail(error.message, error.repair); }
  }

  let revision = 0, pasting = false;
  source.addEventListener('input', event => {
    clearError();
    revision++;
    const pasted = pasting || event.inputType === 'insertFromPaste';
    pasting = false;
    if (pasted) render();
  });
  // Some mobile browsers omit inputType on a paste.
  source.addEventListener('paste', () => {
    const before = source.value;
    pasting = true;
    setTimeout(() => {
      if (pasting && before !== source.value && book.hidden) render();
      pasting = false;
    }, 0);
  });
  $('pick').onclick = () => $('file').click();
  $('file').onchange = async event => {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = '';
    const current = ++revision;
    clearError();
    if (!/\.json$/i.test(file.name)) return fail('请选择扩展名为 .json 的年报文件。');
    if (file.size > maxSize * 4) return fail('文件过大。请只选择 AI 生成的年报 JSON。');
    try {
      const text = await file.text();
      if (current !== revision) return;
      source.value = text;
      render();
    } catch {
      if (current === revision) fail('无法读取文件，请直接复制 JSON 到输入框。');
    }
  };
  $('repair').onclick = async () => {
    let copied = false;
    try { await navigator.clipboard.writeText(repairText); copied = true; }
    catch {
      const box = document.createElement('textarea');
      box.className = 'clipboard';
      box.readOnly = true;
      box.value = repairText;
      document.body.append(box);
      box.select();
      try { copied = document.execCommand('copy'); } catch {}
      box.remove();
      $('repair').focus();
    }
    $('copy-status').textContent = copied ? '已复制。粘贴到刚才的 AI 对话中，再把修好的 JSON 带回来。' : '浏览器不允许复制。可在系统浏览器重试，或直接请 AI 修复上面的错误。';
  };
  $('composer').onsubmit = event => { event.preventDefault(); revision++; render(); };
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
    source.focus();
    source.select();
  };
  $('reset').onclick = () => {
    revision++;
    source.value = '';
    $('file').value = '';
    clearError();
    $('poster').removeAttribute('src');
    $('poster').alt = '年度分享海报';
    $('public-badge').value = '';
    $('public-share').value = '';
    book.querySelectorAll('.chapter').forEach(node=>node.remove());
    for (const id of ['bookYear','title','scope','badge','question','answer','wish','letter','notice']) $(id).textContent = '';
    $('letter-page').hidden = true;
    $('quiz-page').hidden = true;
    source.focus();
  };
})();
