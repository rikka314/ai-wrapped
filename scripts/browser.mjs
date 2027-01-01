// Common offline renderer. Each call starts a temporary browser profile.
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { isAbsolute, join } from 'node:path';
const require = createRequire(import.meta.url);
export async function startBrowser(){
  const { PW_MODULE_PATH, CHROME_PATH } = process.env;
  if (PW_MODULE_PATH && !isAbsolute(PW_MODULE_PATH)) throw Error('PW_MODULE_PATH must be absolute');
  const bundled = join(homedir(), '.cache', 'codex-runtimes', 'codex-primary-runtime',
                       'dependencies', 'node', 'node_modules', 'playwright');
  let chromium;
  for (const name of PW_MODULE_PATH ? [PW_MODULE_PATH] : ['playwright', 'playwright-core', bundled]) {
    try {
      chromium = require(name).chromium;
      if (chromium) break;
    } catch (e) {
      if (e.code !== 'MODULE_NOT_FOUND') throw e;
    }
  }
  if (!chromium) throw Error('Provide PW_MODULE_PATH pointing to an installed Playwright package');
  const args = ['--disable-background-networking', '--disable-component-update', '--no-first-run',
                '--host-resolver-rules=MAP * ~NOTFOUND', '--disable-sync'];
  let browser;
  for (const opt of CHROME_PATH ? [{executablePath: CHROME_PATH}] : [{channel: 'chrome'}, {}]) {
    try {
      browser = await chromium.launch({headless: true, args, ...opt});
      break;
    } catch (e) {
      if (CHROME_PATH || !opt.channel) throw e;
    }
  }
  return browser;
}

// Verify the actual offline capabilities used for both exports, in a temporary profile.
if (process.argv[2] === '--check') {
  const browser = await startBrowser();
  try {
    const page = await browser.newPage({offline:true, serviceWorkers:'block'});
    await page.setContent('<!doctype html><meta charset="utf-8"><p>纸飞机</p>');
    const pdf = await page.pdf();
    const png = await page.screenshot();
    if (pdf.slice(0, 5).toString() !== '%PDF-' || png.slice(1, 4).toString() !== 'PNG')
      throw Error('Cannot export PDF and PNG');
    console.log('OK');
  } finally {
    await browser.close();
  }
}
