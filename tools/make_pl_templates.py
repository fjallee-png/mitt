#!/usr/bin/env python3
"""One-time extraction of the PL template assets from toolkit r2 (+ the r3 sidoslit outline for PL1800).

Fitting happens here, once: the values r2 computed at import time from the GA/template DXF data (sweep profile, Det 3 key
points and front edge, sidoslit contour, half-moon facet plane, wall-plane fit) are written at full precision into
bucketgen/families/pl/data/<MODEL>.json. A build then only evaluates rules on these numbers.

    git worktree add ../mitt-r2 234f486          # toolkit r2 was removed from the branch after that commit
    python tools/make_pl_templates.py --r2 ../mitt-r2/legacy/pl_bucket_toolkit_r2   # writes PL1600.json and PL1800.json

Each model is extracted in its own subprocess because the r2 modules compute everything at import (module globals, env).
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY = os.environ.get('BUCKETGEN_R2') or (sys.argv[sys.argv.index('--r2') + 1] if '--r2' in sys.argv else '')
if not os.path.isdir(os.path.join(LEGACY, 'lib')):
    sys.exit('Toolkit r2 is not in the repository any more (archived at commit 234f486). Check it out with\n'
             '  git worktree add ../mitt-r2 234f486\nand pass --r2 ../mitt-r2/legacy/pl_bucket_toolkit_r2')
OUT = os.path.join(ROOT, 'bucketgen', 'families', 'pl', 'data')
R3_PARTS = os.path.join(ROOT, 'tests', 'goldens', 'r3_PL1800_S70', 'PL1800_S70_parts.json')

COMMON = r'''
import json, math, sys, numpy as np
def L(v): return [float(x) for x in np.asarray(v, float).ravel()]
def seg2(s):
    """2D template segment -> JSON ('L', p0, p1) / ('A', p0, pm, p1)"""
    return [s[0]] + [L(q) for q in s[1:]]
'''

PL1600 = COMMON + r'''
import design2 as D2, plb_build as B, sweep as SW
out = dict(model='PL1600', source='toolkit r2: PL1600 utan rör MALL (sweep.py, side.py, design.py, plb_build.py, outlines.json)')
out['profile'] = dict(lip_mid=L(SW.lip_mid), a_floor_deg=12.0, Lf=SW.Lf, C=L(SW.C), Rm=SW.Rm, th0_deg=282.0, dth_deg=78.0,
                      Lb=SW.Lb, back_rule='template')
out['side_pts'] = {k: L(getattr(B, k)) for k in ('A', 'B', 'Cc', 'D', 'Ept')}
H, G, F, mid_GH = B.H, B.G, B.F, B.mid_GH
out['side_front'] = dict(segs=[['L', L(B.A), L(H)], ['A', L(H), L(mid_GH), L(G)], ['L', L(G), L(F)]],
                         ext_start=150.0, ext_end=260.0, note='A-H line, R264.8 arc H-G (centre Cg), G-F line; template Det 3')
out['sidoslit'] = dict(kind='segs', segs=[seg2(s) for s in B.SLIT2D], tipB=L(B.tipB),
                       note='template arcs moved onto the side by Cg/rot 0.345 deg (r2 m6); back edge = side front edge')
out['facet'] = dict(FC=L(D2.FC), FN=L(D2.FN), note='half-moon facet plane fitted to the template sweep trim curve (mid-surface), t 359.0-1096.2')
out['wall'] = dict(plan_deg=B.PLAN, lean_deg=B.LEAN, X0=B.X0_FIT, note='r2 PL1600 rounded fit (design2 ledge fit)')
out['roof'] = dict(main=567.15, flange=120.67, t_template=10.0)
out['det5'] = dict(deg=42.0, leg_hi=120.67, leg_lo=254.61, t_template=10.0, th1_bracket_deg=[-40.0, 20.0])
out['ref_width'] = dict(W_cut=B.W_CUT_MALL)
out['thickness'] = dict(svep=10.0, sida=8.0, slit=20.0, tak=10.0, takf=10.0, skar=25.0, skar_w=250.0)
json.dump(out, sys.stdout)
'''

PL1800 = COMMON + r'''
import pl1800_design as P, pl1800_build as B
from shapely.geometry import Polygon
out = dict(model='PL1800', source='toolkit r2: HR delar/pl 1800 s70 ny + nerskalad 6% + PL1800 MALL 2011 Valsas; sidoslit outline from the r3 build')
out['profile'] = dict(lip_mid=L(P.lip_mid), a_floor_deg=float(P.TPL['profile']['a_floor_deg']), Lf=P.Lf, C=L(P.C), Rm=P.Rm,
                      th0_deg=float(P.TPL['profile']['th0_deg']), dth_deg=float(P.TPL['profile']['dth_deg']), Lb=P.Lb,
                      back_rule='roof_underside')
out['side_pts'] = {k: L(getattr(P, k)) for k in ('A', 'B', 'Cc', 'D', 'Ept')}
segs = []
for s in B.FRONT2D[1:-1]:   # drop the two extension segments; the builder re-creates them from ext_start/ext_end
    segs.append(seg2(s))
out['side_front'] = dict(segs=segs, ext_start=150.0, ext_end=260.0, note='s70 ny Det 3 front edge A-F4, arc F4-F3, F3-F2-F1-Ept')
out['facet'] = dict(FC=L(P.FC), FN=L(P.FN), rms=P.FACET_RMS, note='half-moon facet plane fitted to the s70 ny sweep trim curve')
out['wall'] = dict(plan_deg=B.PLAN, lean_deg=B.LEAN, X0=B.X0_FIT, note='least squares X0 at plan 10.4 / lean 2.1 (r2)')
out['roof'] = dict(main=P.TPL['tak']['main'], flange=P.TPL['tak']['flange'], t_template=10.0)
out['det5'] = dict(deg=30.0, leg_hi=P.TPL['takf']['leg_hi'], leg_lo=P.TPL['takf']['leg_lo'], t_template=10.0, th1_bracket_deg=[-60.0, 80.0])
out['ear_s70'] = dict(outline=[L(q) for q in P.TPL['s70_ear']['outline']], cc=P.TPL['s70_ear']['cc'], hole_r=P.TPL['s70_ear']['hole_r'],
                      seat_v=P.TPL['s70_ear']['seat_v'], t=30.0, source='Nest Plans Databas/P1800 30mm S70 Grindar')
out['thickness'] = dict(svep=10.0, sida=10.0, slit=20.0, tak=12.0, takf=12.0, skar=30.0, skar_w=300.0)
# ---- r3 sidoslit: plate outline (FINAL frame) -> GA frame -> Det 3 template frame (same plane as r2: side inner face)
r3 = {p['name']: p for p in json.load(open(sys.argv[1]))['parts']}['06 Sidoslit H']
DX_r3 = json.load(open(sys.argv[1]))['parameters']['DX']
p3 = (B.b, B.c, B.X0_FIT + DX_r3)
o, ex, ey = (np.array(r3[k], float) for k in ('origin', 'ex', 'ey'))
a = -B.a12; ca, sa = math.cos(a), math.sin(a)          # FINAL = translate(-fb_r) * rot(-a12): invert
fb = B.front_top - B.T_SKAR * B.nf; fb_r = np.array([fb[0] * ca - fb[1] * sa, fb[0] * sa + fb[1] * ca])
def final_to_ga(q):
    y, z = q[1] + fb_r[0], q[2] + fb_r[1]
    return np.array([q[0], y * ca + z * sa, -y * sa + z * ca])
V, f, g, k, n = P.side_frame(p3)
pts = []
dmax = 0.0
for u, v in r3['loops'][0]:
    q = final_to_ga(o + u * ex + v * ey)
    dmax = max(dmax, abs((q - V) @ n))
    pts.append(P.Vf + ((q - V) @ f) * P.FA + ((q - V) @ g) * P.GA_)
poly = Polygon(pts).buffer(0)
P2 = np.array(poly.exterior.coords)
A_, B_ = P.A, P.B; u_ab = (B_ - A_) / np.linalg.norm(B_ - A_); n_ab = np.array([-u_ab[1], u_ab[0]])
if n_ab @ (P.Ept - A_) < 0: n_ab = -n_ab
on = P2[np.abs((P2 - A_) @ n_ab) < 0.5]
tipB = on[np.argmin((on - A_) @ u_ab)]
out['sidoslit'] = dict(kind='polygon', pts=[L(q) for q in P2[:-1]], tipB=L(tipB), plane_offset_max=dmax,
                       note='r3 build outline (PL1800_S70_r3_fusion.zip), mapped into the Det 3 frame; r3 rule undocumented')
out['ref_width'] = dict(W_cut=B.w_cut_for(B.X0_FIT), clear_tips=B.clear_tips_for(B.X0_FIT))
json.dump(out, sys.stdout)
'''


def run(code, *args):
    env = dict(os.environ, PLB_DATA=os.path.join(LEGACY, 'data'))
    for k in ('PL_WCUT', 'PL_CLEAR_TIPS', 'PL_LEDGE', 'PL_EAR_INSIDE'):
        env.pop(k, None)
    r = subprocess.run([sys.executable, '-c', code, *args], cwd=os.path.join(LEGACY, 'lib'), env=env,
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    return json.loads(r.stdout)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name, code, args in (('PL1600', PL1600, ()), ('PL1800', PL1800, (R3_PARTS,))):
        d = run(code, *args)
        fn = os.path.join(OUT, f'{name}.json')
        json.dump(d, open(fn, 'w'), indent=1)
        print('wrote', os.path.relpath(fn, ROOT), '| keys:', ', '.join(d))
