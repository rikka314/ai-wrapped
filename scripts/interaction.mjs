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
 if(await l('#topic').count()){await tap('#topic');await wait('#interests[open]');await tap('#interests [data-close]')}
 await tap('#index');await tap('#menu [data-jump="8"]');await wait('.night.active');await tap('.look');await wait('.night.lit');
 await tap('#next');await wait('.end.active');await tap('.endnav [data-note]');await wait('#info[open]');
 await page.keyboard.press('Escape');assert(!await l('#info').isVisible());
 await page.keyboard.press('Home');await wait('.cover.active');
 if(await l('#music').count()){
    await tap('#sound');await page.waitForFunction(()=>document.querySelector('#music').currentTime>0.1);
    await tap('#sound');assert(await l('#music').evaluate(a=>a.paused));
 }
 assert.deepEqual(errors,[]);
 const fallback=await browser.newPage({javaScriptEnabled:false,offline:true,viewport:{width:375,height:812}});
 await fallback.setContent(source);
 for(const sel of ['.printmonths','#notes','.reveal']) assert(await fallback.locator(sel).isVisible());
 console.log('PASS: navigation, details, slider, all months, voice switches, topics, constellation, modal, keys, available audio, static fallback and zero requests during interaction.');
} finally {await browser.close()}
