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


def _section_face(z0):
    def p(v):
        return np.array([v[0], v[1], z0])
    c = V2['bend_centre']
    l1i, l1o, l2i, l2o = V2['leg1_inner'], V2['leg1_outer'], V2['leg2_inner'], V2['leg2_outer']

    def arc(a, b, r):
        a0 = math.degrees(math.atan2(a[1] - c[1], a[0] - c[0]))
        a1 = math.degrees(math.atan2(b[1] - c[1], b[0] - c[0]))
        if abs(a1 - a0) > 180:
            a1 += 360 if a1 < a0 else -360
        return ('A', p(a), p(_arc_mid(c, r, a0, a1)), p(b))
    segs = [('L', p(l1i[0]), p(l1i[1])), ('L', p(l1i[1]), p(l1o[1])), ('L', p(l1o[1]), p(l1o[0])),
            arc(l1o[0], l2o[0], V2['ri'] + V2['t']),
            ('L', p(l2o[0]), p(l2o[1])), ('L', p(l2o[1]), p(l2i[1])), ('L', p(l2i[1]), p(l2i[0])),
            arc(l2i[0], l1i[0], V2['ri'])]
    return face(segs)


def keps_local(length, taper_corner, slots, z_mid=V2['z_mid'], r=V2['r_round'], drop=V2['taper_drop'], run=V2['taper_run']):
    """Rule-built keps in V2's local frame.

    length: overall length; taper_corner: distance of the taper's virtual corner from the keps centre (outer stag mid-plane);
    slots: list of (z0, z1, depth) in local z (slot walls) with depth measured from leg 1's free edge."""
    t = V2['t']
    z0, z1 = z_mid - length / 2, z_mid + length / 2
    body = prism(_section_face(z0), (0, 0, length))
    L1 = _Leg(V2['leg1_inner'], V2['leg1_outer'], t)
    L2 = _Leg(V2['leg2_inner'], V2['leg2_outer'], t)
    m = 30.0                                               # cutter overshoot past the free edge / end faces
    # leg 1: R15 end corners (free edge x end faces)
    sf = L1.s_free
    for ze, sg in ((z1, 1.0), (z0, -1.0)):
        c = (sf - r, ze - sg * r)
        a_end = (sf - r, ze)
        a_edge = (sf, ze - sg * r)
        mid = (c[0] + r * math.cos(math.radians(45)), c[1] + sg * r * math.sin(math.radians(45)))
        segs = [('A', a_end, mid, a_edge), ('L', a_edge, (sf + m, ze - sg * r)), ('L', (sf + m, ze - sg * r), (sf + m, ze + sg * m)),
                ('L', (sf + m, ze + sg * m), (sf - r, ze + sg * m)), ('L', (sf - r, ze + sg * m), a_end)]
        body = cut(body, L1.cutter(segs))
    # leg 1: slots with R15 mouth rounds
    for za, zb, depth in slots:
        sb = sf - depth
        ca, cb = (sf - r, za - r), (sf - r, zb + r)
        ma = (ca[0] + r * math.cos(math.radians(45)), ca[1] + r * math.sin(math.radians(45)))
        mb = (cb[0] + r * math.cos(math.radians(-45)), cb[1] + r * math.sin(math.radians(-45)))
        segs = [('L', (sf + m, za - r), (sf, za - r)), ('A', (sf, za - r), ma, (sf - r, za)), ('L', (sf - r, za), (sb, za)),
                ('L', (sb, za), (sb, zb)), ('L', (sb, zb), (sf - r, zb)), ('A', (sf - r, zb), mb, (sf, zb + r)),
                ('L', (sf, zb + r), (sf + m, zb + r)), ('L', (sf + m, zb + r), (sf + m, za - r))]
        body = cut(body, L1.cutter(segs))
    # leg 2: end tapers through the virtual corner on the free edge, R15 at both ends of each taper
    th = math.atan2(drop, run)
    st, ct = math.sin(th), math.cos(th)
    s2 = L2.s_free
    for ze, sg in ((z1, 1.0), (z0, -1.0)):
        zc = z_mid + sg * taper_corner
        # free-edge round: centre at s2 - r; tangent to the taper line
        c1 = (s2 - r, zc + sg * r * (ct - 1) / st)
        t1_edge = (s2, c1[1])
        t1_tap = (c1[0] + r * ct, c1[1] + sg * r * st)
        # end round: centre r below the end face; tangent to the taper line
        s_c2 = s2 - (r + (sg * (ze - zc) - r) * st) / ct
        c2 = (s_c2, ze - sg * r)
        t2_end = (s_c2, ze)
        t2_tap = (c2[0] + r * ct, c2[1] + sg * r * st)
        mid1 = _mid_on_arc(c1, r, t1_edge, t1_tap)
        mid2 = _mid_on_arc(c2, r, t2_tap, t2_end)
        segs = [('L', t1_edge, (s2 + m, c1[1])), ('L', (s2 + m, c1[1]), (s2 + m, ze + sg * m)), ('L', (s2 + m, ze + sg * m), (s_c2, ze + sg * m)),
                ('L', (s_c2, ze + sg * m), t2_end), ('A', t2_end, mid2, t2_tap), ('L', t2_tap, t1_tap), ('A', t1_tap, mid1, t1_edge)]
        body = cut(body, L2.cutter(segs))
    return body, dict(length=length, taper_corner=taper_corner, taper_deg=math.degrees(th),
                      slots=[[round(a, 3), round(b, 3), round(dp, 3)] for a, b, dp in slots])


def _mid_on_arc(c, r, a, b):
    a0 = math.atan2(a[1] - c[1], a[0] - c[0])
    a1 = math.atan2(b[1] - c[1], b[0] - c[0])
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi                 # short way round
    am = a0 + d / 2
    return (c[0] + r * math.cos(am), c[1] + r * math.sin(am))


def ear_depth_into_leg1(ear_local, margin=60.0):
    """Deepest point of an ear (V2 local frame) inside leg 1's thickness band, measured from leg 1's free edge."""
    t = V2['t']
    L1 = _Leg(V2['leg1_inner'], V2['leg1_outer'], t)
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
    inv = G.TS.Inverted()
    slots = []
    for ear in G.ears:
        el = transform(ear, inv)
        lo, hi = bbox_z(el)
        dp = max(ear_depth_into_leg1(el) + kp['slot_clear'], kp['slot_min_depth'])
        slots.append((lo - kp['slot_clear'], hi + kp['slot_clear'], dp))
    slots.sort()
    body, info = keps_local(G.L_KEPS, G.stag_outer_local, slots)
    info['slot_cc'] = (slots[1][0] + slots[1][1]) / 2 - (slots[0][0] + slots[0][1]) / 2 if len(slots) == 2 else None
    info['slot_depth'] = max(s[2] for s in slots) if slots else None
    return transform(body, G.TS), info
