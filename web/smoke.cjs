/** Rehearse the public Agent handoff, HTML examples, and legacy redirects.
 *  node web/smoke.cjs http://127.0.0.1:8643/ [screenshot-dir]
 */
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const {homedir}=require('node:os');
const {createHash}=require('node:crypto');
const home='https://rikka314.github.io/ai-wrapped/';
const root=new URL(process.argv[2] || 'http://127.0.0.1:8643/');
const dir=process.argv[3];
const base=part=>new URL(part,root).href;
const bundled=path.join(homedir(),'.cache','codex-runtimes','codex-primary-runtime','dependencies','node','node_modules','playwright');
let chromium;
for(const mod of [process.env.PW_MODULE_PATH,'playwright','playwright-core',bundled].filter(Boolean)){
  try{chromium=require(mod).chromium;break}catch{}
}
if(dir)fs.mkdirSync(dir,{recursive:true});
const snap=async (p,name,fullPage=false)=>{
  if(dir)await p.screenshot({path:path.join(dir,name+'.png'),animations:'disabled',fullPage});
};
(async()=>{
  let browser;
  try{browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'})}
  catch{browser=await chromium.launch()}
  const errors=[],requests=new Set();
  async function view(width,height,js=true) {
    const mobile=width<=820;
    const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile,javaScriptEnabled:js,
      reducedMotion:'reduce',serviceWorkers:'block',acceptDownloads:true});
    page.on('pageerror',e=>errors.push([width,e.message.slice(0,100)]));
    page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])});
    await page.route('**/*',r=>{
      const req=r.request(),address=new URL(req.url());
      if(address.origin!==root.origin || req.method()!=='GET' || !address.pathname.startsWith(root.pathname)){
        errors.push(['unexpected request',req.method(),address.origin]);return r.abort();
      }
      requests.add(address.pathname.slice(root.pathname.length));
      return r.continue();
    });
    page.setDefaultTimeout(12000);
    return page;
  }
  async function layout(page,checkTargets=true) {
    const results=await page.evaluate(targets=>{
      const bad=[];
      if(document.documentElement.scrollWidth>innerWidth+1)bad.push('overflow');
      for(const x of document.querySelectorAll('a,button,summary,select,main h1,main h2,.sheet h3,.sheet p,.intro p,.letter p')){
        const r=x.getBoundingClientRect();
        if(!r.width||!r.height||x.closest('[hidden]')||(x.closest('details:not([open])')&&!x.matches('summary')))continue;
        const name=x.id||x.tagName+' '+x.className+' '+(x.getAttribute('href')||x.textContent.slice(0,10));
        if(r.right>innerWidth+2||r.left< -2)bad.push([name,'position']);
        if(targets && x.matches('a,button,summary,select') && (r.height<43.8||r.width<43.8))bad.push([name,'touch',r.width,r.height]);
      }
      return bad;
    },checkTargets);
    assert.deepEqual(results,[],String(page.viewportSize().width)+' '+page.url()+' '+JSON.stringify(results));
  }
  try{
    for(const [w,h] of [[320,568],[375,812],[390,844],[430,932],[582,1075],[768,1024],[812,375],[1440,900]]) {
      const page=await view(w,h);
      const $=s=>page.locator(s);
      await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>window.copied=t}}));
      await page.goto(base(''));
      await layout(page);
      assert.equal(await $('textarea,form,input:not([name="cover"]),select:not(#report-year),[data-agent],#choose').count(),0);
      assert.equal(await $('input[type=radio][name="cover"]').count(),3);
      const text=await page.locator('body').innerText();
      assert.doesNotMatch(text,/JSON|Gemini|DeepSeek|复制年报指令|选择平台|选择模型/);
      assert.match(text,/Agent/);
      assert.match(await $('link[rel=canonical]').getAttribute('href'),/ai-wrapped\/$/);
      assert.deepEqual(await page.evaluate(()=>[...document.querySelector('#ai-wrapped-paper-flight-v1').content.querySelectorAll('[data-file]')].map(el=>el.dataset.file)),
        ['book.html','cover.html','monthly.html','exchange.html','exchange.css','letter.html','postcard.html','book.css','covers.css']);
      assert.equal(await $('body > template').isVisible(),false);
      assert.equal(await $('a[download="ai-wrapped.zip"]').count(),1);
      assert.equal(await $('a[href="./demo/"]').first().getAttribute('href'),'./demo/');
      if([320,375,1440].includes(w)){
        await snap(page,'home-'+w);
        await snap(page,'full-'+w,true);
      }
      await $('.begin').click();
      assert.equal(new URL(page.url()).hash,'#start');
      await $('[data-copy="agent"]').click();
      const call=await page.evaluate(()=>window.copied);
      assert.equal((call.match(/https:\/\/[^\s]+/g)||[]).join(),home);
      assert(call.includes('$ai-wrapped') && call.includes('Report.html') && call.includes('模板') && call.includes('--cover') && !call.includes('JSON'));
      const defaultYear=String(await page.evaluate(()=>new Date().getFullYear()-1));
      assert.equal(await $('#report-year').inputValue(),defaultYear);
      assert(call.includes(defaultYear+' 年度回顾'));
      await $('#report-year').selectOption('2023');
      assert.equal(await $('#copy-result').textContent(),'');
      await $('[data-copy="agent"]').click();
      assert.equal(await page.evaluate(()=>window.copied),call.replace(defaultYear+' 年度回顾','2023 年度回顾'));
      for(const [id,name] of [['dusk','晚霞'],['night','星夜']]){
        await $('#pick-'+id).check();
        assert.equal(await $('#copy-result').textContent(),'');
        await $('[data-copy="agent"]').click();
        const picked=await page.evaluate(()=>window.copied);
        assert.equal(new URL(page.url()).hash,'#cover-'+id);
        assert.equal(picked,call.replace(defaultYear+' 年度回顾','2023 年度回顾').replace('晨光',name).replace(home,home+'#cover-'+id));
        assert.equal(await $('#try-cover').evaluate(a=>a.href),base('demo/#cover-'+id));
        if(w===375){
          const swatch=await $('[data-jacket="'+id+'"] .mini-cover').evaluate(el=>getComputedStyle(el).backgroundImage);
          const example=await view(375,812);
          await example.goto(base('demo/#cover-'+id));
          assert.equal(await example.locator('html').getAttribute('data-jacket'),id);
          assert.equal(await example.locator('.cover').evaluate(el=>getComputedStyle(el).backgroundImage),swatch);
          await snap(example,'cover-'+id);
          await example.close();
        }
      }
      await $('#pick-night').press('ArrowRight');
      assert(await $('#pick-dawn').isChecked());
      await $('#report-year').selectOption(defaultYear);
      await $('[data-copy="agent"]').click();
      assert(await $('#manual-copy').isHidden());
      if([320,375,1440].includes(w))await snap(page,'install-'+w);
      await $('#manual summary').click();
      assert((await $('#manual').innerText()).includes('~/.agents/skills/'));
      await $('.letter details').last().locator('summary').click();
      await layout(page);
      if(w===375){
        await page.evaluate(()=>{Object.defineProperty(navigator,'clipboard',{value:undefined});document.execCommand=()=>false});
        await $('[data-copy="agent"]').click();
        assert.equal(await page.evaluate(()=>getSelection().toString()),call);
        assert(await $('#manual-copy').isVisible());
        await layout(page);
        const [download]=await Promise.all([page.waitForEvent('download'),$('a[download="ai-wrapped.zip"]').click()]);
        assert.equal(download.suggestedFilename(),'ai-wrapped.zip');
        const bytes=await fs.promises.readFile(await download.path());
        const sum=createHash('sha256').update(bytes).digest('hex');
        const [checksum]=await Promise.all([page.waitForEvent('download'),$('#manual a[download]').click()]);
        assert.equal(checksum.suggestedFilename(),'ai-wrapped.zip.sha256');
        const expected=await fs.promises.readFile(await checksum.path(),'utf8');
        assert.equal(expected.trim(),sum+'  ai-wrapped.zip');
        assert(bytes.equals(fs.readFileSync(path.join(__dirname,'../docs/ai-wrapped.zip'))));
      }
      await $('.horizon a').click();
      assert(await $('#seed').isVisible());
      await $('[data-page="clock"]').click();
      await $('[data-hour="18"]').click();assert.match(await $('#answer').innerText(),/31/);
      await $('[data-hour="8"]').click();assert.match(await $('#answer').innerText(),/猜中了/);
      await layout(page);
      await $('[data-page="clock"]').press('ArrowRight');assert(await $('#mail').isVisible());
      await layout(page);
      if([375,1440].includes(w)) await snap(page,'sample-'+w);
      await $('[data-page="seed"]').click();assert(await $('#seed').isVisible());
      await page.goto(base('share/'));await layout(page);
      assert.equal(await $('.showcase').innerText(),home);
      await $('[data-copy="home"]').click();assert.equal(await page.evaluate(()=>window.copied),home);
      assert.deepEqual(await $('figure img').evaluate(i=>[i.naturalWidth,i.naturalHeight]),[1080,1920]);
      if([375,1440].includes(w))await snap(page,'share-'+w,true);
      await page.close();
    }
    for(const id of ['dusk','night']){
      const page=await view(390,844);
      await page.goto(base('#cover-'+id));
      assert(await page.locator('#pick-'+id).isChecked());
      assert.equal(await page.locator('#try-cover').evaluate(a=>a.hash),'#cover-'+id);
      await snap(page,'link-'+id);
      await page.close();
    }
    for(const part of ['ai/','studio/']){
      const page=await view(375,812);
      await page.goto(base(part+'?old=1#old'),{waitUntil:'domcontentloaded'});
      await page.waitForURL(base('#start'));
      await page.waitForSelector('[data-copy="agent"]:visible');
      await page.close();
    }
    for(const [part,n] of [['demo/',12],['short/',6]]){
      const page=await view(375,812);
      await page.goto(base(part));
      assert.equal(await page.locator('.page').count(),n);
      assert.match(await page.locator('.edition').innerText(),/虚构示例/);
      assert.match(await page.locator('meta[name="ai-wrapped-design"]').getAttribute('content'),/^paper-flight-/);
      assert.equal(await page.locator('#guide').getAttribute('href'),home);
      assert.equal(await page.locator('#repo').getAttribute('href'),'https://github.com/rikka314/ai-wrapped');
      await snap(page,'story-'+n);
      if(n===12){
        await page.goto(base(part+'#s3'));await page.waitForSelector('.numbers.active');
        await page.locator('#month').fill('4');
        await page.locator('.sourceTabs button[aria-controls="ledger-chatgpt"]').tap();
        assert.equal(await page.locator('#other-result').innerText(),'4 月　13 条');
        assert.match(await page.locator('.overlap').innerText(),/37 天.*4 月有 13 天/);
        await page.locator('#other-month').fill('11');
        assert.equal(await page.locator('#other-result').innerText(),'11 月　0 条');
        await page.locator('.sourceTabs button[aria-controls="ledger-codex"]').tap();
        assert.equal(await page.locator('#month').inputValue(),'11');
        await page.goto(base(part+'#s5'));await page.waitForSelector('.months.active');
        assert.equal(await page.locator('.months .exchange').count(),12);
        assert.match(await page.locator('.exchange:visible .reply').innerText(),/感叹号/);
        await page.locator('[data-month="12"]').tap();
        assert.match(await page.locator('.exchange:visible .reply').innerText(),/种子/);
        await snap(page,'exchange-'+n);
        await page.goto(base(part+'#s9'));await page.waitForSelector('.game.active');
        const counts=(await page.locator('#hour').getAttribute('data-values')).split(',').map(Number);
        assert.equal(counts.indexOf(Math.max(...counts)),8);assert.equal(counts[8],31);
      }
      await page.goto(base(part+'#s'+(n-1)));await page.waitForSelector('.mail.active');
      await page.locator('#unseal').tap();assert(await page.locator('#letterText').isVisible());
      await page.locator('.mailtools [data-jump]').tap();await page.waitForSelector('.send.active');
      await snap(page,'postcard-'+n);
      await page.locator('#shareImage').tap();
      await page.locator('#toggleQR').tap();
      assert.equal(await page.locator('#scanPanel a').getAttribute('href'),home);
      assert(await page.locator('#scanPanel svg').isVisible());
      await snap(page,'zoom-'+n);
      await page.locator('#preview [data-close]').tap();
      await page.close();
    }
    const simple=await view(375,812,false);
    await simple.goto(base(''));
    assert(await simple.locator('[data-copy]').isHidden());
    assert(await simple.locator('#covers').isHidden());
    assert(await simple.locator('a[download="ai-wrapped.zip"]').isVisible());
    assert(await simple.locator('#seed').isVisible());
    await simple.locator('#manual summary').click();
    assert((await simple.locator('#manual').innerText()).includes('SKILL.md'));
    assert(await simple.locator('a[download][href="./ai-wrapped.zip.sha256"]').isVisible());
    await layout(simple);
    await simple.close();
    assert.deepEqual(errors,[]);
    console.log('PASS: 8 viewports, three verified covers, public template, copy/blocked clipboard, skill ZIP and checksum, keyboard, two stories, deep links, cards, old URLs, JS off. GET paths:',[...requests].sort().join(' '));
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
