// BucketGen prototype core: stretch an engine build the way the engine's rules stretch a bucket, and recompute the figures
// and the size-dependent checks. Shared by the page (inlined by tools/prototype_page.py) and tools/prototype_check.js.
//
// Inputs that are previewed (each maps to one stretch; everything else is carried to the job file for the engine):
//   width (any width definition)    sides, sidoslit, sidoskär move out by dW/2; ears stay (coupler); the outer S60/S70 stag
//                                   moves dW/4 (midway); plates across the width stretch outside the ear zone; teeth
//                                   spread with the outermost on the sidoslit (Filip rounds 12, 19, 25)
//   profile.floor_len               the cutter moves forward along the floor; the back, arc, roof and coupler stay; the
//                                   side's front edge shears from the floor (full) to the roof front (none) (round 12)
//   profile.roof_h (PL), profile.back_len (VA)   everything above the arc's back tangent moves up the back
//   profile.scale (PL)              the side view scales about the svep back at the arc's height; ears ride on the roof
//   thickness.*, roof.stiffener.t, keps.t, coupler.ear_t   mass (and bend force) per part; the shapes are not redrawn
(function (root) {
'use strict';
const BEND_PRESS_T = 242, DIE_L = 3000, ROLL_W = 2000, PLATE = [2000, 4000], MARGIN = 10;
const DENS = 7.85e-6;                                                           // kg/mm3 (bucketgen.model.DENSITY)

const THICK = {
  pl: { 'thickness.svep': ['01'], 'thickness.tak': ['02'], 'thickness.sida': ['03', '04'], 'thickness.takf': ['05'],
        'thickness.slit': ['06'], 'thickness.skar': ['07'], 'coupler.ear_t': ['08'], 'keps.t': ['09'] },
  va: { 'thickness.svep': ['01'], 'thickness.tak': ['02'], 'thickness.sida': ['03'], 'thickness.sidoslit': ['06'],
        'thickness.sidoskar': ['12'], 'thickness.skar': ['07'], 'thickness.slitlist': ['13'], 'roof.stiffener.t': ['05'],
        'coupler.ear_t': ['08'] },
};
const LIVE = {
  pl: ['width', 'width_def', 'profile.floor_len', 'profile.roof_h', 'profile.scale', 'profile.radius', 'coupler.size', 'keps.enabled', 'tag', 'rev', 'sizing.target_l',
       'sizing.basis', 'sizing.vary', 'materials.*', 'welds.mode', 'checks.clash_max_cm3', 'sweep.valsmall', 'sweep.roll_notches',
       'sweep.notch_step_deg'],
  va: ['width', 'profile.floor_len', 'profile.back_len', 'profile.Ri', 'coupler.size', 'tag', 'rev', 'sizing.target_l', 'sizing.basis', 'sizing.vary',
       'materials.*', 'welds.mode', 'checks.clash_max_cm3', 'sweep.valsmall', 'sweep.roll_notches', 'sweep.notch_step_deg'],
};

function get(d, key) {
  let cur = d;
  for (const k of key.split('.')) {
    if (Array.isArray(cur) && /^\d+$/.test(k)) { cur = cur[+k]; continue; }
    if (cur == null || typeof cur !== 'object' || !(k in cur)) return undefined;
    cur = cur[k];
  }
  return cur;
}
function put(d, key, v) {
  const ks = key.split('.'); let cur = d;
  for (const k of ks.slice(0, -1)) {
    if (Array.isArray(cur) && /^\d+$/.test(k)) { if (+k >= cur.length) return; cur = cur[+k]; continue; }
    if (cur[k] == null || typeof cur[k] !== 'object') cur[k] = {};
    cur = cur[k];
  }
  const last = ks[ks.length - 1];
  if (Array.isArray(cur) && /^\d+$/.test(last)) { if (+last < cur.length) cur[+last] = v; return; }
  cur[last] = v;
}
const live = (fam, key) => (LIVE[fam] || []).some((k) => k === key || (k.endsWith('.*') && key.startsWith(k.slice(0, -1))))
  || Object.prototype.hasOwnProperty.call(THICK[fam] || {}, key);

// the stretch amounts for a job against its preset
function deltas(data, job) {
  const fam = data.family, sp = data.spec, D = data.datums, notes = [];
  let dW = 0;
  const wdef = job.width_def || sp.width_def;
  if (job.width != null) {
    const ref = D.width_ref[wdef];
    if (ref == null) notes.push('Width definition ' + wdef + ' is not previewed; the width is read as ' + sp.width_def);
    dW = +job.width - (ref != null ? ref : +sp.width);
  }
  const num = (k) => { const a = get(job, k), b = get(sp, k); return (a == null || b == null) ? null : +a - +b; };
  let dFloor = 0, dRoof = 0, scale = 1, dR = 0;
  const rk_ = fam === 'pl' ? 'profile.radius' : 'profile.Ri';
  const dr_ = num(rk_);
  if (dr_ != null) dR = dr_;
  else if (get(job, rk_) != null && get(sp, rk_) == null) notes.push('This preset builds its profile from the shop template: ' + rk_ + ' is not previewed');
  const f = num('profile.floor_len');
  if (f != null) dFloor = f;
  else if (get(job, 'profile.floor_len') != null && get(sp, 'profile.floor_len') == null)
    notes.push('This preset builds its profile from the shop template: floor length is not previewed (the engine applies it)');
  const rk = fam === 'pl' ? 'profile.roof_h' : 'profile.back_len';
  const r = num(rk);
  if (r != null) dRoof = r;
  else if (get(job, rk) != null && get(sp, rk) == null) notes.push('This preset builds its profile from the shop template: ' + rk + ' is not previewed');
  if (fam === 'pl') {
    const s0 = +(get(sp, 'profile.scale') || 1), s1 = +(get(job, 'profile.scale') || 1);
    scale = s1 / s0;
  }
  const tk = {};
  for (const [k, dets] of Object.entries(THICK[fam] || {})) {
    const a = get(job, k), b = get(sp, k);
    if (a != null && b != null && Math.abs(+a - +b) > 1e-9) for (const d of dets) tk[d] = +a / +b;
  }
  return { dW, dFloor, dRoof, scale, dR, tk, notes };
}

// ------------------------------------------------------------------ the stretch of one point in the side view (Y, Z)
// roof: the point belongs to the roof or rides on it (roof, Det 5, ears, keps, stag); null = decide by position (the
// cavity's outline: on or above the roof underside line)
const ROOF_DETS = ['02', '05', '08', '09', '10'];
function yzMap(D, m) {
  const uf = D.uf, nf = D.nf, ub = D.ub, a0 = D.arc0, b0 = D.back0, O = D.scale_o;
  const rd = D.roof_dir, B = D.B;
  const nearRoof = (y, z) => {                                                  // within 15 mm of the roof underside, or above it
    if (!rd) return false;
    const nx = -rd[1], ny = rd[0], up = ny >= 0 ? 1 : -1;
    return up * ((y - B[0]) * nx + (z - B[1]) * ny) > -15;
  };
  const roofStays = D.floor_rule === 'shift' && D.roof_follows === 'back';
  // the radius: the floor and the front stay (the frame's origin is the cutter), the arc's centre rises dR along the
  // floor normal, the arc is offset radially (plates keep their thickness), and the back with everything above the arc's
  // end translates with the arc's end. The roof front rides with the back (PL, tandskopa: a roof of fixed length) or stays
  // on its own line, which moved with the back (VA500's roof to the face rule).
  const C0 = D.C;
  let dB = [0, 0];
  if (m.dR) {
    const Rb = Math.hypot(D.back0[0] - C0[0], D.back0[1] - C0[1]);
    const C1 = [C0[0] + m.dR * nf[0], C0[1] + m.dR * nf[1]];
    dB = [C1[0] + (D.back0[0] - C0[0]) * (Rb + m.dR) / Rb - D.back0[0], C1[1] + (D.back0[1] - C0[1]) * (Rb + m.dR) / Rb - D.back0[1]];
  }
  const roofFront = (D.floor_rule === 'shift' && D.roof_follows === 'front');
  const radius = (y, z, roof, innerArc) => {
    const s = (y - a0[0]) * uf[0] + (z - a0[1]) * uf[1];
    const q = (y - b0[0]) * ub[0] + (z - b0[1]) * ub[1];
    const isRoof = roof == null ? nearRoof(y, z) : roof;
    // filler 8: a VA sidoslit's inner arc is Rin about the svep centre + inner_c (families/va/profile.py): it rides with
    // the centre and keeps its radius, while the outer edge follows the svep out, so the band thickens by dR
    if (innerArc && s >= -0.5 && q <= 0.5) return [y + m.dR * nf[0], z + m.dR * nf[1]];
    if (isRoof) {
      if (!roofFront) return [y + dB[0], z + dB[1]];
      const lam = Math.min(1, Math.max(0, (y - B[0]) / ((b0[0] - B[0]) || 1)));       // 0 at the roof front, 1 at the back
      const k = D.roof_slope || 0;
      return [y + dB[0] * lam, z + dB[1] + k * dB[0] * (1 - lam)];
    }
    if (q > 0.5) return [y + dB[0], z + dB[1]];                                        // the back, above the arc
    if (s >= -0.5) {                                                                   // the arc: radial offset
      const r = Math.hypot(y - C0[0], z - C0[1]) || 1;
      const C1 = [C0[0] + m.dR * nf[0], C0[1] + m.dR * nf[1]];
      return [C1[0] + (y - C0[0]) * (r + m.dR) / r, C1[1] + (z - C0[1]) * (r + m.dR) / r];
    }
    // ahead of the arc: the front stays; its top (the side's upper front edge, under the roof) follows the roof front
    const h = (y - a0[0]) * nf[0] + (z - a0[1]) * nf[1];
    const h0 = D.floor_rule === 'shift' ? D.h_corner : (D.h_shear || 0);
    const u = Math.min(1, Math.max(0, (h - h0) / Math.max(1, D.h_top - h0)));
    if (!roofFront) return [y + dB[0] * u, z + dB[1] * u];
    return [y, z + u * (dB[1] + (D.roof_slope || 0) * dB[0])];
  };
  return function (y, z, roof, innerArc) {
    if (m.dR) { const q = radius(y, z, roof, innerArc); y = q[0]; z = q[1]; }
    if (m.dFloor) {
      const s = (y - a0[0]) * uf[0] + (z - a0[1]) * uf[1];
      const isRoof = roof == null ? nearRoof(y, z) : roof;
      if (s < -0.5 && !(roofStays && isRoof)) {
        const h = (y - a0[0]) * nf[0] + (z - a0[1]) * nf[1];
        const w = D.floor_rule === 'shift' ? 1 : Math.min(1, Math.max(0, 1 - h / (D.h_shear || D.h_top)));
        y -= m.dFloor * w * uf[0]; z -= m.dFloor * w * uf[1];
        if (D.floor_rule === 'shift' && D.roof_slope && !roofStays) {          // VA: the roof front rises along the roof line
          const u = Math.min(1, Math.max(0, (h - D.h_corner) / Math.max(1, D.h_top - D.h_corner)));
          y += m.dFloor * D.roof_slope * u * nf[0]; z += m.dFloor * D.roof_slope * u * nf[1];
        }
      }
    }
    if (m.dRoof) {
      const q = (y - b0[0]) * ub[0] + (z - b0[1]) * ub[1];
      if (q > 0.5) { y += m.dRoof * ub[0]; z += m.dRoof * ub[1]; }
    }
    if (m.scale !== 1) { y = O[0] + m.scale * (y - O[0]); z = O[1] + m.scale * (z - O[1]); }
    return [y, z];
  };
}

// ------------------------------------------------------------------ mesh
function tetVol(P, a, b) {                                                     // signed volume of triangles a..b (of 9 floats)
  let v = 0;
  for (let t = a; t < b; t++) {
    const i = 9 * t;
    const ax = P[i], ay = P[i + 1], az = P[i + 2], bx = P[i + 3], by = P[i + 4], bz = P[i + 5], cx = P[i + 6], cy = P[i + 7], cz = P[i + 8];
    v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx);
  }
  return v / 6;
}

// pos: Float32Array of every triangle (9 floats each) in part order; parts: [{name, role, ntri, ...}] as in data/<tag>.json.
// Returns the stretched copy and per part [lo, hi] boxes and volumes.
function stretch(data, pos, m) {
  const D = data.datums, map = yzMap(D, m), out = new Float32Array(pos.length);
  const xs = data.ear_x ? data.ear_x + 5 : 0;
  const [, pb, pc] = D.side_plane || [0, 0, 0];                               // the sides' plane: |x| = a + b y + c z
  const slide = (dy, dz) => pb * dy + pc * dz;                                // a point moved in the side view stays on its side
  let o = 0, xOut = 0;
  const cx = [], xmax = [];
  for (const p of data.parts) {                                               // part centres (X) and the outermost tooth
    let s = 0, n = 0, xm = 0;
    for (let i = 9 * o; i < 9 * (o + p.ntri); i += 3) { s += pos[i]; n++; xm = Math.max(xm, Math.abs(pos[i])); }
    cx.push(n ? s / n : 0);
    xmax.push(xm);
    if (p.role === 'tooth') xOut = Math.max(xOut, Math.abs(s / n));
    o += p.ntri;
  }
  const kT = xOut > 1 ? (xOut + m.dWe / 2) / xOut : 1;
  const info = [];
  o = 0;
  data.parts.forEach((p, k) => {
    const a = 9 * o, b = 9 * (o + p.ntri);
    // filler 8: a VA's Det 5 keeps its rule legs under the roof front, so it rides there as one body (it stretched with
    // the floor: VA500 at floor +100 put it 8 kg heavy)
    // and a wear rib is laid out whole by the engine, never stretched: it moves as one body (the floor's shear stretched
    // the ribs across the arc's start, PL1600 at floor 595: 27 kg)
    const rigid = p.role === 'ear' || p.role === 'mid' || p.role === 'tooth' || p.det === '13' ||
                  (p.det === '05' && D.floor_rule === 'shift');
    let dy = 0, dz = 0;
    if (rigid) {                                                               // ears ride on the roof, teeth on the cutter
      let ay = 0, az = 0, n = 0, zmin = Infinity;
      for (let i = a; i < b; i += 3) { ay += pos[i + 1]; az += pos[i + 2]; n++; if (pos[i + 2] < zmin) zmin = pos[i + 2]; }
      ay /= n; az /= n;
      const anchor = p.role === 'tooth' ? [ay, az] : [ay, zmin];
      const q = map(anchor[0], anchor[1], ROOF_DETS.includes(p.det)); dy = q[0] - anchor[0]; dz = q[1] - anchor[1];
    }
    const sx = Math.sign(cx[k]) || 1, isRoof = ROOF_DETS.includes(p.det);
    // a VA sidoslit under a radius change: within the arc's sector, its points inside the outer edge (3 mm in from the
    // farthest from the svep centre there) belong to the inner arc and its ends (the bottom tangent ahead of the arc is
    // farther from the centre than the arc, so the sector bounds the search)
    let rOut = 0;
    const vaSlit = p.det === '06' && data.family === 'va' && m.dR;
    const inSector = (y, z) => (y - D.arc0[0]) * D.uf[0] + (z - D.arc0[1]) * D.uf[1] >= -0.5 &&
                               (y - D.back0[0]) * D.ub[0] + (z - D.back0[1]) * D.ub[1] <= 0.5;
    if (vaSlit) for (let i = a; i < b; i += 3) {
      if (inSector(pos[i + 1], pos[i + 2])) rOut = Math.max(rOut, Math.hypot(pos[i + 1] - D.C[0], pos[i + 2] - D.C[1]));
    }
    for (let i = a; i < b; i += 3) {
      let x = pos[i], y = pos[i + 1], z = pos[i + 2];
      let vy = dy, vz = dz;
      if (!rigid) {
        const inner = vaSlit && inSector(y, z) && Math.hypot(y - D.C[0], z - D.C[1]) < rOut - 3;
        const q = map(y, z, isRoof, inner); vy = q[0] - y; vz = q[1] - z;
      }
      y += vy; z += vz;
      if (p.role === 'side') x += sx * (m.dWe / 2 + slide(vy, vz));
      else if (p.role === 'mid') x += sx * (m.dWe / 2 + slide(vy, vz)) / 2;
      else if (p.role === 'tooth') x += cx[k] * (kT - 1);
      else if (p.role === 'centre') {
        // the ear zone holds the roof's parts at the coupler; a bottom plate (svep, skär, ribs, bars) stretches from the
        // centre line (filler 8: a narrow profilskopa's 200 mm skär lay inside the zone and did not widen at all)
        // a part on the centre line (the gallerskopa's banana plate) keeps its thickness
        const lim = isRoof ? xs : (xmax[k] < 20 ? Infinity : 0);
        const ax = Math.abs(x), r = Math.min(1, Math.max(0, ax - lim));
        x += (Math.sign(x) || 1) * (m.dWe / 2 + slide(vy, vz)) * r;
      }
      out[i] = x; out[i + 1] = y; out[i + 2] = z;
    }
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], lo0 = lo.slice(), hi0 = hi.slice();
    for (let i = a; i < b; i += 3) for (let c = 0; c < 3; c++) {
      lo[c] = Math.min(lo[c], out[i + c]); hi[c] = Math.max(hi[c], out[i + c]);
      lo0[c] = Math.min(lo0[c], pos[i + c]); hi0[c] = Math.max(hi0[c], pos[i + c]);
    }
    info.push({ name: p.name, v0: tetVol(pos, o, o + p.ntri), v1: tetVol(out, o, o + p.ntri), lo, hi, lo0, hi0 });
    o += p.ntri;
  });
  return { pos: out, info, kT };
}

// the width is held where the engine measures it: a stretch that moves that point along the sloping sides moves the
// sides by the difference (PL: the cutter front, sides converging 10.5 deg towards the back; VA: the svep front)
function effectiveWidth(D, m) {
  const map = yzMap(D, m), r = D.wref || D.A, q = map(r[0], r[1], false);
  const [, pb, pc] = D.side_plane || [0, 0, 0];
  return m.dW - 2 * (pb * (q[0] - r[0]) + pc * (q[1] - r[1]));
}

// area and first moments of a polygon (y, z)
function polyMoments(P) {
  let a = 0, my = 0, mz = 0;
  for (let i = 0; i < P.length; i++) {
    const p = P[i], q = P[(i + 1) % P.length], c = p[0] * q[1] - q[0] * p[1];
    a += c; my += (p[0] + q[0]) * c; mz += (p[1] + q[1]) * c;
  }
  const sg = a < 0 ? -1 : 1;
  return { A: sg * a / 2, My: sg * my / 6, Mz: sg * mz / 6 };
}

function polyArea(P) {
  let a = 0;
  for (let i = 0; i < P.length; i++) { const p = P[i], q = P[(i + 1) % P.length]; a += p[0] * q[1] - q[0] * p[1]; }
  return Math.abs(a) / 2;
}
const heapF = (a, b) => { const lo = Math.min(a, b), hi = Math.max(a, b); return lo * lo * hi / 4 - lo * lo * lo / 12; };

// ------------------------------------------------------------------ everything for one job
function evaluate(data, pos, job) {
  const fam = data.family, m = deltas(data, job), D = data.datums, F = data.figures;
  m.dWe = effectiveWidth(D, m);
  const S = stretch(data, pos, m);
  const map = yzMap(D, m);
  // mass per part: the engine's mass x stretched/original volume x thickness ratio (scale: plates across the width keep t)
  const partMass = {};
  let mass = 0;
  data.parts.forEach((p, k) => {
    const I = S.info[k];
    let r = I.v0 > 0 ? I.v1 / I.v0 : 1;
    if (m.scale !== 1 && p.role === 'centre') r /= m.scale;
    r *= m.tk[p.det] || 1;
    partMass[p.name] = (p.mass != null ? +p.mass : p.vol * DENS) * r;
    mass += partMass[p.name];
  });
  // wear ribs: the engine fills a longer floor / radius with whole ribs at their pitch; the stretch only spaces the
  // existing ones out, so the page adds the expected number of ribs (an estimate within half a rib)
  if (data.family === 'pl' && (Math.abs(m.dFloor) > 150 || Math.abs(m.dRoof) > 75) && data.parts.some((p) => p.det === '06'))
    m.notes = m.notes.concat(['A large floor or roof change on a PL: the engine redraws the sidoslit band and the sides along the new ' +
                              'front edge, the preview shears them - the mass may read up to 3 % light (the engine build is exact)']);
  const ribs = data.parts.filter((p) => p.det === '13');
  if (ribs.length && D.rib_pitch) {
    const span = m.dFloor + m.dR * (D.arc_rad || Math.PI / 2);
    if (D.rib_end != null && D.rib_first != null && D.rib_w != null) {
      // filler 8: whole ribs by the engine's rule (from the first gap at the pitch, while a rib still ends within the
      // span to the radius' end); a rib added or taken away is the last one, on the radius: its mass
      const count = (end) => (end + 1e-6 >= D.rib_first + D.rib_w ? Math.floor((end + 1e-6 - D.rib_first - D.rib_w) / D.rib_pitch) + 1 : 0);
      const n = count(D.rib_end + span) - count(D.rib_end);
      if (n) {
        const last = ribs.reduce((a, p) => (p.name > a.name ? p : a), ribs[0]);
        mass += n * partMass[last.name];
        m.notes = m.notes.concat([(n > 0 ? '+' : '') + n + ' wear rib' + (Math.abs(n) > 1 ? 's' : '') + ' (' +
                                  (n * partMass[last.name]).toFixed(1) + ' kg) for the ' + (span > 0 ? 'longer' : 'shorter') + ' svep']);
      }
    } else {
      const n = span / D.rib_pitch;                                           // an older page's data: the estimate
      if (Math.abs(n) > 0.05) {
        const mean = ribs.reduce((a, p) => a + partMass[p.name], 0) / ribs.length;
        mass += n * mean;
        m.notes = m.notes.concat(['About ' + (n > 0 ? '+' : '') + n.toFixed(1) + ' wear ribs (' + (n * mean).toFixed(1) +
                                  ' kg) for the ' + (span > 0 ? 'longer' : 'shorter') + ' svep: the engine places whole ribs']);
      }
    }
  }
  // ISO 7451: the cavity's section at the centre plane, stretched, times the local inside width 2 (x0 + b y + c z) of the
  // sloping sides (x0 calibrated so the preset's section gives the engine's struck volume); the 1:1 heap over the
  // stretched opening (the engine's heap scaled by the formula a^2 b / 4 - a^3 / 12)
  const [, pb, pc] = D.side_plane || [0, 0, 0];
  const mom = (polys, f) => polys.reduce((s, P) => { const q = polyMoments(f ? P.map((v) => f(v[0], v[1])) : P); return { A: s.A + q.A, My: s.My + q.My, Mz: s.Mz + q.Mz }; }, { A: 0, My: 0, Mz: 0 });
  const M0 = mom(data.cavity), M1 = mom(data.cavity, map);
  let struck;
  if (M0.A > 0) {
    const x0 = (F.struck * 1e6 / 2 - pb * M0.My - pc * M0.Mz) / M0.A;      // half width at y = z = 0
    struck = 2 * ((x0 + m.dWe / 2) * M1.A + pb * M1.My + pc * M1.Mz) / 1e6;
  } else struck = F.struck * (D.width_in + m.dWe) / D.width_in;
  const Am = map(D.A[0], D.A[1], false), Bm = map(D.B[0], D.B[1], true);
  const a1 = Math.hypot(Bm[0] - Am[0], Bm[1] - Am[1]);
  const b0 = F.opening_b, a0 = F.opening_a;
  const mid0 = [(D.A[0] + D.B[0]) / 2, (D.A[1] + D.B[1]) / 2], mid1 = [(Am[0] + Bm[0]) / 2, (Am[1] + Bm[1]) / 2];
  const b1 = b0 + m.dWe + 2 * (pb * (mid1[0] - mid0[0]) + pc * (mid1[1] - mid0[1]));
  const heap = (F.heap != null && a0 && b0) ? F.heap * heapF(a1, b1) / heapF(a0, b0) : (F.heaped - F.struck) * (D.width_in + m.dWe) / D.width_in;
  // box
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (const I of S.info) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], I.lo[c]); hi[c] = Math.max(hi[c], I.hi[c]); }
  const checks = recheck(data, job, m, S);
  if (data.cls) {                                                              // a class swapped in: the engine's own ears
    const w = data.clsWarnings || [];
    checks.push({ key: 'coupler', label: 'Fäste mot S-standarden', status: w.length ? 'WARN' : 'OK', live: true,
                  notes: [data.cls + ': the engine\'s ears for this class (pins, spacing and plate by the S-standard)'].concat(w) });
    m.notes = m.notes.concat(w.map((x) => 'Coupler ' + data.cls + ': ' + x));
  }
  const changed = m.dW !== 0 || m.dFloor !== 0 || m.dRoof !== 0 || m.scale !== 1 || m.dR !== 0 || Object.keys(m.tk).length > 0;
  return { m, pos: S.pos, info: S.info, partMass, mass, struck, heaped: struck + heap, heap, box: hi.map((h, c) => h - lo[c]),
           checks, changed, notes: m.notes };
}

// ------------------------------------------------------------------ checks that depend on the stretched sizes
function recheck(data, job, m, S) {
  const out = [];
  const byName = {}; data.parts.forEach((p, k) => { byName[p.name] = k; });
  const partsOf = (part) => data.parts.map((p, k) => [p, k]).filter(([p]) => p.name === part || p.name.startsWith(part + ' '));
  const ext = (k, c) => S.info[k].hi[c] - S.info[k].lo[c], ext0 = (k, c) => S.info[k].hi0[c] - S.info[k].lo0[c];
  // bends: press length and force, rolls width and moment
  const rows = [];
  let worst = 'OK';
  const worse = (s) => { if (s === 'FAIL' || (s === 'WARN' && worst === 'OK')) worst = s; };
  for (const b of data.bends || []) {
    const ps = partsOf(b.part);
    const det = String(b.part).slice(0, 2);
    const kt = m.tk[det] || 1;
    const k = ps.length ? ps[0][1] : null;
    const dL = k != null && data.parts[k].role === 'centre' ? (ext(k, 0) - ext0(k, 0)) : 0;
    const notes = [];
    if (b.punch || b.die) {
      const L = b.length + dL;
      if (b.force_t != null) {
        const f = b.force_t * (L / b.length) * kt * kt;
        if (f > BEND_PRESS_T) { notes.push('force ' + f.toFixed(0) + ' t > press ' + BEND_PRESS_T + ' t'); worse('FAIL'); }
        else if (f > 0.85 * BEND_PRESS_T) { notes.push('force ' + f.toFixed(0) + ' t within 15 % of the press'); worse('WARN'); }
      }
      if (b.t_per_m != null && b.tool_rating_t_per_m && b.t_per_m * kt * kt > b.tool_rating_t_per_m && kt > 1) {
        notes.push((b.t_per_m * kt * kt).toFixed(0) + ' t/m > tool rating ' + b.tool_rating_t_per_m + ' t/m'); worse('WARN');
      }
      if (L > DIE_L) { notes.push('bend ' + L.toFixed(0) + ' mm longer than the longest die setup (' + DIE_L + ' mm)'); worse('FAIL'); }
      (b.notes || []).filter((n) => /accepted|Rp\/t|W\/t|flange/.test(n)).forEach((n) => { notes.push(n + ' (preset)'); if (!/accepted/.test(n)) worse(/Rp\/t/.test(n) ? 'FAIL' : 'WARN'); });
    } else if (b.plate_width != null) {
      const pw = b.plate_width + dL;
      if (pw > ROLL_W) { notes.push('plate ' + pw.toFixed(0) + ' mm wide > rolls ' + ROLL_W + ' mm'); worse('FAIL'); }
      if (b.roll_index != null) {
        const idx = b.roll_index * kt * kt * (b.length + dL) / b.length;
        if (idx > 1.01) { notes.push('bending moment ' + idx.toFixed(2) + ' x the largest known roll job: check the rolls'); worse('WARN'); }
      }
    } else (b.notes || []).forEach((n) => notes.push(n + ' (preset)'));
    rows.push({ part: b.part, notes });
  }
  out.push({ key: 'bends', label: 'Bockning / valsning', status: worst, notes: rows.filter((r) => r.notes.length).map((r) => r.part + ': ' + r.notes.join('; ')), live: true });
  // plate fit: each flat's two sizes follow the stretch of the part's two largest sizes (the svep: its developed length)
  const fitN = [];
  let fitS = 'OK';
  for (const [key, f] of Object.entries(data.flats || {})) {
    if (!f.flat || /verktyg|alt/.test(key)) continue;
    const ps = partsOf(key.replace(/ \(.*\)$/, ''));
    if (!ps.length) continue;
    const k = ps[0][1], p = data.parts[k];
    let d = f.flat.slice();
    if (p.det === '01') {                                                      // svep: width across, developed length along
      const across = d.reduce((a, x) => Math.abs(x - ext0(k, 0)) < Math.abs(a - ext0(k, 0)) ? x : a, d[0]);
      const along = d[0] === across ? d[1] : d[0];
      d = [across + (ext(k, 0) - ext0(k, 0)), (along + m.dFloor + m.dRoof) * m.scale];
    } else {
      const e0 = [0, 1, 2].map((c) => ext0(k, c)), e1 = [0, 1, 2].map((c) => ext(k, c));
      const ord = [0, 1, 2].sort((a, b) => e0[b] - e0[a]);                    // two largest = the plate's plane (roughly)
      const r = ord.slice(0, 2).map((c) => e1[c] / (e0[c] || 1));
      const ds = d.slice().sort((a, b) => b - a);
      d = [ds[0] * r[0], ds[1] * r[1]];
    }
    const L = Math.max(...d), Wd = Math.min(...d);
    if (L > PLATE[1] - 2 * MARGIN || Wd > PLATE[0] - 2 * MARGIN) { fitN.push(key + ': ' + L.toFixed(0) + ' × ' + Wd.toFixed(0) + ' mm does not fit 2000 × 4000'); fitS = 'FAIL'; }
  }
  out.push({ key: 'plate_fit', label: 'Plåtpassning', status: fitS, notes: fitN, live: true });
  // the coupler's ears must stay between the sides (a narrower bucket than the coupler allows)
  if (data.ear_x) {
    // the sides' inner face at the ears' height (the plane moved by dWe / 2; the half-moon and sidoslit are lower down)
    const [pa, pb, pc] = data.datums.side_plane || [0, 0, 0];
    const ears = data.parts.map((p, k) => [p, k]).filter(([p]) => p.role === 'ear' && p.det === '08');
    const gap = Math.min(...ears.map(([, k]) => {
      const I = S.info[k], y = (I.lo[1] + I.hi[1]) / 2, z = I.lo[2];
      return pa + pb * y + pc * z + m.dWe / 2 - data.ear_x;
    }));
    out.push({ key: 'ears_fit', label: 'Öron mellan sidorna', status: gap < 5 ? 'FAIL' : 'OK', live: true,
               notes: [gap < 5 ? 'the ears reach ' + (-gap).toFixed(0) + ' mm into the sides: too narrow for this coupler' : (gap.toFixed(0) + ' mm from the ears to the sides')] });
  }
  // tooth pitch
  const teeth = data.parts.filter((p) => p.role === 'tooth' && /^11 Tand \d/.test(p.name));
  const maxSp = get(job, 'teeth.max_spacing');
  if (teeth.length > 1 && maxSp) {
    const xs = teeth.map((p) => { const k = byName[p.name]; return (S.info[k].lo[0] + S.info[k].hi[0]) / 2; }).sort((a, b) => a - b);
    const pitch = (xs[xs.length - 1] - xs[0]) / (xs.length - 1);
    out.push({ key: 'teeth', label: 'Tanddelning', status: pitch > maxSp ? 'WARN' : 'OK', live: true,
               notes: pitch > maxSp ? ['pitch ' + pitch.toFixed(0) + ' mm > ' + maxSp + ' mm: the engine adds a tooth'] : ['pitch ' + pitch.toFixed(0) + ' mm (' + teeth.length + ' teeth)'] });
  }
  return out;
}

// ------------------------------------------------------------------ size to volume (the page's version of bucketgen/sizing.py)
function sizeWidth(data, pos, job, target, basis, lo, hi) {
  const f = (w) => { const j = JSON.parse(JSON.stringify(job)); j.width = w; const r = evaluate(data, pos, j);
                    return basis === 'struck' ? r.struck : basis === 'heaped_2to1' ? r.struck + r.heap / 2 : r.heaped; };
  let x0 = +job.width, v0 = f(x0), x1 = Math.min(hi, Math.max(lo, x0 * target / v0)), v1 = f(x1);
  for (let i = 0; i < 12 && Math.abs(v1 - target) > 0.001 * target && Math.abs(v1 - v0) > 1e-9; i++) {
    const x2 = Math.min(hi, Math.max(lo, x1 + (target - v1) * (x1 - x0) / (v1 - v0)));
    x0 = x1; v0 = v1; x1 = x2; v1 = f(x1);
    if (x1 === lo || x1 === hi) break;
  }
  return { width: Math.round(x1 * 100) / 100, volume: v1, reached: Math.abs(v1 - target) <= 0.003 * target };
}

// ------------------------------------------------------------------ the coupler class: the engine's own ears for each class
// data.classes[size] holds the ears (and keps / stag) the engine builds for that S class on this bucket; a job with another
// class swaps them in (exact parts, then stretched like the preset's ears). Returns { data, cls, error }.
function classData(data, job) {
  // the coupler class's own ears; on a planeringsskopa also with or without a keps (round 55: 'S60' / 'S60+keps')
  const want = get(job, 'coupler.size'), have = data.cls != null ? data.cls : get(data.spec, 'coupler.size');
  const kw = !!get(job, 'keps.enabled'), kh = data.keps != null ? !!data.keps : !!get(data.spec, 'keps.enabled');
  const kepsVar = !!(data.classes && Object.keys(data.classes).some((k) => k.endsWith('+keps')));
  if (!data.classes || want == null || (want === have && (!kepsVar || kw === kh))) return { data, cls: null };
  const key = want + (kepsVar && kw ? '+keps' : '');
  const v = data.classes[key];
  if (!v || v.error) return { data, cls: key, error: v ? v.error : 'no engine ears for ' + key + ' on this bucket' };
  const COUPLER = v.ribs ? ['08', '09', '10', '13'] : ['08', '09', '10'];   // class-rule wear ribs follow the class too
  const ref = data.parts.find((p) => p.det === '08') || {};
  const keep = data.parts.filter((p) => !COUPLER.includes(p.det));
  const extra = v.parts.map((p) => Object.assign({ color: ref.color || '#c8a24a', material: ref.material || 'S355J2+N', cap: [], seg: [] }, p));
  return { data: Object.assign({}, data, { parts: keep.concat(extra), ear_x: v.ear_x, variant: key, clsWarnings: v.warnings || [],
                                            clsNotes: v.notes || [] }), cls: key };
}

// ------------------------------------------------------------------ registry validation (bucketgen/registry.py validate)
function active(p, job) {
  const w = p.when; if (!w) return true;
  return Object.entries(w).every(([k, v]) => Array.isArray(v) ? v.includes(get(job, k)) : get(job, k) === v);
}
function validate(fam, job) {
  const probs = [];
  for (const p of fam.params) {
    if (!active(p, job)) continue;
    let v = get(job, p.key);
    if (v == null || v === '') { if (!p.nullable && p.default == null && p.type !== 'bool') probs.push(p.key + ': a value is required'); continue; }
    if (p.type === 'float' || p.type === 'int') {
      v = +v;
      if (Number.isNaN(v)) { probs.push(p.key + ': not a number'); continue; }
      if ((p.min != null && v < p.min) || (p.max != null && v > p.max)) probs.push(p.label + ' [' + p.key + ']: ' + v + (p.unit ? ' ' + p.unit : '') + ' is outside the range the generator builds, ' +
                                                                 p.min + '-' + p.max + (p.unit ? ' ' + p.unit : '') + ': type a value in it');
    }
    if (p.type === 'choice' && p.choices && !p.choices.some((c) => c.value === v)) probs.push(p.label + ': ' + v + ' is not one of the choices');
  }
  return probs;
}

const api = { get, put, live, deltas, classData, yzMap, effectiveWidth, polyMoments, stretch, evaluate, recheck, sizeWidth, validate, active, polyArea, heapF, tetVol };
if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.BucketGenCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
