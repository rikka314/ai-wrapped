/* Public, static showcase. The selected year only changes clipboard text. No storage or requests. */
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
  const year = $('#report-year');
  if(year) {
    const current = new Date().getFullYear();
    for(let y=current; y>=Math.min(2022,current-1); --y) {
      year.add(new Option(y+' 年',String(y),y===current-1,y===current-1));
    }
    year.closest('label').hidden=false;
    year.onchange=()=>{
      backup.hidden=true;
      backup.textContent='';
      notify.textContent='';
    };
  }
  for(const b of all('[data-copy]')) {
    b.hidden = false;
    b.onclick = async () => {
      const agent = b.dataset.copy === 'agent';
      const chosen = year?.value;
      const value = agent
        ? document.querySelector('meta[name="ai-wrapped-request"]').content.replace('2026 年度回顾',chosen+' 年度回顾')
        : $('.showcase').href;
      let ok = false;
      try {await navigator.clipboard.writeText(value); ok = true;} catch {}
      if(agent && chosen!==year.value) return;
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
      notify.textContent = ok ? (agent?'已复制 '+chosen+' 年的请求，粘贴到 Agent 即可。':'已复制展示页网址。') : '浏览器限制了复制，请长按选中的内容复制。';
      if(!agent) {
        clearTimeout(window.wrappedNotice);
        window.wrappedNotice=setTimeout(()=>notify.textContent='',3500);
      }
    };
  }
})();
