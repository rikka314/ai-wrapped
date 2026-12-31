/** Usage: node web/smoke.cjs http://127.0.0.1:8643/ [screenshot-dir] */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const home='https://rikka314.github.io/ai-wrapped/';
const root=process.argv[2] || 'http://127.0.0.1:8643/';
const dir=process.argv[3];
if(dir)fs.mkdirSync(dir,{recursive:true});
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  const errors=[];
  try{
    const ctx=await browser.newContext({permissions:['clipboard-read','clipboard-write'],reducedMotion:'reduce'});
    const page=await ctx.newPage();
    page.setDefaultTimeout(12000);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('response',r=>{if(r.status()>=400)errors.push([r.url(),r.status()])});
    page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))errors.push('unexpected request '+r.url().slice(0,100))});
    const shot=async(name)=>{if(dir)await page.screenshot({path:path.join(dir,name+'.png')})};
    const go=async s=>{const r=await page.goto(root+s);assert.equal(r.status(),200)};
    const copy=async selector=>{
      await page.locator(selector).first().click();
      await page.waitForTimeout(160);
      return await page.evaluate(()=>navigator.clipboard.readText());
    };
    for(const endpoint of ['','ai/','share/','studio/','demo/']){
      await go(endpoint);
      for(const [width,height] of [[320,568],[375,812],[430,932],[768,1024],[1024,768],[1440,900]]){
        await page.setViewportSize({width,height});
        await page.waitForTimeout(100);
        const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
        if(overflow>1)errors.push([endpoint,width,overflow]);
        if([375,1440].includes(width))await shot((endpoint.replace(/[^a-z]/g,'')||'home')+'-'+width);
      }
    }
    await go('');
    const full=fs.readFileSync(path.join(__dirname,'guide.txt'),'utf8').trim();
    const example=JSON.parse(full.split('\n').find(line=>line.startsWith('{"year":')));
    const sample={...example, year:2025, title:'种子的一年', badge:'窗台记录员', scope:'虚构 · 三段对话',
      chapters:[{label:'春',headline:'收下一粒种子',text:'你问要不要先泡一夜。'},
                {label:'夏',headline:'一盆薄荷',text:'有两片叶子。'},
                {label:'秋',headline:'一张书签',text:'你写下了「叶子」,} 和 ,]。'}],
      quiz:{question:'还记得有几片叶子吗？',answer:'两片。'},wish:'明年再种一盆。',
      letter:'给明年的你\n\n记得去看那盆薄荷。\n\n你的 AI', share:'一粒种子，长成一张书签。'};
    const checkStart=async()=>{
      assert(await page.isVisible('#choose'));
      assert(await page.isHidden('#copy'));
      assert(await page.isHidden('#method'));
      assert.equal(await page.locator('textarea').count(),0);
      assert.doesNotMatch(await page.innerText('body'),/JSON.parse|完整年报指令|翻开示例|链接口令/);
    };
    await checkStart();
    assert.equal(await page.locator('.hero a,.hero button').count(),1);
    assert.match(await page.innerText('.begin'),/生成我的年报/);
    assert.equal(await page.getAttribute('nav .import','href'),'./studio/');
    await page.click('.begin');
    await page.setViewportSize({width:375,height:812});
    await shot('choose');
    const verifyCopy=async (exported)=>{
      const prompt=await copy('#copy');
      assert(prompt.includes(full.replace('"year":2026','"year":2025')));
      assert(prompt.includes('目标年份为 2025 年'));
      assert.equal(prompt.includes('这次新对话中'),exported);
      assert.equal(await page.locator('textarea').count(),0);
      assert.doesNotMatch(await page.innerText('body'),/JSON.parse/);
    };
    for(const agent of ['chatgpt','gemini','deepseek','other']){
      await page.click('[data-agent="'+agent+'"]');
      await page.selectOption('#year','2025');
      if(['chatgpt','gemini'].includes(agent)){
        assert(await page.isVisible('#method'));
        assert(await page.isHidden('#confirm'));
        assert(await page.isEnabled('#copy'));
        await shot(agent+'-direct');
        await verifyCopy(false);
        await page.click('[data-mode="export"]');
      }else assert(await page.isHidden('#method'));
      assert.match(await page.innerText('#steps'),/新对话/);
      if(agent==='deepseek')assert.match(await page.innerText('#steps'),/数据管理/);
      if(agent==='gemini')assert.match(await page.innerText('#steps'),/我的活动记录/);
      assert(await page.isDisabled('#copy'));
      await page.check('#ready');
      await verifyCopy(true);
      await page.uncheck('#ready');
      assert(await page.isDisabled('#copy'));
      await page.click('#change');
      await checkStart();
    }
    await go('ai/');
    await checkStart();
    await go('share/');
    assert.equal(await page.innerText('.showcase'),home);
    assert.equal(await copy('[data-copy="home"]'),home);
    await go('');
    await page.evaluate(()=>{
      Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});
      document.execCommand=()=>false;
    });
    await page.click('[data-agent="chatgpt"]');
    await page.click('#copy');
    assert(await page.isVisible('#save-file'));
    const [txt]=await Promise.all([page.waitForEvent('download'),page.click('#save-file')]);
    assert.match(fs.readFileSync(await txt.path(),'utf8'),/JSON.parse/);
    assert.doesNotMatch(await page.innerText('body'),/JSON.parse/);
    await page.click('.handoff a');
    await page.waitForURL(root+'studio/');
    const raw=JSON.stringify(sample);
    const submit=async s=>{
      await page.fill('#source',s);
      await page.click('#composer [type=submit]');
    };
    const traffic=[];
    page.on('request',r=>{if(/^https?:/.test(r.url()))traffic.push(r.url())});
    for(const bad of ['ordinary text','[]','{"mapping":{}}','{"status":"need_input","message":"private"}',JSON.stringify(example),JSON.stringify({...sample,chapters:[]}),raw.slice(0,-1)]){
      await submit(bad);
      assert(await page.isVisible('#error'));
      assert(await page.isHidden('#book'));
    }
    assert(!(await copy('#repair')).includes(sample.letter));
    await page.click('#reset');
    const fence=String.fromCharCode(96).repeat(3);
    const messy='以下是报告\n'+fence+'json\n'+raw.slice(0,-1)+',}\n'+fence+'\n完成';
    await page.evaluate(t=>navigator.clipboard.writeText(t),messy);
    await page.focus('#source');
    await page.keyboard.press(process.platform==='darwin'?'Meta+v':'Control+v');
    await page.waitForSelector('#book:not([hidden])');
    assert.equal(await page.textContent('#letter'),sample.letter);
    assert.equal(await page.locator('.chapter').count(),3);
    await page.click('#reveal summary');
    assert.equal(await page.textContent('#answer'),sample.quiz.answer);
    await page.click('#back');
    await page.click('#reset');
    await page.setInputFiles('#file',{name:'book.json',mimeType:'application/json',buffer:Buffer.from('\ufeff'+raw)});
    await page.waitForSelector('#book:not([hidden])');
    assert(await page.locator('#reveal').evaluate(n=>!n.open));
    assert.equal(await page.textContent('#title'),sample.title);
    await shot('generated');
    await page.click('#jump');
    assert.equal(await copy('#copy'),home);
    assert(await page.isDisabled('#png'));
    await page.check('#consent');
    const [download]=await Promise.all([page.waitForEvent('download'),page.click('#png')]);
    const png=fs.readFileSync(await download.path());
    assert.equal(png.readUInt32BE(16),1080);assert.equal(png.readUInt32BE(20),1920);
    const [html]=await Promise.all([page.waitForEvent('download'),page.click('#download')]);
    const offline=await browser.newPage({offline:true});
    await offline.setContent(fs.readFileSync(await html.path(),'utf8'));
    await offline.click('#jump');
    assert(await offline.locator('#poster').evaluate(e=>e.naturalWidth===1080));
    const still=await browser.newPage({offline:true,javaScriptEnabled:false,viewport:{width:393,height:727}});
    await still.setContent(fs.readFileSync(await html.path(),'utf8'));
    assert(await still.locator('#letter-page').isVisible());
    assert.equal(await still.locator('#letter').textContent(),sample.letter);
    assert.equal(await still.locator('#invite').getAttribute('href'),home);
    const image=still.locator('#sheets > section:last-child img#poster');
    assert(await image.isVisible());
    assert(await image.getAttribute('src')==='data:image/png;base64,'+png.toString('base64'));
    assert((await image.boundingBox()).width>=269);
    if(dir)await still.locator('#sheets > section:last-child').screenshot({path:path.join(dir,'studio-static.png')});
    assert.deepEqual(traffic,[]);
    assert.deepEqual(errors,[]);
    console.log('PASS: 30 responsive views, 6 AI routes, export gating, clipboard fallback, JSON paste/import, repair, quiz, zero uploads, share consent, PNG, offline HTML.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
