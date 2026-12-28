// The three moods' music with their quiet ambience, each a loop of about 77 s: sounds/sunset.ogg, storm.ogg, deep.ogg.
//   node tools/make_music.js [sunset|storm|deep]
// All written for this bar (no borrowed tunes). Rendered offline with the user's audio workshop (Csound and the CC0 sample
// packs VCSL and VSCO 2 CE, see C:\Projects\AudioWorkshop\README.md); nothing plays aloud. Prints levels, the loop's join,
// and every sung note that rubs a semitone against its chord.
const W = 'C:/Projects/AudioWorkshop/scripts/', path = require('path'), fs = require('fs');
const { Score, inst, render, hz, midi, OUT } = require(W + 'lib'), T = require(W + 'theme');
const V = 'VCSL/', O = 'VSCO-2-CE/', ST = V + 'Idiophones/Struck Idiophones/', ME = V + 'Membranophones/Struck Membranophones/';
const only = process.argv[2];

const ORC = T.ORC + `
instr 6 ; surf or rain: p4 amp p5 low cut p6 high cut p7 rise share p8 pan
 ae linseg 0, p3*p7, 1, p3*(1-p7), 0
 ae = sin(ae*1.5707963)
 an pinker
 am pinker
 aL butterhp an, p5
 aR butterhp am, p5
 aL butterlp aL, p6*(.35+.65*k(ae))
 aR butterlp aR, p6*(.35+.65*k(ae))
 gaDL += aL*ae*p4*(1-p8)*2
 gaDR += aR*ae*p4*p8*2
endin
instr 7 ; a drop on the glass or a bubble: p4 hz p5 amp p6 pan p7 how far the note bends (1 = not)
 ae expon 1, p3, .001
 kf expon p4, p3, p4*p7
 as oscili p5, kf
 af linseg 0, .002, 1, p3-.002, 1
 as = as*ae*af
 gaDL += as*(1-p6)
 gaDR += as*p6
 gaL += as*.4
 gaR += as*.4
endin
instr 8 ; far thunder: p4 amp
 ae linseg 0, p3*.12, 1, p3*.88, 0
 k1 rspline .3, 1, .7, 2.5
 an pinker
 am pinker
 aL butterlp an, 110+90*ae
 aR butterlp am, 110+90*ae
 gaDL += aL*ae*ae*k1*p4
 gaDR += aR*ae*ae*k1*p4
 gaL += aL*ae*ae*p4*.3
 gaR += aR*ae*ae*p4*.3
endin
`;
const warn = [];
// melody notes against the chord under them: only a semitone rub held a beat or more is worth a look
const check = (name, bar, chord, notes) => notes.forEach(([b, d, m]) => { if (d >= 1) for (const c of chord) { const x = Math.abs(m - c) % 12; if (x === 1 || x === 11) if (!chord.some(q => q % 12 === m % 12)) warn.push(`${name} bar ${bar + 1}: ${m} rubs on ${c}`); } });
const pluck = (s, ins, m, t, o) => { const c = ins.near(m); s.hit(c, t, { rate: 2 ** ((m - c.m) / 12), rel: .3, ...o }); };
const pad = (s, ins, t, d, ns, amp, o = {}) => ns.forEach((m, i) => s.note(ins, m, t, d + .5, { amp, atk: 1.2, rel: 1.4, rev: .5, lp: 2600, pan: .3 + .4 * i / Math.max(1, ns.length - 1), ...o }));
// (everything 0.15 s late, so the loop's join falls in the quiet before a downbeat)
const out = (name, s, o) => { s.ev.forEach(e => e[1] += .15); render('tiki_' + name, s, { loop: true, ...o }); if (!process.env.NOTUNE) fs.copyFileSync(OUT + '/tiki_' + name + '.ogg', path.resolve(__dirname, '../sounds', name + '.ogg')); };

const harp = inst(O + 'Strings/Harp', /_m[fp]/, 'pluck'), mar = inst(ST + 'Marimba', /soft|med/, 'pluck'), chime = inst(ST + 'Hand Chimes', /./, 'pluck');
const vla = inst(O + 'Strings/Viola Section/susvib', /v1/), vc = inst(O + 'Strings/Cello Section/susvib', /v1/), cb = inst(O + 'Strings/Solo Contrabass/SusVib', /v1/);

// ---- sunset: a slow beguine in F, 75 beats a minute (the parrot bobs once in two beats). 24 bars: tune, answer, tune
if (!only || only === 'sunset') {
  const R = T.rng(41), B = .8, BAR = 4 * B, s = new Score({ seed: 5, orc: ORC, room: .82, damp: 6500, wet: .5 }), flute = inst(O + 'Woodwinds/Flute/expvib', /./);
  const C = { F: [53, 57, 60, 64, 67], Dm: [50, 57, 60, 64, 65], Gm: [55, 58, 62, 65, 69], C13: [48, 58, 62, 64, 69], Eb: [51, 55, 58, 62, 69], Csus: [48, 58, 60, 65, 67], Bb: [46, 57, 60, 62, 65], Bbm: [46, 55, 58, 61, 65], Am: [45, 55, 60, 64, 67], D7: [50, 54, 57, 60, 63], C9: [48, 58, 62, 64, 67], Gb: [54, 58, 60, 61, 65] };
  const A = ['F', 'Dm', 'Gm', 'C13', 'F', 'Eb', 'Gm', 'Csus'], M = ['Bb', 'Bbm', 'Am', 'D7', 'Gm', 'C9', 'F', 'Gb'], seq = [...A, ...M, ...A];
  const tA = [[[.5, .5, 72], [1, 1.5, 76], [2.5, .5, 74], [3, 1, 72]], [[0, 2.5, 69], [3, .5, 72], [3.5, .5, 74]], [[0, 1.5, 77], [1.5, .5, 74], [2, 1.5, 70], [3.5, .5, 69]], [[0, 3, 67], [3.5, .5, 69]],
    [[0, 1, 72], [1, .5, 69], [1.5, 1.5, 79], [3, 1, 76]], [[0, 2, 74], [2, 1, 70], [3, 1, 69]], [[0, 1.5, 70], [1.5, .5, 72], [2, 2, 74]], [[0, 3, 72]]];
  const tB = [[[0, 1, 74], [1, .5, 77], [1.5, 2.5, 81]], [[0, 1, 79], [1, .5, 77], [1.5, 2.5, 73]], [[0, 1, 72], [1, .5, 76], [1.5, 2.5, 79]], [[0, 1, 78], [1, .5, 75], [1.5, 2.5, 72]],
    [[0, 1, 70], [1, .5, 74], [1.5, 2, 77], [3.5, .5, 76]], [[0, 1, 76], [1, .5, 74], [1.5, 2.5, 70]], [[0, 3, 69]], [[0, 1, 70], [1, 1, 73], [2, 2, 72]]];
  const tune = [...tA, ...tB, ...tA];
  seq.forEach((n, b) => { const t = b * BAR, c = C[n], part = b >> 3; check('sunset', b, c, tune[b]);
    (process.env.NOTUNE ? [] : tune[b]).forEach(([q, d, m]) => { const at = t + q * B + .01 * R();
      if (part === 1) { for (let k = 0; k * .2 < d * B - .05; k++) pluck(s, mar, m, at + k * .2 + .012 * R(), { amp: (k ? .11 : .2) * (.8 + .2 * R()), pan: .42, rev: .4, lp: 6000 }); s.note(vla, m - 12, at, d * B, { amp: .05, atk: .2, rel: .5, rev: .5, lp: 3000 }); }
      else { s.note(flute, m, at, d * B * .96, { amp: part ? .15 : .19, atk: .09, rel: .3, rev: .55, lp: 5200, pan: .45 }); if (part === 2) pluck(s, chime, m, at, { amp: .12, pan: .62, rev: .7, rel: .8, lp: 5000 }); } });
    if (part !== 1) [[2.5, 3], [3, 4], [3.5, 2]].forEach(([q, k]) => pluck(s, mar, c[k], t + q * B, { amp: .13, pan: .66, rev: .4, lp: 5000 })); // marimba answers under the long notes
    [0, 1, 2, 3, 4, 3, 2, 1].forEach((k, i) => { if (i) pluck(s, harp, c[k] + (k ? 0 : 12), t + i * B / 2 + .012 * R(), { amp: .085 + (i % 2 ? 0 : .02), pan: .3, rev: .45, lp: 4200 }); });
    const lo = c[0] > 47 ? c[0] - 12 : c[0], five = lo + 7; [[0, lo, .3, 1.3], [1.5, five, .2, .5], [2, lo, .24, .9], [3, five, .2, .8]].forEach(([q, m, a, d]) => { pluck(s, harp, m, t + q * B, { amp: a * 1.1, lp: 1300, rev: .1, dur: d * B + .5, rel: .3 }); s.note(cb, m, t + q * B, d * B * .7, { amp: a * .5, atk: .03, rel: .2, rev: .05, lp: 700 }); });
    pad(s, vla, t, BAR, c.slice(1, 4), .038);
    const h = (f, q, a, p) => s.hit(ME + f, t + q * B + .008 * R(), { amp: a * (.85 + .3 * R()), pan: p, rev: .25, lp: 7000 });
    h('Conga/Tumba_HitN_v2_rr1_Sum.wav', 0, .16, .55); h('Conga/Conga_HitN_v1_rr1_Sum.wav', 1.5, .1, .62); h('Conga/Conga_HitN_v2_rr1_Sum.wav', 3, .12, .62); h('Conga/Conga_HitN_v1_rr2_Sum.wav', 3.5, .1, .62);
    [0, .5, 1, 2, 2.5, 3].forEach((q, i) => h(`Bongos/Bongo${i % 3 === 1 ? 'H' : 'L'}_Hit1_v1_rr${1 + i % 2}_Mid.wav`, q, .06, .36));
    for (let i = 0; i < 8; i++) s.hit(ST + `Shaker, Small/Mid_ShakerLowFaster_${i % 2 ? 'Up' : 'Down'}_rr${1 + (b & 1)}.wav`, t + i * B / 2, { amp: (i % 4 === 2 ? .06 : .035) * (.85 + .3 * R()), pan: .72, rev: .15 });
  });
  [[0, 9], [8, 11], [18, 10], [27, 11], [37, 9], [45, 11], [55, 10], [64, 11], [72, 9]].forEach(([t, d], i) => s.raw(6, t, d, .03, 250, 2600, .35, .35 + .3 * (i % 2))); // small waves on the sand
  out('sunset', s, { len: 24 * BAR, tail: 6, lufs: -21, q: 1 });
}

// ---- storm: D minor, 60 beats a minute. 20 bars: cello, recorder, a quiet end that leans back to the start
if (!only || only === 'storm') {
  const R = T.rng(97), s = new Score({ seed: 9, orc: ORC, room: .9, damp: 4200, wet: .55 }), BAR = 4, rec = inst(V + 'Aerophones/Edge-blown Aerophones/Baroque Tenor Recorder/SusVib', /./);
  const C = { Dm: [50, 57, 62, 64, 65], Bb: [46, 53, 57, 62, 65], As: [45, 52, 55, 62, 64], A7: [45, 52, 55, 58, 61], Gm: [43, 50, 58, 62, 65], DF: [41, 50, 57, 62, 65], Em: [40, 50, 55, 58, 64], C6: [48, 52, 55, 57, 62], Am: [45, 52, 55, 60, 64], G6: [43, 50, 58, 62, 64] };
  const seq = ['Dm', 'Dm', 'Bb', 'As', 'Gm', 'DF', 'Em', 'A7', 'Bb', 'C6', 'Am', 'Dm', 'Gm', 'Bb', 'Em', 'A7', 'Dm', 'G6', 'Dm', 'As'];
  const tune = [[[0, 3, 62], [3, 1, 64]], [[0, 3, 65], [3, 1, 64]], [[0, 2, 62], [2, 2, 57]], [[0, 4, 62]], [[0, 3, 58], [3, 1, 62]], [[0, 2, 65], [2, 2, 69]], [[0, 2, 67], [2, 2, 64]], [[0, 4, 61]],
    [[0, 1, 77], [1, 3, 74]], [[0, 1, 76], [1, 3, 72]], [[0, 1, 72], [1, 3, 67]], [[0, 2, 69], [2, 2, 76]], [[0, 1, 74], [1, 3, 70]], [[0, 2, 74], [2, 2, 77]], [[0, 3, 76], [3, 1, 74]], [[0, 4, 73]],
    [[0, 4, 57]], [[0, 4, 58]], [[0, 4, 57]], [[0, 4, 57]]];
  seq.forEach((n, b) => { const t = b * BAR, c = C[n], part = b < 8 ? 0 : b < 16 ? 1 : 2; check('storm', b, c, tune[b]);
    (process.env.NOTUNE ? [] : tune[b]).forEach(([q, d, m]) => part === 1 ? s.note(rec, m, t + q, d * .97, { amp: .2, atk: .14, rel: .4, rev: .7, lp: 4200, pan: .55, vib: .002 }) : s.note(vc, m, t + q, d * .98, { amp: part ? .1 : .19, atk: .22, rel: .6, rev: .5, lp: 3000, pan: .42 }));
    [0, 1, 2, 1, 3, 1, 2, 1].forEach((k, i) => { if (part < 2 || i % 2 === 0) pluck(s, mar, c[k], t + i * .5 + .015 * R(), { amp: (i % 4 ? .12 : .19) * (.85 + .3 * R()), pan: .62, rev: .35, lp: 2600 }); });
    [[1.5, 4], [2.5, 3], [3.5, 2]].forEach(([q, k]) => { if ((b + (q > 2 ? 1 : 0)) % 2) pluck(s, harp, c[k] + 12, t + q, { amp: .11, pan: .3, rev: .8, rel: .8, lp: 3000 }); });
    const lo = c[0] > 45 ? c[0] - 12 : c[0]; s.note(cb, lo, t, 3.4, { amp: .17, atk: .4, rel: .8, rev: .2, lp: 900 });
    pad(s, vla, t, BAR, c.slice(2), .045, { lp: 1900 });
    s.hit(ME + 'Frame Drum/HDrumL_Hit_v2_rr1_Sum.wav', t, { amp: .24, rate: .8, rev: .4, lp: 1400 }); s.hit(ME + 'Frame Drum/HDrumL_Hit_v2_rr2_Sum.wav', t + 2.5, { amp: .13, rate: .8, rev: .4, lp: 1200 });
    if (b % 4 === 3) s.hit(ST + 'Slit Drum/LogDrumLo_MedM_v1_rr1_Sum.wav', t + 3.5, { amp: .12, rev: .7, pan: .7, lp: 2500 });
  });
  for (let t = 0; t < 80; t += 8) { s.raw(6, t, 16, .022, 900, 6500, .5, .5); s.raw(3, t, 15, .03 + .015 * R(), 380 + 240 * R()); } // rain and wind
  for (let i = 0; i < 420; i++) s.raw(7, 80 * R(), .03 + .05 * R(), 900 + 2600 * R(), .004 + .009 * R(), R(), .7 + .2 * R()); // drops on the glass
  [[6, 8, .5], [33, 9, .35], [58, 8, .5]].forEach(([t, d, a]) => s.raw(8, t, d, a)); // three far rolls
  out('storm', s, { len: 80, tail: 9, lufs: -21, q: 1 });
}

// ---- deep: three in a bar, 67 beats a minute, raised fourths, everything ringing. 14 chords of two bars
if (!only || only === 'deep') {
  const R = T.rng(63), B = .9, L = 6 * B, s = new Score({ seed: 3, orc: ORC, room: .94, damp: 5000, wet: .75 }), glass = inst(V + 'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow', /./);
  const C = { D: [50, 57, 61, 64, 66], Fm: [54, 57, 61, 64, 69], G: [43, 54, 57, 59, 62], Em: [52, 55, 59, 62, 66], Bb: [46, 57, 60, 62, 65], C: [48, 55, 59, 62, 64], Bm: [47, 54, 57, 61, 62], As: [45, 55, 59, 62, 64] };
  const seq = ['D', 'Fm', 'G', 'Em', 'Bb', 'C', 'D', 'Bm', 'G', 'Fm', 'Em', 'Bb', 'C', 'As'];
  const tune = [[[0, 3, 81], [3, 2, 78], [5, 1, 76]], [[0, 4, 73], [4, 2, 76]], [[0, 3, 74], [3, 3, 71]], [[0, 5, 78]], [[0, 3, 77], [3, 2, 74], [5, 1, 72]], [[0, 4, 76], [4, 2, 79]], [[0, 5, 78]], [[0, 3, 74], [3, 3, 73]],
    [[0, 3, 71], [3, 3, 74]], [[0, 5, 69]], [[0, 2, 67], [2, 2, 71], [4, 2, 74]], [[0, 3, 72], [3, 3, 74]], [[0, 5, 71]], [[0, 3, 71], [3, 3, 69]]];
  seq.forEach((n, b) => { const t = b * L, c = C[n]; check('deep', b, c, tune[b]);
    (process.env.NOTUNE ? [] : tune[b]).forEach(([q, d, m]) => { pluck(s, chime, m, t + q * B, { amp: .3, pan: .5, rev: .8, rel: 1.5, lp: 5000 }); pluck(s, harp, m, t + q * B + .02, { amp: .12, pan: .45, rev: .8, rel: 1, lp: 3500 }); s.raw(5, t + q * B, d * B, hz(m - 12), .04, .5); });
    [0, 1, 2, 3, 4, 3, 1, 2, 3, 4, 3, 2].forEach((k, i) => pluck(s, harp, c[k] + (i > 5 && k ? 12 : 0), t + i * B / 2 + .02 * R(), { amp: (i % 6 ? .1 : .17) * (.85 + .3 * R()), pan: .25 + .04 * i, rev: .6, rel: .8, lp: 3000 }));
    c.slice(1, 4).forEach((m, i) => s.raw(5, t - .4, L + 1.6, hz(m), .05, .2 + .3 * i)); s.note(glass, c[3] + 12, t, L, { amp: .03, atk: 2, rel: 2.5, rev: .8, pan: b % 2 ? .3 : .7 });
    const lo = c[0] > 47 ? c[0] - 12 : c[0]; s.raw(2, t - .5, L + 1.5, hz(lo), .07, 240); s.note(vc, lo + 12, t, L, { amp: .06, atk: 1.6, rel: 2, rev: .4, lp: 900 });
  });
  const len = 14 * L; for (let t = 0; t < len; t += 9.45) s.raw(3, t, 18, .06, 150);
  for (let i = 0; i < 16; i++) { const t = len * (i + .6 * R()) / 16, p = .2 + .6 * R(), n = 3 + Math.floor(5 * R()); for (let k = 0; k < n; k++) s.raw(7, t + k * (.07 + .08 * R()), .1 + .08 * R(), 380 + 500 * R(), .008 + .01 * R(), p, 1.5 + .7 * R()); } // bubbles going by
  out('deep', s, { len, tail: 9, lufs: -21, q: 1 });
}
console.log(warn.length ? warn.join('\n') : 'no held note rubs its chord');
