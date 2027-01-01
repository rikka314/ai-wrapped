#!/usr/bin/env node
/**
 * Local export for trusted, self-contained AI Wrapped decks.
 *   node print.mjs report.html output [--qa private-screenshots]
 * PW_MODULE_PATH may point to a Playwright package. CHROME_PATH may name a binary.
 * The browser has an ephemeral profile and no network access.
 */
import {startBrowser} from './browser.mjs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { extname, join, resolve } from 'node:path';

const [input, dest, flag, scratch, ...extra] = process.argv.slice(2);
if (!input || !dest || !/^\.html?$/i.test(extname(input)) ||
    (flag && (flag !== '--qa' || !scratch)) || extra.length) {
  throw Error('Usage: node print.mjs report.html output-dir [--qa private-scratch-dir]');
}
const source = await readFile(input, 'utf8');
if (!/<meta\b(?=[^>]*\bname=["']generator["'])(?=[^>]*\bcontent=["']ai-wrapped["'])[^>]*>/i.test(source)) {
  throw Error('Expected a trusted AI Wrapped HTML with <meta name="generator" content="ai-wrapped">');
}
const browser=await startBrowser();
const out = resolve(dest);
const qaDir = scratch && resolve(scratch);
const errors = [];
const summary = { tests: [], errors };
const save = async (name, buffer) => writeFile(name, buffer, {mode: 0o600});
const views = [[375, 812], [812, 375], [390, 844], [768, 1024], [1440, 900], [320, 568],
               [375, 812, 2], [1024, 768]];

async function openDeck(width, height, {scale = 1, print = false, scheme = 'light', zoom = 1,
                                        poster = false, motion = 'reduce', script = true} = {}) {
  const ctx = await browser.newContext({
    viewport: {width, height}, deviceScaleFactor: scale, reducedMotion: motion,
    colorScheme: scheme, javaScriptEnabled: script, offline: true, serviceWorkers: 'block',
    hasTouch: width < 1025, isMobile: width < 1025, acceptDownloads: false
  });
  const page = await ctx.newPage();
  page.setDefaultTimeout(10000);
  page.on('pageerror', e => errors.push({width, reason: e.name + ': ' + e.message.slice(0, 150)}));
  await ctx.route('**/*', r => {
    errors.push({width, reason: 'Blocked dependency', type: r.request().resourceType()});
    return r.abort();
  });
  if (print) await page.emulateMedia({media: 'print'});
  // No file: URL or profile access. All assets must be embedded by the generator.
  await page.setContent(source, {waitUntil: 'load'});
  if (!await page.locator('.page').count() || await page.locator('#poster').count() !== 1) {
    throw Error('Expected at least one .page and a unique #poster');
  }
  if (poster) await page.evaluate(() => document.documentElement.classList.add('posterMode'));
  if (print) {
    await page.addStyleTag({content: '@page {size:420px 760px; margin:0} html{print-color-adjust:exact;-webkit-print-color-adjust:exact}'});
  }
  if (zoom !== 1) {
    // Simulate text-only scaling for both rem and fixed-pixel typography.
    await page.evaluate(ratio => {
      const list = [...document.querySelectorAll('.page, .page *, header *, nav *, .appendix *')];
      const px = list.map(el => parseFloat(getComputedStyle(el).fontSize));
      list.forEach((el, i) => {
        if (el instanceof HTMLElement && px[i] > 0)
          el.style.setProperty('font-size', px[i] * ratio + 'px', 'important');
      });
    }, zoom);
  }
  if (script) await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(im => im.decode().catch(() => {})));
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  });
  return page;
}

async function audit(width, height, zoom = 1) {
  const label = width + 'x' + height + (zoom > 1 ? '-text' + zoom * 100 : '');
  const scheme = width === 390 || width === 1024 ? 'dark' : 'light';
  const motion = width === 390 ? 'no-preference' : 'reduce';
  const page = await openDeck(width, height, {zoom, scheme, motion});
  const metrics = await page.evaluate(() => {
    const doc = document.documentElement;
    const pages = [...document.querySelectorAll('.page')];
    const key = el => el.id || el.className || el.tagName;
    const clipped = [];
    const undersize = [];
    const textWarnings = [];
    const frame = pages.map((el, i) => {
      const rect = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      if (rect.width < 1 || rect.height < 1 || rect.left < -2 || rect.right > innerWidth + 2)
        clipped.push({page: i + 1, kind: 'page width or hidden'});
      if (el.scrollHeight > el.clientHeight + 3 && ['hidden','clip'].includes(cs.overflowY))
        clipped.push({page: i + 1, kind: 'check vertical clip', amount: el.scrollHeight-el.clientHeight});
      // Keep the warning log text-free. Charts may intentionally place text in a carousel.
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      const range = document.createRange();
      let node;
      while ((node = walker.nextNode())) {
        const parent = node.parentElement;
        if (!node.textContent.trim() || !parent ||
            parent.closest('script, style, svg, [hidden], [aria-hidden=true], .sr-only, .visually-hidden')) continue;
        range.selectNodeContents(node);
        const box = range.getBoundingClientRect();
        if (!box.width || !box.height || getComputedStyle(parent).visibility === 'hidden') continue;
        let reason;
        if (box.left < -3 || box.right > innerWidth + 3) reason = 'horizontal';
        if (box.top < rect.top - 3 || box.bottom > rect.bottom + 3) reason = 'vertical';
        if (reason) textWarnings.push({page:i+1, tag: parent.tagName, element:String(key(parent)).slice(0,50), reason});
      }
      return [Math.round(rect.width), Math.round(rect.height)];
    });
    for (const el of document.querySelectorAll('button, a[href], [role=button], summary')) {
      const b = el.getBoundingClientRect();
      if (b.width && b.height && (b.width < 43.9 || b.height < 43.9))
        undersize.push(String(key(el)).slice(0, 50));
    }
    return {frame, clipped, textWarnings, undersize, horizontalOverflow: Math.max(0, doc.scrollWidth - doc.clientWidth),
      reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
      brokenImages: [...document.images].filter(im => !im.naturalWidth).length};
  });
  summary.tests.push({label, scheme, motion, ...metrics});
  if (metrics.horizontalOverflow > 2 || metrics.brokenImages ||
      metrics.reducedMotion !== (motion === 'reduce') ||
      metrics.textWarnings.length || metrics.undersize.length || metrics.clipped.length) {
    errors.push({label, reason: 'Layout, media or image check failed. See metrics in qa.json.'});
  }
  // Per-screen captures avoid full-page limits and preserve fixed navigation.
  await page.addStyleTag({content: 'html,body,*{scroll-behavior:auto!important;scroll-snap-type:none!important}'});
  const pages = page.locator('.page');
  for (let i=0; i<metrics.frame.length; i++) {
    await pages.nth(i).evaluate(el => el.scrollIntoView({block: 'start', behavior: 'instant'}));
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    const name = label + '-' + String(i+1).padStart(2,'0') + '.png';
    await save(join(qaDir, name), await page.screenshot({animations: 'disabled'}));
  }
  await page.context().close();
}

try {
  await mkdir(out, {recursive:true, mode:0o700});
  if (qaDir) await mkdir(qaDir, {recursive:true, mode:0o700});
  const page = await openDeck(420, 760, {print:true});
  summary.screens = await page.locator('.page').count();
  summary.appendices = await page.locator('.appendix:not(.page)').count();
  summary.printOverflow = await page.evaluate(() =>
    [...document.querySelectorAll('.page,.appendix')].flatMap((el, i) => {
      const overflow = el.scrollHeight - el.clientHeight;
      if (overflow < 3) return [];
      // Scenery may intentionally bleed. Check the text boxes instead of the illustration.
      const bounds=el.getBoundingClientRect();
      const text=[...el.querySelectorAll('p,h1,h2,li,blockquote,.lettercopy,.method,.printmonths')];
      return text.some(part=>{
        const r=part.getBoundingClientRect();
        return r.width && (r.bottom>bounds.bottom+2 || r.top<bounds.top-2);
      }) ? [i+1] : [];
    }));
  if (summary.printOverflow.length) errors.push({reason:'Printed text extends beyond the page. Shorten the copy or revise layout.'});
  const pdf = await page.pdf({preferCSSPageSize:true, width:'420px', height:'760px',
                              printBackground:true, tagged:true, displayHeaderFooter:false});
  summary.pdfPages = (pdf.toString('latin1').match(/\/Type\s*\/Page\b/g) || []).length;
  if (summary.pdfPages !== summary.screens + summary.appendices)
    errors.push({reason:'PDF pagination mismatch, inspect page breaks and appendix.'});
  await page.context().close();

  const card = await openDeck(432, 768, {scale:2.5, poster:true});
  const poster = card.locator('#poster');
  await poster.waitFor({state:'visible'});
  const bounds = await poster.boundingBox();
  if (Math.abs(bounds.width-432) > .1 || Math.abs(bounds.height-768) > .1)
    throw Error('Expected #poster to be 432×768 CSS pixels. Actual bounds ' + JSON.stringify(bounds));
  const png = await poster.screenshot({animations:'disabled', scale:'device'});
  summary.posterPixels = [png.readUInt32BE(16),png.readUInt32BE(20)];
  if (summary.posterPixels.join('x') !== '1080x1920') throw Error('Unexpected PNG dimensions');
  const share = await card.locator('#shareImage').evaluate(image => {
    if (!image.src.startsWith('data:image/png;base64,') || image.naturalWidth!==1080 || image.naturalHeight!==1920)
      throw Error('The share image must be embedded before PDF export');
    return image.src.split(',')[1];
  });
  const postcard = Buffer.from(share, 'base64');
  summary.sharePixels = [postcard.readUInt32BE(16),postcard.readUInt32BE(20)];
  if (summary.sharePixels.join('x') !== '1080x1920') throw Error('Unexpected Share.png dimensions');
  await card.context().close();
  // The static view is the source of the private letter, even if the interactive
  // envelope starts closed. This file must never go into a public share packet.
  const mail = await openDeck(420,760,{scale:3,script:false});
  if (!await mail.locator('#letterText').isVisible()) throw Error('Missing private letter');
  const letter = await mail.locator('.mail').screenshot({animations:'disabled',scale:'device'});
  summary.letterPixels = [letter.readUInt32BE(16),letter.readUInt32BE(20)];
  await mail.context().close();
  await save(join(out, 'Letter.png'),letter);
  await save(join(out, 'Report.pdf'),pdf);
  await save(join(out, 'Poster.png'),png);
  await save(join(out, 'Share.png'),postcard);
  if (qaDir) {
    for (const size of views) await audit(...size);
    await save(join(qaDir, 'qa.json'), JSON.stringify(summary,null,2)+'\n');
  }
  console.log(JSON.stringify({...summary, tests:summary.tests.length}));
  if (errors.length) process.exitCode=1;
} finally {
  await browser.close();
}
