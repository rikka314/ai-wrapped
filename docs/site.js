(() => {
  'use strict';
  const $ = (sel) => document.querySelector(sel);
  const each = (sel, fn) => document.querySelectorAll(sel).forEach(fn);
  const field = $('#message');
  const prompts = {
    home: $('[data-home]').dataset.home,
    full: field ? field.defaultValue : $('#guide')?.textContent,
    short: $('#short')?.content.textContent,
    codex: '用 $ai-wrapped 做我的 AI 年度回顾。检查本机、我已授权的其他个人设备、ChatGPT 对话和独立记忆。不等导出，标明资料缺口，不编造。生成含私人信的离线互动年报和纸飞机分享卡，卡上印出展示页网址，并保留指向同一页的二维码。'
  };
  let timer;
  function flash(message){
    clearTimeout(timer);
    $('#feedback').textContent=message;
    timer=setTimeout(()=>$('#feedback').textContent='',3200);
  }

  // Some in-app browsers restrict clipboard access or lack native modal dialogs.
  const manual=$('#manual');
  const selection=manual.querySelector('textarea');
  function selectText(){
    selection.focus();
    selection.select();
    selection.setSelectionRange(0,selection.value.length);
    selection.scrollTop=0;
  }
  $('#select-all').onclick=selectText;
  $('#dismiss').onclick=()=>manual.close?manual.close():manual.removeAttribute('open');
  async function copy(text,success){
    if(!text.trim()){flash('请先填写要复制的内容');return}
    try{
      await navigator.clipboard.writeText(text);
      flash(success);
    }catch{
      selection.value=text;
      if(manual.showModal)manual.showModal();else manual.setAttribute('open','');
      selectText();
      // Older embedded browsers may still allow copy during the user's tap.
      try{
        if(document.execCommand('copy')){
          $('#dismiss').click();
          flash(success);
        }
      }catch{ /* Leave the selected text available for long-press. */ }
    }
  }
  each('[data-copy]',b=>b.onclick=()=>{
    const key=b.dataset.copy;
    const text=key==='message'?field.value:prompts[key];
    copy(text,key==='home'?'首页网址已复制，可以发给朋友。':'已复制，粘贴到常用的 AI 对话框。');
  });

  if(!field)return;
  const hints={
    chatgpt:$('#hint').textContent,
    codex:'已安装 ai-wrapped？选「本地 Skill」调用它。还没安装也能用完整指令制作文字版。',
    deepseek:'把完整指令粘贴到 DeepSeek。如果看不到以前的对话，再补充几段摘录。',
    doubao:'把完整指令粘贴到豆包。你可以补充一件年初常问的事，和一件后来亲手做成的事。',
    other:'完整指令可直接粘贴，无需联网。若 AI 看不到历史记录，补充几段自己选的聊天摘录。'
  };
  const press=(s,k)=>each('[data-'+s+']',el=>el.setAttribute('aria-pressed',String(el.dataset[s]===k)));
  function setMode(mode){
    press('mode',mode);
    field.rows=mode==='full'?7:5;
    field.value=prompts[mode];
    field.scrollTop=0;
    $('#copyLabel').textContent=({short:'复制链接口令',full:'复制完整年报指令',codex:'复制本地 Skill 口令'})[mode];
  }
  each('[data-agent]',b=>b.onclick=()=>{
    const agent=b.dataset.agent;
    press('agent',agent);
    $('#hint').textContent=hints[agent];
    $('[data-mode="codex"]').hidden=agent!=='codex';
    setMode('full');
  });
  each('[data-mode]',b=>b.onclick=()=>setMode(b.dataset.mode));
  each('[data-guess]',b=>b.onclick=()=>{
    press('guess',b.dataset.guess);
    $('#answer').textContent=(b.dataset.guess==='1'?'猜中了！':'答案是「能活吗？」')+'这句话单独出现了 12 次。到了四月，第一句「发芽了！」也来了。';
  });
})();
