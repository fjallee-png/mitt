// Checks the prototype page's stretch against real engine builds (node tools/prototype_check.js [out/prototype] [--json]).
// tools/prototype_page.py writes data/<preset>.json (the preset's engine build) and validation.json (engine builds of the
// same presets with changed inputs). For each validation case this applies the page's stretch to the preset and compares
// mass and ISO 7451 volume with the engine's. Exit code 1 if any case is off by more than LIMIT_PCT.
'use strict';
const fs = require('fs');
const path = require('path');
const core = require('./prototype_core.js');

const LIMIT_PCT = { mass: 2.5, struck: 2.0, heaped: 2.0 };
// cases over the limit for a reason the page cannot follow, as tools/regression.py's EXPLAINED (filler 8); the page shows
// the same reason as a note when such a change is made
const EXPLAINED = {
  'PL1600_S60 {"profile.floor_len":595.09,"profile.roof_h":93.2579}':
    'floor +200 and roof -100 on a PL: the engine redraws the sidoslit band and the sides along the new front edge, the preview shears them',
  'PL1200_S45 {"coupler.size":"S40","keps.enabled":true,"profile.scale":0.7,"width":1200}':
    'profile scale 0.8 -> 0.7 (the configurator\'s S40 planeringsskopa): the scaled cavity reads 1.5-2.4 % small',
};
const dir = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(path.dirname(__dirname), 'out', 'prototype');
const asJson = process.argv.includes('--json');
const val = JSON.parse(fs.readFileSync(path.join(dir, 'validation.json'), 'utf8'));
const hash = (p) => p.toLowerCase().replace(/_/g, '-');

function positions(d) {
  const n = d.parts.reduce((a, p) => a + p.ntri, 0), pos = new Float32Array(n * 9);
  let o = 0;
  for (const p of d.parts) {
    const b = Buffer.from(p.q, 'base64'), q = new Uint16Array(b.buffer, b.byteOffset, b.length / 2);
    const lo = p.lo || d.lo, sp = p.span || d.span;
    for (let i = 0; i < q.length; i += 3) for (let k = 0; k < 3; k++) pos[o * 9 + i + k] = lo[k] + q[i + k] / 65535 * sp[k];
    o += p.ntri;
  }
  return pos;
}

const cache = {};
const rows = [];
let worst = { mass: 0, struck: 0, heaped: 0 }, bad = 0;
for (const c of val) {
  if (c.error) { rows.push({ case: c.preset + ' ' + JSON.stringify(c.overrides), error: c.error }); continue; }
  const f = path.join(dir, 'data', hash(c.preset) + '.json');
  if (!fs.existsSync(f)) continue;
  const d0 = cache[c.preset] || (cache[c.preset] = JSON.parse(fs.readFileSync(f, 'utf8')));
  const job = JSON.parse(JSON.stringify(d0.spec));
  for (const [k, v] of Object.entries(c.overrides)) core.put(job, k, v);
  const cd = core.classData(d0, job);
  const d = cd.data, key = c.preset + '#' + (cd.cls || '');
  const pos = cache[key] || (cache[key] = positions(d));
  const r = core.evaluate(d, pos, job);
  const e = (a, b) => 100 * (a - b) / b;
  const err = { mass: e(r.mass, c.mass), struck: e(r.struck, c.struck), heaped: e(r.heaped, c.heaped) };
  for (const k of Object.keys(worst)) worst[k] = Math.max(worst[k], Math.abs(err[k]));
  const over = Object.keys(LIMIT_PCT).filter((k) => Math.abs(err[k]) > LIMIT_PCT[k]);
  const why = over.length ? EXPLAINED[c.preset + ' ' + JSON.stringify(c.overrides)] : null;
  if (over.length && !why) bad++;
  rows.push({ case: c.preset + ' ' + JSON.stringify(c.overrides), engine: [c.mass, c.struck, c.heaped], page: [r.mass, r.struck, r.heaped].map((x) => +x.toFixed(1)),
              err: Object.fromEntries(Object.entries(err).map(([k, v]) => [k, +v.toFixed(2)])), over, explained: why || undefined });
}
if (!asJson) {
  for (const r of rows) {
    if (r.error) { console.log('%s\n   engine refused: %s', r.case, r.error); continue; }
    console.log('%s\n   engine %s kg, %s / %s l   page %s kg, %s / %s l   error mass %s %%, struck %s %%, heaped %s %%%s', r.case,
      r.engine[0], r.engine[1], r.engine[2], r.page[0], r.page[1], r.page[2], r.err.mass, r.err.struck, r.err.heaped,
      r.over.length ? '   OVER ' + r.over.join(',') + (r.explained ? ' (explained: ' + r.explained + ')' : '') : '');
  }
}
const summary = { cases: rows.filter((r) => !r.error).length, refused: rows.filter((r) => r.error).length, over_limit: bad,
                  explained: rows.filter((r) => r.explained).length,
                  max_err_pct: Object.fromEntries(Object.entries(worst).map(([k, v]) => [k, +v.toFixed(2)])), limit_pct: LIMIT_PCT,
                  rows };
console.log(JSON.stringify(asJson ? summary : { cases: summary.cases, over_limit: bad, explained: summary.explained, max_err_pct: summary.max_err_pct }));
process.exit(bad ? 1 : 0);
