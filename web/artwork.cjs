/** Export only public illustrations in a clean browser, with no access to personal input. */

const path=require('node:path'),fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const dir=path.resolve(__dirname,'../docs');
(async()=>{
  let browser;
  try{
    const {startBrowser}=await import('../scripts/browser.mjs');
    browser=await startBrowser();
    const page=await browser.newPage({viewport:{width:1400,height:760},reducedMotion:'reduce'});
    await page.route('http*/**', r=>r.abort());
    await page.goto(pathToFileURL(path.join(dir,'index.html')).href);
    await page.addScriptTag({url:'./share.js'});
    const image=await page.evaluate(()=>window.WrappedShare.draw(document.createElement('canvas'),{year:2026}).toDataURL('image/png'));
    fs.writeFileSync(path.join(dir,'media/share.png'),Buffer.from(image.split(',')[1],'base64'));
    await page.evaluate(()=>{
      document.querySelector('nav').textContent='RIKKA314   /   AI-WRAPPED';
      document.querySelector('.dek').textContent='把你和 AI 的对话，折成一份年度回顾。';
      document.querySelector('.horizon span:last-child').textContent='AI WRAPPED　 /　年 度 回 顾';
      document.querySelector('.actions').remove();
      document.querySelector('.sub').remove();

    });
    await page.screenshot({path:path.join(dir,'media/cover.png')});
    await page.setViewportSize({width:375,height:812});
    await page.goto(pathToFileURL(path.join(dir,'demo/index.html')).href);
    if(!await page.locator('.edition').innerText().then(s=>s.includes('虚构示例')))throw Error('Only use the fictional example');
    for(const [id,name] of [[2,'seed'],[9,'clock'],[11,'letter'],[12,'card']]){
      await page.locator('#s'+id).evaluate(el=>el.scrollIntoView({behavior:'instant'}));
      await page.waitForSelector('#s'+id+'.active');
      if(id===11)await page.locator('#unseal').click();
      if(id===9){await page.locator('#hour').fill('8');await page.locator('#guess').click();await page.mouse.move(0,0)}
      await page.waitForTimeout(220);
      await page.screenshot({path:path.join(dir,'media/'+name+'.png')});
    }
  }finally{await browser?.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
