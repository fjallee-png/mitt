"""The prototype page's core (tools/prototype_core.js): its geometry rules on a synthetic box bucket, run in node.

The full check against engine builds is tools/prototype_check.js (needs out/prototype from tools/prototype_page.py);
this test runs everywhere CI runs."""
import json
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JS = r"""
const C = require(process.argv[1]);
const out = {};
// a 1 x 1 m square: area 1e6, first moments about the origin
out.mom = C.polyMoments([[0, 0], [1000, 0], [1000, 1000], [0, 1000]]);
out.heap = C.heapF(1000, 2000);                       // a^2 b / 4 - a^3 / 12
const job = { width: 1200, sizing: { target_l: null } };
const fam = { params: [{ key: 'width', label: 'Width', type: 'float', min: 300, max: 2000 },
                       { key: 'sizing.target_l', label: 'Size', type: 'float', nullable: true }] };
out.valid = C.validate(fam, job);
C.put(job, 'width', 2500);
out.invalid = C.validate(fam, job);
// datums of a box bucket: floor along +Y at z = 0, back vertical at y = 1000, strike from A (0, 0) to B (0, 800)
const D = { uf: [1, 0], nf: [0, 1], ub: [0, 1], arc0: [500, 0], back0: [1000, 300], scale_o: [1000, 300], h_top: 800,
            h_shear: 400, floor_rule: 'shear', A: [0, 0], B: [0, 800], wref: [0, 0], side_plane: [500, 0, 0], roof_dir: [-1, 0] };
const m = { dW: 0, dFloor: 100, dRoof: 0, scale: 1 };
const f = C.yzMap(D, m);
out.floor_low = f(0, 0, false);                       // full shift at the floor
out.floor_mid = f(0, 200, false);                     // half way to the shear height
out.floor_high = f(0, 600, false);                    // above it: stays
out.behind = f(800, 0, false);                        // behind the arc start: stays
m.dFloor = 0; m.dRoof = 50;
out.roof = [C.yzMap(D, m)(1000, 600), C.yzMap(D, m)(1000, 100)];
D.side_plane = [500, -0.1, 0];                        // sides converge 0.1 per mm towards the back
out.dWe = C.effectiveWidth(D, { dW: 0, dFloor: 100, dRoof: 0, scale: 1 });
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which('node') is None, reason='node not installed')
def test_prototype_core_rules():
    r = subprocess.run(['node', '-e', JS, os.path.join(ROOT, 'tools', 'prototype_core.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o['mom'] == {'A': 1e6, 'My': 5e8, 'Mz': 5e8}
    assert abs(o['heap'] - (1e6 * 2000 / 4 - 1e9 / 12)) < 1e-3
    assert o['valid'] == [] and 'outside' in o['invalid'][0]
    assert o['floor_low'] == [-100, 0] and o['floor_mid'] == [-50, 200] and o['floor_high'] == [0, 600]
    assert o['behind'] == [800, 0]
    assert o['roof'] == [[1000, 650], [1000, 100]]      # above the back datum moves up, below stays
    # the cutter front moved 100 forward (-Y) on sides with |x| = 500 - 0.1 y: holding the width there narrows the
    # bucket by 2 x 0.1 x 100 = 20 mm everywhere else
    assert abs(o['dWe'] - (-20.0)) < 1e-9


CLS = r"""
const C = require(process.argv[1]);
const P = (det) => ({ det, tris: [] });
const data = { cls: 'S60', keps: true, spec: { coupler: { size: 'S60' }, keps: { enabled: true } },
               parts: [P('01'), P('08'), P('09'), P('10'), P('13')],
               classes: { 'S60': { parts: [P('08')], ear_x: 1 }, 'S70+keps': { parts: [P('08'), P('09')], ear_x: 2 } } };
const r = (job) => { const o = C.classData(data, job); return [o.cls, o.data.variant || null, o.data.parts.map((p) => p.det).join(','), o.error || null]; };
console.log(JSON.stringify({
  same: r({ coupler: { size: 'S60' }, keps: { enabled: true } }),
  off: r({ coupler: { size: 'S60' }, keps: { enabled: false } }),
  up: r({ coupler: { size: 'S70' }, keps: { enabled: true } }),
  none: r({ coupler: { size: 'S80' }, keps: { enabled: true } }) }));
"""


@pytest.mark.skipif(shutil.which('node') is None, reason='node not installed')
def test_class_variants_follow_the_keps():
    """Round 55: a planeringsskopa's class variants are keyed 'S60' (keps off) and 'S60+keps'; the coupler parts swap
    when the class or the keps changes, the cache key carries the keps, and a missing variant is an error."""
    r = subprocess.run(['node', '-e', CLS, os.path.join(ROOT, 'tools', 'prototype_core.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o['same'] == [None, None, '01,08,09,10,13', None]
    assert o['off'] == ['S60', 'S60', '01,13,08', None]
    assert o['up'] == ['S70+keps', 'S70+keps', '01,13,08,09', None]
    assert o['none'][0] == 'S80+keps' and 'no engine ears' in o['none'][3]


VIEW = r"""
const V = require(process.argv[1]);
// a unit cube as one part: 12 triangles, quantised over lo [0,0,0] span [1,1,1]
const P = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]];
const F = [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]];
const q = new Uint16Array(F.flat().flatMap((i) => P[i].map((c) => c * 65535)));
const b64 = Buffer.from(q.buffer).toString('base64');
const d = { lo: [0, 0, 0], span: [1, 1, 1], parts: [{ ntri: 12, q: b64 }] };
globalThis.atob = (s) => Buffer.from(s, 'base64').toString('binary');
const pos = V.basePositions(d), E = V.edgePairs(d, pos);
console.log(JSON.stringify({ n: pos.length, max: Math.max(...pos), edges: E.idx.length / 2, spans: E.spans, lines: V.linesFrom(pos, E).length }));
"""


@pytest.mark.skipif(shutil.which('node') is None, reason='node not installed')
def test_view3d_geometry():
    """Round 56: the customer page's viewer decodes an engine build and finds its sharp edges: a cube has 12, the
    diagonals of its faces are not edges."""
    js = 'globalThis.window = undefined;' + open(os.path.join(ROOT, 'tools', 'view3d.js'), encoding='utf-8').read() + \
         ';module.exports = globalThis.BucketGenView;'
    path = os.path.join(ROOT, 'out', '_view3d_test.js')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(js)
    r = subprocess.run(['node', '-e', VIEW, path], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o == {'n': 108, 'max': 1, 'edges': 12, 'spans': [[0, 12]], 'lines': 72}


def test_standalone_embeds_json_safely():
    """Round 57: the standalone customer file carries its data as JSON script tags; no '<' may stand in them (a
    '</script' would end the tag, a '<!--' with '<script' would swallow it), and the text must read back the same."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from prototype_page import embed_json
    obj = {'name': '</script><!--<script>å ä ö', 'q': 'AAEC/+==', 'n': [1, 2.5]}
    tag = embed_json('data/pl1600-s60/S60k.json', obj)
    assert tag.startswith('<script type="application/json" id="d:data/pl1600-s60/S60k.json">') and tag.endswith('</script>')
    inner = tag[tag.index('>') + 1:-len('</script>')]
    assert '<' not in inner and json.loads(inner) == obj


def test_customer_files_keep_what_the_preview_reads():
    """Round 58: the customer files (shared outside the shop) keep only the spec keys the core reads. If the core starts
    reading another key from a job or a spec, it must be added to SPEC_KEYS, or the shared file previews it wrong."""
    import re
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from prototype_page import SPEC_KEYS, pick_keys, _lean_parts
    core = open(os.path.join(ROOT, 'tools', 'prototype_core.js'), encoding='utf-8').read()
    deltas = core[core.index('function deltas('):core.index('\n}\n', core.index('function deltas('))]
    thick = core[core.index('const THICK = {'):core.index('};', core.index('const THICK = {'))]
    read = set(re.findall(r"get\((?:job|sp|data\.spec),\s*'([^']+)'\)", core))
    read |= set(re.findall(r"num\('([^']+)'\)", deltas))
    read |= {k for pair in re.findall(r"\? '([\w.]+)' : '([\w.]+)'", deltas) for k in pair}
    read |= set(re.findall(r"'([\w.]+)':", thick))
    read |= set(re.findall(r'\b(?:job|sp)\.(\w+)\b', deltas))
    assert read and read <= set(SPEC_KEYS), sorted(read - set(SPEC_KEYS))
    spec = {'width': 1600, 'profile': {'radius': None, 'scale': 1.0, 'other': 5}, 'welds': {'a': 4}, 'coupler': {'size': 'S60'}}
    assert pick_keys(spec, SPEC_KEYS) == {'width': 1600, 'profile': {'radius': None, 'scale': 1.0}, 'coupler': {'size': 'S60'}}
    lean = _lean_parts([{'name': '01 Svep', 'det': '01', 'material': 'Hardox 450', 't': 10, 'color': '#fff', 'q': 'AA',
                         'ntri': 1, 'mass': 9.0, 'vol': 1.0, 'role': 'svep', 'cap': [1], 'seg': [2]},
                        {'name': '02 Tak', 'det': '02', 'material': 'S355J2+N', 't': 10, 'q': 'AA', 'ntri': 1}])
    assert lean == [{'name': '01 Svep', 'det': '01', 'role': 'svep', 'mass': 9.0, 'vol': 1.0, 'ntri': 1, 'q': 'AA', 'material': 'Hardox'},
                    {'name': '02 Tak', 'det': '02', 'ntri': 1, 'q': 'AA'}]


def test_skopguiden_picture_card():
    """Round 60: the Skopguiden's picture cards are drawn from the engine build at build time: a PNG of the right size
    with the part drawn (opaque pixels) on a transparent ground, Hardox parts in steel grey, the rest in graphite."""
    import base64 as b64
    import io
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from PIL import Image
    from prototype_page import render_thumb
    import numpy as np
    P = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]])
    F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
    q = b64.b64encode((P[np.array(F).ravel()] * 65535).astype('<u2').tobytes()).decode()
    for mat, grey in (('Hardox', True), (None, False)):
        part = dict(ntri=12, q=q, **({'material': mat} if mat else {}))
        im = Image.open(io.BytesIO(render_thumb(dict(lo=[0, 0, 0], span=[500, 500, 500], parts=[part]))))
        assert im.size == (320, 210) and im.mode == 'RGBA'
        px = [tuple(p) for p in np.asarray(im).reshape(-1, 4) if p[3] == 255]
        assert len(px) > 5000 and im.getpixel((0, 0))[3] == 0
        r = sorted(p[0] for p in px)[len(px) // 2]
        assert (r > 90) == grey, r            # bare steel is light, the paint is graphite
