"""PL1800 'utan rör' (templates: HR delar/pl 1800 s70 ny) + S70 (P1800 30 mm ears, 455 inside, c/c 600) + keps.
Rules (Filip, PL1600, carried over 2026-11-25): sides stand on the sweep with a LEDGE outside; bent half-moon from the side
plate, flange standing on the sweep curve with the same ledge (R25 punch, Ri 25); sidoslit inner face flush with the side,
standing on the cutter; roof on top of the walls, flush with their outer faces, notched around the sidoslits, 90° flange
(R10/V160: Ri 16 / K 0.33); Det 5 inside the box between the side plates; cutter butt to the lip, top flush with the floor.
Thicknesses: sweep/sides Hardox 450 t10, sidoslit Hardox 400 t20, roof + Det 5 S355 t12, cutter Hardox 500 30 x 300,
S70 ears t30, keps/stag t10 (STEP). Width: PL_CLEAR_TIPS = clear width between the sidoslit inner faces at their bottom
tips (Filip 2026-11-25), or PL_WCUT = cutter length (over the sidoslit outer planes at the cutter's front edge)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))
import sys, os, math, json, numpy as np
from pl1800_design import (TPL, A, B, Cc, D, Ept, Vf, FA, GA_, flat2s, prof, lip_mid, uf, a12, C as ARC_C, Rm, Lf, La, Lb, L_SW,
                           T_SWEEP, T_SIDE, T_SLIT, T_TAK, T_TAKF, T_MONE, T_SKAR, W_SKAR, LEDGE, nf, lip_in, lip_out,
                           Yb_mid, Yb_in, Yb_out, V_in, FC as FC0, FN, side_planes, Xface, side_frame, det3_to3d, roof_line,
                           resid, P_FIT, FACET_RMS, flat_ang, HW)
from cad import *
from occ_util import read_step, solids
from OCP.gp import gp_Trsf, gp_Ax1, gp_GTrsf, gp_Mat, gp_XYZ, gp_Ax2
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from scipy.optimize import brentq, least_squares
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union

MODEL = 'PL1800'
PLAN = float(os.environ.get('PL_PLAN', 10.4)); LEAN = float(os.environ.get('PL_LEAN', 2.1))
b, c = -math.tan(math.radians(PLAN)), math.tan(math.radians(LEAN))
FIT_X0 = least_squares(lambda x: resid((b, c, x[0])), [P_FIT[2]])
X0_FIT = float(FIT_X0.x[0]); RESID_FIXED = FIT_X0.fun
R_in, R_out = Rm - T_SWEEP / 2, Rm + T_SWEEP / 2
def yz(y, z, x=0.0): return np.array([x, y, z], float)
def mir(v): v = np.array(v, float); v[0] = -v[0]; return v
def arcpt(R, deg): return ARC_C + R * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
T_in, T_out = arcpt(R_in, 282), arcpt(R_out, 282)
Bk_in, Bk_out = arcpt(R_in, 360), arcpt(R_out, 360)
front_top = lip_in - W_SKAR * uf
def lines(pts, closed=True):
    out = []; n = len(pts)
    for i in range(n if closed else n - 1):
        a_, b_ = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
        if np.linalg.norm(a_ - b_) > 1e-6: out.append(('L', a_, b_))
    return out
def yz_prism(segs2d, x0=-1700.0, x1=1700.0):
    segs = []
    for s in segs2d:
        if s[0] == 'L': segs.append(('L', yz(*s[1], x=x0), yz(*s[2], x=x0)))
        else: segs.append(('A', yz(*s[1], x=x0), yz(*s[2], x=x0), yz(*s[3], x=x0)))
    return prism(face(segs), (x1 - x0, 0, 0))

# ---------------- 06 Sidoslit outline (Det 3 flat frame): nerskalad 6% nedre + övre slit front contour, back edge = s70 ny
# side front edge, bottom on the A-B line (stands on the cutter top = floor inner surface)
SIDE_POLY = Polygon(TPL['sida_outline']).buffer(0)
u_ab = (B - A) / np.linalg.norm(B - A)
n_ab = np.array([-u_ab[1], u_ab[0]])
if n_ab @ (Ept - A) < 0: n_ab = -n_ab                      # towards the side's top
def _snap_bottom(P):
    P = np.array(P, float)
    d_ = (P - A) @ n_ab
    m_ = d_ < 6.0
    P[m_] -= np.outer(d_[m_], n_ab)                       # template bottom points onto the A-B line (cutter top)
    return P
NEDRE = Polygon(_snap_bottom(TPL['slit_nedre'])).buffer(0); OVRE = Polygon(TPL['slit_ovre']).buffer(0)
slit_raw = unary_union([NEDRE.buffer(0.05), OVRE.buffer(0.05)]).buffer(-0.05)
above_ab = Polygon([A - 4000 * u_ab, A + 4000 * u_ab, A + 4000 * u_ab + 4000 * n_ab, A - 4000 * u_ab + 4000 * n_ab])
SLIT_POLY = slit_raw.difference(SIDE_POLY).intersection(above_ab)
if SLIT_POLY.geom_type != 'Polygon': SLIT_POLY = max(SLIT_POLY.geoms, key=lambda g: g.area)
SLIT_POLY = SLIT_POLY.simplify(0.02)
# tip: lowest-front corner of the sidoslit on the A-B line
_sp = np.array(SLIT_POLY.exterior.coords)
_on = _sp[np.abs((_sp - A) @ n_ab) < 0.5]
tipB = _on[np.argmin((_on - A) @ u_ab)]
SLIT_TIP_AHEAD_OF_A = float((A - tipB) @ u_ab)

# ---------------- width rule
def clear_tips_for(X0):
    return 2 * det3_to3d(tipB, (b, c, X0))[0]
def w_cut_for(X0):
    return 2 * Xface((b, c, X0), *front_top, offset_in=T_SIDE - T_SLIT)
if os.environ.get('PL_CLEAR_TIPS'):
    CLEAR = float(os.environ['PL_CLEAR_TIPS']); DX = (CLEAR - clear_tips_for(X0_FIT)) / 2
    W_CUT = w_cut_for(X0_FIT + DX)
else:
    W_CUT = float(os.environ.get('PL_WCUT', w_cut_for(X0_FIT))); DX = (W_CUT - w_cut_for(X0_FIT)) / 2
p = (b, c, X0_FIT + DX)
FC = FC0 + np.array([DX, 0, 0])
n_out, Pout = side_planes(p)
P_inR = Pout - T_SIDE * n_out
CLEAR_TIPS = clear_tips_for(p[2])

# ---------------- roof lines (bottom on the side plates' top edge D-Ept; top T_TAK above)
Dp, d = roof_line(p); nu = np.array([d[1], -d[0]]); ub = -d
if nu[1] < 0: nu = -nu
RB_bot = Dp[1:] + d * ((Yb_out - Dp[1]) / d[0])
RB_top = RB_bot + T_TAK * nu
Z_TOP = float(RB_bot[1] + (Yb_mid - RB_bot[0]) * d[1] / d[0])     # sweep back trimmed to the roof underside (rule)
Z_TOP_TEMPLATE = ARC_C[1] + Lb
top_in, top_out = np.array([Yb_in, Z_TOP]), np.array([Yb_out, Z_TOP])
Lb_eff = Z_TOP - ARC_C[1]
L_SW_EFF = Lf + La + Lb_eff
RI, KF = float(_os.environ.get('PL_RI_ROOF', 16.0)), float(_os.environ.get('PL_K_ROOF', 0.33))
def bd(angle_deg, t):
    a_ = math.radians(angle_deg); return 2 * (RI + t) * math.tan(a_ / 2) - a_ * (RI + KF * t)
T_TPL = 10.0                                     # thickness the roof/Det 5 templates were drawn for (2011 BOM: t=10)
ROOF = TPL['tak']
L_MAIN = ROOF['main'] + bd(90, T_TPL) / 2; L_FL = ROOF['flange'] + bd(90, T_TPL) / 2    # outer-mould-line lengths
P0 = RB_top + d * L_MAIN
below_Dline = halfspace(yz(*RB_bot), np.array([0, -nu[0], -nu[1]]))

# ---------- regions
def interior(lip, T_, R, Bk, top):
    F0 = lip - 3000 * uf; Yfar = F0[0] - 1500
    segs = lines([F0, T_], False) + [('A', T_, arcpt(R, 321), Bk)] + lines([Bk, top, top + [0, 3000], [Yfar, top[1] + 3000], [Yfar, F0[1]], F0], False)
    return yz_prism(segs, -3000, 3000)
IN_inner = interior(lip_in, T_in, R_in, Bk_in, top_in)
IN_outer = interior(lip_out, T_out, R_out, Bk_out, top_out)
inside_out_R, inside_out_L = halfspace(Pout, -n_out), halfspace(mir(Pout), -mir(n_out))
inside_in_R, inside_in_L = halfspace(P_inR, -n_out), halfspace(mir(P_inR), -mir(n_out))
P_ledge = Pout + LEDGE * n_out
inside_ledge_R, inside_ledge_L = halfspace(P_ledge, -n_out), halfspace(mir(P_ledge), -mir(n_out))
facetkeep_R, facetkeep_L = halfspace(FC, FN), halfspace(mir(FC), mir(FN))

# ---------- 01 Svep
prof_segs = lines([lip_in, T_in], False) + [('A', T_in, arcpt(R_in, 321), Bk_in)] + lines([Bk_in, top_in, top_out, Bk_out], False) \
    + [('A', Bk_out, arcpt(R_out, 321), T_out)] + lines([T_out, lip_out, lip_in], False)
svep = yz_prism(prof_segs, -1600, 1600)
for h in (inside_ledge_R, inside_ledge_L, facetkeep_R, facetkeep_L): svep = common(svep, h)

# ---------- 03 Sida (right): s70 ny Det 3 front edge, design-intent bottom/back/chord/top
def flat3d(q): return det3_to3d(q, p)
SPt = {k: np.array(v) for k, v in TPL['sida_pts'].items()}
F1, F2, F3, F4 = SPt['F1'], SPt['F2'], SPt['F3'], SPt['F4']
ARC = TPL['sida_front_arc']; c_arc = np.array(ARC['c']); r_arc = ARC['r']
def apt(deg): return c_arc + r_arc * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
A_ext = A + (A - F4) / np.linalg.norm(A - F4) * 150; E_ext = Ept + (Ept - F1) / np.linalg.norm(Ept - F1) * 260
FRONT2D = [('L', A_ext, A), ('L', A, F4), ('A', F4, apt((ARC['a0'] + ARC['a1']) / 2), F3), ('L', F3, F2), ('L', F2, F1), ('L', F1, Ept),
           ('L', Ept, E_ext)]
butt_back = [(s[0],) + tuple(flat3d(q) for q in s[1:]) for s in FRONT2D] + \
    [('L', flat3d(E_ext), flat3d(E_ext + [2500, 0])), ('L', flat3d(E_ext + [2500, 0]), flat3d(A_ext + [2500, 0])),
     ('L', flat3d(A_ext + [2500, 0]), flat3d(A_ext))]
tr = gp_Trsf(); tr.SetTranslation(gp_Vec(*(-20 * n_out)))
behind_butt = transform(prism(face(butt_back), 60 * n_out), tr)
sida_v2 = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, facetkeep_R, below_Dline, behind_butt): sida_v2 = common(sida_v2, h_)

# ---------- 06 Sidoslit (right)
def poly_to_segs3(P2):
    P2 = np.asarray(P2)[:-1]; pts = [flat3d(q) for q in P2]
    return poly_segs(pts)
slit_f = face(poly_to_segs3(np.array(SLIT_POLY.exterior.coords)))
tr2 = gp_Trsf(); tr2.SetTranslation(gp_Vec(*(-2 * n_out)))
sidoslit = common(transform(prism(slit_f, (T_SLIT + 4) * n_out), tr2), slab(P_inR, n_out, 0, T_SLIT))

# ---------- 03 Sida med bockad halvmåne (right)
def facet_X(Y, Z): return FC[0] - (FN[1] * (Y - FC[1]) + FN[2] * (Z - FC[2])) / FN[0]
def outer_prof(s):
    P_, tng = prof(s); return P_ + np.array([tng[1], -tng[0]]) * T_SWEEP / 2
def inner_prof(s):
    P_, tng = prof(s); return P_ - np.array([tng[1], -tng[0]]) * T_SWEEP / 2
M_out = FC + LEDGE * FN; M_in = FC + (LEDGE + T_MONE) * FN
nf_out = -FN
lvec = np.cross(n_out, FN); lvec /= np.linalg.norm(lvec)
theta_b = math.acos(float(np.clip(n_out @ nf_out, -1, 1)))
RI_B = float(_os.environ.get('PL_RI_HM', 25.0))
KF_B = float(_os.environ.get('PL_K_HM', round(0.325 + 0.25 * math.log10(RI_B / T_SIDE), 2)))   # DIN 6935
Cb = np.linalg.solve(np.array([n_out, nf_out, lvec]), np.array([n_out @ P_inR - RI_B, nf_out @ M_in - RI_B, lvec @ P_inR]))
Ts_i, Tf_i = Cb + RI_B * n_out, Cb + RI_B * nf_out
Ts_o, Tf_o = Cb + (RI_B + T_SIDE) * n_out, Cb + (RI_B + T_SIDE) * nf_out
g_s = np.cross(lvec, n_out); g_s /= np.linalg.norm(g_s)
if g_s @ FN < 0: g_s = -g_s
g_f = np.cross(lvec, FN); g_f /= np.linalg.norm(g_f)
if g_f @ n_out > 0: g_f = -g_f
bis = (n_out + nf_out) / np.linalg.norm(n_out + nf_out)
LB = 1600.0
bprof = [('A', Ts_i, Cb + RI_B * bis, Tf_i), ('L', Tf_i, Tf_i + LB * g_f), ('L', Tf_i + LB * g_f, Tf_o + LB * g_f),
         ('L', Tf_o + LB * g_f, Tf_o), ('A', Tf_o, Cb + (RI_B + T_SIDE) * bis, Ts_o), ('L', Ts_o, Ts_i)]
trL = gp_Trsf(); trL.SetTranslation(gp_Vec(*(-2000.0 * lvec)))
bendfl = transform(prism(face(bprof), 4000.0 * lvec), trL)
side_up = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, below_Dline, behind_butt, halfspace(Ts_i, g_s)): side_up = common(side_up, h_)
trD = gp_Trsf(); trD.SetTranslation(gp_Vec(*(-500 * n_out)))
behind_butt_deep = transform(prism(face(butt_back), 560 * n_out), trD)
for h_ in (IN_inner, below_Dline, behind_butt_deep): bendfl = common(bendfl, h_)
sidab = fuse(side_up, bendfl)
sida_w = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, below_Dline, behind_butt, halfspace(M_in, FN)): sida_w = common(sida_w, h_)
mone_w = common(common(common(halfspace(M_out, FN), halfspace(M_in, -FN)), IN_inner), inside_out_R)
mone_w = common(mone_w, behind_butt_deep)

# ---------- 02 Tak + flange, 05 Takförstärkning
CR = P0 - (RI + T_TAK) * nu - (RI + T_TAK) * d
b45 = (nu + d) / np.linalg.norm(nu + d)
T_top, T_fo = P0 - (RI + T_TAK) * d, P0 - (RI + T_TAK) * nu
T_fi, T_bi = CR + RI * d, CR + RI * nu
roof_segs = lines([RB_top, T_top], False) + [('A', T_top, CR + (RI + T_TAK) * b45, T_fo)] \
    + lines([T_fo, P0 - L_FL * nu, P0 - L_FL * nu + T_TAK * ub, T_fi], False) + [('A', T_fi, CR + RI * b45, T_bi)] \
    + lines([T_bi, RB_top - T_TAK * nu, RB_top], False)
tak = yz_prism(roof_segs, -1300, 1300)
for h_ in (inside_out_R, inside_out_L): tak = common(tak, h_)
tak = cut(cut(tak, sidoslit), mirror_x(sidoslit))
DET5_DEG = float(os.environ.get('PL_DET5_DEG', 30.0))
TF = TPL['takf']
def _leg_mid(flat):                               # template flat leg (to the bend line, drawn for t 10) -> mid-line leg for T_TAKF
    return flat + bd(DET5_DEG, T_TPL) / 2 - (T_TAKF / 2) * math.tan(math.radians(DET5_DEG / 2))
L1 = _leg_mid(TF['leg_hi']); L2 = _leg_mid(TF['leg_lo'])         # 156 leg on the flange, 140 leg up to the roof underside
Q1 = P0 - L_FL * nu + (T_TAK / 2) * ub
def det5_end(th1):
    s1 = math.cos(th1) * ub + math.sin(th1) * nu; s2 = math.cos(th1 + math.radians(DET5_DEG)) * ub + math.sin(th1 + math.radians(DET5_DEG)) * nu
    Q2 = Q1 + L1 * s1; return Q2, Q2 + L2 * s2, s2
th1 = brentq(lambda th: nu @ (det5_end(th)[1] - RB_top) + T_TAK, math.radians(-60), math.radians(80))
Q2, Q3, s2 = det5_end(th1)
s1_ = math.cos(th1) * ub + math.sin(th1) * nu
def bent_strip(Pa, sa_, Pb_, sb_, t, ri, ext_end=20.0):
    cz = sa_[0] * sb_[1] - sa_[1] * sb_[0]; sgn = 1.0 if cz > 0 else -1.0
    lft = lambda v: np.array([-v[1], v[0]]) * sgn
    al = math.acos(float(np.clip(sa_ @ sb_, -1, 1))); rm = ri + t / 2
    Qc = Pa + (L1) * sa_
    ta, tb = Qc - rm * math.tan(al / 2) * sa_, Qc + rm * math.tan(al / 2) * sb_
    Cc_ = ta + rm * lft(sa_)
    bis_ = (lft(sa_) + lft(sb_)); bis_ = -bis_ / np.linalg.norm(bis_)
    def off(q, v, h): return q + h * lft(v)
    E = Pb_ + ext_end * sb_
    inner = [off(Pa, sa_, t / 2), off(ta, sa_, t / 2)], ('A', off(ta, sa_, t / 2), Cc_ + (rm - t / 2) * bis_, off(tb, sb_, t / 2)), [off(tb, sb_, t / 2), off(E, sb_, t / 2)]
    outer = [off(E, sb_, -t / 2), off(tb, sb_, -t / 2)], ('A', off(tb, sb_, -t / 2), Cc_ + (rm + t / 2) * bis_, off(ta, sa_, -t / 2)), [off(ta, sa_, -t / 2), off(Pa, sa_, -t / 2)]
    segs = lines(inner[0], False) + [inner[1]] + lines(inner[2], False) + lines([inner[2][1], outer[0][0]], False) \
        + lines(outer[0], False) + [outer[1]] + lines(outer[2], False) + lines([outer[2][1], inner[0][0]], False)
    return segs, Cc_
takf_segs, C5 = bent_strip(Q1, s1_, Q3, s2, T_TAKF, RI)
takf = yz_prism(takf_segs, -1300, 1300)
below_roof_bot = halfspace(yz(*(RB_top - T_TAK * nu)), np.array([0, -nu[0], -nu[1]]))
for h_ in (inside_in_R, inside_in_L, below_roof_bot): takf = common(takf, h_)
takf = cut(takf, tak)

# ---------- 07 Skär
skar = yz_prism(lines([lip_in, front_top, front_top - T_SKAR * nf, lip_in - T_SKAR * nf]), -W_CUT / 2, W_CUT / 2)
sidoslit = cut(sidoslit, skar)
SLIT_TIP_BEHIND_FRONT = float((det3_to3d(tipB, p)[1:] - front_top) @ uf)

# ---------- 08 S70 ears (P1800 30 mm), seat on the roof top, hook against the flange front face
EAR = TPL['s70_ear']; EAR_IN = float(os.environ.get('PL_EAR_INSIDE', 455.0)); T_EAR = 30.0
EO = np.array(EAR['outline']); EAR_CC = EAR['cc']; EAR_R = EAR['hole_r']; V_SEAT = EAR['seat_v']
_face = EO[(EO[:, 1] > V_SEAT + 10) & (np.abs(EO[:, 0]) < 3)]
U_FACE = float(np.median(_face[:, 0])) if len(_face) else 0.0     # ear's contact line with the flange front face
def ear_pt(u, v, x): return np.array([x, *(P0 + (u - U_FACE) * ub + (V_SEAT - v) * nu)])
def ear_solid(x_in):
    pts = [ear_pt(u, v, x_in) for u, v in EO[:-1]]
    sol = prism(face(poly_segs(pts)), (T_EAR, 0, 0))
    for uc in (0.0, EAR_CC):
        cc_ = ear_pt(uc, 0.0, x_in - 1)
        sol = cut(sol, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*cc_), gp_Dir(1, 0, 0)), EAR_R, T_EAR + 2).Shape())
    return sol
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
def unify(s_):
    u_ = ShapeUpgrade_UnifySameDomain(s_, True, True, False); u_.Build(); return u_.Shape()
ear_R = unify(ear_solid(EAR_IN / 2)); ear_L = mirror_x(ear_R)
PIN_FRONT = ear_pt(0, 0, 0)[1:]; PIN_REAR = ear_pt(EAR_CC, 0, 0)[1:]

# ---------- 09 Keps + 10 stag from the V2 STEP (S60 design), anchored at the roof's front-top corner as on PL1600
K = solids(read_step(_os.path.join(DATA, 'keps_v2.step')))   # 0,3 outboard gussets; 1,2 ear gussets; 4,5 end plates; 6,7 ears; 8 keps
e_x = np.array([0, -nu[0], -nu[1]]); e_y = np.array([0, ub[0], ub[1]]); e_z = np.array([1.0, 0, 0])
o_ = yz(*P0) - 5 * e_x - 83 * e_y - 192.5 * e_z
TS = gp_Trsf(); TS.SetValues(e_x[0], e_y[0], e_z[0], o_[0], e_x[1], e_y[1], e_z[1], o_[1], e_x[2], e_y[2], e_z[2], o_[2])
def to_b(q): return o_ + q[0] * e_x + q[1] * e_y + q[2] * e_z
att = to_b([25.0, 85.0, 192.5])
L_KEPS = 2 * Xface(p, att[1], att[2]) - 8.0
kf = L_KEPS / 1485.0
g_ = gp_GTrsf(); g_.SetVectorialPart(gp_Mat(1, 0, 0, 0, 1, 0, 0, 0, kf)); g_.SetTranslationPart(gp_XYZ(0, 0, 192.5 * (1 - kf)))
keps = transform(BRepBuilderAPI_GTransform(K[8], g_, True).Shape(), TS)
def xshift(s, dx): t_ = gp_Trsf(); t_.SetTranslation(gp_Vec(dx, 0, 0)); return transform(s, t_)
X_EAR_MID = EAR_IN / 2 + T_EAR / 2
g_in = [transform(K[i], TS) for i in (1, 2)]                       # S60 ear-plane gussets at -/+182.5
g_in = [xshift(g_in[0], -(X_EAR_MID - 182.5)), xshift(g_in[1], X_EAR_MID - 182.5)]
g_in = [cut(g_in[0], ear_L), cut(g_in[1], ear_R)]
g_out_raw = [transform(K[i], TS) for i in (0, 3)]                 # outboard at -/+467.5
cen_go = centroid(g_out_raw[1])
X_SIDE_MID = Xface(p, cen_go[1], cen_go[2], T_SIDE / 2)
X_GUSSET_OUT = (X_EAR_MID + X_SIDE_MID) / 2
g_out = [xshift(g_out_raw[0], -(X_GUSSET_OUT - 467.5)), xshift(g_out_raw[1], X_GUSSET_OUT - 467.5)]
gussets = [g_out[0], g_in[0], g_in[1], g_out[1]]
for e_ in (ear_L, ear_R): keps = cut(keps, e_)
keps = cut(keps, tak)

# ---------- assemble + final frame (floor horizontal, origin cutter front-bottom centre)
parts = {'01 Svep': svep, '02 Tak': tak, '03 Sida H': sidab, '03 Sida V': mirror_x(sidab),
         '05 Takförstärkning': takf, '06 Sidoslit H': sidoslit, '06 Sidoslit V': mirror_x(sidoslit),
         '07 Skär': skar, '08 S70 öra H': ear_R, '08 S70 öra V': ear_L, '09 Keps': keps}
for i, gs in enumerate(gussets): parts[f'10 S70 stag {i + 1}'] = gs
fb = front_top - T_SKAR * nf
rotT = gp_Trsf(); rotT.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), -a12)
ca, sa = math.cos(-a12), math.sin(-a12)
fb_r = np.array([fb[0] * ca - fb[1] * sa, fb[0] * sa + fb[1] * ca])
trn = gp_Trsf(); trn.SetTranslation(gp_Vec(0, -fb_r[0], -fb_r[1]))
FINAL = trn.Multiplied(rotT)
def to_final_pt(q):
    q = np.asarray(q, float); return np.array([q[0], q[1] * ca - q[2] * sa - fb_r[0], q[1] * sa + q[2] * ca - fb_r[1]])
def to_final_vec(v):
    v = np.asarray(v, float); return np.array([v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca])
final = {k_: transform(v_, FINAL) for k_, v_ in parts.items()}
tip3 = det3_to3d(tipB, p)
meta = dict(W_cut=W_CUT, clear_tips=CLEAR_TIPS, DX=DX, plan=PLAN, lean=LEAN, ledge=LEDGE, X0=p[2],
            clear_lip=2 * Xface(p, *lip_in, T_SIDE), sweep_lip=2 * (Xface(p, *lip_mid) + LEDGE / n_out[0]),
            sweep_top=2 * (Xface(p, ARC_C[0] + Rm, Z_TOP) + LEDGE / n_out[0]),
            roof_back=2 * Xface(p, *RB_bot), roof_bend=2 * Xface(p, *(P0 - T_TAK * nu)), keps_len=L_KEPS,
            det5_th1=math.degrees(th1), det5_deg=DET5_DEG, bend_deg=math.degrees(theta_b), flange_ledge=LEDGE,
            slit_tip_behind_cutter_front=SLIT_TIP_BEHIND_FRONT, sweep_top_trim=Z_TOP_TEMPLATE - Z_TOP,
            ear_inside=EAR_IN, ear_mid_x=X_EAR_MID, gusset_out_x=X_GUSSET_OUT, side_mid_x_at_gusset=X_SIDE_MID,
            pin_front_above_roof=float((PIN_FRONT - P0) @ nu), pin_front_ahead_of_face=float(-(PIN_FRONT - P0) @ ub - 0.0))


# ---------------- model description used by the generic exporter (toolkit r2)
TITLE = 'utan rör + S70'
L_SWEEP = L_SW_EFF
MAT = {'01': ('Hardox 450', T_SWEEP), '02': ('S355J2+N', T_TAK), '03': ('Hardox 450', T_SIDE), '04': ('Hardox 450', T_SIDE),
       '05': ('S355J2+N', T_TAKF), '06': ('Hardox 400', T_SLIT), '07': ('Hardox 500', T_SKAR), '08': ('S355J2+N', T_EAR),
       '09': ('enl. STEP', 10), '10': ('enl. STEP', 10)}
for _k in MAT: MAT[_k] = (MAT[_k][0], int(MAT[_k][1]) if float(MAT[_k][1]).is_integer() else MAT[_k][1])
NB_SWEEP = 14                                    # as the template's 14 bend lines (first/last on the tangents)
SWEEP_BEND_S = [Lf + k_ * La / (NB_SWEEP - 1) for k_ in range(NB_SWEEP)]
SWEEP_BEND_NOTE = '%.2f°' % (78.0 / NB_SWEEP)
SWEEP_LABEL = ['Valsas Ri %.1f / 78°  ELLER kantbockas %d x %.2f° (c/c %.1f)' % (R_in, NB_SWEEP, 78.0 / NB_SWEEP, La / (NB_SWEEP - 1)),
               'Utbredning på mittytan (K 0.5). Nederkant = skärsida. Halvmåne-/sidkant: %.0f mm avsats.' % LEDGE]
SWEEP_ROW_NOTE = 'Valsas Ri %.1f/78° eller %d x %.2f° kantbockning' % (R_in, NB_SWEEP, 78.0 / NB_SWEEP)
PLATE_SPECS = lambda: [('06 Sidoslit', sidoslit, 2, 'spegelvänd 1 av 2', (P_inR, n_out), 'Spegelvänt par'),
                       ('07 Skär', skar, 1, 'standard flatstål %dx%d' % (T_SKAR, W_SKAR), (None, None),
                        'Flatstål %dx%d kapat %.0f' % (T_SKAR, W_SKAR, W_CUT)),
                       ('08 S70 öra', ear_R, 2, 'hål c/c %.1f, Ø%.1f' % (EAR_CC, 2 * EAR_R), (None, None),
                        'Hål c/c %.1f, Ø%.1f (nest P1800 30mm S70 Grindar)' % (EAR_CC, 2 * EAR_R)),
                       ('10 S70 stag yttre', g_out[1], 2, 'spegelvänd 1 av 2', (None, None), 'x = ±%.1f' % X_GUSSET_OUT),
                       ('10 S70 stag inre', g_in[1], 2, 'spegelvänd 1 av 2', (None, None), 'i öronens mittplan, x = ±%.1f' % X_EAR_MID)]
PLATE_NAMES = {'06 Sidoslit H', '06 Sidoslit V', '07 Skär', '08 S70 öra H', '08 S70 öra V'}
KEPS_NOTE = 'Längd %.0f (din STEP 1485), urtag för S70-öronen' % L_KEPS
DET5_LABEL = '%.0f-benet kant-mot-kant mot takflänsen, %.0f-benet upp mot takets undersida (mallens ben, ritade för t10).' % (TF['leg_hi'], TF['leg_lo'])
DET5_ROW_NOTE = '%.0f-benet mot flänsen' % TF['leg_hi']
SIDE_LABEL_EXTRA = ['Ri/t %.1f < SSAB 3.5 (Hardox 450): nästla med bocklinjen tvärs valsriktningen, slipa plasmakanterna vid bockändarna.' % (RI_B / T_SIDE)]
