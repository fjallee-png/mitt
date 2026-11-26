"""PL1600 'utan rör' + S60, v4 design intent (v3 + Filip 2026-11-23: half-moon bend on an R25 punch (Ri 25), roof flange and
Det 5 modelled with their press-brake bend radius (R10 punch, V160 die: Filip's Ri 16 / K 0.33 pair) instead of sharp corners).
v3: keps end plates removed; half-moons bent from the side plates, flange standing on the sweep curve with the same 10 mm ledge
as the sides; Det 5 per GA.
Rules (Filip + fit): sides stand on sweep with 10 mm ledge outside; walls 10.5° plan taper, 3.0° outward lean;
sidoslit inner face flush with side plate (12 mm proud outside); roof sits on top of walls, edges flush with side-plate
outer faces, notched around sidoslits; flange 90°; Det 5 inside the box; cutter butt to lip, top flush with floor;
keps + S60 from 'Overfill protection and Coupler V2.step', ear notch on roof top-front corner.
Width: W_CUT = cutter length = overall width over sidoslit outer faces at cutter front edge (env PL_WCUT, default MALL).
Other env parameters: PL_LEDGE (10), PL_RI_ROOF/PL_K_ROOF (16/0.33), PL_RI_HM/PL_K_HM (25/0.45). Data: PLB_DATA (toolkit/data)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))

import sys, os, math, json, numpy as np
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from design2 import (A, B, Cc, D, Ept, Vf, flat2s, prof, lip_mid, uf, a12, ARC_C, Rm, T_SWEEP, T_SIDE, T_SLIT, T_TAK,
                     T_MONE, nf, lip_in, lip_out, Yb_in, Yb_out, V_in, Z_TOP, FC as FC0, FN, side_planes, Xface,
                     side_frame, det3_to3d, roof_line, LEDGE)
from cad import *
from occ_util import read_step, solids
from OCP.gp import gp_Trsf, gp_Ax1, gp_GTrsf, gp_Mat, gp_XYZ, gp_Ax2
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from scipy.optimize import brentq

LEDGE = float(_os.environ.get('PL_LEDGE', LEDGE))                # sweep edge / half-moon ledge outside the side plates, mm
PLAN, LEAN = 10.5, 3.0
X0_FIT = 709.03
b, c = -math.tan(math.radians(PLAN)), math.tan(math.radians(LEAN))
R_in, R_out = Rm - T_SWEEP / 2, Rm + T_SWEEP / 2
def yz(y, z, x=0.0): return np.array([x, y, z], float)
def mir(v): v = np.array(v, float); v[0] = -v[0]; return v
def arcpt(R, deg): return ARC_C + R * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
T_in, T_out = arcpt(R_in, 282), arcpt(R_out, 282)
Bk_in, Bk_out = arcpt(R_in, 360), arcpt(R_out, 360)
top_in, top_out = np.array([Yb_in, Z_TOP]), np.array([Yb_out, Z_TOP])
front_top = lip_in - 250 * uf
def lines(pts, closed=True):
    out = []; n = len(pts)
    for i in range(n if closed else n - 1):
        a_, b_ = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
        if np.linalg.norm(a_ - b_) > 1e-6: out.append(('L', a_, b_))
    return out
def yz_prism(segs2d, x0=-1600.0, x1=1600.0):
    segs = []
    for s in segs2d:
        if s[0] == 'L': segs.append(('L', yz(*s[1], x=x0), yz(*s[2], x=x0)))
        else: segs.append(('A', yz(*s[1], x=x0), yz(*s[2], x=x0), yz(*s[3], x=x0)))
    return prism(face(segs), (x1 - x0, 0, 0))
def w_cut_for(X0):
    p_ = (b, c, X0); return 2 * Xface(p_, *front_top, offset_in=T_SIDE - T_SLIT)
W_CUT_MALL = w_cut_for(X0_FIT)
W_CUT = float(os.environ.get('PL_WCUT', W_CUT_MALL))
DX = (W_CUT - W_CUT_MALL) / 2
p = (b, c, X0_FIT + DX)
FC = FC0 + np.array([DX, 0, 0])
n_out, Pout = side_planes(p)
P_inR = Pout - T_SIDE * n_out

# ---------- regions
def interior(lip, T, R, Bk, top):
    F0 = lip - 3000 * uf; Yfar = F0[0] - 1500
    segs = lines([F0, T], False) + [('A', T, arcpt(R, 321), Bk)] + lines([Bk, top, top + [0, 3000], [Yfar, top[1] + 3000], [Yfar, F0[1]], F0], False)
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
svep = yz_prism(prof_segs, -1500, 1500)
for h in (inside_ledge_R, inside_ledge_L, facetkeep_R, facetkeep_L): svep = common(svep, h)

# ---------- roof lines: bottom through D along side-plate top edge; top 10 above
Dp, d = roof_line(p); nu = np.array([d[1], -d[0]]); ub = -d
RB_bot = Dp[1:] + d * ((Yb_out - Dp[1]) / d[0])
RB_top = RB_bot + T_TAK * nu
RI, KF = float(_os.environ.get('PL_RI_ROOF', 16.0)), float(_os.environ.get('PL_K_ROOF', 0.33))   # roof flange + Det 5: R10 punch, V160 (Filip's verified pair)
def bd(angle_deg, t=10.0):
    a_ = math.radians(angle_deg); return 2 * (RI + t) * math.tan(a_ / 2) - a_ * (RI + KF * t)
BD90 = bd(90); L_MAIN = 567.15 + BD90 / 2; L_FL = 120.67 + BD90 / 2
P0 = RB_top + d * L_MAIN
below_Dline = halfspace(yz(*RB_bot), np.array([0, -nu[0], -nu[1]]))

# ---------- 03 Sida (right) — template front edge, design-intent bottom/back/chord/top
def flat3d(q): return det3_to3d(q, p)
Cg = np.array([9403.93, 7025.23]); Rg = 264.8
G = np.array([9668.71, 7028.75]); H = np.array([9535.21, 6795.26]); F = np.array([9665.66, 7258.51])
mid_GH = Cg + Rg * np.array([math.cos(math.radians(330)), math.sin(math.radians(330))])
A_ext = A + (A - H) / np.linalg.norm(A - H) * 150; F_ext = F + (F - G) / np.linalg.norm(F - G) * 260
butt_back = [('L', flat3d(A_ext), flat3d(A)), ('L', flat3d(A), flat3d(H)), ('A', flat3d(H), flat3d(mid_GH), flat3d(G)),
             ('L', flat3d(G), flat3d(F)), ('L', flat3d(F), flat3d(F_ext)), ('L', flat3d(F_ext), flat3d(F_ext + [2500, 0])),
             ('L', flat3d(F_ext + [2500, 0]), flat3d(A_ext + [2500, 0])), ('L', flat3d(A_ext + [2500, 0]), flat3d(A_ext))]
tr = gp_Trsf(); tr.SetTranslation(gp_Vec(*(-20 * n_out)))
behind_butt = transform(prism(face(butt_back), 60 * n_out), tr)
sida_v2 = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, facetkeep_R, below_Dline, behind_butt): sida_v2 = common(sida_v2, h_)

# ---------- 06 Sidoslit (right)
c6 = np.array([6029.81, 7067.28]); rot6 = math.radians(0.345)
Rm6 = np.array([[math.cos(rot6), -math.sin(rot6)], [math.sin(rot6), math.cos(rot6)]])
def m6(q): return Rm6 @ (np.asarray(q, float) - c6) + Cg
def a6(cen, R, a0, a1):
    am = (a0 + a1) / 2
    return [m6(np.asarray(cen) + R * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])) for a in (a0, am, a1)]
tipT = m6([5637.43, 6692.96]); tipB6 = m6([5637.35, 6660.17])
u_ab = (B - A) / np.linalg.norm(B - A); u_tip = (tipT - tipB6) / np.linalg.norm(tipT - tipB6)
tipB = A + np.linalg.solve(np.array([u_ab, -u_tip]).T, tipB6 - A)[0] * u_ab
fil19 = a6([5656.74, 6692.91], 19.31, 179.86, 119.86)
r119a = a6(c6, 119.62, 299.86, 334.86); r119b = a6(c6, 119.62, 334.86, 372.19)
r36a = a6([6152.99, 7235.64], 36.2, 192.14, 166.98); r24 = a6([6168.26, 7355.28], 24.13, 166.98, 76.98)
r36b = a6([6250.3, 7323.92], 36.2, 76.98, 28.26); r90 = a6([6202.68, 7298.33], 90.26, 28.26, 0.42)
SLIT2D = [('L', A, tipB), ('L', tipB, tipT), ('A', *fil19), ('L', fil19[2], r119a[0]), ('A', *r119a), ('A', *r119b),
          ('L', r119b[2], r36a[0]), ('A', *r36a), ('L', r36a[2], r24[0]), ('A', *r24), ('L', r24[2], r36b[0]), ('A', *r36b),
          ('A', r90[0], r90[1], F), ('L', F, G), ('A', G, mid_GH, H), ('L', H, A)]
slit_f = face([(s[0],) + tuple(flat3d(q) for q in s[1:]) for s in SLIT2D])
tr2 = gp_Trsf(); tr2.SetTranslation(gp_Vec(*(-2 * n_out)))
sidoslit = common(transform(prism(slit_f, (T_SLIT + 4) * n_out), tr2), slab(P_inR, n_out, 0, T_SLIT))

# ---------- 03 Sida med bockad halvmåne (right) — v3
# sweep chamfer edge plane stays FC/FN (fitted to the template sweep trim curve); flange outer face LEDGE mm inboard of it
def facet_X(Y, Z): return FC[0] - (FN[1] * (Y - FC[1]) + FN[2] * (Z - FC[2])) / FN[0]
def outer_prof(s):
    P_, tng = prof(s); return P_ + np.array([tng[1], -tng[0]]) * T_SWEEP / 2
def inner_prof(s):
    P_, tng = prof(s); return P_ - np.array([tng[1], -tng[0]]) * T_SWEEP / 2
M_out = FC + LEDGE * FN; M_in = FC + (LEDGE + T_MONE) * FN          # flange outer / inner face planes (normal FN)
nf_out = -FN                                                       # flange outward normal
lvec = np.cross(n_out, FN); lvec /= np.linalg.norm(lvec)           # bend axis direction
theta_b = math.acos(float(np.clip(n_out @ nf_out, -1, 1)))         # bend (deflection) angle
RI_B, KF_B = float(_os.environ.get('PL_RI_HM', 25.0)), float(_os.environ.get('PL_K_HM', 0.45))   # half-moon: R25 punch; K per DIN 6935 for Ri/t 3.1
Cb = np.linalg.solve(np.array([n_out, nf_out, lvec]), np.array([n_out @ P_inR - RI_B, nf_out @ M_in - RI_B, lvec @ P_inR]))
Ts_i, Tf_i = Cb + RI_B * n_out, Cb + RI_B * nf_out                 # inner tangent lines (side / flange)
Ts_o, Tf_o = Cb + (RI_B + T_SIDE) * n_out, Cb + (RI_B + T_SIDE) * nf_out
g_s = np.cross(lvec, n_out); g_s /= np.linalg.norm(g_s)
if g_s @ FN < 0: g_s = -g_s                                        # into the side plate body (away from the bend)
g_f = np.cross(lvec, FN); g_f /= np.linalg.norm(g_f)
if g_f @ n_out > 0: g_f = -g_f                                     # into the flange (towards the sweep)
bis = (n_out + nf_out) / np.linalg.norm(n_out + nf_out)
LB = 1500.0
bprof = [('A', Ts_i, Cb + RI_B * bis, Tf_i), ('L', Tf_i, Tf_i + LB * g_f), ('L', Tf_i + LB * g_f, Tf_o + LB * g_f),
         ('L', Tf_o + LB * g_f, Tf_o), ('A', Tf_o, Cb + (RI_B + T_SIDE) * bis, Ts_o), ('L', Ts_o, Ts_i)]
trL = gp_Trsf(); trL.SetTranslation(gp_Vec(*(-2000.0 * lvec)))
bendfl = transform(prism(face(bprof), 4000.0 * lvec), trL)
side_up = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, below_Dline, behind_butt, halfspace(Ts_i, g_s)): side_up = common(side_up, h_)
trD = gp_Trsf(); trD.SetTranslation(gp_Vec(*(-500 * n_out)))
behind_butt_deep = transform(prism(face(butt_back), 560 * n_out), trD)   # same front-edge cut, deep enough for the flange
for h_ in (IN_inner, below_Dline, behind_butt_deep): bendfl = common(bendfl, h_)
sidab = fuse(side_up, bendfl)
# welded equivalents under the same rule (validation against template Det 3 / Det 4 only; not in the assembly)
sida_w = slab(Pout, -n_out, 0, T_SIDE)
for h_ in (IN_inner, below_Dline, behind_butt, halfspace(M_in, FN)): sida_w = common(sida_w, h_)
mone_w = common(common(common(halfspace(M_out, FN), halfspace(M_in, -FN)), IN_inner), inside_out_R)
mone_w = common(mone_w, behind_butt_deep)

# ---------- 02 Tak + flange, 05 Takförstärkning
def thick_poly(mid, t):
    mid = [np.asarray(q, float) for q in mid]; n = len(mid); L_ = []; R_ = []
    for i in range(n):
        if i in (0, n - 1):
            dv = mid[1] - mid[0] if i == 0 else mid[-1] - mid[-2]; nn = np.array([-dv[1], dv[0]]) / np.linalg.norm(dv)
            L_.append(mid[i] + nn * t / 2); R_.append(mid[i] - nn * t / 2); continue
        d1 = (mid[i] - mid[i - 1]) / np.linalg.norm(mid[i] - mid[i - 1]); d2 = (mid[i + 1] - mid[i]) / np.linalg.norm(mid[i + 1] - mid[i])
        n1 = np.array([-d1[1], d1[0]]); n2 = np.array([-d2[1], d2[0]]); m_ = n1 + n2; m_ /= np.linalg.norm(m_)
        k_ = (t / 2) / (m_ @ n1); L_.append(mid[i] + m_ * k_); R_.append(mid[i] - m_ * k_)
    return L_ + R_[::-1]
# roof + 90° flange with the press-brake radius (Ri 16, Ro 26) about centre CR; L_MAIN / L_FL stay outer-mould-line lengths
CR = P0 - (RI + T_TAK) * nu - (RI + T_TAK) * d
b45 = (nu + d) / np.linalg.norm(nu + d)
T_top, T_fo = P0 - (RI + T_TAK) * d, P0 - (RI + T_TAK) * nu          # outer tangents (roof top / flange front)
T_fi, T_bi = CR + RI * d, CR + RI * nu                               # inner tangents (flange back / roof underside)
roof_segs = lines([RB_top, T_top], False) + [('A', T_top, CR + (RI + T_TAK) * b45, T_fo)] \
    + lines([T_fo, P0 - L_FL * nu, P0 - L_FL * nu + 10 * ub, T_fi], False) + [('A', T_fi, CR + RI * b45, T_bi)] \
    + lines([T_bi, RB_top - 10 * nu, RB_top], False)
tak = yz_prism(roof_segs, -1200, 1200)
for h_ in (inside_out_R, inside_out_L): tak = common(tak, h_)
tak = cut(cut(tak, sidoslit), mirror_x(sidoslit))
BD42 = bd(42)
L1 = 120.67 + BD42 / 2 - 5 * math.tan(math.radians(21)); L2 = 254.61 + BD42 / 2 - 5 * math.tan(math.radians(21))
Q1 = P0 - L_FL * nu + 5 * ub
def det5_end(th1):
    s1 = math.cos(th1) * ub + math.sin(th1) * nu; s2 = math.cos(th1 + math.radians(42)) * ub + math.sin(th1 + math.radians(42)) * nu
    Q2 = Q1 + L1 * s1; return Q2, Q2 + L2 * s2, s2
th1 = brentq(lambda th: nu @ (det5_end(th)[1] - RB_top) + 10.0, math.radians(-40), math.radians(20))
Q2, Q3, s2 = det5_end(th1)
s1_ = math.cos(th1) * ub + math.sin(th1) * nu
def bent_strip(Pa, sa_, Pb_, sb_, t, ri, ext_end=20.0):
    """2D profile of a plate whose mid-line runs Pa->corner->Pb with one bend of inner radius ri (concave side found automatically)"""
    cz = sa_[0] * sb_[1] - sa_[1] * sb_[0]; sgn = 1.0 if cz > 0 else -1.0                 # +1: turns CCW, concave side = left
    lft = lambda v: np.array([-v[1], v[0]]) * sgn                                        # normal towards the concave side
    al = math.acos(float(np.clip(sa_ @ sb_, -1, 1))); rm = ri + t / 2
    Qc = Pa + (L1) * sa_                                                                 # mid-line corner (= Q2)
    ta, tb = Qc - rm * math.tan(al / 2) * sa_, Qc + rm * math.tan(al / 2) * sb_         # mid-line tangent points
    Cc = ta + rm * lft(sa_)
    bis_ = (lft(sa_) + lft(sb_)); bis_ = -bis_ / np.linalg.norm(bis_)                    # from the centre towards the corner
    def off(q, v, h): return q + h * lft(v)                                              # h>0: concave (inner) side
    E = Pb_ + ext_end * sb_
    inner = [off(Pa, sa_, t / 2), off(ta, sa_, t / 2)], ('A', off(ta, sa_, t / 2), Cc + (rm - t / 2) * bis_, off(tb, sb_, t / 2)), [off(tb, sb_, t / 2), off(E, sb_, t / 2)]
    outer = [off(E, sb_, -t / 2), off(tb, sb_, -t / 2)], ('A', off(tb, sb_, -t / 2), Cc + (rm + t / 2) * bis_, off(ta, sa_, -t / 2)), [off(ta, sa_, -t / 2), off(Pa, sa_, -t / 2)]
    segs = lines(inner[0], False) + [inner[1]] + lines(inner[2], False) + lines([inner[2][1], outer[0][0]], False) \
        + lines(outer[0], False) + [outer[1]] + lines(outer[2], False) + lines([outer[2][1], inner[0][0]], False)
    return segs, Cc
takf_segs, C5 = bent_strip(Q1, s1_, Q3, s2, 10.0, RI)
takf = yz_prism(takf_segs, -1200, 1200)
below_roof_bot = halfspace(yz(*(RB_top - 10 * nu)), np.array([0, -nu[0], -nu[1]]))
for h_ in (inside_in_R, inside_in_L, below_roof_bot): takf = common(takf, h_)
takf = cut(takf, tak)

# ---------- 07 Skär
X_slit_out_front = W_CUT / 2
skar = yz_prism(lines([lip_in, front_top, front_top - 25 * nf, lip_in - 25 * nf]), -X_slit_out_front, X_slit_out_front)
sidoslit = cut(sidoslit, skar)

# ---------- 08–10 S60 + keps from V2 STEP
K = solids(read_step(_os.path.join(DATA, 'keps_v2.step')))   # 0,3 outboard gussets; 1,2 ear gussets; 4,5 end plates; 6,7 ears; 8 keps
e_x = np.array([0, -nu[0], -nu[1]]); e_y = np.array([0, ub[0], ub[1]]); e_z = np.array([1.0, 0, 0])
o_ = yz(*P0) - 5 * e_x - 83 * e_y - 192.5 * e_z
TS = gp_Trsf(); TS.SetValues(e_x[0], e_y[0], e_z[0], o_[0], e_x[1], e_y[1], e_z[1], o_[1], e_x[2], e_y[2], e_z[2], o_[2])
def to_b(q): return o_ + q[0] * e_x + q[1] * e_y + q[2] * e_z
att = to_b([25.0, 85.0, 192.5])                          # keps attachment at box front
L_KEPS = 2 * Xface(p, att[1], att[2]) - 8.0              # flush with side-plate outer planes, 4 mm/side clearance
kf = L_KEPS / 1485.0
g_ = gp_GTrsf(); g_.SetVectorialPart(gp_Mat(1, 0, 0, 0, 1, 0, 0, 0, kf)); g_.SetTranslationPart(gp_XYZ(0, 0, 192.5 * (1 - kf)))
keps = transform(BRepBuilderAPI_GTransform(K[8], g_, True).Shape(), TS) if abs(kf - 1) > 1e-4 else transform(K[8], TS)
def zshift(s, dz): t_ = gp_Trsf(); t_.SetTranslation(gp_Vec(0, 0, dz)); return transform(s, t_)
def fix_holes(ear):
    z0, z1 = round(bbox(ear)[0][2], 3), round(bbox(ear)[1][2], 3)    # exact plate faces (bbox carries a tolerance gap)
    ear = fuse(ear, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-96.107, 533.523, z0), gp_Dir(0, 0, 1)), 30.30, z1 - z0).Shape())   # fill old hole, plate thickness only
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    def unify(s_):
        u_ = ShapeUpgrade_UnifySameDomain(s_, True, True, False); u_.Build(); return u_.Shape()
    ear = unify(ear)                     # merge the fill's end faces into the plate faces (else the flat keeps the old hole)
    newc = np.array([-96.058, 52.988]) + 480.0 * np.array([-0.049, 480.535]) / np.linalg.norm([-0.049, 480.535])
    return unify(cut(ear, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(newc[0], newc[1], z0 - 1), gp_Dir(0, 0, 1)), 30.25, z1 - z0 + 2).Shape()))
ears = [transform(fix_holes(K[i]), TS) for i in (6, 7)]
gussets = [transform(K[i], TS) for i in (0, 1, 2, 3)]
for e_ in ears: keps = cut(keps, e_)
keps = cut(keps, tak)

# ---------- assemble + final frame (floor horizontal, origin cutter front-bottom centre)
parts = {'01 Svep': svep, '02 Tak': tak, '03 Sida H': sidab, '03 Sida V': mirror_x(sidab),
         '05 Takförstärkning': takf, '06 Sidoslit H': sidoslit, '06 Sidoslit V': mirror_x(sidoslit),
         '07 Skär': skar, '08 S60 öra H': ears[1], '08 S60 öra V': ears[0], '09 Keps': keps}
for i, gs in enumerate(gussets): parts[f'10 S60 stag {i + 1}'] = gs
fb = front_top - 25 * nf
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
meta = dict(W_cut=W_CUT, W_cut_MALL=W_CUT_MALL, DX=DX, plan=PLAN, lean=LEAN, ledge=LEDGE,
            clear_tips=2 * tip3[0], clear_lip=2 * Xface(p, *lip_in, T_SIDE),
            sweep_lip=2 * (Xface(p, *lip_mid) + LEDGE / n_out[0]), sweep_top=2 * (Xface(p, ARC_C[0] + Rm, Z_TOP) + LEDGE / n_out[0]),
            roof_back=2 * Xface(p, *RB_bot), roof_bend=2 * Xface(p, *(P0 - 10 * nu)), keps_len=L_KEPS,
            det5_th1=math.degrees(th1), bend_deg=math.degrees(theta_b), flange_ledge=LEDGE)


# ---------------- model description used by the generic exporter (toolkit r2)
MODEL = 'PL1600'
TITLE = 'utan rör + S60'
T_TAKF = 10.0; DET5_DEG = 42.0; T_SKAR = 25.0; W_SKAR = 250.0
L_SWEEP = 395.09 + Rm * math.radians(78) + 192.6
MAT = {'01': ('Hardox 450', 10), '02': ('S355J2+N', 10), '03': ('Hardox 450', 8), '04': ('Hardox 450', 8),
       '05': ('S355J2+N', 10), '06': ('Hardox 400', 20), '07': ('Hardox 500', 25), '08': ('enl. STEP', 20),
       '09': ('enl. STEP', 10), '10': ('enl. STEP', 10)}
SWEEP_BEND_S = [395.09 + k_ * (Rm * math.radians(78)) / 11 for k_ in range(12)]
SWEEP_BEND_NOTE = '6.5°'
SWEEP_LABEL = ['Valsas Ri 482.5 / 78°  ELLER kantbockas 12 x 6.5° (c/c %.1f)' % ((Rm * math.radians(78)) / 11),
               'Utbredning på mittytan (K 0.5). Nederkant = skärsida. Halvmåne-/sidkant: 10 mm avsats.']
SWEEP_ROW_NOTE = 'Valsas Ri 482.5/78° eller 12 x 6.5° kantbockning'
PLATE_SPECS = lambda: [('06 Sidoslit', sidoslit, 2, 'spegelvänd 1 av 2', (P_inR, n_out), 'Spegelvänt par'),
                       ('07 Skär', skar, 1, 'standard flatstål 25x250', (None, None), 'Flatstål 25x250 kapat %.0f' % W_CUT),
                       ('08 S60 öra', fix_holes(K[7]), 2, 'hål c/c 480.0', (None, None), 'Hål c/c 480.0'),
                       ('10 S60 stag yttre', K[3], 2, 'spegelvänd 1 av 2', (None, None), ''),
                       ('10 S60 stag inre', K[1], 2, 'spegelvänd 1 av 2', (None, None), '')]
PLATE_NAMES = {'06 Sidoslit H', '06 Sidoslit V', '07 Skär', '08 S60 öra H', '08 S60 öra V'}
KEPS_NOTE = 'Längd %.0f (din STEP 1485)' % L_KEPS
DET5_LABEL = 'Kort ben kant-mot-kant mot takflänsen, långt ben upp mot takets undersida (enl. GA).'
DET5_ROW_NOTE = 'kort ben mot flänsen'
SIDE_LABEL_EXTRA = []
