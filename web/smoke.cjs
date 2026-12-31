/** Usage: node web/smoke.cjs http://127.0.0.1:8643/ [screenshot-dir] */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const url='https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt';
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
    assert.equal(await copy('[data-copy="url"]'),url);
    for(const agent of ['chatgpt','codex','deepseek','doubao','other']){
      await page.click('[data-agent="'+agent+'"]');
      let text=await copy('[data-copy="message"]');
      assert(text.includes(agent==='codex'?'$ai-wrapped':agent==='chatgpt'?url:'chapters'));
    }
    await page.click('[data-guess="1"]');
    assert.match(await page.innerText('#answer'),/猜中了/);
    await shot('games');
    await page.click('[data-agent="chatgpt"]');
    await shot('letter');
    await page.click('[data-mode="full"]');
    const full=await copy('[data-copy="message"]');
    await go('ai/');
    assert.equal(await copy('[data-copy="guide"]'),full);
    assert(full.includes('chapters') && full.includes('rikka314/ai-wrapped'));
    const sample=JSON.parse(full.trim().split('\n').pop());
    await go('share/');
    assert.equal(await copy('[data-copy="url"]'),url);
    await go('studio/');
    await page.fill('#source',JSON.stringify(sample));
    await page.click('#composer [type="submit"]');
    await page.waitForSelector('#book:not([hidden])');
    await page.click('#jump');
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
    const image=still.locator('#sheets > section:last-child img#poster');
    assert(await image.isVisible());
    assert(await image.getAttribute('src')==='data:image/png;base64,'+png.toString('base64'));
    assert((await image.boundingBox()).width>=269);
    if(dir)await still.locator('#sheets > section:last-child').screenshot({path:path.join(dir,'studio-static.png')});
    assert.deepEqual(errors,[]);
    console.log('PASS: 30 responsive views, 5 AI choices, copy, quiz, guide schema, share consent, PNG, offline HTML.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
