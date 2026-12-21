// QC for the home page: screenshots of each 3D model and the left/right edges of every section, at desktop and phone sizes.
import puppeteer from 'puppeteer-core';
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const [url, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const cd = path.join(os.homedir(), '.cache/puppeteer/chrome'), ver = fs.readdirSync(cd).sort().pop();
const browser = await puppeteer.launch({ executablePath: path.join(cd, ver, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'), headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars'] });
const pg = await browser.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(e.message)); pg.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
for (const [w, h, tag] of [[1440, 900, 'desk'], [390, 844, 'phone']]) {
  await pg.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  await pg.goto(url, { waitUntil: 'networkidle0' });
  await pg.evaluate(() => document.querySelectorAll('.reveal').forEach((e) => e.classList.add('in')));
  const edges = await pg.evaluate(() => {
    const r = (el) => { const b = el.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right)]; };
    const out = {};
    for (const [k, sel] of Object.entries({ heroText: '.hero2-text', heroGlobe: '.hero2-globe', feature: '.feature', cards4: '.cards.four', lab: '.lab', labStage: '.lab-stage', labSide: '.lab-side', guesses: '.guesses', shorts: '.shorts', series: '.series2', why: '.why', follow: '.follow', footer: 'footer.site .wrap', headLatest: '#main section:nth-of-type(1) .sec-head h2' })) { const el = document.querySelector(sel); out[k] = el ? r(el) : null; }
    out.overflow = [...document.querySelectorAll('body *')].filter((e) => { const b = e.getBoundingClientRect(); return b.width && (b.right > innerWidth + 1 || b.left < -1) && !e.closest('.ticker,.shorts,.skip,.sd'); }).map((e) => e.className || e.tagName).slice(0, 8);
    return out; });
  console.log(tag, JSON.stringify(edges));
  await pg.evaluate(() => document.getElementById('models').scrollIntoView());
  const el0 = await pg.$('.lab-stage'); await el0.screenshot({ path: path.join(out, `${tag}-poster.png`) });
  await pg.evaluate(() => document.querySelector('[data-lab-go]').click());
  await pg.waitForFunction(() => document.querySelector('[data-lab]').classList.contains('ready'), { timeout: 60000 });
  const plan = await pg.evaluate(() => [...document.querySelectorAll('.lab-list [data-model]')].map((b) => [b.getAttribute('data-model'), JSON.parse(b.getAttribute('data-variants')).length]));
  for (const [key, n] of plan) for (let i = 0; i < n; i++) {
    await pg.evaluate((k, i) => { document.querySelector(`.lab-list [data-model=${k}]`).click(); const s = document.querySelectorAll('[data-seg] button'); if (s[i]) s[i].click(); }, key, i);
    await new Promise((r) => setTimeout(r, 4500));
    const el = await pg.$('.lab-stage'); await el.screenshot({ path: path.join(out, `${tag}-${key}-${i}.png`) });
  }
}
console.log('errors', JSON.stringify(errs)); await browser.close();
