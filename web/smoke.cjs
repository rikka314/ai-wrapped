/** Usage: node web/smoke.cjs http://127.0.0.1:8643/ [screenshot-dir] */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const url='https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt';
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
    for(const endpoint of ['','ai/','share/','studio/','studio/?demo']){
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
    const full=await copy('[data-copy="full"]');
    assert.equal(full,fs.readFileSync(path.join(__dirname,'guide.txt'),'utf8').trim());
    assert(full.includes('chapters') && full.includes('私人信') && full.includes(home));
    const sample=JSON.parse(full.trim().split('\n').pop());
    assert.equal(await page.inputValue('#message'),full);
    await page.click('[data-mode="short"]');
    const short=await copy('[data-copy="message"]');
    assert(short.includes(url) && short.includes('Skill') && short.includes('打不开链接'));
    assert.equal(await copy('[data-copy="full"]'),full);
    for(const agent of ['chatgpt','codex','deepseek','doubao','other']){
      await page.click('[data-agent="'+agent+'"]');
      assert.equal(await copy('[data-copy="message"]'),full);
      if(agent==='codex'){
        await page.click('[data-mode="codex"]');
        assert((await copy('[data-copy="message"]')).includes('$ai-wrapped'));
      }
    }
    await page.click('[data-guess="1"]');
    assert.match(await page.innerText('#answer'),/猜中了/);
    await shot('games');
    await page.click('[data-agent="chatgpt"]');
    await shot('letter');
    await go('ai/');
    assert.equal(await copy('[data-copy="full"]'),full);
    assert.equal(await copy('[data-copy="short"]'),short);
    await go('share/');
    assert.equal(await page.innerText('.showcase'),home);
    assert.equal(await page.getAttribute('.showcase','href'),home);
    assert.equal(await page.getAttribute('.sharepage .note a:first-of-type','href'),'../demo/');
    assert.equal(await copy('[data-copy="home"]'),home);
    // Verify the long-press fallback on narrow screens, with and without <dialog>.
    const mobile=await ctx.newPage();
    mobile.on('pageerror',e=>errors.push(e.message));
    await mobile.setViewportSize({width:320,height:568});
    await mobile.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:undefined}));
    await mobile.goto(root);
    await mobile.click('[data-copy="full"]');
    assert.equal(await mobile.evaluate(()=>document.querySelector('#manual').hasAttribute('open')),false);
    assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),full);
    await mobile.evaluate(()=>{document.execCommand=()=>false});
    for(const native of [true,false]){
      if(!native)await mobile.locator('#manual').evaluate(el=>{el.showModal=null;el.close=null});
      await mobile.click('[data-copy="full"]');
      const text=mobile.locator('#manual textarea');
      assert(await text.isVisible());
      assert.equal(await text.inputValue(),full);
      await text.evaluate(t=>t.setSelectionRange(0,0));
      await mobile.click('#select-all');
      assert.deepEqual(await text.evaluate(t=>[t.selectionStart,t.selectionEnd]),[0,full.length]);
      assert(await mobile.locator('#manual').evaluate(el=>el.scrollWidth<=el.clientWidth));
      if(dir&&native)await mobile.screenshot({path:path.join(dir,'manual.png')});
      await mobile.click('#dismiss');
      assert(await text.isHidden());
    }
    await mobile.close();
    await go('studio/');
    await page.fill('#source',JSON.stringify(sample));
    await page.click('#composer [type="submit"]');
    await page.waitForSelector('#book:not([hidden])');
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
    assert.deepEqual(errors,[]);
    console.log('PASS: 30 responsive views, 5 AI choices, full/short/home copy, manual clipboard fallback, quiz, guide schema, share consent, PNG, offline HTML.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
