"""Freeze the VA900 stor shop files into the VA template (bucketgen/families/va/data/VA900_stor.json). Run once:

    python -I tools/make_va_templates.py [tests/goldens/va900_stor]

The part DXFs are true shapes. The side, sidoskär and sidoslit lie in side planes tilted about 1.83 deg to the centre
plane. The template stores them projected onto the side view (Y back, Z up), so the engine's tilted plates come back
to the shop's true shapes:
  - tilt: b = floor taper of the svep flat, c from the roof flat's taper along the roof line (half-width X = X0 + bY + cZ)
  - frame: origin at the side's front tip on the svep's inner floor, floor along +Y
  - sidoskär: fitted on the side by its two straight edges (corner bisector), then given the side's own front edge
  - sidoslit: concentric with the svep curve
  - ear: the S70 plate for the bent roof, located by its front leg (against the roof flange) and its base line
"""
import json
import math
import os
import sys

import ezdxf
import numpy as np
from ezdxf import path as ezpath
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, snap, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'tests', 'goldens', 'va900_stor')
OUT = os.path.join(ROOT, 'bucketgen', 'families', 'va', 'data', 'VA900_stor.json')


def outline(fn, layer='I', tol=0.02):
    msp = ezdxf.readfile(os.path.join(SRC, fn)).modelspace()
    ls = [LineString([(v.x, v.y) for v in ezpath.make_path(e).flattening(tol)]) for e in msp
          if e.dxftype() in ('LINE', 'ARC', 'LWPOLYLINE') and e.dxf.layer == layer]
    u = unary_union(ls)
    ps = list(polygonize(u))
    if not ps:
        u = unary_union([snap(l, u, 0.05) for l in ls])
        ps = list(polygonize(u))
    return max(ps, key=lambda p: p.area)


def circle_fit(P):
    P = np.asarray(P, float)
    A = np.c_[2 * P, np.ones(len(P))]
    c = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    R = math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    return c[:2], R, float(np.abs(np.hypot(*(P - c[:2]).T) - R).max())


def isect(p1, d1, p2, d2):
    t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1)
    return p1 + t[0] * d1


unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
r3 = lambda a: [round(float(x), 4) for x in a]

# ---------------------------------------------------------------- tilt from the svep and roof flats
b = -(6437.02 - 6413.13) / (2817.34 - 1932.60)                    # svep flat: floor edge 23.89 in over 884.74
roof_taper = (4009.27 - 3987.75) / (1988.12 - 1308.12)              # roof flat: 21.52 out over 680.0 (widens forward)
side = outline('va900_stor_sida.dxf')
S = np.array(side.exterior.coords)[:-1]
TIP = np.array([3804.30, 537.93])
FLOOR_END = np.array([4694.59, 537.62])
rot = math.atan2(*(FLOOR_END - TIP)[::-1])                          # floor direction in the DXF (0.02 deg off horizontal)
Rm = np.array([[math.cos(-rot), -math.sin(-rot)], [math.sin(-rot), math.cos(-rot)]])
to_yz = lambda P: (Rm @ (np.asarray(P, float) - TIP).T).T
TOPC_T, TOPF_T = to_yz([[5269.81, 1329.17], [4694.88, 1582.25]])
d_roof = unit(TOPF_T - TOPC_T)
c = (roof_taper - b * d_roof[0]) / d_roof[1]
tilt = math.atan(math.hypot(b, c))
g = unit([b, c])
cos_t = math.cos(tilt)
project = lambda P: np.asarray(P, float) - (1 - cos_t) * np.outer(np.asarray(P, float) @ g, g)   # true shape -> side view

# ---------------------------------------------------------------- side: svep curve before / after projection
Syz = to_yz(S)
near = lambda P, c0=np.array([890.7, 574.8]): [p for p in P if abs(np.hypot(*(p - c0)) - 575.0) < 8.0 and p[0] > 890.0 and p[1] < 575.5]
curve = near(Syz)
C_true, R_true, res_true = circle_fit(curve)
side_p = project(Syz)
curve_p = near(side_p)
C_p, R_p, res_p = circle_fit(curve_p)
print('tilt b %.6f c %.6f -> %.4f deg; svep curve R %.3f (residual %.4f) true shape -> R %.3f (residual %.4f) projected'
      % (b, c, math.degrees(tilt), R_true, res_true, R_p, res_p))
TOPC, TOPF = project([TOPC_T, TOPF_T])
Y_back = float(C_p[0] + R_p)

# ---------------------------------------------------------------- sidoskär fitted on the side by its straight edges
sk = outline('va900_sidoskar.dxf')
sv0, sv1, ss0, ss1 = map(np.array, ([4694.88, 1582.25], [4697.17, 1156.08], [4503.26, 799.12], [3827.45, 571.04]))
kv0, kv1, ks0, ks1 = map(np.array, ([3638.20, 1778.01], [3638.77, 1350.26], [3448.00, 987.98], [2773.64, 762.39]))
cs = isect(sv0, unit(sv1 - sv0), ss0, unit(ss1 - ss0))
ck = isect(kv0, unit(kv1 - kv0), ks0, unit(ks1 - ks0))
bs = unit(unit(sv0 - cs) + unit(ss1 - cs))
bk = unit(unit(kv0 - ck) + unit(ks1 - ck))
th = math.atan2(bs[1], bs[0]) - math.atan2(bk[1], bk[0])
Rk = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
SK_dxf = (Rk @ (np.array(sk.exterior.coords)[:-1] - ck).T).T + cs
SKP = Polygon(project(to_yz(SK_dxf)))
SIDEP = Polygon(side_p)
overlap0 = SKP.intersection(SIDEP).area
band = SKP.buffer(2.0).intersection(SIDEP.buffer(2.0))
SK_fix = SKP.union(band).difference(SIDEP)
if SK_fix.geom_type != 'Polygon':
    SK_fix = max(SK_fix.geoms, key=lambda q: q.area)
SK_fix = SK_fix.simplify(0.01)
print('sidoskär: rotation %.3f deg; overlap with the side %.0f mm2 -> %.2f mm2 after taking the side edge; area %.0f -> %.0f'
      % (math.degrees(th), overlap0, SK_fix.intersection(SIDEP).area, SKP.area, SK_fix.area))

# ---------------------------------------------------------------- sidoslit concentric with the svep curve
sl = outline('va900_sidoslit.dxf')
SL_C_DXF = np.array([6071.50, 1061.47])                              # its R604.9 arcs (two pieces, centres 0.1 apart)
C_true_dxf = np.linalg.inv(Rm) @ C_true + TIP
SL = np.array(sl.exterior.coords)[:-1] - SL_C_DXF + C_true_dxf
SLP = Polygon(project(to_yz(SL)))
print('sidoslit: lowest point Z %.2f (svep outside -10, ribs to -%.1f)' % (SLP.bounds[1], -SLP.bounds[1] - 10))

# ---------------------------------------------------------------- ear (S70, bent roof): DXF frame kept, reference lines
msp = ezdxf.readfile(os.path.join(SRC, 's70_VA-planer_stor_bockat_tak.dxf')).modelspace()
holes = [(e.dxf.center.x, e.dxf.center.y, 2 * e.dxf.radius) for e in msp if e.dxftype() == 'CIRCLE']
ear = outline('s70_VA-planer_stor_bockat_tak.dxf', tol=0.05)
EAR = np.array(ear.exterior.coords)[:-1]

# ---------------------------------------------------------------- reference flats (comparison only)
svep = outline('va900_stor_svep_ny.dxf')
tak = outline('va900_tak_bockat.dxf')
vm = outline('valsmall_va900_ny.dxf')

tpl = dict(
    source='Part Databas 2026-11-12: va 900 stor sida / sidoskär / sidoslit / svep ny / tak bockat / valsmall va900 ny; '
           's70 VA-planer stor bockat tak',
    frame='side view: Y back, Z up; origin at the side front tip on the svep inner floor; outlines projected from the true shapes',
    tilt=dict(b=round(b, 7), c=round(c, 7), deg=round(math.degrees(tilt), 5), svep_front_halfwidth=875.60 / 2),
    profile=dict(Ri=round(R_p, 4), C=r3(C_p), Y_back=round(Y_back, 4), Z_top=round(float(TOPC[1]), 4),
                 roof_back=r3(TOPC), roof_front=r3(TOPF), svep_t=10.0, side_t=10.0),
    side=[r3(p) for p in side_p],
    sidoskar=[r3(p) for p in np.array(SK_fix.exterior.coords)[:-1]],
    sidoslit=[r3(p) for p in np.array(SLP.exterior.coords)[:-1]],
    sidoslit_proud=round(-SLP.bounds[1] - 10.0, 3),
    ear=dict(outline=[r3(p) for p in EAR], holes=[r3(h) for h in holes], leg_x=1446.36, base_y=2386.15, leg_depth=140.0),
    roof=dict(flat_to_bend=770.0, length=910.0, back_width=820.81),
    ref=dict(svep=[r3(p) for p in np.array(svep.exterior.coords)[:-1]], tak=[r3(p) for p in np.array(tak.exterior.coords)[:-1]],
             tak_bend_y=2078.12, valsmall=[r3(p) for p in np.array(vm.exterior.coords)[:-1]]),
    fit=dict(svep_curve_residual_true=round(res_true, 4), svep_curve_residual_projected=round(res_p, 4),
             sidoskar_overlap_mm2=round(overlap0, 1), sidoskar_rotation_deg=round(math.degrees(th), 4)),
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump(tpl, fh, indent=1, ensure_ascii=False)
print('wrote', OUT)
