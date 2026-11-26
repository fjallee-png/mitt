"""v3: flat pattern of '03 Sida med bockad halvmåne' and the as-fabricated (square-cut, bent) solid built back from that flat.
Import after build3 (uses its geometry). All flat coordinates are in the side plate's OUTER-face frame."""
import math, numpy as np
from model import *
from plb_flats import planar_outline, simplify
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity

BA_B = theta_b * (RI_B + KF_B * T_SIDE)                     # bend allowance (neutral arc), mm
L_SW = L_SWEEP                                 # developed mid-surface length (model)


def plane_X(M, Y, Z):
    return M[0] - (FN[1] * (Y - M[1]) + FN[2] * (Z - M[2])) / FN[0]


def contact(M, Tf, n=3000):
    """flange-face ∩ sweep inner surface: arrays (l, d) measured from the face's own tangent line"""
    out = []
    for s in np.linspace(0, L_SW, n):
        Y, Z = inner_prof(s); q = np.array([plane_X(M, Y, Z), Y, Z])
        out.append(((q - Tf) @ lvec, (q - Tf) @ g_f))
    a = np.array(out); return a[a[:, 1] > 0]


co, ci = contact(M_out, Tf_o), contact(M_in, Tf_i)
lg = np.linspace(min(co[:, 0].min(), ci[:, 0].min()), max(co[:, 0].max(), ci[:, 0].max()), 1500)
def interp(c):
    o = np.argsort(c[:, 0]); return np.interp(lg, c[o, 0], c[o, 1], left=0.0, right=0.0)
D_l = np.minimum(interp(co), interp(ci))                      # square cut: the shorter face governs (outer face: acute side)
keep = D_l > 0.05
l_fa, l_fb = lg[keep][0], lg[keep][-1]

# side portion: outer face outline of the contoured part, in its own 2D frame
o_s, ex_s, ey_s, n_s, loops_s = planar_outline(sidab, Pout, n_out)
def to2(q): return np.array([(q - o_s) @ ex_s, (q - o_s) @ ey_s])
def to3(P): return o_s + P[0] * ex_s + P[1] * ey_s
side_pts = []
for L in loops_s[:1]:
    for _, sp, _ in L:
        for q in sp:
            v = to2(q)
            if not side_pts or np.linalg.norm(v - side_pts[-1]) > 1e-6: side_pts.append(v)
side_poly_o = Polygon(side_pts).buffer(0)
# square-cut side portion: keep only what lies inside BOTH face outlines (projected along the plate normal), so no edge of the
# plasma-cut plate pokes past the sweep or the roof underside where the ideal edge is bevelled
_oi, _exi, _eyi, _ni, loops_i = planar_outline(sidab, P_inR, n_out)
side_pts_i = []
for L in loops_i[:1]:
    for _, sp, _ in L:
        for q in sp:
            v = np.array([(q - o_s) @ ex_s, (q - o_s) @ ey_s])
            if not side_pts_i or np.linalg.norm(v - side_pts_i[-1]) > 1e-6: side_pts_i.append(v)
side_poly = side_poly_o.intersection(Polygon(side_pts_i).buffer(0))
if side_poly.geom_type != 'Polygon': side_poly = max(side_poly.geoms, key=lambda g_: g_.area)
T2 = to2(Ts_o); l2 = to2(Ts_o + lvec) - T2; l2 /= np.linalg.norm(l2); gs2 = to2(Ts_o + g_s) - T2; gs2 /= np.linalg.norm(gs2)
def flat_pt(l, off): return T2 + l * l2 + off * gs2           # off: + into side body, − across the bend into the flange
# side tangent-edge extent (where the side outer face meets the bend)
P_side = np.array(side_poly.exterior.coords)
on_T = np.abs((P_side - T2) @ gs2) < 0.05
ls_on = (P_side[on_T] - T2) @ l2
l_sa, l_sb = ls_on.min(), ls_on.max()
fl_poly = Polygon([flat_pt(l, -BA_B) for l in (l_fa, l_fb)][::-1] + [flat_pt(l, -BA_B - d) for l, d in zip(lg[keep], D_l[keep])]).buffer(0)
# bend zone ends: for each station across the bend, the l-range where both the inner and the outer fibre are above the sweep
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
w_b = (nf_out - math.cos(theta_b) * n_out) / math.sin(theta_b)
def _inside_bucket(P):
    c_ = BRepClass3d_SolidClassifier(IN_inner, gp_Pnt(*map(float, P)), 1e-4); return c_.State() in (TopAbs_IN, TopAbs_ON)
def _fibre(l, ph, r): return Cb + l * lvec + r * (math.cos(ph * theta_b) * n_out + math.sin(ph * theta_b) * w_b)
def _ok(l, ph): return _inside_bucket(_fibre(l, ph, RI_B)) and _inside_bucket(_fibre(l, ph, RI_B + T_SIDE))
def _edge(ph, sgn):
    lo, hi = 0.0, sgn * 900.0
    for _ in range(40):
        m_ = (lo + hi) / 2
        if _ok(m_, ph): lo = m_
        else: hi = m_
    return lo
PH = np.linspace(0.0, 1.0, 13)
LA = np.array([_edge(ph, -1) for ph in PH]); LB = np.array([_edge(ph, +1) for ph in PH])
bend_quad = Polygon([flat_pt(l_, -ph * BA_B) for l_, ph in zip(LB, PH)] + [flat_pt(l_, -ph * BA_B) for l_, ph in zip(LA[::-1], PH[::-1])]).buffer(0)
flat_union = unary_union([side_poly.buffer(0.3, join_style=2), bend_quad.buffer(0.3, join_style=2), fl_poly.buffer(0.3, join_style=2)]).buffer(-0.3, join_style=2)
if flat_union.geom_type != 'Polygon': flat_union = max(flat_union.geoms, key=lambda g_: g_.area)
FLAT = np.array(flat_union.exterior.coords)
bend_a = flat_pt(float(np.interp(0.5, PH, LA)), -BA_B / 2); bend_b = flat_pt(float(np.interp(0.5, PH, LB)), -BA_B / 2)
# V160 check: flange width from the bend line, along the bend
W_from_bend = BA_B / 2 + D_l
def formable(th):
    ok = lg[(W_from_bend >= th) & keep]; return (ok.min(), ok.max()) if len(ok) else (None, None)


# ---------- as-fabricated solid from the flat (square-cut edges everywhere)
def poly3(P2, M3):
    pts = [M3(p_) for p_ in P2[:-1]]
    return face(poly_segs(pts))
from cad import poly_segs
half_side = flat_union.intersection(Polygon([flat_pt(-5000, 0.0), flat_pt(5000, 0.0), flat_pt(5000, 3000.0), flat_pt(-5000, 3000.0)]))
half_fl = flat_union.intersection(Polygon([flat_pt(-5000, -BA_B), flat_pt(5000, -BA_B), flat_pt(5000, -3000.0), flat_pt(-5000, -3000.0)]))
def flange3(P):
    l = (np.asarray(P) - T2) @ l2; off = (np.asarray(P) - T2) @ gs2; d = -off - BA_B
    return Tf_o + l * lvec + d * g_f
def largest(g_):
    return g_ if g_.geom_type == 'Polygon' else max(g_.geoms, key=lambda x: x.area)
hs = largest(side_poly); hf = largest(fl_poly)      # analytic pieces (the union's seams can leave sub-mm slivers)
def clean2d(g_, tol=0.02, dmin=0.05):
    P_ = np.array(g_.simplify(tol, preserve_topology=True).exterior.coords)
    out = [P_[0]]
    for q in P_[1:]:
        if np.linalg.norm(q - out[-1]) >= dmin: out.append(q)
    if np.linalg.norm(out[0] - out[-1]) < dmin: out[-1] = out[0]
    else: out.append(out[0])
    return np.array(out)
side_fab = prism(poly3(clean2d(hs), to3), -T_SIDE * n_out)
fl_fab = prism(poly3(clean2d(hf), flange3), T_SIDE * FN)
w_b = (nf_out - math.cos(theta_b) * n_out) / math.sin(theta_b)
_dir = lambda a: math.cos(a) * n_out + math.sin(a) * w_b
_dl = math.radians(1.0)          # extend the bend 1° into both legs so the fuse sees overlapping volumes, not touching faces
shell_prof = [('A', Cb + RI_B * _dir(-_dl), Cb + RI_B * bis, Cb + RI_B * _dir(theta_b + _dl)),
              ('L', Cb + RI_B * _dir(theta_b + _dl), Cb + (RI_B + T_SIDE) * _dir(theta_b + _dl)),
              ('A', Cb + (RI_B + T_SIDE) * _dir(theta_b + _dl), Cb + (RI_B + T_SIDE) * bis, Cb + (RI_B + T_SIDE) * _dir(-_dl)),
              ('L', Cb + (RI_B + T_SIDE) * _dir(-_dl), Cb + RI_B * _dir(-_dl))]
trS = gp_Trsf(); trS.SetTranslation(gp_Vec(*(-2000.0 * lvec)))
shell = transform(prism(face(shell_prof), 4000.0 * lvec), trS)
for h_ in (IN_inner, below_Dline, behind_butt_deep): shell = common(shell, h_)   # bend-zone ends follow the sweep (≤ BA wide)
sidab_fab = fuse(fuse(side_fab, shell), fl_fab)
BENT = dict(theta_deg=math.degrees(theta_b), BA=BA_B, Ri=RI_B, K=KF_B, l_range_flange=(l_fa, l_fb), l_range_side=(l_sa, l_sb),
            bend_len=float(np.linalg.norm(bend_b - bend_a)), flange_max_from_bend=float(W_from_bend.max()))
