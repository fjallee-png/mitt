// BucketGen 3D view (round 56): the prototype page's renderer as a module for the customer page. WebGL, else software;
// shaded parts, sharp edges, the baseline's outline; orbit, pan, pinch and wheel zoom; no picking or section view.
//   const V = BucketGenView(el, { colorFor: (part) => '#rrggbb', edge: () => '#..', ghost: () => '#..' });
//   V.setMesh(data.parts, pos, edges); V.frame(pos); V.setGhost(Float32Array | null); V.view('iso'); V.ghostOn(true)
(function (root) {
'use strict';
function hexf(c) { const n = parseInt(String(c).replace('#', ''), 16); return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; }

// ---------------------------------------------------------------- geometry from an engine build (quantised triangles)
function decode(b64) { const s = atob(b64), u8 = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u8[i] = s.charCodeAt(i); return new Uint16Array(u8.buffer); }
function basePositions(d) {
  const n = d.parts.reduce((a, p) => a + p.ntri, 0), pos = new Float32Array(n * 9);
  let o = 0;
  for (const p of d.parts) { const q = decode(p.q), lo = p.lo || d.lo, sp = p.span || d.span; for (let i = 0; i < q.length; i += 3) for (let k = 0; k < 3; k++) pos[o * 9 + i + k] = lo[k] + q[i + k] / 65535 * sp[k]; o += p.ntri; }
  return pos;
}
function edgePairs(d, pos) {                     // vertex index pairs of the sharp and open edges, per part, once per build
  const out = [], spans = []; let o = 0;
  for (const p of d.parts) {
    const fn = [];
    for (let t = o; t < o + p.ntri; t++) { const a = 9 * t, ux = pos[a + 3] - pos[a], uy = pos[a + 4] - pos[a + 1], uz = pos[a + 5] - pos[a + 2], vx = pos[a + 6] - pos[a], vy = pos[a + 7] - pos[a + 1], vz = pos[a + 8] - pos[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1; fn.push([nx / l, ny / l, nz / l]); }
    const key = (i) => Math.round(pos[3 * i] * 20) + ',' + Math.round(pos[3 * i + 1] * 20) + ',' + Math.round(pos[3 * i + 2] * 20);
    const seen = new Map(), e0 = out.length;
    for (let t = o; t < o + p.ntri; t++) for (let e = 0; e < 3; e++) {
      const ia = 3 * t + e, ib = 3 * t + (e + 1) % 3, ka = key(ia), kb = key(ib), k = ka < kb ? ka + '|' + kb : kb + '|' + ka;
      const prev = seen.get(k);
      if (prev === undefined) { seen.set(k, [t, ia, ib]); continue; }
      if (prev === null) continue;
      const n1 = fn[t - o], n2 = fn[prev[0] - o];
      if (Math.abs(n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]) < 0.906) out.push(ia, ib);
      seen.set(k, null);
    }
    for (const val of seen.values()) if (val) out.push(val[1], val[2]);
    spans.push([e0 / 2, (out.length - e0) / 2]);
    o += p.ntri;
  }
  return { idx: out, spans };
}
function linesFrom(pos, E) {                    // the edge vertices of a (stretched) position array
  const f = new Float32Array(E.idx.length * 3);
  for (let j = 0; j < E.idx.length; j++) { const i = E.idx[j]; f[3 * j] = pos[3 * i]; f[3 * j + 1] = pos[3 * i + 1]; f[3 * j + 2] = pos[3 * i + 2]; }
  return f;
}

function BucketGenView(el, opt) {
  opt = opt || {};
  const cvGL = document.createElement('canvas'), cvSW = document.createElement('canvas');
  el.prepend(cvSW); el.prepend(cvGL);
  let gl = null, why = '';
  let W = 1, H = 1, DPR = 1, parts = [], nTri = 0, posF = null, nrmF = null, edgesF = null, ghostF = null, center = [0, 0, 0], diag = 1;
  let az = 35, el_ = 26, zoom = 1, pan = [0, 0], dirty = true, ghostOn = false, interacting = false, PF = null, PL = null, B = {};
  cvGL.addEventListener('webglcontextcreationerror', (e) => { why = e.statusMessage || why; });
  try {
    const o = { antialias: true, alpha: true, premultipliedAlpha: true };
    gl = cvGL.getContext('webgl', o) || cvGL.getContext('experimental-webgl', o);
    if (!gl && !why) why = 'no WebGL context';
    if (gl) {
      const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(s)); return s; };
      const prog = (vs, fs) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs));
        gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('program: ' + gl.getProgramInfoLog(p)); return p; };
      const PREC = '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n';
      // two lights: a key light from the viewer's upper left and a soft fill from below, so no face goes flat black
      PF = prog('attribute vec3 aPos; attribute vec3 aNrm; uniform mat4 uM; uniform vec3 uL; varying float vS;' +
                'void main(){ gl_Position = uM * vec4(aPos, 1.0); float k = abs(dot(aNrm, uL)); vS = 0.34 + 0.56 * k + 0.10 * k * k; }',
                PREC + 'uniform vec3 uC; varying float vS; void main(){ gl_FragColor = vec4(uC * vS, 1.0); }');
      PL = prog('attribute vec3 aPos; uniform mat4 uM; void main(){ gl_Position = uM * vec4(aPos, 1.0); }',
                PREC + 'uniform vec3 uC; uniform float uA; void main(){ gl_FragColor = vec4(uC * uA, uA); }');
      for (const k of ['pos', 'nrm', 'edge', 'ghost']) B[k] = gl.createBuffer();
      cvGL.addEventListener('webglcontextlost', (e) => { e.preventDefault(); gl = null; why = 'the graphics context was lost'; useMode(); });
    }
  } catch (err) { gl = null; why = (why ? why + '; ' : '') + err.message; }
  let mode = 'sw';
  function useMode() { mode = gl ? 'gl' : 'sw'; cvGL.hidden = mode !== 'gl'; cvSW.hidden = mode !== 'sw'; dirty = true; }
  useMode();
  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = Math.max(1, el.clientWidth); H = Math.max(1, el.clientHeight);
    cvGL.width = Math.round(W * DPR); cvGL.height = Math.round(H * DPR);
    for (const c of [cvGL, cvSW]) { c.style.width = W + 'px'; c.style.height = H + 'px'; }
    dirty = true;
  }
  const ro = new ResizeObserver(resize); ro.observe(el); resize();
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  function camera() {
    const a = az * Math.PI / 180, e = el_ * Math.PI / 180;
    const v = [Math.cos(e) * Math.sin(a), -Math.cos(e) * Math.cos(a), Math.sin(e)], r = [Math.cos(a), Math.sin(a), 0];
    const u = [v[1] * r[2] - v[2] * r[1], v[2] * r[0] - v[0] * r[2], v[0] * r[1] - v[1] * r[0]];
    const s = (opt.fill || 0.84) * Math.min(W, H) / diag * zoom;
    const sx = 2 * s / W, sy = 2 * s / H, sz = -1 / diag;
    const tx = -dot(r, center) * sx + 2 * pan[0] / W, ty = -dot(u, center) * sy - 2 * pan[1] / H, tz = -dot(v, center) * sz;
    const m = new Float32Array([r[0] * sx, u[0] * sy, v[0] * sz, 0, r[1] * sx, u[1] * sy, v[1] * sz, 0, r[2] * sx, u[2] * sy, v[2] * sz, 0, tx, ty, tz, 1]);
    const L = [0, 1, 2].map((k) => -0.40 * r[k] + 0.55 * u[k] + 0.73 * v[k]);
    return { m, L, v, r, u, s };
  }
  const colour = (fn, dflt) => hexf((fn && fn()) || dflt);
  function attrib(p, name, buf) { const l = gl.getAttribLocation(p, name); if (l < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 3, gl.FLOAT, false, 0, 0); }
  function glDraw() {
    gl.viewport(0, 0, cvGL.width, cvGL.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (!nTri) return;
    const { m, L } = camera();
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.0, 1.0);
    for (let i = 0; i < 4; i++) gl.disableVertexAttribArray(i);
    gl.useProgram(PF); attrib(PF, 'aPos', B.pos); attrib(PF, 'aNrm', B.nrm);
    gl.uniformMatrix4fv(gl.getUniformLocation(PF, 'uM'), false, m); gl.uniform3fv(gl.getUniformLocation(PF, 'uL'), L);
    const uC = gl.getUniformLocation(PF, 'uC');
    for (const p of parts) { gl.uniform3fv(uC, p.rgb); gl.drawArrays(gl.TRIANGLES, p.t0, p.tn); }
    for (let i = 0; i < 4; i++) gl.disableVertexAttribArray(i);
    gl.useProgram(PL); gl.uniformMatrix4fv(gl.getUniformLocation(PL, 'uM'), false, m);
    const lC = gl.getUniformLocation(PL, 'uC'), lA = gl.getUniformLocation(PL, 'uA');
    attrib(PL, 'aPos', B.edge); gl.uniform3fv(lC, colour(opt.edge, '#1b1d20')); gl.uniform1f(lA, 0.85);
    gl.drawArrays(gl.LINES, 0, edgesF.length / 3);
    if (ghostOn && ghostF && ghostF.length) {
      attrib(PL, 'aPos', B.ghost); gl.disable(gl.DEPTH_TEST); gl.uniform3fv(lC, colour(opt.ghost, '#ff4f00')); gl.uniform1f(lA, 0.55);
      gl.drawArrays(gl.LINES, 0, ghostF.length / 3); gl.enable(gl.DEPTH_TEST);
    }
  }
  // software fallback: a z-buffered rasteriser at reduced resolution while the view moves
  const ctx = cvSW.getContext('2d');
  let sw = 0, shh = 0, img = null, dep = null;
  function tri(px, w, h, x0, y0, z0, x1, y1, z1, x2, y2, z2, R, G, Bc) {
    const area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0); if (Math.abs(area) < 1e-9) return;
    const inv = 1 / area, ymin = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), ymax = Math.min(h - 1, Math.floor(Math.max(y0, y1, y2) - 0.5));
    const E = [[x0, y0, x1, y1], [x1, y1, x2, y2], [x2, y2, x0, y0]];
    for (let y = ymin; y <= ymax; y++) {
      const py = y + 0.5; let lo = Infinity, hi = -Infinity;
      for (const [ax, ay, bx, by] of E) { if ((py - ay) * (py - by) > 0 || ay === by) continue; const x = ax + (py - ay) * (bx - ax) / (by - ay); if (x < lo) lo = x; if (x > hi) hi = x; }
      if (lo > hi) continue;
      for (let x = Math.max(0, Math.ceil(lo - 0.5)), xb = Math.min(w - 1, Math.floor(hi - 0.5)); x <= xb; x++) {
        const qx = x + 0.5, b0 = ((x1 - qx) * (y2 - py) - (y1 - py) * (x2 - qx)) * inv, b1 = ((x2 - qx) * (y0 - py) - (y2 - py) * (x0 - qx)) * inv;
        const z = b0 * z0 + b1 * z1 + (1 - b0 - b1) * z2, i = y * w + x;
        if (z < dep[i]) continue;
        const o = 4 * i; px[o] = R; px[o + 1] = G; px[o + 2] = Bc; px[o + 3] = 255; dep[i] = z;
      }
    }
  }
  function line(px, w, h, x0, y0, z0, x1, y1, z1, rgb, tol) {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let k = 0; k <= n; k++) {
      const t = k / n, x = Math.floor(x0 + (x1 - x0) * t), y = Math.floor(y0 + (y1 - y0) * t);
      if (x < 0 || y < 0 || x >= w || y >= h) continue;
      const i = y * w + x; if (z0 + (z1 - z0) * t < dep[i] - tol) continue;
      const o = 4 * i; px[o] = rgb[0]; px[o + 1] = rgb[1]; px[o + 2] = rgb[2]; px[o + 3] = 255;
    }
  }
  function swDraw() {
    const k = interacting ? 0.5 : Math.min(DPR, 1.5), w = Math.max(1, Math.round(W * k)), h = Math.max(1, Math.round(H * k));
    if (w !== sw || h !== shh) { cvSW.width = w; cvSW.height = h; sw = w; shh = h; img = ctx.createImageData(w, h); dep = new Float32Array(w * h); }
    const px = img.data; px.fill(0); dep.fill(-Infinity);
    if (nTri) {
      const { v, r, u, s, L } = camera(), S = s * k, cx = (W / 2 + pan[0]) * k, cy = (H / 2 + pan[1]) * k;
      const pr = (P, i) => { const qx = P[3 * i] - center[0], qy = P[3 * i + 1] - center[1], qz = P[3 * i + 2] - center[2];
        return [cx + (qx * r[0] + qy * r[1] + qz * r[2]) * S, cy - (qx * u[0] + qy * u[1] + qz * u[2]) * S, qx * v[0] + qy * v[1] + qz * v[2]]; };
      for (const p of parts) for (let t = p.t0 / 3; t < (p.t0 + p.tn) / 3; t++) {
        const A = pr(posF, 3 * t), Bp = pr(posF, 3 * t + 1), Cp = pr(posF, 3 * t + 2);
        const kk = Math.abs(nrmF[9 * t] * L[0] + nrmF[9 * t + 1] * L[1] + nrmF[9 * t + 2] * L[2]), f = 255 * (0.34 + 0.56 * kk + 0.10 * kk * kk);
        tri(px, w, h, A[0], A[1], A[2], Bp[0], Bp[1], Bp[2], Cp[0], Cp[1], Cp[2], p.rgb[0] * f, p.rgb[1] * f, p.rgb[2] * f);
      }
      const tol = 2.5 / S + 0.002 * diag, lines = (arr, rgb, tl) => { for (let i = 0; i < arr.length / 3; i += 2) { const A = pr(arr, i), Bp = pr(arr, i + 1); line(px, w, h, A[0], A[1], A[2], Bp[0], Bp[1], Bp[2], rgb, tl); } };
      lines(edgesF, colour(opt.edge, '#1b1d20').map((c) => 255 * c), tol);
      if (ghostOn && ghostF) lines(ghostF, colour(opt.ghost, '#ff4f00').map((c) => 255 * c), Infinity);
    }
    ctx.putImageData(img, 0, 0);
  }
  (function loop() { if (dirty) { dirty = false; if (mode === 'gl' && gl) glDraw(); else swDraw(); } requestAnimationFrame(loop); })();
  // orbit (drag), pan (shift / right drag), zoom (wheel, pinch); a double tap or double click goes back to the start view
  let settle = null, ptrs = new Map(), pinch0 = null;
  const busy = () => { interacting = true; clearTimeout(settle); settle = setTimeout(() => { interacting = false; dirty = true; }, 160); };
  for (const cv of [cvGL, cvSW]) {
    cv.style.touchAction = 'none';
    cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); pinch0 = null; });
    cv.addEventListener('pointermove', (e) => {
      if (!ptrs.has(e.pointerId)) return;
      const prev = ptrs.get(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      const dx = e.clientX - prev[0], dy = e.clientY - prev[1];
      if (ptrs.size === 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch0) zoom = Math.min(8, Math.max(0.4, zoom * d / pinch0)); pinch0 = d; }
      else if (e.shiftKey || e.buttons === 2 || e.buttons === 4) { pan[0] += dx; pan[1] += dy; }
      else { az -= dx * 0.45; el_ = Math.max(-89, Math.min(89, el_ + dy * 0.45)); }
      busy(); dirty = true;
    });
    const up = (e) => { ptrs.delete(e.pointerId); pinch0 = null; };
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('contextmenu', (e) => e.preventDefault());
    cv.addEventListener('dblclick', () => api.view(api.current));
    cv.addEventListener('wheel', (e) => { e.preventDefault(); zoom = Math.min(8, Math.max(0.4, zoom * Math.exp(-e.deltaY * 0.0012))); busy(); dirty = true; }, { passive: false });
  }
  const VIEWS = { iso: [35, 26], front: [0, 0], side: [90, 0], top: [0, 89] };
  const api = {
    current: 'iso',
    get mode() { return mode; }, get why() { return why; },
    setMesh(dparts, pos, E) {
      nTri = dparts.reduce((a, p) => a + p.ntri, 0);
      const nrm = new Float32Array(nTri * 9);
      for (let t = 0; t < nTri; t++) { const a = 9 * t, ux = pos[a + 3] - pos[a], uy = pos[a + 4] - pos[a + 1], uz = pos[a + 5] - pos[a + 2], vx = pos[a + 6] - pos[a], vy = pos[a + 7] - pos[a + 1], vz = pos[a + 8] - pos[a + 2];
        const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1;
        for (let k = 0; k < 3; k++) { nrm[a + 3 * k] = nx / l; nrm[a + 3 * k + 1] = ny / l; nrm[a + 3 * k + 2] = nz / l; } }
      let o = 0; parts = dparts.map((p) => { const q = { rgb: hexf(opt.colorFor ? opt.colorFor(p) : p.color), t0: o * 3, tn: p.ntri * 3 }; o += p.ntri; return q; });
      posF = pos; nrmF = nrm; edgesF = linesFrom(pos, E);
      if (gl) { for (const [k, a] of [['pos', pos], ['nrm', nrm], ['edge', edgesF]]) { gl.bindBuffer(gl.ARRAY_BUFFER, B[k]); gl.bufferData(gl.ARRAY_BUFFER, a, gl.DYNAMIC_DRAW); } }
      dirty = true;
    },
    recolour() { if (posF) dirty = true; },
    frame(pos) {
      const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
      for (let i = 0; i < pos.length; i += 3) for (let k = 0; k < 3; k++) { const x = pos[i + k]; if (x < mn[k]) mn[k] = x; if (x > mx[k]) mx[k] = x; }
      center = [0, 1, 2].map((k) => (mn[k] + mx[k]) / 2); diag = Math.hypot(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) || 1; dirty = true;
    },
    setGhost(f) { ghostF = f; if (gl && f) { gl.bindBuffer(gl.ARRAY_BUFFER, B.ghost); gl.bufferData(gl.ARRAY_BUFFER, f, gl.STATIC_DRAW); } dirty = true; },
    ghostOn(on) { ghostOn = !!on; dirty = true; },
    view(n) { api.current = n; [az, el_] = VIEWS[n]; zoom = 1; pan = [0, 0]; dirty = true; },
    redraw() { dirty = true; },
  };
  return api;
}
BucketGenView.basePositions = basePositions; BucketGenView.edgePairs = edgePairs; BucketGenView.linesFrom = linesFrom;
root.BucketGenView = BucketGenView;
})(typeof window !== 'undefined' ? window : globalThis);
