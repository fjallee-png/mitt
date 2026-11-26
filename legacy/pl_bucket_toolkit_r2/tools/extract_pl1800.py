"""Extract the PL1800 'pl 1800 s70 ny' templates (+ the sidoslit/half-moon from 'pl1800 nerskalad 6%' and the S70 ear from
'P1800 30mm S70 Grindar') into data/pl1800/templates.json.

Usage: python3 extract_pl1800.py <dir with the DXFs> <out json>
Expected files in <dir>: svep.dxf, sida.dxf, tak.dxf, takforstarkning_fram.dxf (HR delar/pl 1800 s70 ny),
nedre_slit_utan_ror.dxf, ovre_slit_utan_ror.dxf, halvmona.dxf (HR delar/pl1800 nerskalad 6%),
P1800_30mm_S70_Grindar.dxf (Nest Plans Databas), PL1800_MALL_2011-12-08_org.dxf (sweep 'Valsas' side view)."""
import sys, os, math, json
import numpy as np
import ezdxf
from ezdxf import path as ezpath
from shapely.geometry import Polygon, LineString
from shapely.ops import polygonize, unary_union

SRC, OUT = sys.argv[1], sys.argv[2]
TOL = 0.2


def ents(fn, layers=None):
    doc = ezdxf.readfile(os.path.join(SRC, fn)); res = []
    for e in doc.modelspace():
        if layers and e.dxf.layer not in layers: continue
        t = e.dxftype()
        if t == 'LINE':
            res.append(dict(k='L', p=[(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]))
        elif t == 'ARC':
            c = e.dxf.center; r = e.dxf.radius; a0 = e.dxf.start_angle; a1 = e.dxf.end_angle
            if a1 < a0: a1 += 360
            n = max(3, int(math.ceil((a1 - a0) / 1.0)) + 1)
            pts = [(c.x + r * math.cos(math.radians(a)), c.y + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
            res.append(dict(k='A', p=pts, c=(c.x, c.y), r=r, a0=a0, a1=a1))
        elif t == 'CIRCLE':
            res.append(dict(k='C', c=(e.dxf.center.x, e.dxf.center.y), r=e.dxf.radius))
        elif t in ('LWPOLYLINE', 'POLYLINE'):
            pts = [(v.x, v.y) for v in ezpath.make_path(e).flattening(0.01)]
            closed = e.closed if t == 'LWPOLYLINE' else e.is_closed
            if closed and pts[0] != pts[-1]: pts.append(pts[0])
            res.append(dict(k='P', p=pts, closed=closed, n=len(e) if t == 'LWPOLYLINE' else None))
        elif t in ('SPLINE', 'ELLIPSE'):
            res.append(dict(k='L', p=[(v.x, v.y) for v in e.flattening(0.01)]))   # open curve, chained like a line
    return res


def chain(segs):
    op = [s for s in segs if s['k'] in 'LAP' and not (s['k'] == 'P' and s.get('closed'))]
    loops = [s['p'] for s in segs if s['k'] == 'P' and s.get('closed')]
    used = [False] * len(op)
    close = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]) < TOL
    for i, s in enumerate(op):
        if used[i]: continue
        used[i] = True; path = list(s['p']); grown = True
        while grown and not close(path[0], path[-1]):
            grown = False
            for j, t in enumerate(op):
                if used[j]: continue
                q = t['p']
                if close(path[-1], q[0]): path += q[1:]
                elif close(path[-1], q[-1]): path += q[::-1][1:]
                elif close(path[0], q[-1]): path = q[:-1] + path
                elif close(path[0], q[0]): path = q[::-1][:-1] + path
                else: continue
                used[j] = True; grown = True; break
        loops.append(path)
    return loops


def biggest_closed(fn, layers=None):
    L = [l for l in chain(ents(fn, layers)) if math.hypot(l[0][0] - l[-1][0], l[0][1] - l[-1][1]) < TOL and len(l) > 3]
    return max(L, key=lambda l: Polygon(l).area)


T = {}
# ---------------- 01 Svep (s70 ny): outline, lip-centred, y = flat station from the lip; bend lines
sv = biggest_closed('svep.dxf')
A = np.array(sv); y0 = A[:, 1].min()
lip = A[np.abs(A[:, 1] - y0) < 1e-3]; xc = (lip[:, 0].min() + lip[:, 0].max()) / 2
A[:, 0] -= xc; A[:, 1] -= y0
T['svep_outline'] = np.round(A, 4).tolist()
bl = sorted({round(s['p'][0][1] - y0, 3) for s in ents('svep.dxf') if s['k'] == 'L' and abs(s['p'][0][1] - s['p'][1][1]) < 1e-6
             and 0.5 < s['p'][0][1] - y0 < A[:, 1].max() - 120})
T['svep_bend_lines'] = bl
poly = Polygon(A)
L_flat = float(A[:, 1].max())
def widths(t):
    ln = LineString([(-3000, t), (3000, t)]); g = poly.intersection(ln)
    xs = [c[0] for c in (g.coords if g.geom_type == 'LineString' else [p for gg in g.geoms for p in gg.coords])]
    return min(xs), max(xs)
st = np.round(np.arange(0.5, L_flat - 0.4, 2.0), 3)
W = np.array([widths(t) for t in st])
T['svep_stations'] = st.tolist(); T['svep_xl'] = np.round(W[:, 0], 4).tolist(); T['svep_xr'] = np.round(W[:, 1], 4).tolist()
T['svep_length'] = L_flat; T['svep_lip_width'] = float(lip[:, 0].max() - lip[:, 0].min())
# ---------------- 03 Sida (s70 ny): key points + contour, native flat frame
sd = ents('sida.dxf')
T['sida_outline'] = np.round(np.array(biggest_closed('sida.dxf')), 4).tolist()
T['sida_pts'] = dict(A=[2114.59, 1422.64], B=[2578.99, 1415.50], Cc=[3227.40, 1925.22], D=[3246.71, 2014.80], Ept=[2783.65, 2119.34],
                     F1=[2783.97, 2066.17], F2=[2782.49, 2058.76], F3=[2671.90, 1777.40], F4=[2579.63, 1671.96])
arc = [s for s in sd if s['k'] == 'A'][0]
T['sida_front_arc'] = dict(c=list(arc['c']), r=arc['r'], a0=arc['a0'], a1=arc['a1'])
# exact key points from the entities (snap the typed values above to the nearest line ends)
ends = np.array([q for s in sd if s['k'] == 'L' for q in s['p']])
for k, v in list(T['sida_pts'].items()):
    i = int(np.argmin(np.linalg.norm(ends - np.array(v), axis=1))); T['sida_pts'][k] = np.round(ends[i], 4).tolist()
# ---------------- 02 Tak (s70 ny)
tk = np.array(biggest_closed('tak.dxf'))
ys = sorted(set(np.round(tk[:, 1], 2)))
def wy(P, y): q = P[np.abs(P[:, 1] - y) < 0.2]; return float(q[:, 0].max() - q[:, 0].min())
bend_y = [s['p'][0][1] for s in ents('tak.dxf') if s['k'] == 'L' and abs(s['p'][0][1] - s['p'][1][1]) < 1e-6
          and tk[:, 1].min() + 1 < s['p'][0][1] < tk[:, 1].max() - 1][0]
T['tak'] = dict(back=wy(tk, tk[:, 1].min()), bend=float(np.ptp(tk[np.abs(tk[:, 1] - bend_y) < 0.5][:, 0])), flange_edge=wy(tk, tk[:, 1].max()),
                main=float(bend_y - tk[:, 1].min()), flange=float(tk[:, 1].max() - bend_y))
# ---------------- 05 Takförstärkning fram (s70 ny)
tf = np.array(biggest_closed('takforstarkning_fram.dxf'))
bend_y = [s['p'][0][1] for s in ents('takforstarkning_fram.dxf') if s['k'] == 'L' and abs(s['p'][0][1] - s['p'][1][1]) < 1e-6
          and tf[:, 1].min() + 1 < s['p'][0][1] < tf[:, 1].max() - 1][0]
corner = tf[np.abs(tf[:, 1] - bend_y) < 0.3]
T['takf'] = dict(edge_hi=wy(tf, tf[:, 1].max()), bend=float(np.ptp(corner[:, 0])), edge_lo=wy(tf, tf[:, 1].min()),
                 leg_hi=float(tf[:, 1].max() - bend_y), leg_lo=float(bend_y - tf[:, 1].min()))
# ---------------- 06 sidoslit (nerskalad 6%: nedre + övre), moved into the s70 ny side frame by the shared R207.9 front arc
c_s = np.array(T['sida_front_arc']['c'])
ov = [s for s in ents('ovre_slit_utan_ror.dxf') if s['k'] == 'A' and abs(s['r'] - 207.9) < 0.01][0]
sh_ov = c_s - np.array(ov['c'])
T['slit_ovre'] = np.round(np.array(biggest_closed('ovre_slit_utan_ror.dxf')) + sh_ov, 4).tolist()
# nedre: no shared arc; placed so that its split edge (113.2 long, -57.75°) lies on the övre's split edge
def split_edge(fn):
    L = [s for s in ents(fn) if s['k'] == 'L' and 112.5 < math.hypot(s['p'][1][0] - s['p'][0][0], s['p'][1][1] - s['p'][0][1]) < 114.0]
    q = sorted([np.array(L[0]['p'][0]), np.array(L[0]['p'][1])], key=lambda v: v[1])
    return q                                                        # [lower end, upper end]
so, sn = split_edge('ovre_slit_utan_ror.dxf'), split_edge('nedre_slit_utan_ror.dxf')
sh_nd = ((so[0] + sh_ov) - sn[0] + (so[1] + sh_ov) - sn[1]) / 2
T['slit_nedre'] = np.round(np.array(biggest_closed('nedre_slit_utan_ror.dxf')) + sh_nd, 4).tolist()
T['slit_note'] = ('övre placed on the shared R207.9 front arc; nedre placed on the övre split edge (end mismatch %.2f mm)'
                  % float(np.linalg.norm((so[0] + sh_ov - sn[0]) - (so[1] + sh_ov - sn[1]))))
# ---------------- 04 half-moon (nerskalad 6%), native frame
T['halvmona'] = np.round(np.array(biggest_closed('halvmona.dxf')), 4).tolist()
# ---------------- S70 ear (P1800 30 mm): lower ear of the nest; frame: origin front pin centre, u along the pin line
# towards the rear pin, v away from the seat edge (into the ear body)
doc = ezdxf.readfile(os.path.join(SRC, 'P1800_30mm_S70_Grindar.dxf'))
ear = None; holes = []
for e in doc.modelspace().query('LWPOLYLINE[layer=="I"]'):
    pts = e.get_points('xyb')
    if len(pts) == 17 and min(p[1] for p in pts) < -1000 and ear is None: ear = e
    if e.closed and len(pts) == 4 and max(p[1] for p in pts) < -750:
        xs = [p[0] for p in pts]; ys_ = [p[1] for p in pts]
        holes.append(((min(xs) + max(xs)) / 2, (min(ys_) + max(ys_)) / 2, (max(xs) - min(xs)) / 2))
holes = sorted({(round(h[0], 3), round(h[1], 3), round(h[2], 3)) for h in holes}, key=lambda h: -h[1])
P = [(v.x, v.y) for v in ezpath.make_path(ear).flattening(0.01)]
P = np.array(P); front = np.array(holes[0][:2]); rear = np.array(holes[1][:2])
u = (rear - front) / np.linalg.norm(rear - front); v = np.array([u[1], -u[0]])
seat_pt = np.array([-445.108, -1495.000])
if (seat_pt - front) @ v < 0: v = -v
loc = np.stack([(P - front) @ u, (P - front) @ v], 1)
T['s70_ear'] = dict(outline=np.round(loc, 4).tolist(), hole_r=holes[0][2], cc=float(np.linalg.norm(rear - front)),
                    seat_v=float((seat_pt - front) @ v), note='u: front pin -> rear pin; v: from the pin line towards the seat edge')
# ---------------- MALL 2011 sweep side view ('Valsas'), mid-surface
T['profile'] = dict(lip_mid=[2255.982, -6968.734], a_floor_deg=12.0, Lf=584.587, C=[2728.574, -6380.395], Rm=477.225, th0_deg=282.0,
                    dth_deg=78.0, Lb_mall=261.617, t_drawn=9.45)
json.dump(T, open(OUT, 'w'))
print('svep', T['svep_lip_width'], T['svep_length'], 'bend lines', T['svep_bend_lines'])
print('sida', T['sida_pts'])
print('tak', T['tak']); print('takf', T['takf'])
print('ear cc', T['s70_ear']['cc'], 'hole r', T['s70_ear']['hole_r'], 'seat_v', T['s70_ear']['seat_v'])
