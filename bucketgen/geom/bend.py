"""Press-brake bend helpers (all lengths mm, angles in degrees unless noted).

Conventions (as in toolkit r2):
  * bend angle = deflection angle (0 deg = flat, 90 deg = square flange)
  * Ri = inner radius (for Hardox the plate follows the punch, so Ri = punch radius)
  * K = neutral-fibre position as a fraction of t from the inside
"""
import math
import numpy as np


def din6935_k(ri, t):
    """K-factor per DIN 6935: K = 0.325 + 0.25 * lg(Ri/t) for 0.65 < Ri/t < 5, limited to 0.5 above (rounded to 0.01)."""
    if ri / t >= 5.0:
        return 0.5
    return round(0.325 + 0.25 * math.log10(ri / t), 2)


def bend_allowance(angle_deg, ri, t, k):
    """Length of the neutral fibre through the bend."""
    return math.radians(angle_deg) * (ri + k * t)


def bend_deduction(angle_deg, ri, t, k):
    """OML-based deduction: 2 (Ri + t) tan(a/2) - BA. Outer-mould-line lengths minus this = flat length."""
    a = math.radians(angle_deg)
    return 2 * (ri + t) * math.tan(a / 2) - a * (ri + k * t)


def _lines(pts, closed=True):
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a_, b_ = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
        if np.linalg.norm(a_ - b_) > 1e-6:
            out.append(('L', a_, b_))
    return out


def contact_strip(P_ol, ub, nu, Tt, T, L1, L2, deg, roof_pt, lo_deg=-85.0, hi_deg=40.0):
    """A square-cut bent strip under a box roof's front flange, placed by contact so the plate fits as cut (Filip rounds
    25-26: the tandskopa stiffener and PL Det 5). All 2D (Y, Z):
      P_ol: the flange's outer lower corner; ub: unit along the roof towards the back; nu: roof normal, up; Tt: flange t;
      T: strip t; L1, L2: mid-line legs to the virtual corner; deg: bend; roof_pt: a point on the roof's underside line.
    The flange's lower end rests on the short leg's upper face: on the leg's front-top corner when the leg falls towards
    the back, on the flange's inner corner when it rises; the leg's forward-most front corner lies in the flange's outer
    face. The first leg's direction th1 is solved so the long leg's upper end corner touches the roof underside, a wedge
    opening on the other face for the weld. Returns dict(th1, S, V, E, s1, s2, n1, n2, flange_gap, roof_angle, roof_wedge)
    (S, E: the mid-line's ends; V: its virtual corner), or None if no direction in [lo_deg, hi_deg] reaches the roof."""
    from scipy.optimize import brentq
    P_ol, ub, nu, roof_pt = (np.asarray(v, float) for v in (P_ol, ub, nu, roof_pt))
    th = math.radians(deg)
    rot = lambda a: math.cos(a) * ub + math.sin(a) * nu

    def place(th1):
        s1, s2 = rot(th1), rot(th1 + th)
        sg = 1.0 if s1[0] * s2[1] - s1[1] * s2[0] > 0 else -1.0
        lft = lambda v: sg * np.array([-v[1], v[0]])                    # towards the concave side (the box inside)
        n1, n2 = lft(s1), lft(s2)
        fu = max(0.0, T * float(ub @ n1))                                # forward-most front corner in the outer face
        fn = -(Tt - fu) * math.tan(th1) if th1 > 0 else 0.0              # the flange's end touches the upper face
        F = P_ol + fu * ub + fn * nu                                     # the leg's front-top corner
        S = F - (T / 2) * n1
        V = S + L1 * s1
        E = V + L2 * s2
        Ec = E + (T / 2) * n2 * (1.0 if nu @ n2 > 0 else -1.0)           # the long leg's end corner nearer the roof
        return s1, s2, n1, n2, S, V, E, Ec
    f = lambda a: float(nu @ (place(a)[7] - roof_pt))
    lo, hi = math.radians(lo_deg), math.radians(hi_deg)
    if f(lo) * f(hi) > 0:
        return None
    th1 = brentq(f, lo, hi, xtol=1e-12)
    s1, s2, n1, n2, S, V, E, Ec = place(th1)
    a_roof = math.degrees(math.acos(float(np.clip(abs(s2 @ ub), -1, 1))))
    return dict(th1=th1, S=S, V=V, E=E, s1=s1, s2=s2, n1=n1, n2=n2, flange_gap=Tt * math.tan(abs(th1)),
                roof_angle=a_roof, roof_wedge=T * math.cos(math.radians(a_roof)))


def bent_strip(Pa, sa_, L1, Pb_, sb_, t, ri, ext_end=20.0):
    """2D profile of a plate whose mid-line runs Pa -> corner (Pa + L1 sa) -> Pb with one bend of inner radius ri.

    The concave side is found automatically. Returns (segments, bend centre). Identical to r2's bent_strip with the
    first-leg length passed explicitly instead of read from a module global."""
    cz = sa_[0] * sb_[1] - sa_[1] * sb_[0]
    sgn = 1.0 if cz > 0 else -1.0                                       # +1: turns CCW, concave side = left
    lft = lambda v: np.array([-v[1], v[0]]) * sgn                       # normal towards the concave side
    al = math.acos(float(np.clip(sa_ @ sb_, -1, 1)))
    rm = ri + t / 2
    Qc = Pa + L1 * sa_                                                  # mid-line corner
    ta, tb = Qc - rm * math.tan(al / 2) * sa_, Qc + rm * math.tan(al / 2) * sb_
    Cc = ta + rm * lft(sa_)
    bis_ = lft(sa_) + lft(sb_)
    bis_ = -bis_ / np.linalg.norm(bis_)                                 # from the centre towards the corner

    def off(q, v, h):
        return q + h * lft(v)                                           # h > 0: concave (inner) side

    E = Pb_ + ext_end * sb_
    inner = ([off(Pa, sa_, t / 2), off(ta, sa_, t / 2)],
             ('A', off(ta, sa_, t / 2), Cc + (rm - t / 2) * bis_, off(tb, sb_, t / 2)),
             [off(tb, sb_, t / 2), off(E, sb_, t / 2)])
    outer = ([off(E, sb_, -t / 2), off(tb, sb_, -t / 2)],
             ('A', off(tb, sb_, -t / 2), Cc + (rm + t / 2) * bis_, off(ta, sa_, -t / 2)),
             [off(ta, sa_, -t / 2), off(Pa, sa_, -t / 2)])
    segs = _lines(inner[0], False) + [inner[1]] + _lines(inner[2], False) + _lines([inner[2][1], outer[0][0]], False) \
        + _lines(outer[0], False) + [outer[1]] + _lines(outer[2], False) + _lines([outer[2][1], inner[0][0]], False)
    return segs, Cc


def ssab_punch_force_t(b_mm, t_mm, rm_mpa, w_mm):
    """Air-bending force [metric t] per SSAB's bending guidance: P = c b t^2 Rm / (W 9800), c = 1 + 4 t / W.

    Inference/check value: the constants follow SSAB's published formula as recorded for this toolkit; verify against the
    current SSAB bending brochure before relying on it near the press limit."""
    c = 1 + 4 * t_mm / w_mm
    return c * b_mm * t_mm ** 2 * rm_mpa / (w_mm * 9800.0)


def die_min_flange(v_mm, angle_deg):
    """Minimum flange from the bend line so the plate still bridges the die shoulder: (V/2) / cos(a/2). Inference (r2)."""
    return (v_mm / 2) / math.cos(math.radians(angle_deg) / 2)
