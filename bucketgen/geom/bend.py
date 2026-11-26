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
