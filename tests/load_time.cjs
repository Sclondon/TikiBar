// Where the wait for the bar goes, and how long the first of everything freezes it. Signed out; changes nothing.
//   node tests/load_time.cjs <build folder> <chrome|webkit> <runs> [mbps=0] [use] [cpu=1] [shots=<folder>] [programs=<file>]
// Each run is a first visit (a new profile) and then a second visit (the same profile, another start of the browser).
// mbps: the server sends no faster than this, all files together (0 = as fast as it can). Files go gzipped, as GitHub Pages sends them.
// use: in a stand-in page that lets it be edited (nothing is sent anywhere); after the bar opens, turn it, open a drink, change mood three times, open the recipe screen, and time the longest frame of each.
// cpu: slows Chrome's processor so many times.  programs: writes down every shader program asked for, and whether it was drawn with.
const { chromium, webkit } = require('C:/Projects/scareathon/trailer/node_modules/playwright-core');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib'), os = require('os');
const [root, which, runsS, ...opts] = process.argv.slice(2);
const opt = (k, d) => { const o = opts.find((x) => x === k || x.startsWith(k + '=')); return o ? (o.includes('=') ? o.split('=')[1] + (o.split('=').length > 2 ? '=' + o.split('=').slice(2).join('=') : '') : true) : d; };
const mbps = +opt('mbps', 0), cpu = +opt('cpu', 1), use = opt('use', false), shots = opt('shots', ''), programs = opt('programs', '');
const types = { '.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm', '.avif': 'image/avif', '.webp': 'image/webp', '.png': 'image/png', '.json': 'application/json' };
const files = {};
for (const f of fs.readdirSync(root)) { const p = path.join(root, f); if (fs.statSync(p).isFile()) { const b = fs.readFileSync(p); const zip = !/avif|webp|png/.test(f); files['/' + f] = { body: zip ? zlib.gzipSync(b, { level: 6 }) : b, zip, type: types[path.extname(f)] || 'application/octet-stream', tag: '"' + b.length + '-' + fs.statSync(p).mtimeMs + '"' }; } }
let queue = Promise.resolve();
const srv = http.createServer(async (q, r) => {
  if (q.url === '/page') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end(`<meta name=viewport content="width=device-width,initial-scale=1"><style>html,body{margin:0;background:#000;overflow:hidden}iframe{position:fixed;inset:0;width:100%;height:100%;border:0}</style><iframe id=g src="/index.html" allow=autoplay></iframe><script>addEventListener('message',(e)=>{const g=document.getElementById('g').contentWindow;if(e.data&&e.data.type==='TIKIBAR_HELLO')g.postMessage({type:'TIKIBAR_BAR',canEdit:true,who:'nobody-test',bar:null},'*')})</script>`); }
  const f = files[q.url.split('?')[0]]; if (!f) { r.writeHead(404); return r.end(); }
  if (q.headers['if-none-match'] === f.tag) { r.writeHead(304, { ETag: f.tag }); return r.end(); }
  r.writeHead(200, { 'Content-Type': f.type, 'Content-Length': f.body.length, ETag: f.tag, 'Cache-Control': 'max-age=600', ...(f.zip ? { 'Content-Encoding': 'gzip' } : {}) });
  if (!mbps) return r.end(f.body);
  const step = 32768;
  for (let i = 0; i < f.body.length; i += step) { const part = f.body.subarray(i, i + step);
    queue = queue.then(() => new Promise((ok) => { r.write(part); const until = Date.now() + part.length * 8 / mbps / 1000 + (srv.owed || 0); const t = Date.now(); setTimeout(() => { srv.owed = until - Date.now(); ok(); }, Math.max(0, until - t)); })); await queue; }
  r.end();
});
const hook = (want) => {
  window.__glRecord = !!want; const T = window.__t = { gl: 0, n: 0, wasm: [], gaps: [], marks: {}, progs: [] }; const now = () => performance.now();
  for (const n of ['instantiate', 'instantiateStreaming', 'compileStreaming']) { const o = WebAssembly[n]; if (o) WebAssembly[n] = function (...a) { const t = now(); return o.apply(WebAssembly, a).then((x) => { T.wasm.push([n, t, now()]); return x; }); }; }
  const G = window.WebGL2RenderingContext && WebGL2RenderingContext.prototype;
  if (G) {
    const src = new WeakMap(), sh = new WeakMap(); let cur = null;
    for (const n of ['shaderSource', 'compileShader', 'linkProgram', 'getProgramParameter', 'getShaderParameter', 'getProgramInfoLog', 'getShaderInfoLog', 'getUniformLocation', 'getUniformBlockIndex', 'uniformBlockBinding']) { const o = G[n];
      G[n] = function (...a) { const t = now(); T.firstGL ??= t; const r = o.apply(this, a); const d = now() - t; T.gl += d; if (n === 'linkProgram') { T.n++; T.firstProg ??= t; T.lastProg = now(); }
        if (want) { if (n === 'shaderSource') src.set(a[0], a[1]); if (n === 'linkProgram') { const e = { p: a[0], s: (sh.get(a[0]) || []).map((x) => src.get(x)), ms: d, at: t, drawn: 0 }; T.progs.push(e); a[0].__e = e; } else if (n === 'getProgramParameter' && a[0].__e) a[0].__e.ms += d; }
        return r; }; }
    if (want) { const at = G.attachShader; G.attachShader = function (p, s) { (sh.get(p) || sh.set(p, []).get(p)).push(s); return at.call(this, p, s); }; const up = G.useProgram; G.useProgram = function (p) { cur = p; return up.call(this, p); };
      for (const n of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced']) { const o = G[n]; G[n] = function (...a) { if (cur && cur.__e) { cur.__e.drawn++; cur.__e.first ??= T.open ? 'after' : 'before'; } return o.apply(this, a); }; } }
  }
  let last = now(); const tick = () => { const n = now(); if (n - last > 40) T.gaps.push([last, n - last]); last = n; requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  new MutationObserver(() => { const s = document.getElementById('status'); if (s && s.classList.contains('open')) T.open ??= now(); }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
};
const med = (a) => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
srv.listen(0, '127.0.0.1', async () => {
  const url = `http://127.0.0.1:${srv.address().port}/${use ? 'page' : 'index.html'}`, all = { first: [], second: [] };
  for (let run = 0; run < +runsS; run++) {
    const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'tikiload-'));
    for (const visit of ['first', 'second']) {
      const o = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, hasTouch: true, isMobile: which !== 'webkit' ? true : undefined, headless: true };
      const c = which === 'webkit' ? await webkit.launchPersistentContext(prof, o) : await chromium.launchPersistentContext(prof, { ...o, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'] });
      const kill = setTimeout(() => { console.log('TIMEOUT'); c.close().finally(() => process.exit(1)); }, 240000);
      const p = c.pages()[0] || await c.newPage(); await p.addInitScript(hook, !!programs);
      p.on('console', (m) => { if (/error|GL program failed/i.test(m.type() + m.text()) && !/glBlitFramebuffer|validation messages/.test(m.text())) console.log('  console:', m.text().slice(0, 300)); }); p.on('pageerror', (e) => console.log('  PAGEERROR', e.message.slice(0, 200)));
      if (cpu > 1) { const s = await c.newCDPSession(p); await s.send('Emulation.setCPUThrottlingRate', { rate: cpu }); }
      await p.goto(url, { waitUntil: 'commit' });
      let g = p; while (use && g === p) { g = p.frames().find((x) => /index\.html/.test(x.url())) || p; await p.waitForTimeout(30); }
      await g.waitForFunction(() => window.__t.open, null, { timeout: 200000, polling: 250 });
      await p.waitForTimeout(500);
      const r = await g.evaluate(() => { const T = window.__t, e = performance.getEntriesByType('resource'), f = (n) => { const x = e.find((y) => y.name.includes(n)); return x ? x.responseEnd : 0; }; const w = T.wasm[0] || [0, 0, 0];
        const L = window.__lazyGL, S = window.__shaders;
        return { open: T.open, pck: f('index.pck'), wasmFile: f('index.wasm'), wasmReady: w[2], firstGL: T.firstGL, firstProg: T.firstProg, lastProg: T.lastProg, shaders: T.gl, programs: T.n, frozen: T.gaps.filter((g) => g[0] < T.open).reduce((a, g) => a + g[1], 0), extra: L ? `asked ${L.n} drawn ${L.made} wait ${Math.round(L.ms)}ms ahead ${S.hits}/${S.listed}` : '' }; });
      all[visit].push(r);
      console.log(which, run, visit, Object.entries(r).map(([k, v]) => typeof v === 'number' ? k + ' ' + (k === 'programs' ? v : (v / 1000).toFixed(2)) : v).join('  '));
      if (use && visit === 'first') {
        const longest = async (name, act, wait = 3500) => { const t = await g.evaluate(() => performance.now()); await act(); await p.waitForTimeout(wait); const w = await g.evaluate((t) => window.__t.gaps.filter((x) => x[0] + x[1] > t).map((x) => Math.round(x[1])), t); console.log('   ', name.padEnd(14), 'longest frame', Math.max(0, ...w), 'ms; over 40 ms:', w.length); if (shots) { fs.mkdirSync(shots, { recursive: true }); await p.screenshot({ path: path.join(shots, which + '_' + name.replace(/ /g, '_') + '.png') }); } };
        const touch = (type, x, y) => g.evaluate(([type, x, y]) => { const k = document.querySelector('canvas'), m = { identifier: -1829374, target: k, clientX: x, clientY: y, pageX: x, pageY: y, screenX: x, screenY: y }; let ev;
          try { const q = new Touch(m), l = type === 'touchend' ? [] : [q]; ev = new TouchEvent(type, { bubbles: true, cancelable: true, touches: l, targetTouches: l, changedTouches: [q] }); } catch (e) { ev = new Event(type, { bubbles: true, cancelable: true }); Object.defineProperty(ev, 'changedTouches', { value: [m] }); } k.dispatchEvent(ev); }, [type, x, y]);
        const tap = async (x, y) => { await touch('touchstart', x, y); await p.waitForTimeout(60); await touch('touchend', x, y); };
        await longest('at rest', async () => {}, 2500);
        await longest('first turn', async () => { await touch('touchstart', 330, 500); for (let i = 1; i < 30; i++) { await touch('touchmove', 330 - i * 9, 500); await p.waitForTimeout(16); } await touch('touchend', 60, 500); }, 2500);
        await longest('turn back', async () => { await touch('touchstart', 60, 500); for (let i = 1; i < 30; i++) { await touch('touchmove', 60 + i * 9, 500); await p.waitForTimeout(16); } await p.waitForTimeout(300); await touch('touchend', 330, 500); }, 2500);
        for (const n of ['mood 1', 'mood 2', 'mood 3']) await longest(n, () => tap(52, 790), 4500);
        for (const [n, x, y] of JSON.parse(fs.readFileSync(path.join(__dirname, 'load_time_taps.json'), 'utf8'))) await longest(n, () => tap(x, y), 4000);
      }
      if (programs && visit === 'first') fs.writeFileSync(programs, JSON.stringify(await g.evaluate(() => ({ progs: window.__t.progs.map((e) => ({ s: e.s, ms: e.ms, at: e.at, drawn: e.drawn, first: e.first })), shaders: window.__shaders && { T: window.__shaders.T, used: window.__shaders.used, grows: window.__grows } }))));
      clearTimeout(kill); await c.close();
    }
  }
  for (const v of ['first', 'second']) { const a = all[v].map((x) => x.open / 1000); console.log(`== ${which} ${v} visit: bar open ${med(a).toFixed(1)} s (${Math.min(...a).toFixed(1)} to ${Math.max(...a).toFixed(1)}), waiting on shaders ${(med(all[v].map((x) => x.shaders)) / 1000).toFixed(1)} s, frozen ${(med(all[v].map((x) => x.frozen)) / 1000).toFixed(1)} s`); }
  process.exit(0);
});
