/** Interaction smoke tests. No user profile, no servers and no external requests. */
import {createRequire} from 'node:module';
import {readFile} from 'node:fs/promises';
import {homedir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const require=createRequire(import.meta.url);
let chromium;
for(const lib of [process.env.PW_MODULE_PATH,'playwright',join(homedir(),'.cache','codex-runtimes','codex-primary-runtime','dependencies','node','node_modules','playwright')].filter(Boolean)){
  try{chromium=require(lib).chromium;break}catch{}
}
if (!chromium)throw Error('Set PW_MODULE_PATH to a local Playwright module');
const source=await readFile(process.argv[2],'utf8');
assert.match(source,/<meta name="generator" content="ai-wrapped">/);
let browser;
try {
  browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'});
} catch {browser=await chromium.launch()}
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
 await tap('.start');await wait('.find.active');
 await tap('summary');assert(await l('.aside[open]').count());
 await tap('#next');await wait('.numbers.active');
 await l('#month').press('Home');assert.equal(await l('#month').inputValue(),'1');
 await tap('#index');await tap('#menu [data-jump="5"]');await wait('.months.active');
 for(const b of await l('button[data-month]').all()){
    await b.tap();const month=await b.getAttribute('data-month');
    assert(await l('[data-memory="'+month+'"]').isVisible());
 }
 await tap('#next');await wait('.words.active');await tap('[data-side="1"]');assert(await l('[data-cloud="1"]').isVisible());
 await tap('#topic');await wait('#interests[open]');
 assert.equal(await l('#interests .seasons li').count(),4);
 await tap('#interests summary');await wait('#interests details[open] p:first-of-type');
 await tap('#interests [data-close]');
 await tap('#index');await tap('#menu [data-jump="8"]');await wait('.night.active');await tap('.look');await wait('.night.lit');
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
 await tap('#next');await wait('.end.active');await tap('.endnav [data-note]');await wait('#info[open]');
 await page.keyboard.press('Escape');assert(!await l('#info').isVisible());
 await tap('.endnav [data-jump="11"]');await wait('.send.active.drawn');
 await tap('#shareCanvas');await wait('#preview[open] img');
 assert.equal(await l('#preview img').evaluate(i=>i.naturalWidth),1080);
 await tap('#preview [data-close]');
 assert.equal(await l('#repo').getAttribute('href'),'https://github.com/rikka314/ai-wrapped');
 const url='https://rikka314.github.io/ai-wrapped/ai/';
 assert.equal(await l('#guide').getAttribute('href'),url);
 await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>window.copied=text}}));
 await tap('#copyURL');assert.equal(await page.evaluate(()=>window.copied),'https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt');
 const [download]=await Promise.all([page.waitForEvent('download'),tap('#savePNG')]);
 assert.equal(download.suggestedFilename(),'Share.png');
 const chunks=[];
 for await(const chunk of await download.createReadStream())chunks.push(chunk);
 const png=Buffer.concat(chunks);
 assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],[1080,1920]);
 assert.equal(png.toString('base64'),await l('#shareCanvas').evaluate(canvas=>canvas.toDataURL().split(',')[1]));
 await page.keyboard.press('Home');await wait('.cover.active');
 if(await l('#music').count()){
    await tap('#sound');await page.waitForFunction(()=>document.querySelector('#music').currentTime>0.1);
    await tap('#sound');assert(await l('#music').evaluate(a=>a.paused));
 }
 assert.deepEqual(errors,[]);
 const fallback=await browser.newPage({javaScriptEnabled:false,offline:true,viewport:{width:375,height:812}});
 await fallback.setContent(source);
 for(const sel of ['.printmonths','#notes','.reveal','.solution','.factlist','.cardtext','#guide','.staticTopics']) assert(await fallback.locator(sel).isVisible());
 // A second, synthetic peak must also count as a correct answer.
 const tie=Array.from({length:24},(_,i)=>i===0||i===23?2:1);
 await page.setContent(source.replace(/(id="hour"[^>]*data-values=")[0-9,]+"/,(_,before)=>before+tie.join(',')+'"'));
 await l('#hour').fill('23');await tap('#guess');
 assert.equal(await l('#verdict').textContent(),'猜中了！');
 await tap('#guess');assert(!await l('.solution').isVisible());
 await tap('#guess');assert.equal(await l('#verdict').textContent(),'这次没猜中。');
 assert.deepEqual(errors,[]);
 console.log('PASS: navigation, details, months, voices, quarterly leaders, constellation, clock with ties, all memory draws, share PNG and URL, modal, keys, audio, static fallback and zero requests.');
} finally {await browser.close()}
