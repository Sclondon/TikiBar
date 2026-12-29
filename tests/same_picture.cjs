// Do two web builds draw the very same pictures? Both are run in Chrome (or WebKit) with a clock that moves a thirtieth of a second a
// frame and the same dice, taken to the same frames by the same touches, and their canvases compared pixel by pixel.
//   node tests/same_picture.cjs <build A> <build B> <out folder> [chrome|webkit] [phone|desktop]
// Compare a build with itself first: that shows what the browser alone changes. Nothing is saved or sent.
const { chromium, webkit } = require('C:/Projects/scareathon/trailer/node_modules/playwright-core');
const http = require('http'), fs = require('fs'), path = require('path');
const [A, B, out, which = 'chrome', shape = 'phone'] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.avif': 'image/avif', '.webp': 'image/webp' };
let root = A;
const srv = http.createServer((q, r) => {
  if (q.url === '/page') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end(`<meta name=viewport content="width=device-width,initial-scale=1"><style>html,body{margin:0;background:#000;overflow:hidden}iframe{position:fixed;inset:0;width:100%;height:100%;border:0}</style><iframe id=g src="/index.html"></iframe><script>addEventListener('message',(e)=>{const g=document.getElementById('g').contentWindow;if(e.data&&e.data.type==='TIKIBAR_HELLO')g.postMessage({type:'TIKIBAR_BAR',canEdit:true,who:'nobody-test',bar:null},'*')})</script>`); }
  fs.readFile(path.join(root, q.url.split('?')[0]), (e, b) => { r.writeHead(e ? 404 : 200, { 'Content-Type': types[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(b); });
});
const clock = () => {
  const V = window.__v = { t: 1000, n: 0, stop: 0, going: false, held: [] };
  performance.now = () => V.t; Date.now = () => 1767200000000 + V.t; let s = 7; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647;
  crypto.getRandomValues = (a) => { new Uint8Array(a.buffer, a.byteOffset, a.byteLength).fill(5); return a; };
  const G = window.WebGL2RenderingContext && WebGL2RenderingContext.prototype;
  if (G) for (const n of ['drawArrays', 'drawElements']) { const o = G[n]; G[n] = function (...a) { V.going = true; return o.apply(this, a); }; }
  const raf = window.requestAnimationFrame.bind(window);
  const run = (cb) => { if (V.going) { V.n++; V.t += 1000 / 30; } cb(V.t); };
  window.requestAnimationFrame = (cb) => { if (!/runner|MainLoop|scheduler/i.test(cb.toString() + cb.name)) return raf(() => cb(V.t)); return raf(() => { if (V.n >= V.stop && V.going) V.held.push(cb); else run(cb); }); };
  V.to = (n) => { V.stop = n; for (const cb of V.held.splice(0)) raf(() => run(cb)); };
};
const T = shape === 'phone' ? { size: [390, 844], dpr: 2 } : { size: [1440, 900], dpr: 1 };
const [W, H] = T.size;
const drag = (x0, x1, y) => ({ drag: [x0, x1, y] }), tap = (x, y) => ({ tap: [x, y] });
const mood = shape === 'phone' ? tap(52, 790) : tap(52, 846);
const PLAN = [ // [frames to run, then this touch, then the name of the picture taken before it]
  [150, 'opening sunset', mood], [150, 'storm', mood], [150, 'deep sea', mood], [150, 'sunset again', drag(330, 60, 500)],
  [90, 'turned once', drag(330, 60, 500)], [90, 'turned twice', drag(330, 60, 500)], [90, 'turned thrice', drag(330, 60, 500)], [90, 'turned four times', drag(330, 60, 500)], [90, 'turned five times', mood],
  [150, 'storm from there', mood], [150, 'deep sea from there', mood], [120, 'before a drink', shape === 'phone' ? tap(195, 575) : tap(652, 690)],
  [120, 'a drink', shape === 'phone' ? tap(347, 384) : tap(1390, 60)], [120, 'closed', shape === 'phone' ? tap(195, 790) : tap(1402, 828)],
  [120, 'recipe screen', tap(152, 390)], [90, 'its glasses', tap(238, 390)], [90, 'its garnishes', null]];
async function shoot(b, dir, name) {
  root = dir; const c = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: T.dpr, hasTouch: true });
  const p = await c.newPage(); await p.addInitScript(clock); await p.goto(`http://127.0.0.1:${srv.address().port}/page`);
  let f; while (!(f = p.frames().find((x) => /index\.html/.test(x.url())))) await p.waitForTimeout(50);
  const pics = []; let n = 0;
  const to = async (k) => { n += k; await f.evaluate((n) => window.__v.to(n), n); await f.waitForFunction((n) => window.__v.n >= n && window.__v.held.length, n, { timeout: 150000, polling: 100 }); };
  const touch = (type, x, y) => f.evaluate(([type, x, y]) => { const k = document.querySelector('canvas'), m = { identifier: 912, target: k, clientX: x, clientY: y, pageX: x, pageY: y, screenX: x, screenY: y }; let ev;
    try { const q = new Touch(m), l = type === 'touchend' ? [] : [q]; ev = new TouchEvent(type, { bubbles: true, cancelable: true, touches: l, targetTouches: l, changedTouches: [q] }); } catch (e) { ev = new Event(type, { bubbles: true, cancelable: true }); Object.defineProperty(ev, 'changedTouches', { value: [m] }); } k.dispatchEvent(ev); }, [type, x, y]);
  for (const [k, title, act] of PLAN) {
    await to(k); await p.waitForTimeout(title === 'opening sunset' ? 3000 : 150); // (the second file is taken in between frames)
    const url = await f.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); pics.push([title, url]);
    fs.writeFileSync(path.join(out, name + '_' + title.replace(/ /g, '_') + '.png'), Buffer.from(url.split(',')[1], 'base64'));
    if (act && act.tap) { await touch('touchstart', ...act.tap); await to(2); await touch('touchend', ...act.tap); }
    if (act && act.drag) { const [a, z, y] = act.drag; await touch('touchstart', a, y); for (let i = 1; i <= 9; i++) { await to(1); await touch('touchmove', a + (z - a) * i / 9, y); } await to(8); await touch('touchend', z, y); }
  }
  await c.close(); return pics;
}
srv.listen(0, '127.0.0.1', async () => {
  const b = which === 'webkit' ? await webkit.launch() : await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'] });
  const kill = setTimeout(() => { console.log('TIMEOUT'); b.close().finally(() => process.exit(1)); }, 400000);
  const a = await shoot(b, A, 'A'), z = await shoot(b, B, 'B'); const p = await b.newPage(); let bad = 0;
  for (let i = 0; i < a.length; i++) {
    const d = await p.evaluate(async ([u, v]) => { const get = async (s) => { const m = new Image(); m.src = s; await m.decode(); const c = document.createElement('canvas'); c.width = m.width; c.height = m.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(m, 0, 0); return g.getImageData(0, 0, m.width, m.height); };
      const x = await get(u), y = await get(v); if (x.width !== y.width || x.height !== y.height) return { size: [x.width, y.width] }; let n = 0, most = 0, over = 0; for (let k = 0; k < x.data.length; k += 4) { const e = Math.max(Math.abs(x.data[k] - y.data[k]), Math.abs(x.data[k + 1] - y.data[k + 1]), Math.abs(x.data[k + 2] - y.data[k + 2])); if (e) n++; if (e > 8) over++; most = Math.max(most, e); } return { n, most, over, all: x.data.length / 4 }; }, [a[i][1], z[i][1]]);
    if (d.n) bad++; console.log(a[i][0].padEnd(20), d.size ? 'SIZES DIFFER ' + d.size : d.n === 0 ? 'the same, every pixel of ' + d.all : `${d.n} of ${d.all} pixels differ, by at most ${d.most} of 255; ${d.over} by more than 8`);
  }
  console.log(bad ? bad + ' pictures differ' : 'ALL THE SAME'); clearTimeout(kill); await b.close(); process.exit(0);
});
