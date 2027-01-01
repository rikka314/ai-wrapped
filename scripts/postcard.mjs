// Render once and embed the same PNG in HTML, PDF and downloads.
// No evidence, letter, report path, or raw quotes reach this browser.
import { readFile } from 'node:fs/promises';
import { startBrowser } from './browser.mjs';
let data='';
process.stdin.setEncoding('utf8');
for await(const chunk of process.stdin) data+=chunk;
const {year,badge,share}=JSON.parse(data);
const browser=await startBrowser();
try {
  const page=await browser.newPage({offline:true,serviceWorkers:'block'});
  await page.route('**/*',route=>route.abort());
  const content=await readFile(new URL('../assets/share.js',import.meta.url),'utf8');
  await page.addScriptTag({content});
  const url=await page.evaluate(async model=>{
    await document.fonts.ready;
    const canvas=WrappedShare.draw(document.createElement('canvas'),model);
    return canvas.toDataURL('image/png');
  },{year,badge,share});
  process.stdout.write(url);
}finally{await browser.close()}
