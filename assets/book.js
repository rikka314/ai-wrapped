(() => {
  const $ = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)];
  const pages=all('.page'), reduce=matchMedia('(prefers-reduced-motion: reduce)');
  document.documentElement.classList.add('js');
  let index=-1, busy=false;
  const music=$('#music'), sound=$('#sound');
  if(music){
    sound.hidden=false; music.volume=.48;
    const status=()=>{ sound.setAttribute('aria-pressed',String(!music.paused)); sound.setAttribute('aria-label',music.paused?'播放原创音乐':'暂停原创音乐') };
    music.onplay=music.onpause=status;
    sound.onclick=async()=>{if (music.paused){try{await music.play()}catch{sound.title='请在系统浏览器打开以播放配乐';status()}}else music.pause()};
    document.addEventListener('visibilitychange',()=>{if(document.hidden) music.pause()});
  }
  function jump(n){
    all('dialog[open]').forEach(d=>d.close());
    const goal=pages[Math.max(0,Math.min(pages.length-1,n))];
    goal.scrollIntoView({behavior:reduce.matches?'instant':'smooth',block:'start'});
  }
  function update(){
    busy=false; let current=0;
    pages.forEach((p,j)=>{if(p.getBoundingClientRect().top<=innerHeight*.48) current=j});
    if(current===index) return;
    index=current;
    pages.forEach((p,i)=>p.classList.toggle('active',i===index));
    const page=pages[index];
    document.documentElement.dataset.theme=page.matches('.ink,.blue,.mail')?'dark':'light';
    document.documentElement.dataset.cover=String(index===0);
    $('#pos').textContent=String(index+1).padStart(2,'0')+' / '+String(pages.length).padStart(2,'0');
    $('.progress i').style.transform='scaleX('+((index+1)/pages.length)+')';
    $('#prev').disabled=!index;$('#next').disabled=index===pages.length-1;
    const number=page.querySelector('.current [data-count]');
    if(number&&!number.dataset.played&&!reduce.matches){
      number.dataset.played='yes';
      const start=performance.now(), end=Number(number.dataset.count);
      function tick(now){
        const x=matchMedia('print').matches?1:Math.min(1,Math.max(0,(now-start)/820));
        number.textContent=Math.round(end*(1-Math.pow(1-x,4))).toLocaleString('en-US');
        if(x<1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick)
    }
  }
  document.addEventListener('scroll',()=>{if(!busy) requestAnimationFrame(update);busy=true},{passive:true});
  addEventListener('resize',update);
  $('#prev').onclick=()=>jump(index-1);$('#next').onclick=()=>jump(index+1);
  all('[data-jump]').forEach(b=>b.onclick=()=>jump(Number(b.dataset.jump)-1));
  function openDialog(d){all('dialog[open]').forEach(v=>v.close()); d.showModal();d.scrollTop=0}
  if($('#topic')) $('#topic').onclick=()=>openDialog($('#interests'));
  $('#index').onclick=()=>openDialog($('#menu'));
  all('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  all('[data-note]').forEach(b=>b.onclick=()=>openDialog($('#info')));
  all('dialog').forEach(d=>d.addEventListener('click',e=>{
    const r=d.getBoundingClientRect();
    if(e.target===d && (e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))d.close()
  }));
  document.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||$('dialog[open]')||e.target.matches('input,textarea'))return;
    const keys={ArrowUp:index-1,ArrowLeft:index-1,ArrowRight:index+1,ArrowDown:index+1,Home:0,End:pages.length-1};
    if(e.key in keys){e.preventDefault();jump(keys[e.key])}
  });
  const picker=$('#month');
  if(picker){
    const ledgers=all('.ledger'), tabs=all('.sourceTabs button'), overlap=$('[data-overlap]');
    function monthChanged(value){
      const idx=Number(value)-1;
      const shared=overlap?overlap.dataset.overlap.split(',')[idx]:null;
      if(overlap){
        const full=overlap.dataset.full.split(',').includes(String(value));
        overlap.textContent='　/　'+value+' 月'+(full?' '+shared+' 天全勤':'有 '+shared+' 天');
      }
      for(const panel of ledgers){
        const input=panel.querySelector('input'), result=panel.querySelector('output');
        input.value=value;
        const n=Number(input.dataset.values.split(',')[idx]);
        result.textContent=value+' 月　'+n.toLocaleString('en-US')+' 条';
        input.setAttribute('aria-valuetext',result.textContent+(overlap?'，两边都有发言的日子 '+shared+' 天':''));
        panel.querySelectorAll('.bars i').forEach((item,i)=>item.classList.toggle('peak',idx===i));
      }
    }
    ledgers.forEach(panel=>panel.querySelector('input').oninput=e=>monthChanged(e.target.value));
    monthChanged(picker.value);
    for(const tab of tabs)tab.onclick=()=>{
      for(const b of tabs)b.setAttribute('aria-pressed',String(b===tab));
      for(const p of ledgers)p.classList.toggle('current',p.id===tab.getAttribute('aria-controls'));
      document.dispatchEvent(new Event('ledgerchange'));
    };
    // Printed copies always highlight each series' own highest month(s).
    function printMonths(){
      for(const panel of ledgers){
        const series=panel.querySelector('input').dataset.values.split(',').map(Number);
        const count=panel.querySelector('[data-count]');
        count.textContent=Number(count.dataset.count).toLocaleString('en-US');
        panel.querySelectorAll('.bars i').forEach((item,i)=>item.classList.toggle('peak',series[i]===Math.max(...series)));
      }
    }
    if(matchMedia('print').matches)printMonths();
    addEventListener('beforeprint',printMonths);
    addEventListener('afterprint',()=>monthChanged(picker.value));
    for(const [prefix,item] of [['month','memory'],['side','cloud']]){
      const controls=all('[data-'+prefix+']');
      for(const b of controls) b.onclick=()=>{
        controls.forEach(v=>v.setAttribute('aria-pressed',String(v===b)));
        all('[data-'+item+']').forEach(v=>v.hidden=v.dataset[item]!==b.dataset[prefix]);
      }
    }
  }
  $('.look').onclick=()=>{
    const on=$('.night').classList.toggle('lit');
    $('.look').setAttribute('aria-pressed',String(on));
    $('.look span').textContent=on?'收起星图':'轻点星光';
    $('.reveal').setAttribute('aria-hidden',String(!on));
  };
  $('.reveal').setAttribute('aria-hidden','true');

  if($('#hour')){
    // The dial masks activity until the guess. Every tied hour wins.
    const hour=$('#hour'), counts=hour.dataset.values.split(',').map(Number);
    const peak=Math.max(...counts), game=$('.game'), guess=$('#guess');
    function paintHour(print=false){
      const value=print?counts.indexOf(peak):Number(hour.value);
      const time=String(value).padStart(2,'0')+':00';
      const note=print||game.classList.contains('answered')?counts[value].toLocaleString('en-US')+' 条':'我的猜测';
      $('.dialtime').textContent=time;
      $('.dialnote').textContent=note;
      $('#needle').setAttribute('transform','rotate('+15*value+' 150 150)');
      hour.setAttribute('aria-valuetext',time+'，'+note);
    }
    hour.oninput=()=>paintHour();
    guess.onclick=()=>{
      const answered=game.classList.toggle('answered');
      const hit=counts[Number(hour.value)]===peak;
      $('#verdict').textContent=answered?(hit?'猜中了！':'这次没猜中。'):'';
      guess.textContent=answered?'再猜一次':'揭晓答案';
      if(!answered)hour.value='12';
      paintHour();
      hour.focus({preventScroll:true});
    };
    paintHour(matchMedia('print').matches);
    addEventListener('beforeprint',()=>paintHour(true));
    addEventListener('afterprint',()=>paintHour());

    // Shuffle once per reading. Opening the box after the last draw shows a recap.
    const cards=all('.factlist article'), deck=cards.slice(), blind=$('#blind');
    const another=$('#another'), draw=$('#draw');
    for(let i=deck.length-1;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));
      [deck[i],deck[j]]=[deck[j],deck[i]];
    }
    function drawCard(){
      const card=deck.pop();
      if(card){
        $('#prize').replaceChildren(card.cloneNode(true));
        $('#drawCount').textContent=(cards.length-deck.length)+' / '+cards.length;
      }else{
        $('#prize').replaceChildren(...cards.map(c=>c.cloneNode(true)));
        $('#drawCount').textContent='全部回忆';
      }
      if(!deck.length){
        draw.textContent='查看全部回忆';
        another.textContent='收好回忆';
      }
      blind.scrollTop=0;
    }
    draw.onclick=()=>{drawCard();openDialog(blind)};
    another.onclick=()=>{if(deck.length)drawCard();else blind.close()};

  }
  const envelope=$('#unseal'), mail=$('.mail'), letter=$('#letterText');
  if(envelope){
    const fold=$('#fold');
    const setOpen=open=>{
      mail.classList.toggle('unsealed',open);
      envelope.setAttribute('aria-expanded',String(open));
      (open?letter:envelope).focus({preventScroll:true});
      if(mail.getBoundingClientRect().top< -12 || mail.getBoundingClientRect().top>12)
        mail.scrollIntoView({block:'start',behavior:'instant'});
    };
    envelope.onclick=()=>setOpen(true);
    fold.onclick=()=>setOpen(false);
    mail.classList.add('canOpen');
  }
  const card=$('#shareImage'), status=$('#shareStatus'), guide=$('#guide');
  const preview=$('#preview');
  if(typeof preview.showModal==='function'){
    const qr=$('#scanPanel'), toggle=$('#toggleQR');
    function showCode(on){
      qr.hidden=!on;
      preview.querySelector('img').hidden=on;
      toggle.textContent=on?'看整张图':'放大二维码';
      toggle.setAttribute('aria-expanded',String(on));
      preview.scrollTop=0;
    }
    toggle.onclick=()=>showCode(qr.hidden);
    const zoom=e=>{
      if(!preview.querySelector('img')){
        const full=new Image(1080,1920);
        full.alt=card.alt;full.src=card.src;preview.append(full);
      }
      const box=card.getBoundingClientRect();
      const hit=e?.detail>0 && (e.clientX-box.left)/box.width>=.57 && (e.clientY-box.top)/box.height>=.76;
      showCode(hit);
      openDialog(preview);
    };
    card.setAttribute('role','button');
    card.setAttribute('aria-label','放大预览，'+card.alt);
    card.setAttribute('aria-haspopup','dialog');
    card.tabIndex=0;
    card.onclick=zoom;
    card.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();zoom()}};
    status.textContent='点图可放大，完整报告请留给自己。';
  }
  let timer;
  function announce(text){
    status.textContent=text;
    status.classList.add('flash');
    clearTimeout(timer);
    timer=setTimeout(()=>status.classList.remove('flash'),3000);
  }
  $('#savePNG').onclick=async()=>{
    let url=card.src;
    if(!url.startsWith('data:image/png;')){
      try{
        await card.decode();
        const canvas=document.createElement('canvas');
        canvas.width=1080;canvas.height=1920;
        canvas.getContext('2d').drawImage(card,0,0,1080,1920);
        url=canvas.toDataURL('image/png');
      }catch{announce('请长按或右键保存明信片。');return}
    }
    const a=document.createElement('a');
    a.download='Share.png';a.href=url;
    document.body.append(a);a.click();a.remove();
    announce('若未下载，点开明信片，长按图片保存。');
  };
  $('#copyURL').onclick=async()=>{
    let copied=false;
    try{
      await navigator.clipboard.writeText($('#copyURL').dataset.url);
      copied=true;
    }catch{
      const temp=document.createElement('textarea');
      temp.value=$('#copyURL').dataset.url;
      temp.setAttribute('readonly','');
      temp.style.cssText='position:fixed;inset:0;opacity:0;pointer-events:none';
      document.body.append(temp);temp.select();
      try{copied=document.execCommand('copy')}catch{}
      temp.remove();
      if(!copied){
        guide.classList.add('manual');
        guide.textContent=$('#copyURL').dataset.url;
        guide.href=guide.textContent;
        const selection=getSelection(), range=document.createRange();
        range.selectNodeContents(guide);
        selection.removeAllRanges();selection.addRange(range);
      }
    }
    announce(copied?'已复制年报首页网址。':'请长按或选中下方链接复制。');
  };
  update();
})();
if(typeof ResizeObserver!=='undefined' && !matchMedia('print').matches){
  const sample=document.querySelector('.lead .caption');
  const adapt=()=>{document.documentElement.classList.toggle('bigText',parseFloat(getComputedStyle(sample).fontSize)>28 && innerWidth<820)};
  new ResizeObserver(adapt).observe(sample);
  adapt();
}
// Fit only display lettering under OS text enlargement. Keep running text fully reflowable.
if(typeof ResizeObserver!=='undefined' && !matchMedia('print').matches){
  const large=document.querySelectorAll('header .mast, h1, .display, .words h2');
  function fit(){
    for(const x of large){
      const brand=x.matches('header .mast');
      const fitWidth=brand?innerWidth-document.querySelector('.controls').offsetWidth-2*parseFloat(getComputedStyle(document.querySelector('header')).left)-68:x.closest('.split')?.children[0].clientWidth || innerWidth*.87;
      x.style.removeProperty('zoom');
      const width=brand?x.scrollWidth:x.matches('.display')?parseFloat(getComputedStyle(x).fontSize)*Math.max(3.35,x.textContent.length*.6):x.matches('h1, .words h2')?parseFloat(getComputedStyle(x).fontSize)*4:0;
      if(width>fitWidth && fitWidth>0 && (brand||document.documentElement.classList.contains('bigText')||x.matches('.display'))){
        x.style.zoom=Math.min(1,fitWidth/width);
      }
    }
  }
  new ResizeObserver(()=>requestAnimationFrame(fit)).observe(document.querySelector('.lead .caption'));
  document.addEventListener('ledgerchange',fit);
  addEventListener('resize',fit);fit();
}
