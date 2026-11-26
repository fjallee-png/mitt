"""PL1800 'utan rör' (template set 'pl 1800 s70 ny'): template data, sweep profile and the fitted wall plane.
Frame (as for PL1600): side-view coordinates of the MALL 2011 'Valsas' view: Y = GA x (towards the back), Z = GA y (up),
X = lateral half-width (+ right side). Floor at 12°, back straight vertical.
Joint rules (Filip, PL1600, carried over): sides stand on the sweep, outer face LEDGE mm inboard of the sweep edge; the
half-moon flange stands on the sweep curve with the same ledge; roof sits on the walls flush with the outer faces."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))
import json, math, numpy as np
from scipy.optimize import least_squares

TPL = json.load(open(_os.path.join(DATA, 'pl1800', 'templates.json')))
# ---------------- thicknesses (Filip 2026-11-25: as PL1600 except sides 10, roof + box 12, cutter 30 x 300; ears 30)
T_SWEEP = float(_os.environ.get('PL_T_SWEEP', 10.0)); T_SIDE = float(_os.environ.get('PL_T_SIDE', 10.0))
T_SLIT = 20.0; T_TAK = float(_os.environ.get('PL_T_TAK', 12.0)); T_TAKF = T_TAK; T_MONE = T_SIDE
T_SKAR = float(_os.environ.get('PL_T_SKAR', 30.0)); W_SKAR = float(_os.environ.get('PL_W_SKAR', 300.0))
LEDGE = float(_os.environ.get('PL_LEDGE', 10.0))
# ---------------- sweep profile (mid-surface), MALL 2011 'Valsas'; back length from the s70 ny flat
PR = TPL['profile']
lip_mid = np.array(PR['lip_mid']); a12 = math.radians(PR['a_floor_deg']); uf = np.array([math.cos(a12), math.sin(a12)])
Lf = PR['Lf']; C = np.array(PR['C']); Rm = PR['Rm']; th0 = math.radians(PR['th0_deg']); dth = math.radians(PR['dth_deg'])
La = Rm * dth
BL = TPL['svep_bend_lines']; L_FLAT = TPL['svep_length']
t_floor, t_back = BL[0], BL[-1]                 # flat stations of the floor/arc and arc/back tangents (first/last bend line)
Lb = L_FLAT - t_back
L_SW = Lf + La + Lb


def prof(s):
    """mid-surface point and unit tangent at mid-surface arclength s from the lip"""
    if s <= Lf: return lip_mid + uf * s, uf
    if s <= Lf + La:
        th = th0 + (s - Lf) / Rm; return C + Rm * np.array([math.cos(th), math.sin(th)]), np.array([-math.sin(th), math.cos(th)])
    p0 = np.array([C[0] + Rm, C[1]]); return p0 + np.array([0, 1.0]) * (s - Lf - La), np.array([0, 1.0])


F = [(0.0, t_floor, 0.0, Lf), (t_floor, t_back, Lf, Lf + La), (t_back, L_FLAT, Lf + La, L_SW)]
def flat2s(t):
    for a, b, c, d in F:
        if t <= b + 1e-9: return c + (t - a) / (b - a) * (d - c)
    return L_SW


ST = np.array(TPL['svep_stations']); XL = np.array(TPL['svep_xl']); XR = np.array(TPL['svep_xr'])
HWt = (XR - XL) / 2                                    # template half-width (mean of both edges) vs flat station
def HW(t): return float(np.interp(t, ST, HWt))
def E3(t, hw): s = flat2s(t); P, _ = prof(s); return np.array([hw, P[0], P[1]])
# zones of the template trim curve (flat stations): straight floor edge, half-moon trace, top notch
_outl = np.array(TPL['svep_outline'])
T_STRAIGHT = 488.97              # end of the straight floor edge (left 488.97, right 486.29 in the template)
T_NOTCH = 1382.4                 # start of the constant-width top notch
# ---------------- sweep surfaces
nf = np.array([-math.sin(a12), math.cos(a12)])          # floor interior normal (YZ)
lip_in = lip_mid + nf * T_SWEEP / 2; lip_out = lip_mid - nf * T_SWEEP / 2
Yb_mid = C[0] + Rm; Yb_in = Yb_mid - T_SWEEP / 2; Yb_out = Yb_mid + T_SWEEP / 2
Z_TOP = C[1] + Lb
def corner_pt(lip, Yb): return np.array([Yb, lip[1] + (Yb - lip[0]) * math.tan(a12)])
V_in = corner_pt(lip_in, Yb_in)
# half-moon facet plane fitted to the template trim curve (mid-surface), as for PL1600
FP = np.array([E3(t, HW(t)) for t in ST if T_STRAIGHT + 20 <= t <= T_NOTCH - 15])
FC = FP.mean(0); FN = np.linalg.svd(FP - FC)[2][2]
if FN[0] > 0: FN = -FN
FACET_RMS = float(np.sqrt((((FP - FC) @ FN) ** 2).mean()))
# ---------------- Det 3 (side) key points, s70 ny flat frame
SP = {k: np.array(v) for k, v in TPL['sida_pts'].items()}
A, B, Cc, D, Ept = SP['A'], SP['B'], SP['Cc'], SP['D'], SP['Ept']
def isect(p1, d1, p2, d2):
    M = np.array([d1, -d2]).T; t = np.linalg.solve(M, p2 - p1); return p1 + t[0] * d1
Vf = isect(A, B - A, D, Cc - D)
flat_ang = math.degrees(math.acos(((A - Vf) @ (D - Vf)) / np.linalg.norm(A - Vf) / np.linalg.norm(D - Vf)))
FA = (A - Vf) / np.linalg.norm(A - Vf); GA_ = np.array([-FA[1], FA[0]])
if GA_ @ (D - Vf) < 0: GA_ = -GA_


def side_planes(p):
    b, c, X0 = p
    n = np.array([1.0, -b, -c]); n /= np.linalg.norm(n)        # outward normal (right wall)
    return n, np.array([X0, V_in[0], V_in[1]])


def Xface(p, Y, Z, offset_in=0.0):
    """X of the outer face at (Y, Z); offset_in > 0 moves inward along the normal"""
    b, c, X0 = p; n, _ = side_planes(p); return X0 + b * (Y - V_in[0]) + c * (Z - V_in[1]) - offset_in / n[0]


def side_frame(p):
    """frame in the side plate's INNER face, origin at the virtual corner on the sweep inner surfaces"""
    b, c, X0 = p; n, _ = side_planes(p)
    V = np.array([Xface(p, *V_in, T_SIDE), V_in[0], V_in[1]])
    dY, dZ = -math.cos(a12), -math.sin(a12); f = np.array([b * dY + c * dZ, dY, dZ]); f /= np.linalg.norm(f)
    k = np.array([c, 0, 1.0]); k /= np.linalg.norm(k)
    g = np.cross(n, f); g /= np.linalg.norm(g)
    if g @ k < 0: g = -g
    return V, f, g, k, n


def det3_to3d(Q, p):
    V, f, g, k, n = side_frame(p); q = np.asarray(Q) - Vf; return V + (q @ FA) * f + (q @ GA_) * g


def roof_line(p):
    Dp = det3_to3d(D, p); Ep = det3_to3d(Ept, p); d = (Ep - Dp)[1:]; d /= np.linalg.norm(d)
    return Dp, d


ROOF = TPL['tak']
FLOOR_T = [0.5, 100.0, 200.0, 300.0, 400.0, 480.0]
def resid(p, roof_w=1.0, back_w=1.0):
    b, c, X0 = p; n, _ = side_planes(p); r = []
    for t in FLOOR_T:
        P, _ = prof(flat2s(t)); r.append(Xface(p, P[0], P[1]) + LEDGE / n[0] - HW(t))
    V, f, g, k, nn = side_frame(p); r.append((math.degrees(math.acos(f @ k)) - flat_ang) * 10)
    Dp, d = roof_line(p)
    back = Dp[1:] + d * ((Yb_out - Dp[1]) / d[0]); Pb = back + d * ROOF['main']
    r.append(roof_w * (2 * Xface(p, *back) - ROOF['back'])); r.append(roof_w * (2 * Xface(p, *Pb) - ROOF['bend']))
    return np.array(r)


FIT = least_squares(resid, [-0.18, 0.05, 800.0])
P_FIT = FIT.x
if __name__ == '__main__':
    b, c, X0 = P_FIT
    print('fit: plan %.3f deg  lean %.3f deg  X0 %.2f  (cost %.3f)' % (math.degrees(math.atan(-b)), math.degrees(math.atan(c)), X0, FIT.cost))
    print('residuals [floor %s | angle*10 | roof back, roof bend]' % FLOOR_T, np.round(FIT.fun, 2))
    print('flat_ang %.3f  facet rms %.2f  FN %s' % (flat_ang, FACET_RMS, np.round(FN, 4)))
    for nm, Q in (('A', A), ('B', B), ('Cc', Cc), ('D', D), ('Ept', Ept)):
        P3 = det3_to3d(Q, P_FIT); print('  %-4s -> X %.1f Y %.1f Z %.1f' % (nm, *P3))
    print('V_in', V_in, 'Yb_in', Yb_in, 'Z_TOP', Z_TOP)
