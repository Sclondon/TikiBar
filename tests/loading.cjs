// Does the loading screen's totem keep turning while the browser is frozen building the game, and does it then clear?
//   node tests/loading.cjs <build folder | live address> <out folder> <chrome|webkit> <WxH> <pixels each> [page|cabinet|alone] [head]
// Chrome: every picture the browser really put up is timed (screencast), and set against the page's own frozen spells.
// WebKit: a film of the page is taken and its frames compared. `head` opens a real window on monitor 2.
const { chromium, webkit } = require('C:/Projects/scareathon/trailer/node_modules/playwright-core');
const http = require('http'), fs = require('fs'), path = require('path');
const [src, out, which, size, dpr, how = 'page', head] = process.argv.slice(2);
const [W, H] = size.split('x').map(Number), live = /^https/.test(src), wk = which === 'webkit';
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm', '.avif': 'image/avif', '.webp': 'image/webp', '.png': 'image/png' };
const serve = (fn) => new Promise((r) => { const s = http.createServer(fn); s.listen(0, '127.0.0.1', () => r(s)); });
(async () => {
  const g = await serve((q, a) => fs.readFile(path.join(live ? '.' : src, q.url.split('?')[0]), (e, d) => {
    if (e) { a.writeHead(404); return a.end(); }
    a.writeHead(200, { 'Content-Type': types[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); a.end(d); }));
  const game = live ? src : `http://127.0.0.1:${g.address().port}/index.html`;
  const css = '<meta name=viewport content="width=device-width,initial-scale=1"><style>html,body{margin:0;background:#222;overflow:hidden}iframe{border:0;display:block}</style>';
  const p = await serve((q, a) => { a.writeHead(200, { 'Content-Type': 'text/html' });
    if (q.url.startsWith('/tiki-bar')) return a.end(css + `<div style="position:fixed;inset:0;background:#000"><iframe src="${game}" allow=autoplay style="position:absolute;inset:0;width:100%;height:100%"></iframe></div>`);
    const h = H - 56, w = W < H ? W : Math.min(W, h * 16 / 9);
    a.end(css + `<div style="height:56px"></div><div style="display:flex;justify-content:center"><iframe src="/tiki-bar" style="width:${w}px;height:${h}px"></iframe></div>`); });
  const b = wk ? await webkit.launch({ headless: !head }) : await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: !head, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--window-position=400,1500'] });
  const kill = setTimeout(() => { console.log('TIMEOUT'); b.close().finally(() => process.exit(1)); }, 150000);
  const c = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: +dpr, hasTouch: true, isMobile: W < H || H < 500,
    ...(wk ? { recordVideo: { dir: out, size: { width: W, height: H } } } : {}) });
  await c.addInitScript(() => {
    const T = window.__t = { progs: 0, gaps: [], open: 0 }; let last = performance.now();
    const tick = () => { const n = performance.now(); if (n - last > 250) T.gaps.push([Math.round(last + performance.timeOrigin), Math.round(n - last)]); last = n; requestAnimationFrame(tick); }; tick();
    if (window.WebGL2RenderingContext) { const G = WebGL2RenderingContext.prototype, o = G.linkProgram; G.linkProgram = function (x) { T.progs++; T.lastProg = Date.now(); T.firstProg ??= Date.now(); return o.call(this, x); }; }
    new MutationObserver(() => { const s = document.getElementById('status'); if (s && s.classList.contains('open')) T.open ||= Date.now(); if (T.seen && !s) T.gone ||= Date.now(); if (s) T.seen = true; }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  });
  const page = await c.newPage();
  page.on('console', (m) => { if (m.type() === 'error') console.log('console:', m.text().slice(0, 200)); });
  const shots = [];
  if (!wk) {
    const cdp = await c.newCDPSession(page);
    cdp.on('Page.screencastFrame', (e) => { shots.push([e.metadata.timestamp * 1000, e.data]); cdp.send('Page.screencastFrameAck', { sessionId: e.sessionId }).catch(() => {}); });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 40, maxWidth: 480, maxHeight: 900, everyNthFrame: 1 });
  }
  const t0 = Date.now(), s = (t) => ((t - t0) / 1000).toFixed(1);
  await page.goto(how === 'alone' ? game : `http://127.0.0.1:${p.address().port}/${how === 'cabinet' ? '' : 'tiki-bar'}`);
  let f; for (let i = 0; i < 100 && !f; i++) { f = page.frames().find((x) => x.url().startsWith(game.split('?')[0])); if (!f) await page.waitForTimeout(100); }
  if (!wk) { await page.waitForTimeout(1500); await page.screenshot({ path: path.join(out, 'early.png') }); }
  await f.waitForFunction(() => window.__t.gone, null, { timeout: 120000, polling: 200 });
  await page.waitForTimeout(live ? 12000 : 3000);
  const t = await f.evaluate(() => window.__t);
  console.log(which, size, how, '| first program', s(t.firstProg), 's, last', s(t.lastProg), 's,', t.progs, 'programs | bar open', t.open ? s(t.open) : '-', 's, screen gone', s(t.gone), 's');
  const froz = t.gaps.filter((x) => x[0] < (t.open || t.gone));
  console.log('page frozen', (froz.reduce((n, x) => n + x[1], 0) / 1000).toFixed(1), 's in', froz.length, 'spells, longest', Math.max(0, ...froz.map((x) => x[1])), 'ms at', froz.length ? s(froz.reduce((m, x) => x[1] > m[1] ? x : m)[0]) : '-');
  if (!wk) {
    const end = t.open || t.gone; const all = shots.filter((x) => x[0] <= end); const ch = [];
    for (const x of all) if (!ch.length || ch[ch.length - 1][1] !== x[1]) ch.push(x);
    const inside = (x) => froz.some((q) => x >= q[0] && x <= q[0] + q[1]);
    const gaps = ch.slice(1).map((x, i) => [ch[i][0], x[0] - ch[i][0]]).sort((a, b) => b[1] - a[1]);
    console.log('new pictures on screen', ch.length, 'of them', ch.filter((x) => inside(x[0])).length, 'while frozen | longest still spells', gaps.slice(0, 8).map((x) => Math.round(x[1]) + 'ms@' + s(x[0])).join(' '));
    const pick = [.1, .3, .5, .7, .9].map((q) => ch[Math.floor(q * ch.length)]); pick.forEach((x, i) => x && fs.writeFileSync(path.join(out, 'wait' + i + '.jpg'), Buffer.from(x[1], 'base64')));
  }
  await page.screenshot({ path: path.join(out, 'open.png') });
  // a tap on the first drink, with a made-up finger number as an iPhone sends
  const [w, h] = await f.evaluate(() => [innerWidth, innerHeight]);
  if (W < H) { const x = w * .17, y = h * .68; for (const type of ['touchstart', 'touchend']) { await f.evaluate(([type, x, y]) => { const k = document.querySelector('canvas'); const m = { identifier: 7, target: k, clientX: x, clientY: y, pageX: x, pageY: y, screenX: x, screenY: y };
    let ev; try { const q = new Touch(m), l = type === 'touchend' ? [] : [q]; ev = new TouchEvent(type, { bubbles: true, cancelable: true, touches: l, targetTouches: l, changedTouches: [q] }); } catch (e) { ev = new Event(type, { bubbles: true, cancelable: true }); Object.defineProperty(ev, 'changedTouches', { value: [m] }); } k.dispatchEvent(ev); }, [type, x, y]); await page.waitForTimeout(80); }
    await page.waitForTimeout(3000); await page.screenshot({ path: path.join(out, 'tapped.png') }); }
  console.log('PAGE START', t0); clearTimeout(kill); await c.close(); await b.close(); process.exit(0);
})().catch((e) => { console.log('ERR', e.message); process.exit(1); });
