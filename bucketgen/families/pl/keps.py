"""09 Keps built by rule (replaces toolkit r2's length-scaled V2 STEP; rule as written in the skill for r3).

Rule (Filip, Nov 2026):
  * V2's cross-section (Filip's 'Overfill protection and Coupler V2.step': t10, two legs, Ri 13 bend) extruded to length;
    length = side plates' outer planes - 8 (measured at the V2 attachment point)
  * V2's end taper on the second leg, its virtual corner on the outer stag mid-plane (in V2 exactly +-467.5);
    V2's taper falls 100 mm over 275 mm (19.98 deg, 'the 20 deg taper') - the angle is kept, never scaled
  * R15 rounds where V2 has them (leg-1 end corners, both ends of each taper, slot mouths)
  * one slot per ear in the ear's plane, open at leg 1's free edge: ear + 2 mm each side, bottom 2 mm past the ear's
    deepest point or V2's 72.4 depth, whichever is deeper
Everything is constructed in V2's local frame (section in x-y, length along z, keps centre at z = 192.5) and placed with
the same transform as the V2 STEP, so a rebuild at V2's own parameters reproduces V2 (tools/check_keps.py).
"""
import math

import numpy as np
from OCP.gp import gp_Trsf
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

from ...geom.cad import face, prism, cut, common, transform, volume, wire

# ---- V2 constants measured from keps_v2.step (solid 8), V2 local frame; see tools/check_keps.py
V2 = dict(
    length=1485.0, z_mid=192.5, t=10.0, ri=13.0, bend_centre=(-31.0801099684181, -50.802757071755),
    # leg 1 (carries the slots, at 75.000 deg): inner face from the bend tangent to the free edge, and the outer face
    leg1_inner=((-18.523074226660178, -54.167404658087904), (18.548257868554536, 84.18469022551272)),
    leg1_outer=((-8.863815963769497, -56.7555951091131), (28.207516131445217, 81.59649977448751)),
    # leg 2 (carries the end tapers, at 200.000 deg; 55 deg bend)
    leg2_inner=((-26.633848105184356, -63.01876114197175), (-157.37973635810968, -110.60637271873189)),
    leg2_outer=((-23.213646671927567, -72.41568734983086), (-153.95953492485316, -120.00329892659113)),
    taper_corner=467.5, taper_drop=100.0, taper_run=275.0, r_round=15.0,
    slot_depth=72.4132795759, slot_clear=2.0, ear_planes=((0.0, 20.0), (365.0, 385.0)),   # 'V2's 72.4' measured exactly
)


def _P(v):
    return np.asarray(v, float)


class _Leg:
    """Plane frame of one keps leg: point(s, z, h) = P0 + s u + z ez + h n (h from the inner to the outer face)."""

    def __init__(self, inner, outer, t):
        self.P0 = _P(inner[0])
        d = _P(inner[1]) - self.P0
        self.s_free = float(np.linalg.norm(d))
        u = d / self.s_free
        self.u = np.array([u[0], u[1], 0.0])
        n = _P(outer[1]) - _P(inner[1])
        n = n / np.linalg.norm(n)
        self.n = np.array([n[0], n[1], 0.0])
        self.t = t

    def pt(self, s, z, h):
        return np.array([self.P0[0], self.P0[1], 0.0]) + s * self.u + np.array([0, 0, z]) + h * self.n

    def cutter(self, segs_sz):
        """Prism through the leg thickness (+1 mm each side) from a closed (s, z) outline of ('L'|'A', pts...) segments."""
        segs = [(s[0],) + tuple(self.pt(q[0], q[1], -1.0) for q in s[1:]) for s in segs_sz]
        return prism(face(segs), (self.t + 2.0) * self.n)


def _arc_mid(c, r, a0, a1):
    am = math.radians((a0 + a1) / 2)
    return (c[0] + r * math.cos(am), c[1] + r * math.sin(am))


def section(ri=V2['ri'], t=V2['t'], keep='outer'):
    """V2's section for a bend inner radius ri and plate thickness t. keep='outer' keeps V2's outer faces (its outer
    mould line: the slotted S60/S70 keps); keep='inner' keeps its inner faces (the plain-ear keps, Filip round 14: leg 1's
    upper face is the roof-top plane the ears sit on, so a thinner keps keeps that face, round 25: S40 t6). The free
    edges stay square; the bend centre slides along the bisector, the tangent points along the legs. section() is V2."""
    if abs(ri - V2['ri']) < 1e-12 and abs(t - V2['t']) < 1e-12:
        return {k: V2[k] for k in ('leg1_inner', 'leg1_outer', 'leg2_inner', 'leg2_outer', 'bend_centre')} | dict(ri=ri, t=t)
    l1i, l1o, l2i, l2o = (np.array(V2[k], float) for k in ('leg1_inner', 'leg1_outer', 'leg2_inner', 'leg2_outer'))
    unit = lambda v: v / np.linalg.norm(v)
    n1, n2 = unit(l1i[1] - l1o[1]), unit(l2i[1] - l2o[1])           # outer -> inner face (V2's free edges are square)
    if keep == 'inner':
        e1i, e2i = l1i[1], l2i[1]
        e1o, e2o = e1i - t * n1, e2i - t * n2
    else:
        e1o, e2o = l1o[1], l2o[1]
        e1i, e2i = e1o + t * n1, e2o + t * n2
    d1 = unit(l1i[1] - l1i[0])                                        # along each leg, towards its free edge
    d2 = unit(l2i[1] - l2i[0])
    M = np.array([d1, -d2]).T
    a, _ = np.linalg.solve(M, e2o - e1o)
    Ko = e1o + a * d1                                                 # virtual corner of the outer faces
    bis = (d1 + d2) / np.linalg.norm(d1 + d2)
    half = math.acos(float(np.clip(d1 @ d2, -1, 1))) / 2
    C = Ko + (ri + t) / math.sin(half) * bis
    foot = lambda P, d: P + ((C - P) @ d) * d
    return dict(leg1_inner=(tuple(foot(e1i, d1)), tuple(e1i)), leg1_outer=(tuple(foot(e1o, d1)), tuple(e1o)),
                leg2_inner=(tuple(foot(e2i, d2)), tuple(e2i)), leg2_outer=(tuple(foot(e2o, d2)), tuple(e2o)),
                bend_centre=tuple(C), ri=ri, t=t)


def _section_face(z0, ri=V2['ri'], t=V2['t'], keep='outer'):
    def p(v):
        return np.array([v[0], v[1], z0])
    S = section(ri, t, keep)
    c = S['bend_centre']
    l1i, l1o, l2i, l2o = S['leg1_inner'], S['leg1_outer'], S['leg2_inner'], S['leg2_outer']

    def arc(a, b, r):
        a0 = math.degrees(math.atan2(a[1] - c[1], a[0] - c[0]))
        a1 = math.degrees(math.atan2(b[1] - c[1], b[0] - c[0]))
        if abs(a1 - a0) > 180:
            a1 += 360 if a1 < a0 else -360
        return ('A', p(a), p(_arc_mid(c, r, a0, a1)), p(b))
    segs = [('L', p(l1i[0]), p(l1i[1])), ('L', p(l1i[1]), p(l1o[1])), ('L', p(l1o[1]), p(l1o[0])),
            arc(l1o[0], l2o[0], ri + S['t']),
            ('L', p(l2o[0]), p(l2o[1])), ('L', p(l2o[1]), p(l2i[1])), ('L', p(l2i[1]), p(l2i[0])),
            arc(l2i[0], l1i[0], ri)]
    return face(segs)


def legs(ri=V2['ri'], t=V2['t'], keep='outer'):
    S = section(ri, t, keep)
    return _Leg(S['leg1_inner'], S['leg1_outer'], S['t']), _Leg(S['leg2_inner'], S['leg2_outer'], S['t'])


def bend_angle_deg():
    """Deflection of V2's bend (legs at 75 and 200 deg -> 55 deg)."""
    L1, L2 = legs()
    return 180.0 - math.degrees(math.acos(float(np.clip(L1.u @ L2.u, -1, 1))))


def cut_regions(length, taper_corner, slots, z_mid=V2['z_mid'], r=V2['r_round'], drop=V2['taper_drop'], run=V2['taper_run'],
                ri=V2['ri'], t=V2['t'], keep='outer'):
    """Every material removal of the keps rule as a closed (s, z) outline on its leg: [(leg 1|2, segments), ...].
    One definition for both the solid (cut through the leg thickness) and the flat (mapped into developed coordinates).
    Every feature is placed from a free edge, so the bend radius does not move it."""
    L1, L2 = legs(ri, t, keep)
    z0, z1 = z_mid - length / 2, z_mid + length / 2
    m = 30.0                                               # overshoot past the free edge / end faces
    out = []
    # leg 1: R15 end corners (free edge x end faces)
    sf = L1.s_free
    for ze, sg in ((z1, 1.0), (z0, -1.0)):
        c = (sf - r, ze - sg * r)
        a_end = (sf - r, ze)
        a_edge = (sf, ze - sg * r)
        mid = (c[0] + r * math.cos(math.radians(45)), c[1] + sg * r * math.sin(math.radians(45)))
        out.append((1, [('A', a_end, mid, a_edge), ('L', a_edge, (sf + m, ze - sg * r)), ('L', (sf + m, ze - sg * r), (sf + m, ze + sg * m)),
                        ('L', (sf + m, ze + sg * m), (sf - r, ze + sg * m)), ('L', (sf - r, ze + sg * m), a_end)]))
    # leg 1: slots with R15 mouth rounds
    for za, zb, depth in slots:
        sb = sf - depth
        ca, cb = (sf - r, za - r), (sf - r, zb + r)
        ma = (ca[0] + r * math.cos(math.radians(45)), ca[1] + r * math.sin(math.radians(45)))
        mb = (cb[0] + r * math.cos(math.radians(-45)), cb[1] + r * math.sin(math.radians(-45)))
        out.append((1, [('L', (sf + m, za - r), (sf, za - r)), ('A', (sf, za - r), ma, (sf - r, za)), ('L', (sf - r, za), (sb, za)),
                        ('L', (sb, za), (sb, zb)), ('L', (sb, zb), (sf - r, zb)), ('A', (sf - r, zb), mb, (sf, zb + r)),
                        ('L', (sf, zb + r), (sf + m, zb + r)), ('L', (sf + m, zb + r), (sf + m, za - r))]))
    # leg 2: end tapers through the virtual corner on the free edge, R15 at both ends of each taper
    th = math.atan2(drop, run)
    st, ct = math.sin(th), math.cos(th)
    s2 = L2.s_free
    for ze, sg in ((z1, 1.0), (z0, -1.0)):
        zc = z_mid + sg * taper_corner
        c1 = (s2 - r, zc + sg * r * (ct - 1) / st)            # free-edge round, tangent to the taper line
        t1_edge = (s2, c1[1])
        t1_tap = (c1[0] + r * ct, c1[1] + sg * r * st)
        s_c2 = s2 - (r + (sg * (ze - zc) - r) * st) / ct      # end round: centre r below the end face
        c2 = (s_c2, ze - sg * r)
        t2_end = (s_c2, ze)
        t2_tap = (c2[0] + r * ct, c2[1] + sg * r * st)
        mid1 = _mid_on_arc(c1, r, t1_edge, t1_tap)
        mid2 = _mid_on_arc(c2, r, t2_tap, t2_end)
        out.append((2, [('L', t1_edge, (s2 + m, c1[1])), ('L', (s2 + m, c1[1]), (s2 + m, ze + sg * m)),
                        ('L', (s2 + m, ze + sg * m), (s_c2, ze + sg * m)), ('L', (s_c2, ze + sg * m), t2_end),
                        ('A', t2_end, mid2, t2_tap), ('L', t2_tap, t1_tap), ('A', t1_tap, mid1, t1_edge)]))
    return out, th


def keps_local(length, taper_corner, slots, z_mid=V2['z_mid'], r=V2['r_round'], drop=V2['taper_drop'], run=V2['taper_run'],
               ri=V2['ri'], t=V2['t'], keep='outer'):
    """Rule-built keps in V2's local frame.

    length: overall length; taper_corner: distance of the taper's virtual corner from the keps centre (outer stag mid-plane);
    slots: list of (z0, z1, depth) in local z (slot walls) with depth measured from leg 1's free edge."""
    z0 = z_mid - length / 2
    body = prism(_section_face(z0, ri, t, keep), (0, 0, length))
    L = dict(zip((1, 2), legs(ri, t, keep)))
    regions, th = cut_regions(length, taper_corner, slots, z_mid, r, drop, run, ri, t, keep)
    for leg, segs in regions:
        body = cut(body, L[leg].cutter(segs))
    return body, dict(length=length, taper_corner=taper_corner, taper_deg=math.degrees(th), ri=ri, t=t,
                      slots=[[round(a, 3), round(b, 3), round(dp, 3)] for a, b, dp in slots])


# ------------------------------------------------------------------------------------------------ flat (cut data)
def _arc_pts(p0, pm, p1, step_deg=3.0):
    """Points on the circular arc p0 -> pm -> p1 (excluding p0), at most step_deg apart."""
    (x1, y1), (x2, y2), (x3, y3) = p0, pm, p1
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1 ** 2 + y1 ** 2) * (y2 - y3) + (x2 ** 2 + y2 ** 2) * (y3 - y1) + (x3 ** 2 + y3 ** 2) * (y1 - y2)) / d
    uy = ((x1 ** 2 + y1 ** 2) * (x3 - x2) + (x2 ** 2 + y2 ** 2) * (x1 - x3) + (x3 ** 2 + y3 ** 2) * (x2 - x1)) / d
    rad = math.hypot(x1 - ux, y1 - uy)
    a0, am, a1 = (math.atan2(y - uy, x - ux) for x, y in (p0, pm, p1))
    def ccw(a, b):
        return (b - a) % (2 * math.pi)
    sweep = ccw(a0, a1) if ccw(a0, am) <= ccw(a0, a1) else -ccw(a1, a0)
    n = max(2, int(abs(math.degrees(sweep)) / step_deg) + 1)
    return [(ux + rad * math.cos(a0 + sweep * i / n), uy + rad * math.sin(a0 + sweep * i / n)) for i in range(1, n + 1)]


def _region_polygon(segs, mapping):
    from shapely.geometry import Polygon
    pts = [mapping(segs[0][1])]
    for s in segs:
        if s[0] == 'L':
            pts.append(mapping(s[2]))
        else:
            pts += [mapping(q) for q in _arc_pts(s[1], s[2], s[3])]
    return Polygon(pts).buffer(0)


def keps_flat(length, taper_corner, slots, ri, k, notch_hulls=(), z_mid=V2['z_mid'], t=V2['t'], keep='outer'):
    """Cut-ready flat of the rule-built keps, developed with the bend tooling's Ri/K.

    Flat frame: x = z (along the keps), y = 0 at leg 1's free edge, across leg 1, the bend zone (BA = theta (Ri + K t)) and
    leg 2. Leg features map (s1, z) -> (z, s1_free - s1) and (s2, z) -> (z, s1_free + BA + s2). notch_hulls: leg-1 (s, z)
    polygons removed after the rule (sidoslit notches), already the union over both faces.
    Returns dict(poly, bend=(p0, p1), BA, y_bend, width)."""
    from shapely.geometry import Polygon, box
    L1, L2 = legs(ri, t, keep)
    th = math.radians(bend_angle_deg())
    BA = th * (ri + k * t)
    s1f, s2f = L1.s_free, L2.s_free
    z0, z1 = z_mid - length / 2, z_mid + length / 2
    m1 = lambda q: (q[1], s1f - q[0])
    m2 = lambda q: (q[1], s1f + BA + q[0])
    flat = box(z0, 0.0, z1, s1f + BA + s2f)
    regions, _ = cut_regions(length, taper_corner, slots, z_mid, ri=ri, t=t, keep=keep)
    for leg, segs in regions:
        flat = flat.difference(_region_polygon(segs, m1 if leg == 1 else m2))
    for hull in notch_hulls:
        flat = flat.difference(Polygon([m1(q) for q in hull]).buffer(0))
    if flat.geom_type != 'Polygon':
        flat = max(flat.geoms, key=lambda g: g.area)
    # a notch that ends at a corner can leave a sliver spike there (PL1600 at a 22 deg lean: 0.16 mm, a self-crossing CUT
    # contour; away fuzz): open the outline by 0.2 mm (mitred, so straight edges and corners stay where they are)
    opened = flat.buffer(-0.2, join_style=2).buffer(0.2, join_style=2)
    if opened.geom_type != 'Polygon':
        opened = max(opened.geoms, key=lambda g: g.area)
    if abs(opened.area - flat.area) < 1e-3 * flat.area:
        flat = opened
    yb = s1f + BA / 2
    return dict(poly=flat, bend=((z0, yb), (z1, yb)), BA=BA, y_bend=yb, width=s1f + BA + s2f, angle=math.degrees(th))


def notch_hulls(removed_local, ri=V2['ri'], t=V2['t'], keep='outer'):
    """Pieces cut off the rule keps afterwards (V2 local frame) -> leg-1 (s, z) convex hulls over the leg's whole thickness
    (the square cut must clear both faces). Pieces off leg 1 are returned separately (the flat cannot show them)."""
    from shapely.geometry import MultiPoint
    from ...geom.occ_util import tris, solids
    from ...geom.cad import volume as _vol
    L1, _ = legs(ri, t, keep)
    P0 = np.array([L1.P0[0], L1.P0[1], 0.0])
    hulls, other = [], []
    for sh in solids(removed_local):
        v = _vol(sh)
        if v < 1e-3:
            continue
        P = tris(sh, 0.05).reshape(-1, 3)
        h = (P - P0) @ L1.n
        if h.min() < -0.5 or h.max() > t + 0.5:
            other.append(round(v, 1))
            continue
        s = (P - P0) @ L1.u
        hull = MultiPoint(list(zip(s, P[:, 2]))).convex_hull
        if hull.geom_type == 'Polygon':
            hulls.append(list(hull.exterior.coords))
    return hulls, other


def flange_profile(flat, y_bend, n=2000):
    """Flange widths from the bend line along the keps: arrays x, leg-1 side, leg-2 side (shapely vertical cuts)."""
    from shapely.geometry import LineString
    x0, y0, x1, y1 = flat.bounds
    xs = np.linspace(x0 + 0.01, x1 - 0.01, n)
    f1, f2 = [], []
    for x in xs:
        cut_ = flat.intersection(LineString([(x, y0 - 1), (x, y1 + 1)]))
        segs = [cut_] if cut_.geom_type == 'LineString' else list(getattr(cut_, 'geoms', []))
        lo = hi = None
        for sgm in segs:
            ys = [c[1] for c in sgm.coords]
            if min(ys) <= y_bend <= max(ys):
                lo, hi = min(ys), max(ys)
        f1.append(y_bend - lo if lo is not None else 0.0)
        f2.append(hi - y_bend if hi is not None else 0.0)
    return xs, np.array(f1), np.array(f2)


def _mid_on_arc(c, r, a, b):
    a0 = math.atan2(a[1] - c[1], a[0] - c[0])
    a1 = math.atan2(b[1] - c[1], b[0] - c[0])
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi                 # short way round
    am = a0 + d / 2
    return (c[0] + r * math.cos(am), c[1] + r * math.sin(am))


def ear_depth_into_leg1(ear_local, margin=60.0, t=V2['t'], keep='outer'):
    """Deepest point of an ear (V2 local frame) inside leg 1's thickness band, measured from leg 1's free edge. The band
    is the keps' own leg (thickness t, reference face `keep`), so a thinner keps is measured where its plate is."""
    L1 = legs(V2['ri'], t, keep)[0]
    lo, hi = bbox_z(ear_local)
    sf = L1.s_free
    band = [('L', (sf - 400.0, lo - margin), (sf + margin, lo - margin)), ('L', (sf + margin, lo - margin), (sf + margin, hi + margin)),
            ('L', (sf + margin, hi + margin), (sf - 400.0, hi + margin)), ('L', (sf - 400.0, hi + margin), (sf - 400.0, lo - margin))]
    segs = [(s[0],) + tuple(L1.pt(q[0], q[1], 0.0) for q in s[1:]) for s in band]
    slab_ = prism(face(segs), t * L1.n)
    inter = common(ear_local, slab_)
    if volume(inter) < 1e-6:
        return 0.0
    # extent along -u (into the leg): rotate u onto +X, take an optimal bounding box
    tr = gp_Trsf()
    u = L1.u
    from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir
    ang = math.atan2(u[1], u[0])
    tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), -ang)
    rot = transform(inter, tr)
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(rot, b, False, False)
    xmin = b.CornerMin().X()
    p0 = L1.P0
    s_p0 = p0[0] * math.cos(-ang) - p0[1] * math.sin(-ang)            # P0 in the rotated frame
    s_min = xmin - s_p0
    return sf - s_min


def bbox_z(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    return b.CornerMin().Z(), b.CornerMax().Z()


def build_keps(G, K):
    """Keps for a PL geometry G (families.pl.geometry.PLGeometry), placed with G.TS like the V2 STEP."""
    kp = G.spec['keps']
    TS = getattr(G, 'TS_KEPS', G.TS)
    inv = TS.Inverted()
    slots = []
    for ear in ([] if getattr(G, 'keps_level', False) else G.ears):     # plain ears sit on a level keps: no slots
        el = transform(ear, inv)
        lo, hi = bbox_z(el)
        dp = max(ear_depth_into_leg1(el, t=getattr(G, 'KEPS_T', V2['t']), keep=getattr(G, 'KEPS_KEEP', 'outer'))
                 + kp['slot_clear'], kp['slot_min_depth'])
        slots.append((lo - kp['slot_clear'], hi + kp['slot_clear'], dp))
    slots.sort()
    kb = getattr(G, 'KEPS_BEND', None) or kp.get('bend', {})
    ri = kb.get('ri', V2['ri'])
    t, keep = getattr(G, 'KEPS_T', V2['t']), getattr(G, 'KEPS_KEEP', 'outer')
    body, info = keps_local(G.L_KEPS, getattr(G, 'keps_taper', G.stag_outer_local), slots, ri=ri, t=t, keep=keep)
    G.keps_slots = slots                                    # exact (local z0, z1, depth) for the flat
    info['slot_cc'] = (slots[1][0] + slots[1][1]) / 2 - (slots[0][0] + slots[0][1]) / 2 if len(slots) == 2 else None
    info['slot_depth'] = max(s[2] for s in slots) if slots else None
    return transform(body, TS), info
