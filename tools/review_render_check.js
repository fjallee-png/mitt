// Checks the review page's software renderer without a browser (node tools/review_render_check.js [data.json] [out.png]).
// It takes the drawing core (BucketGenSoft: tri, line) out of tools/review_page.html, then:
//   1. depth test: a near and a far square drawn far-last must show the near one (the painter's sort failed this);
//   2. renders a bucket from out/review_page/data/*.json the way the page does (iso view, flat shading, sharp edges) to a
//      PNG for a look.
// Exit code 1 if the depth test fails.
'use strict';
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const ROOT = path.dirname(__dirname);
const html = fs.readFileSync(path.join(ROOT, 'tools', 'review_page.html'), 'utf8');
const a = html.indexOf('const SW = window.BucketGenSoft = {');
const b = html.indexOf('\n};\n', a);
if (a < 0 || b < 0) { console.error('drawing core not found in review_page.html'); process.exit(1); }
const window = {};
// eslint-disable-next-line no-eval
const SW = eval('(function(window){' + html.slice(a, b + 3) + 'return SW;})')(window);

function png(file, w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; Buffer.from(rgba.buffer, y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1); }
  const crcT = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crcT[n] = c >>> 0; }
  const crc = (buf) => { let c = 0xffffffff; for (const x of buf) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  const chunk = (t, d) => { const len = Buffer.alloc(4); len.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]);
    const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
}

// 1. depth test, order-independent
{
  const w = 40, h = 40, px = new Uint8ClampedArray(w * h * 4), dep = new Float32Array(w * h).fill(-Infinity);
  const quad = (z, R, G, B) => {
    SW.tri(px, dep, w, h, 5, 5, z, 35, 5, z, 35, 35, z, 0, 0, 0, R, G, B, 1, false);
    SW.tri(px, dep, w, h, 5, 5, z, 35, 35, z, 5, 35, z, 0, 0, 0, R, G, B, 1, false);
  };
  quad(10, 255, 0, 0);          // near, red, drawn first
  quad(-10, 0, 0, 255);         // far, blue, drawn last
  const o = 4 * (20 * w + 20);
  const ok = px[o] === 255 && px[o + 2] === 0 && px[o + 3] === 255;
  console.log('depth test (near drawn first, far last):', ok ? 'OK, the near face shows' : 'FAILED');
  if (!ok) process.exit(1);
}

// 2. a bucket, as the page draws it
const dataFile = process.argv[2] || path.join(ROOT, 'out', 'review_page', 'data', 'tand5t-s40.json');
const outFile = process.argv[3] || path.join(ROOT, 'out', 'review_page', 'soft_render.png');
if (!fs.existsSync(dataFile)) { console.log('no data file (run tools/review_page.py first): render skipped'); process.exit(0); }
const d = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const W = 900, H = 675;
const hexf = (c) => { const n = parseInt(String(c).slice(1), 16); return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; };
let nT = 0; for (const p of d.parts) nT += p.ntri;
const pos = new Float32Array(nT * 9), nrm = new Float32Array(nT * 3), col = [], edges = [];
let o = 0;
for (const p of d.parts) {
  const q = new Uint16Array(Uint8Array.from(Buffer.from(p.q, 'base64')).buffer);
  for (let i = 0; i < q.length; i += 3) for (let k = 0; k < 3; k++) pos[o * 9 + i + k] = d.lo[k] + q[i + k] / 65535 * d.span[k];
  const fn = [];
  for (let t = o; t < o + p.ntri; t++) {
    const A = 9 * t, ux = pos[A + 3] - pos[A], uy = pos[A + 4] - pos[A + 1], uz = pos[A + 5] - pos[A + 2];
    const vx = pos[A + 6] - pos[A], vy = pos[A + 7] - pos[A + 1], vz = pos[A + 8] - pos[A + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1;
    nrm[3 * t] = nx / l; nrm[3 * t + 1] = ny / l; nrm[3 * t + 2] = nz / l; fn.push([nx / l, ny / l, nz / l]); col.push(hexf(p.color));
  }
  const key = (i) => Math.round(pos[3 * i] * 20) + ',' + Math.round(pos[3 * i + 1] * 20) + ',' + Math.round(pos[3 * i + 2] * 20);
  const seen = new Map();
  for (let t = o; t < o + p.ntri; t++) for (let e = 0; e < 3; e++) {
    const ia = 3 * t + e, ib = 3 * t + (e + 1) % 3, ka = key(ia), kb = key(ib), k = ka < kb ? ka + '|' + kb : kb + '|' + ka;
    const prev = seen.get(k);
    if (prev === undefined) { seen.set(k, [t, ia, ib]); continue; }
    if (prev === null) continue;
    const n1 = fn[t - o], n2 = fn[prev[0] - o];
    if (Math.abs(n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]) < 0.906) edges.push([ia, ib]);
    seen.set(k, null);
  }
  for (const v of seen.values()) if (v) edges.push([v[1], v[2]]);
  o += p.ntri;
}
let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
for (let i = 0; i < pos.length; i += 3) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], pos[i + k]); mx[k] = Math.max(mx[k], pos[i + k]); }
const c = [0, 1, 2].map((k) => (mn[k] + mx[k]) / 2), diag = Math.hypot(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]);
const az = 35 * Math.PI / 180, el = 28 * Math.PI / 180;
const v = [Math.cos(el) * Math.sin(az), -Math.cos(el) * Math.cos(az), Math.sin(el)], r = [Math.cos(az), Math.sin(az), 0];
const u = [v[1] * r[2] - v[2] * r[1], v[2] * r[0] - v[0] * r[2], v[0] * r[1] - v[1] * r[0]];
const L = [0, 1, 2].map((k) => 0.35 * r[k] + 0.55 * u[k] + 0.76 * v[k]);
const S = 0.86 * Math.min(W, H) / diag;
const P = (i) => { const q = [pos[3 * i] - c[0], pos[3 * i + 1] - c[1], pos[3 * i + 2] - c[2]];
  return [W / 2 + (q[0] * r[0] + q[1] * r[1] + q[2] * r[2]) * S, H / 2 - (q[0] * u[0] + q[1] * u[1] + q[2] * u[2]) * S, q[0] * v[0] + q[1] * v[1] + q[2] * v[2], pos[3 * i]]; };
const px = new Uint8ClampedArray(W * H * 4), dep = new Float32Array(W * H).fill(-Infinity);
for (let i = 0; i < W * H; i++) { px[4 * i] = 236; px[4 * i + 1] = 239; px[4 * i + 2] = 242; px[4 * i + 3] = 255; }
const t0 = Date.now();
for (let t = 0; t < nT; t++) {
  const A = P(3 * t), B = P(3 * t + 1), C = P(3 * t + 2);
  const f = 0.40 + 0.60 * Math.abs(nrm[3 * t] * L[0] + nrm[3 * t + 1] * L[1] + nrm[3 * t + 2] * L[2]);
  SW.tri(px, dep, W, H, A[0], A[1], A[2], B[0], B[1], B[2], C[0], C[1], C[2], A[3], B[3], C[3], 255 * f * col[t][0], 255 * f * col[t][1], 255 * f * col[t][2], 1, false);
}
const tol = 2.5 / S + 0.002 * diag;
for (const [ia, ib] of edges) { const A = P(ia), B = P(ib); SW.line(px, dep, W, H, A[0], A[1], A[2], B[0], B[1], B[2], A[3], B[3], 39, 48, 58, tol, false); }
png(outFile, W, H, px);
console.log('rendered %s: %d triangles, %d sharp edges, %d ms -> %s', path.basename(dataFile), nT, edges.length, Date.now() - t0, outFile);
