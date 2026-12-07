// Renders ../index.html frame by frame in headless Chromium, driven by timeline.json (no scrolling, no wall clock).
//   node render.mjs OUTDIR                 all frames, 4 workers
//   node render.mjs OUTDIR 12.5 40 88.2    only stills at those seconds
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
const [, , OUT, ...times] = process.argv;
const HERE = path.dirname(new URL(import.meta.url).pathname);
const TL = JSON.parse(fs.readFileSync(path.join(HERE, 'timeline.json')));
const W = +(process.env.W || 1280), H = +(process.env.H || 720), DSF = +(process.env.DSF || 1.5), WORKERS = +(process.env.WORKERS || 4);
fs.mkdirSync(OUT, { recursive: true });

let html = fs.readFileSync(path.join(HERE, '..', 'index.html'), 'utf8');
const HOOK = `
window.__seek = (id, p, T, black) => {
  const c = chapters.find(c => c.id === id);
  for (const o of chapters) o.el.style.display = o === c ? 'block' : 'none';
  if (!c.sized) size(c);
  tint = c.ac.split(',').map(Number); tintT = tint.slice();
  c.p = c.sp = p; beats(c);
  c.g.clearRect(0, 0, c.w, c.h);
  scenes[c.id](c.g, c.w, c.h, p, T, c);
  drawBg(T);
  cut.style.transition = 'none'; cut.style.opacity = black;
};`;
const TAIL = 'requestAnimationFrame(frame);\n})();';
if (html.split(TAIL).length !== 2) throw new Error('hook anchor not unique');
const PORTRAIT = H > W;
const PORTRAIT_CSS = PORTRAIT ? '.lead{font-size:30px!important;line-height:1.2!important}.lead.big{font-size:50px!important}.sub{font-size:17px!important;max-width:100%!important}.beat{bottom:7vh!important}' : '';
html = html.replace(TAIL, HOOK + '\n})();')
  .replace('</head>', '<style>.chapter{height:100vh!important}.rail,.auto{display:none!important}' + PORTRAIT_CSS + '</style></head>');

// where is the video at time t?
function state(t) {
  const s = TL.segs.find(s => t >= s.t0 && t < s.t1) || TL.segs[TL.segs.length - 1];
  const k = Math.min(1, Math.max(0, (t - s.t0) / (s.t1 - s.t0)));
  const ch = TL.chapters.find(c => c.id === s.ch);
  const edge = Math.min(t - ch.t0, ch.t1 - t);
  const black = t < 0 ? 1 : Math.max(0, 1 - edge / TL.fade);
  return { id: s.ch, p: s.a + (s.b - s.a) * k, black: black > 0 ? black * black : 0 };
}

const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', args: ['--no-sandbox', '--disable-gpu-vsync'] });
async function worker(jobs) {
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DSF });
  await ctx.addInitScript(() => { let s = 1; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; });
  const page = await ctx.newPage();
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.setContent(html, { waitUntil: 'load' });
  for (const [name, t] of jobs) {
    const st = state(t);
    await page.evaluate(([id, p, T, b]) => window.__seek(id, p, T, b), [st.id, st.p, t, st.black]);
    await page.screenshot({ path: path.join(OUT, name), type: 'jpeg', quality: 93 });
  }
  await ctx.close();
}
let jobs;
if (times.length) jobs = times.map(t => [`still_${(+t).toFixed(1).padStart(6, '0')}.jpg`, +t]);
else { const n = Math.floor(TL.total * TL.fps); jobs = Array.from({ length: n }, (_, i) => [`f${String(i).padStart(6, '0')}.jpg`, i / TL.fps]); }
jobs = jobs.filter(([n]) => !fs.existsSync(path.join(OUT, n)));   // resumable
const lanes = Array.from({ length: Math.min(WORKERS, jobs.length) || 1 }, () => []);
jobs.forEach((j, i) => lanes[i % lanes.length].push(j));
let done = 0; const t0 = Date.now();
const tick = setInterval(() => console.log(`${done} frames  ${((Date.now() - t0) / 1000).toFixed(0)} s`), 15000);
await Promise.all(lanes.map(async l => { for (let i = 0; i < l.length; i += 50) { await worker(l.slice(i, i + 50)); done += Math.min(50, l.length - i); } }));
clearInterval(tick); await browser.close(); console.log('done', jobs.length);
