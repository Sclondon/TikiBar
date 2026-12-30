// Records tools/web_shaders.json, the drawing programs the page makes while the game downloads (tools/patch_web_gl.js). Do it again
// whenever a shader, or the kind of a material or light, changes: an old list only makes the first load slower again.
//   sh tools/export_web.sh <folder>
//   node tests/load_time.cjs <folder> chrome 1 use programs=<file.json>     (works every mood, a drink and the recipe screen)
//   node tools/record_shaders.js <file.json>                                 then export again
// In load_time's lines, `ahead 35/36` = found ready / on the list, and `drawn` = made late because they were not. One list fits every
// browser: the page gives the one part of a source that depends on the browser the same words (S.same in patch_web_gl.js).
const fs = require("fs"), path = require("path");
const j = JSON.parse(fs.readFileSync(process.argv[2], "utf8")).shaders, out = path.join(__dirname, "web_shaders.json");
const at = new Map(), bits = [], progs = [];
const id = (t) => { if (!at.has(t)) { at.set(t, bits.length); bits.push(t); } return at.get(t); };
for (const k of new Set(j.used)) progs.push(k.split("|").map((p) => p.split(",").map((i) => id(j.T[+i]))));
fs.writeFileSync(out, JSON.stringify({ bits, progs }));
console.log("recorded", progs.length, "programs in", out);
