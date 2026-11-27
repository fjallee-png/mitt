"""VA900 stor mock-up from the shop's part DXFs: fits the sidoskär and sidoslit onto the side, then builds svep, sidor,
sidoskär, sidoslit, the bent roof and S70 ears in 3D, lists masses and clashes and renders four views.

    python -I tools/va_stor_mockup.py DIR OUT.png

DIR holds (Drive, Part Databas 2026-11-12): pd_va900_stor_sida.dxf, pd_va900_sidoskar.dxf, pd_va900_sidoslit.dxf
(downloaded from "va 900 stor sida", "va 900 sidoskär", "va 900 sidoslit"). Assumptions are in docs/families/va.md
("VA900 stor: plates and assembly"); this is the hypothesis shown to Filip, not the family builder.
"""
import sys, os, math, itertools, numpy as np, ezdxf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ezdxf import path as ezpath
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import polygonize, unary_union, snap
from bucketgen.geom.cad import face, prism, common, cut, fuse, halfspace, volume, bbox, poly_segs, mirror_x
from bucketgen.geom.occ_util import tris
D, OUT = sys.argv[1], sys.argv[2]


def outline(fn, layer='I'):
    msp = ezdxf.readfile(fn).modelspace()
    ls = [LineString([(v.x, v.y) for v in ezpath.make_path(e).flattening(0.01)]) for e in msp
          if e.dxftype() in ('LINE', 'ARC', 'LWPOLYLINE') and e.dxf.layer == layer]
    u = unary_union(ls)
    ps = list(polygonize(u))
    if not ps:
        u = unary_union([snap(l, u, 0.05) for l in ls])
        ps = list(polygonize(u))
    return max(ps, key=lambda p: p.area)


# ---------------------------------------------------------------- fit the sidoskär and sidoslit onto the side
def isect(p1, d1, p2, d2):
    A = np.array([d1, -d2]).T; t = np.linalg.solve(A, p2 - p1); return p1 + t[0] * d1
unit = lambda v: v / np.linalg.norm(v)
side = outline(os.path.join(D, 'pd_va900_stor_sida.dxf'))
sk = outline(os.path.join(D, 'pd_va900_sidoskar.dxf'))
sl = outline(os.path.join(D, 'pd_va900_sidoslit.dxf'))
print('areas: side %.0f  sidoskar %.0f  sidoslit %.0f mm2' % (side.area, sk.area, sl.area))
# side front edge: vertical (4694.88,1582.25)->(4697.17,1156.08); slope (4503.26,799.12)->(3827.45,571.04)
sv0, sv1 = np.array([4694.88, 1582.25]), np.array([4697.17, 1156.08]); ss0, ss1 = np.array([4503.26, 799.12]), np.array([3827.45, 571.04])
# sidoskar outer edge: vertical (3638.20,1778.01)->(3638.77,1350.26); slope (3448.00,987.98)->(2773.64,762.39)
kv0, kv1 = np.array([3638.20, 1778.01]), np.array([3638.77, 1350.26]); ks0, ks1 = np.array([3448.00, 987.98]), np.array([2773.64, 762.39])
cs = isect(sv0, unit(sv1 - sv0), ss0, unit(ss1 - ss0)); ck = isect(kv0, unit(kv1 - kv0), ks0, unit(ks1 - ks0))
ang = lambda a, b: math.degrees(math.acos(np.clip(unit(a) @ unit(b), -1, 1)))
print('corner angle side %.3f  sidoskar %.3f deg' % (ang(sv0 - cs, ss1 - cs), ang(kv0 - ck, ks1 - ck)))
# rotation: align bisectors
bs = unit(unit(sv0 - cs) + unit(ss1 - cs)); bk = unit(unit(kv0 - ck) + unit(ks1 - ck))
th = math.atan2(bs[1], bs[0]) - math.atan2(bk[1], bk[0]); R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
T = lambda P: (R @ (np.asarray(P) - ck).T).T + cs
skT = Polygon(T(np.array(sk.exterior.coords)))
print('sidoskar rotation %.3f deg, translation corner %s -> %s' % (math.degrees(th), ck.round(2), cs.round(2)))
ov = skT.intersection(side).area
print('overlap sidoskar/side %.0f mm2 (%.1f %% of sidoskar)' % (ov, 100 * ov / sk.area))
# distances of sidoskar outline points to the side outline, along the shared edge
for name, P in (('vertical', np.linspace(T(kv0), T(kv1), 5)), ('slope', np.linspace(T(ks0), T(ks1), 5))):
    print('  %-8s' % name, ' '.join('%.2f' % side.exterior.distance(Point(p)) for p in P))
# corner region: sample the sidoskar arc points
arcs = [p for p in np.array(sk.exterior.coords) if 3448 <= p[0] <= 3639 and 987 <= p[1] <= 1351]
d = [side.exterior.distance(Point(T(p))) for p in arcs]
print('  corner arc gap: max %.2f mean %.2f (n %d)' % (max(d), np.mean(d), len(d)))
print('sidoskar extents in side frame:', np.array(skT.bounds).round(1), ' side:', np.array(side.bounds).round(1))
# sidoslit: concentric with the svep curve (side centre 4694.98,1112.47 R574.83); sidoslit outer R604.9 centre (6071.46,1061.45)
sh = np.array([4694.98 - 6071.46, 1112.47 - 1061.45]); slT = Polygon(np.array(sl.exterior.coords) + sh)
print('sidoslit shift %s ; bottom at y %.2f (svep inner 537.62, outer %.2f)' % (sh.round(2), slT.bounds[1], 537.62 - 10))
print('  overlap sidoslit/side %.0f mm2 ; sidoslit/sidoskar %.0f mm2 ; front x %.1f (side tip 3804.3)' % (slT.intersection(side).area, slT.intersection(skT).area, slT.bounds[0]))
R_, sh = R, sh
# ---------------------------------------------------------------- 3D mock-up
U0, V0 = 3804.30, 537.62                         # side tip / svep inner floor in the side DXF
yz = lambda P: np.c_[np.asarray(P)[:, 0] - U0, np.asarray(P)[:, 1] - V0]
side2 = yz(np.array(outline(os.path.join(D, 'pd_va900_stor_sida.dxf')).exterior.coords))
sk2 = yz((R_ @ (np.array(outline(os.path.join(D, 'pd_va900_sidoskar.dxf')).exterior.coords) - ck).T).T + cs)
sl2 = yz(np.array(outline(os.path.join(D, 'pd_va900_sidoslit.dxf')).exterior.coords) + sh)
T = 10.0; T_SK, T_SL = 25.0, 15.0
b, c, X0 = -0.02701, 0.0172, 875.60 / 2           # outer face half-width X = X0 + b*Y + c*Z (sides flush on the svep)
n_out = np.array([1.0, -b, -c]); kn = np.linalg.norm(n_out); n_out /= kn
def plane_slab(off0, off1):                       # between the planes X - bY - cZ = X0 + off*kn
    p0 = np.array([X0, 0, 0]) + off0 * n_out; p1 = np.array([X0, 0, 0]) + off1 * n_out
    return common(halfspace(p0, n_out), halfspace(p1, -n_out))
def yz_solid(P2, x0=0.0, x1=900.0):
    pts = [np.array([x0, p[0], p[1]]) for p in P2[:-1]]
    return prism(face(poly_segs(pts)), (x1 - x0, 0, 0))
parts = {}
side = common(yz_solid(side2), plane_slab(-T, 0)); parts['03 Sida'] = side
parts['12 Sidoskär'] = common(yz_solid(sk2), plane_slab(-T, -T + T_SK))
parts['06 Sidoslit'] = common(yz_solid(sl2), plane_slab(0, T_SL))
# svep: floor 0..Ya, arc Ri about (Ya, Ri), back to the roof line
Ri = 574.83; Ya = 4694.98 - U0; Yb = Ya + Ri; Zc = 1112.47 - V0
top_c = np.array([5269.81 - U0, 1329.17 - V0]); top_f = np.array([4694.88 - U0, 1582.25 - V0])
d = (top_f - top_c) / np.linalg.norm(top_f - top_c); nu = np.array([d[1], -d[0]])     # roof line dir (forward-up) / up normal
def svep_profile():
    inner = [(0.0, 0.0)] + [(Ya + Ri * math.sin(a), Zc - Ri * math.cos(a)) for a in np.linspace(0, math.pi / 2, 46)] + [(Yb, top_c[1] + 40)]
    outer = [(Yb + T, top_c[1] + 40)] + [(Ya + (Ri + T) * math.sin(a), Zc - (Ri + T) * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 46)] + [(0.0, -T)]
    return np.array(inner + outer + [inner[0]])
sv = common(yz_solid(svep_profile(), -900, 900), plane_slab(-2000, 0))
sv = common(sv, mirror_x(plane_slab(-2000, 0)))
roof_half = halfspace(np.array([0, *top_c]), np.array([0, -nu[0], -nu[1]]))   # keep below the roof underside
parts['01 Svep'] = common(sv, roof_half)
# bent tak: inner face on the roof line from the svep's outer face, flat to the bend, 90 deg down, flange 140 (sharp corner)
tak_pts = [(4009.27, 1308.12), (4830.09, 1308.12), (4851.61, 1988.12), (4845.89, 2218.12), (3994.67, 2218.12), (3987.75, 1988.12)]
L_flat = 770.0; L_fl = 910.0 - 770.0; xc_t = (4009.27 + 4830.09) / 2
s0 = -T / abs(d[0])                              # back end over the svep's top (along the roof line)
def tak_piece(s_a, s_b, origin, ds, dn):
    poly = Polygon(tak_pts).intersection(Polygon([(-1e4, 1308.12 + s_a), (1e4, 1308.12 + s_a), (1e4, 1308.12 + s_b), (-1e4, 1308.12 + s_b)]))
    P = np.array(poly.exterior.coords)[:-1]
    pts = [np.array([p[0] - xc_t, *(origin + (p[1] - 1308.12 - s_a) * ds)]) for p in P]
    return prism(face(poly_segs(pts)), (0, *(dn * T)))
o_back = top_c + s0 * d
parts['02 Tak'] = fuse(tak_piece(0, L_flat, o_back, d, nu), tak_piece(L_flat, 910.0, o_back + L_flat * d, -nu, d))
# S70 ears (bent-roof version): bottom straight on the tak top, front leg against the flange; inside 452, t30
ear_pts = np.array([(2136.36, 2386.15), (1466.36, 2386.15), (1446.36, 2366.15), (1446.36, 2246.15), (1330, 2420), (1318.86, 2505.63),
                    (1350, 2560), (1413.36, 2571.72), (1588.86, 2506.15), (1788.86, 2506.15), (1964.36, 2571.72), (2040, 2560),
                    (2058.86, 2506.15), (2058.86, 2480.96), (2128.60, 2417.15), (2136.36, 2401.34)])
corner_top = o_back + L_flat * d + T * nu          # outer corner of the bend on the tak's top side
def ear_solid(x0, x1):
    pts = []
    for p in ear_pts:
        h_ = p[1] - 2386.15                        # DXF +x runs backwards along the roof (-d)
        q = corner_top + T * d + (p[0] - 1446.36) * (-d) + h_ * nu   # leg inner face on the flange outer face
        pts.append(np.array([x0, *q]))
    return prism(face(poly_segs(pts)), (x1 - x0, 0, 0))
EI, ET = 452.0, 30.0
parts['08 Öra'] = ear_solid(EI / 2, EI / 2 + ET)
mir = {k: mirror_x(v) for k, v in parts.items() if k not in ('01 Svep', '02 Tak')}
allp = list(parts.items()) + [(k + ' (V)', v) for k, v in mir.items()]
print('%-22s %10s %8s  bbox' % ('part', 'cm3', 'kg'))
for k, v in allp:
    lo, hi = bbox(v); print('%-22s %10.0f %8.1f  %s %s' % (k, volume(v) / 1e3, volume(v) * 7.85e-6, lo.round(1), hi.round(1)))
print('total %.1f kg' % sum(volume(v) * 7.85e-6 for _, v in allp))
print('clashes > 1 cm3:')
for (a, A), (b_, B) in itertools.combinations(allp, 2):
    (a0, a1), (b0, b1) = bbox(A), bbox(B)
    if (a1 < b0 - 1).any() or (b1 < a0 - 1).any(): continue
    v = volume(common(A, B)) / 1e3
    if v > 1: print('   %-20s x %-20s %8.1f cm3' % (a, b_, v))
col = {'01': '#8fa3a3', '02': '#c9864a', '03': '#4f7fb8', '06': '#c0392b', '08': '#3d8b4f', '12': '#e8a317'}
names = {'01': '01 Svep HX10', '02': '02 Tak bockat HX10', '03': '03 Sida HX10', '06': '06 Sidoslit HX15', '08': '08 S70 öra (t30?)',
         '12': '12 Sidoskär HX25'}
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch
mesh = [(tris(v, 2.0), col[k[:2]]) for k, v in allp]
allpts = np.concatenate([t.reshape(-1, 3) for t, _ in mesh]); lo, hi = allpts.min(0), allpts.max(0); cc = (lo + hi) / 2; r = (hi - lo).max() / 2 * 0.62
light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
views = [(22, -60, 'Snett framifrån'), (0, 0, 'Från sidan'), (0, -90, 'Framifrån'), (30, 130, 'Snett bakifrån')]
fig = plt.figure(figsize=(14, 12), dpi=100)
for i, (el, az, lab) in enumerate(views):
    ax = fig.add_subplot(2, 2, i + 1, projection='3d')
    for t, c_ in mesh:
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(nrm, axis=1, keepdims=True); ln[ln == 0] = 1; nrm /= ln
        fc = np.clip(np.array(matplotlib.colors.to_rgb(c_))[None, :] * (0.35 + 0.65 * np.abs(nrm @ light))[:, None], 0, 1)
        ax.add_collection3d(Poly3DCollection(t, facecolors=fc, edgecolors='none'))
    ax.set_xlim(cc[0] - r, cc[0] + r); ax.set_ylim(cc[1] - r, cc[1] + r); ax.set_zlim(cc[2] - r, cc[2] + r)
    ax.view_init(elev=el, azim=az); ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.set_title(lab, fontsize=13)
fig.legend(handles=[Patch(color=col[k], label=names[k]) for k in sorted(col)], loc='lower center', ncol=3, fontsize=12, frameon=False)
fig.suptitle('VA900 stor – första sammanställning ur detaljfilerna (förslag, ej verifierad)', fontsize=15)
fig.tight_layout(rect=(0, 0.06, 1, 0.96)); fig.savefig(OUT, facecolor='white'); print('wrote', OUT)
