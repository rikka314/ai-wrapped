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
    document.documentElement.dataset.theme=page.classList.contains('ink')||page.classList.contains('blue')?'dark':'light';
    document.documentElement.dataset.cover=String(index===0);
    $('#pos').textContent=String(index+1).padStart(2,'0')+' / '+String(pages.length).padStart(2,'0');
    $('.progress i').style.transform='scaleX('+((index+1)/pages.length)+')';
    $('#prev').disabled=!index;$('#next').disabled=index===pages.length-1;
    const number=page.querySelector('[data-count]');
    if(number&&!number.dataset.played&&!reduce.matches){
      number.dataset.played='yes';
      const start=performance.now(), end=Number(number.dataset.count);
      function tick(now){
        const x=Math.min(1,Math.max(0,(now-start)/820));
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
  picker.oninput=()=>{
    const idx=Number(picker.value)-1, val=picker.dataset.values.split(',')[idx];
    $('#result').textContent=(idx+1)+' 月　'+Number(val).toLocaleString('en-US')+' 条';
    picker.setAttribute('aria-valuetext',$('#result').textContent);
    all('.bars i').forEach((item,i)=>item.classList.toggle('peak',idx===i));
  }; picker.oninput();
  for(const [prefix,item] of [['month','memory'],['side','cloud']]){
    const controls=all('[data-'+prefix+']');
    for(const b of controls) b.onclick=()=>{
      controls.forEach(v=>v.setAttribute('aria-pressed',String(v===b)));
      all('[data-'+item+']').forEach(v=>v.hidden=v.dataset[item]!==b.dataset[prefix]);
    }
  }
  $('.look').onclick=()=>{
    const on=$('.night').classList.toggle('lit');
    $('.look').setAttribute('aria-pressed',String(on));
    $('.look span').textContent=on?'收起星图':'轻点星光';
    $('.reveal').setAttribute('aria-hidden',String(!on));
  };
  $('.reveal').setAttribute('aria-hidden','true');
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
  addEventListener('resize',fit);fit();
}
