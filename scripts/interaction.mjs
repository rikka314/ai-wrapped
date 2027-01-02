/** Interaction smoke tests. No user profile, no servers and no external requests. */
import {startBrowser} from './browser.mjs';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const source=await readFile(process.argv[2],'utf8');
assert.match(source,/<meta name="generator" content="ai-wrapped">/);
const browser=await startBrowser();
try{
 const page=await browser.newPage({viewport:{width:375,height:812},isMobile:true,hasTouch:true,reducedMotion:'reduce',offline:true});
 const errors=[];
 page.on('pageerror',e=>errors.push(e.name));
 await page.route('**/*',r=>{errors.push('external');return r.abort()});
 await page.setContent(source);
 page.setDefaultTimeout(5000);
 const l=s=>page.locator(s);
 const tap=async s=>l(s).first().tap();
 const wait=async s=>l(s).waitFor({state:'visible'});
 const exchanges=await l('.exchange').count();
 if(exchanges){
   assert.equal(exchanges,await l('button[data-month]').count());
   assert.equal(await l('.openChats').getAttribute('href'),'#s5');
   await tap('.openChats');
   await wait('.months.active');
   assert.equal(await l('.exchange:visible').count(),1);
   await page.keyboard.press('Home');
   await wait('.cover.active');
 }
 await tap('.start');await wait('.find.active');
 const brief=await l('body').getAttribute('data-edition')==='short';
 assert.equal(await l('.page').count(),brief?6:12);
 if(brief){
   assert.equal(await l('#hour,#month,.numbers,.rhythm,.words,.months,#topic').count(),0);
   await tap('#next');
 }else{
   await tap('summary');assert(await l('.aside[open]').count());
   await tap('#next');await wait('.numbers.active');
   await l('#month').press('Home');assert.equal(await l('#month').inputValue(),'1');
   const tabs=l('.sourceTabs button');
   if(await tabs.count()){
     assert.equal(await tabs.count(),2);
     const counts=(await l('[data-overlap]').getAttribute('data-overlap')).split(',').map(Number);
     assert.equal(counts.length,12);
     assert.equal(await l('.overlap strong').innerText(),counts.reduce((sum,n)=>sum+n,0)+' 天');
     await tabs.nth(1).tap();
     assert.equal(await tabs.nth(1).getAttribute('aria-pressed'),'true');
     assert(await l('#other-month').isVisible() && !await l('#month').isVisible());
     assert.equal(await l('#other-month').inputValue(),'1');
     for(const month of [4,11,12]){
       await l('#other-month').fill(String(month));
       assert.equal(await l('#month').inputValue(),String(month));
       const full=(await l('[data-overlap]').getAttribute('data-full')).split(',').includes(String(month));
       const monthText=full?' '+counts[month-1]+' 天全勤':'有 '+counts[month-1]+' 天';
       assert.equal(await l('[data-overlap]').innerText(),'　/　'+month+' 月'+monthText);
       for(const panel of await l('.ledger').all()){
         const series=(await panel.locator('input').getAttribute('data-values')).split(',').map(Number);
         assert.equal(series.reduce((sum,n)=>sum+n,0),Number(await panel.locator('.display').getAttribute('data-count')));
         assert.equal(await panel.locator('output').textContent(),month+' 月　'+series[month-1].toLocaleString('en-US')+' 条');
         assert.equal(await panel.locator('.peak small').textContent(),String(month).padStart(2,'0'));
       }
     }
     await tabs.first().tap();await wait('#month');
     assert.equal(await l('#month').inputValue(),'12');
     assert(!await l('#other-month').isVisible());
   }else{
     assert.equal(await l('.ledger').count(),1);
   }
   await tap('#index');await tap('#menu [data-jump="5"]');await wait('.months.active');
   for(const b of await l('button[data-month]').all()){
      await b.tap();const month=await b.getAttribute('data-month');
      assert(await l('[data-memory="'+month+'"]').isVisible());
      if(exchanges){
        assert.equal(await l('.exchange:visible').count(),1);
        assert.equal(await l('.exchange:visible .human').count(),1);
        assert.equal(await b.getAttribute('aria-pressed'),'true');
      }
   }
   await tap('#next');await wait('.words.active');await tap('[data-side="1"]');assert(await l('[data-cloud="1"]').isVisible());
   await tap('#topic');await wait('#interests[open]');
   assert.equal(await l('#interests .seasons li').count(),4);
   await tap('#interests summary');await wait('#interests details[open] p:first-of-type');
   await tap('#interests [data-close]');
   await tap('#index');await tap('#menu [data-jump="8"]');
 }
 await wait('.night.active');await tap('.look');await wait('.night.lit');
 if(!brief){
   await tap('#next');await wait('.game.active');
   const counts=(await l('#hour').getAttribute('data-values')).split(',').map(Number);
   assert.equal(counts.length,24);
   assert(!await l('.solution').isVisible());
   await l('#hour').fill(String(counts.lastIndexOf(Math.max(...counts))));
   await tap('#guess');await wait('.solution');
   assert.equal(await l('#verdict').textContent(),'猜中了！');
   await l('#hour').press('Home');
   assert.equal(await l('.dialnote').textContent(),counts[0].toLocaleString('en-US')+' 条');
   const seen=new Set(), n=await l('.factlist article').count();
   assert(n>0);
   for(let i=0;i<n;i++){
      await tap(i?'#another':'#draw');await wait('#blind[open]');
      const kind=await l('#prize article').getAttribute('data-fact');
      assert(kind&&!seen.has(kind));seen.add(kind);
   }
   await tap('#another');assert(!await l('#blind').isVisible());
   await tap('#draw');assert.equal(await l('#prize article').count(),n);
   await tap('#blind [data-close]');
 }
 await tap('#next');await wait('.end.active');await tap('.endnav [data-note]');await wait('#info[open]');
 await page.keyboard.press('Escape');assert(!await l('#info').isVisible());
 await tap('.endnav [data-jump]');
 const hasMail=Boolean(await l('#unseal').count());
 assert(hasMail,'Expected a private letter');
 if(hasMail){
   await wait('.mail.active');
   assert(!await l('#letterText').isVisible());
   await tap('#unseal');await wait('#letterText');
   assert.equal(await l('#unseal').getAttribute('aria-expanded'),'true');
   await tap('#fold');await wait('#unseal');
   assert(!await l('#letterText').isVisible());
   await tap('#unseal');await tap('.mailtools [data-jump]');
 }
 await wait('.send.active');
 assert.match(await l('#shareImage').getAttribute('alt'),/微信扫一扫/);
 await tap('#shareImage');await wait('#preview[open] img');
 assert.equal(await l('#preview img').evaluate(i=>i.naturalWidth),1080);
 await tap('#toggleQR');await wait('#scanPanel svg');
 assert.equal(await l('#toggleQR').getAttribute('aria-expanded'),'true');
 assert(!await l('#preview img').isVisible());
 assert.equal(await l('#scanPanel a').getAttribute('href'),'https://rikka314.github.io/ai-wrapped/');
 await tap('#toggleQR');await wait('#preview img');
 await tap('#preview [data-close]');
 assert.equal(await l('#repo').getAttribute('href'),'https://github.com/rikka314/ai-wrapped');
 const url='https://rikka314.github.io/ai-wrapped/';
 assert.equal(await l('#guide').getAttribute('href'),url);
 await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>window.copied=text}}));
 await tap('#copyURL');assert.equal(await page.evaluate(()=>window.copied),url);
 const [download]=await Promise.all([page.waitForEvent('download'),tap('#savePNG')]);
 assert.equal(download.suggestedFilename(),'Share.png');
 const chunks=[];
 for await(const chunk of await download.createReadStream())chunks.push(chunk);
 const png=Buffer.concat(chunks);
 assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],[1080,1920]);
 const src=await l('#shareImage').getAttribute('src');
 if(src.startsWith('data:image/png'))assert(png.toString('base64')===src.split(',')[1],'Download changed the original card');
 await page.keyboard.press('Home');await wait('.cover.active');
 if(await l('#music').count()){
    await tap('#sound');await page.waitForFunction(()=>document.querySelector('#music').currentTime>0.1);
    await tap('#sound');assert(await l('#music').evaluate(a=>a.paused));
 }
 assert.deepEqual(errors,[]);
 const fallback=await browser.newPage({javaScriptEnabled:false,offline:true,viewport:{width:375,height:812}});
 await fallback.setContent(source);
 for(const sel of ['#notes','.reveal','#shareImage','#guide',...(brief?[]:['.printmonths','.solution','.factlist','.staticTopics'])]) assert(await fallback.locator(sel).isVisible());
 if(exchanges){
   assert.equal(await fallback.locator('.paired:visible').count(),exchanges);
   const onScreen=await l('.exchange blockquote').allTextContents();
   const printed=await fallback.locator('.paired blockquote').allTextContents();
   assert(printed.length>exchanges && printed.length===onScreen.length && printed.every((t,i)=>t===onScreen[i]),
          'Static dialogue text must match the selected exchanges');
 }
 for(const panel of await fallback.locator('.ledger').all()){
   assert(await panel.isVisible() && await panel.locator('.kicker').isVisible());
   assert(!await panel.locator('input').isVisible());
 }
 if(hasMail){
   assert(await fallback.locator('#letterText').isVisible());
   assert(!await fallback.locator('#unseal').isVisible());
   assert((await fallback.locator('#letterText').textContent())===(await l('#letterText').textContent()));
 }
 for(const [width,height] of [[320,568],[375,692],[390,844],[582,1075],[812,375],[1440,900]]){
   await fallback.setViewportSize({width,height});
   const image=fallback.locator('main > section:last-child.send #shareImage');
   assert(await image.isVisible());
   assert(await image.getAttribute('src')===src,'Static card and live card differ');
   const frame=await image.boundingBox();
   assert(Math.abs(frame.width/frame.height-9/16)<.005 && frame.x>=0 && frame.x+frame.width<=width+.1);
   assert(frame.width>=Math.min(width*.69,height*.35,300),'Static postcard is too narrow');
   assert(await image.evaluate(el=>el.complete&&el.naturalWidth===1080&&el.naturalHeight===1920));
 }
 const small=await browser.newPage({viewport:{width:320,height:568},hasTouch:true,isMobile:true,offline:true,reducedMotion:'reduce'});
 await small.setContent(source);
 await small.locator('.send').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
 await small.waitForSelector('.send.active');
 const aboveFooter=async sel=>{
    const link=await small.locator(sel).boundingBox();
    const footer=await small.locator('footer').boundingBox();
    assert(link && link.y+link.height<=footer.y, 'Share link hidden by footer');
 };
 await aboveFooter('#repo');
 await small.setViewportSize({width:812,height:375});
 const poster=small.locator('#shareImage');
 await poster.scrollIntoViewIfNeeded();
 const original=await poster.boundingBox();
 assert(original.width>=160);
 await poster.tap({position:{x:original.width*.77,y:original.height*.87}});
 await small.locator('#scanPanel svg').waitFor({state:'visible',timeout:4000});
 const enlarged=await small.locator('#scanPanel svg').boundingBox();
 assert(enlarged.width>original.width && enlarged.y>=0 && enlarged.y+enlarged.height<=375);
 await small.locator('#toggleQR').tap();
 assert((await small.locator('#preview img').boundingBox()).width>original.width);
 await small.locator('#preview [data-close]').tap();
 await small.setViewportSize({width:320,height:568});
 await small.locator('.send').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
 await small.evaluate(()=>{
    Object.defineProperty(navigator,'clipboard',{value:undefined});
    document.execCommand=()=>false;
 });
 await small.locator('#copyURL').tap();
 await aboveFooter('#guide');
 assert.equal(await small.evaluate(()=>getSelection().toString()),url);
 await small.close();
 if(!brief){
   // A second, synthetic peak must also count as a correct answer.
   const tie=Array.from({length:24},(_,i)=>i===0||i===23?2:1);
   await page.setContent(source.replace(/(id="hour"[^>]*data-values=")[0-9,]+"/,(_,before)=>before+tie.join(',')+'"'));
   await l('#hour').fill('23');await tap('#guess');
   assert.equal(await l('#verdict').textContent(),'猜中了！');
   await tap('#guess');assert(!await l('.solution').isVisible());
   await tap('#guess');assert.equal(await l('#verdict').textContent(),'这次没猜中。');
 }
 assert.deepEqual(errors,[]);
 console.log(brief?'PASS: short edition, navigation, constellation, letter, sharing, static fallback and zero requests.':'PASS: navigation, details, months, voices, quarterly leaders, constellation, clock with ties, all memory draws, letter, share PNG and URL, modal, keys, audio, static fallback and zero requests.');
} finally {await browser.close()}
