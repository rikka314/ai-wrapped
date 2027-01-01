/* Public, static showcase. No input fields, analytics, storage, or requests. */
(() => {
  const $ = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const tabs = all('[data-page]');
  if (tabs.length) {
    $('.switcher').hidden = false;
    function show(tab) {
      for (const item of tabs) {
        item.setAttribute('aria-pressed', String(item === tab));
        document.getElementById(item.dataset.page).hidden = item !== tab;
      }
    }
    tabs.forEach((tab,i) => {
      tab.onclick = () => show(tab);
      tab.onkeydown = e => {
        if (!['ArrowRight','ArrowLeft'].includes(e.key)) return;
        e.preventDefault();
        const next = tabs[(i+(e.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length];
        show(next);
        next.focus({preventScroll:true});
      };
    });
    for(const b of all('[data-hour]')) b.onclick = () => {
      const match = b.dataset.hour === '8';
      for(const choice of all('[data-hour]')) choice.setAttribute('aria-pressed',String(choice===b));
      $('#answer').textContent = (match?'猜中了！':'最热闹的是早晨。')+'8 点到 9 点，小满发了 31 条消息。';
    };
  }
  const notify = $('#copy-result') || $('#feedback');
  const backup = $('#manual-copy');
  for(const b of all('[data-copy]')) {
    b.hidden = false;
    b.onclick = async () => {
      const agent = b.dataset.copy === 'agent';
      const value = agent ? document.querySelector('meta[name="ai-wrapped-request"]').content : $('.showcase').href;
      let ok = false;
      try {await navigator.clipboard.writeText(value); ok = true;} catch {}
      if(!ok) {
        backup.hidden = false;
        backup.textContent = value;
        const range = document.createRange();
        range.selectNodeContents(backup);
        const selection = getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        try {ok = document.execCommand('copy');} catch {}
        if(ok) {backup.hidden=true;selection.removeAllRanges();}
        else backup.scrollIntoView({block:'nearest'});
      } else backup.hidden=true;
      notify.textContent = ok ? (agent?'已复制。打开 Codex 等 Agent，粘贴后发送。':'已复制展示页网址。') : '浏览器限制了复制，请长按选中的内容复制。';
      if(!agent) {
        clearTimeout(window.wrappedNotice);
        window.wrappedNotice=setTimeout(()=>notify.textContent='',3500);
      }
    };
  }
})();
