(() => {
  'use strict';
  const $ = (sel) => document.querySelector(sel);
  const each = (sel, fn) => document.querySelectorAll(sel).forEach(fn);
  const url='https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt';
  const fallback=$('#manual');
  let timer;
  function flash(message){
    clearTimeout(timer);
    $('#feedback').textContent=message;
    timer=setTimeout(()=>$('#feedback').textContent='',3200);
  }
  async function copy(text,success){
    try{
      await navigator.clipboard.writeText(text);
      flash(success);
    }catch{
      const t=fallback.querySelector('textarea');
      t.value=text;
      if(fallback.showModal)fallback.showModal();else fallback.setAttribute('open','');
      t.focus();t.select();
    }
  }
  fallback.querySelector('button').onclick=()=>fallback.close?fallback.close():fallback.removeAttribute('open');
  each('[data-copy]',b=>b.onclick=()=>{
    const key=b.dataset.copy;
    const text=key==='url'?url:key==='message'?$('#message').value:$('#guide').textContent;
    if(!text.trim()){flash('请先填写要复制的内容');return}
    copy(text,text===url?'链接已复制，去发给你的 AI 吧。':'已复制，粘贴到你的 AI 聊天框。');
  });
  if(!$('#message'))return;
  const hints={
    chatgpt:'打开平时使用的账号。如果 AI 看不到过去的聊天，挑三段有代表性的对话发给它。',
    codex:'装好 Skill 就能直接用下方口令。没有安装时，请先看 GitHub 的安装说明，或用「完整提示词」制作文字版。',
    deepseek:'可以先试试让 AI 读取链接。读不到就发完整提示词，并补充几段你愿意提供的对话。',
    doubao:'可以把邀请卡图片和「也给我做一份」一起发过去。若不支持读图或外链，直接复制完整提示词。',
    other:'能访问网页就试试链接。仅支持文字输入时，粘贴完整提示词，再给出几段自己的聊天摘录。'
  };
  const press=(s,k)=>each('[data-'+s+']',el=>el.setAttribute('aria-pressed',String(el.dataset[s]===k)));
  const field=$('#message');
  let agent='chatgpt';
  function setMode(mode){
    press('mode',mode);
    field.rows=mode==='full'?9:4;
    field.value=mode==='url'?url:mode==='short'&&agent==='codex'?'用 $ai-wrapped 做我的 AI 年度回顾。检查本机、我已授权的其他个人设备、ChatGPT 对话和独立记忆。不等导出，标明资料缺口，生成离线互动年报和独立分享图。':$('#'+mode).content.textContent.trim();
    field.scrollTop=0;
    $('#copyLabel').textContent=({url:'复制链接',short:'复制口令',full:'复制完整提示词'})[mode];
  }
  each('[data-agent]',b=>b.onclick=()=>{
    agent=b.dataset.agent;
    press('agent',agent);
    $('#hint').textContent=hints[agent];
    setMode(['chatgpt','codex'].includes(agent)?'short':'full');
  });
  each('[data-mode]',b=>b.onclick=()=>setMode(b.dataset.mode));
  $('#fallback').onclick=()=>setMode('full');
  each('[data-guess]',b=>b.onclick=()=>{
    press('guess',b.dataset.guess);
    $('#answer').textContent=(b.dataset.guess==='1'?'猜中了！':'答案是「能活吗？」')+'这句话单独出现了 12 次。到了四月，第一句「发芽了！」也来了。';
  });
})();
