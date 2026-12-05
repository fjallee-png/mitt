"""PL flat patterns (cut data) and the as-fabricated bent side, ported from toolkit r2 (plb_export.py, plb_bent.py).

Every flat is net shape (OmniWin applies kerf). Bent parts are developed with the shop's Ri/K pairs:
  * 01 Svep: analytic, on the mid-surface (K 0.5); section-bend or roll lines marked
  * 02 Tak, 05 Takförstärkning: sampled on the neutral fibre of the modelled bend (Ri/K of the roof tooling)
  * 03 Sida med bockad halvmåne: side outline + bend zone + flange cut on its outer-face contact line (acute side)
"""
import math

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec

from ...geom.cad import face, prism, common, fuse, transform, volume, poly_segs, bbox
from ...geom.flats import simplify, planar_outline, plane_face_area, loops2d, x_right, largest, clean2d
from ...geom.bend import die_min_flange
from ...geom.rolling import notch_positions, cut_notches, valsmall, valsmall_clear, NOTCH
from ...model import FlatDef


def _fmt(x, nd=2):
    return f'{x:.{nd}f}'.rstrip('0').rstrip('.')


# ---------------------------------------------------------------------------------------------- 01 Svep
def sweep_halfwidth(G, s):
    P_, _ = G.prof(s)
    xl = G.Xface(G.p, *P_) + G.LEDGE / G.n_out[0]
    return min(xl, G.facet_X(*P_)) if G.halfmoon else xl


def flat_svep(G, tag, mat):
    S = np.linspace(0, G.L_SW, 800)
    hw = np.array([sweep_halfwidth(G, s) for s in S])
    right = simplify(np.stack([hw, S], 1), 0.05)
    poly = np.vstack([right, (right * [-1, 1])[::-1]])
    sw = G.spec.get('sweep', {})
    nb = int(sw.get('n_bends', 12))
    forming = sw.get('forming', 'either')
    punch, die = sw.get('punch'), sw.get('die')
    tool = ' (%s)' % '/'.join(x for x in (punch, die) if x) if (punch or die) else ''
    step = G.dth / nb
    cc = G.La / (nb - 1)
    bends, bend_data = [], []
    if forming in ('section', 'either'):
        for k in range(nb):
            s_ = G.Lf + k * cc
            h = sweep_halfwidth(G, s_)
            bends.append(((-h, s_), (h, s_), _fmt(step) + '°' if k == 0 else ''))
            bend_data.append(dict(part='01 Svep', angle=step, length=2 * h, ri=None, k=0.5, t=G.T_SWEEP, mat=mat, kind='section',
                                  punch=punch, die=die))
    else:
        for s_, txt in ((G.Lf, 'valsstart'), (G.Lf + G.La, 'valsslut')):
            h = sweep_halfwidth(G, s_)
            bends.append(((-h, s_), (h, s_), txt))
        wmax = 2 * max(sweep_halfwidth(G, s_) for s_ in np.linspace(G.Lf, G.Lf + G.La, 50))
        bend_data.append(dict(part='01 Svep', angle=G.dth, length=wmax, ri=G.R_in, k=0.5, t=G.T_SWEEP, mat=mat, kind='rolled',
                              plate_width=float(2 * hw.max())))
    notch_txt, rep = '', {}
    if forming == 'rolled' and sw.get('roll_notches', True):
        pos, pitch = notch_positions(G.Lf, G.Lf + G.La, G.Rm, float(sw.get('notch_step_deg', NOTCH['step_deg'])))
        poly = cut_notches(poly, lambda s_: sweep_halfwidth(G, s_), pos)
        notch_txt = ' Valsmarkeringar %gx%g mm i båda kanter var %s° (c/c %.1f), %d st/kant.' % (
            NOTCH['depth'], NOTCH['length'], _fmt(float(sw.get('notch_step_deg', NOTCH['step_deg']))), pitch, len(pos))
        rep = dict(roll_notches=len(pos), notch_pitch=round(pitch, 2))
    roll = 'Valsas Ri %.1f / %s°' % (G.R_in, _fmt(G.dth))
    sect = 'kantbockas %d x %s° (c/c %.1f)%s' % (nb, _fmt(step), cc, tool)
    if forming == 'section':
        how, row = 'Kantbockas %d x %s° (c/c %.1f)%s' % (nb, _fmt(step), cc, tool), '%d x %s° kantbockning%s' % (nb, _fmt(step), tool)
    elif forming == 'rolled':
        how, row = roll + ' mellan linjerna', 'Valsas Ri %.1f/%s°' % (G.R_in, _fmt(G.dth))
    else:
        how, row = roll + '  ELLER ' + sect, 'Valsas Ri %.1f/%s° eller %d x %s° kantbockning' % (G.R_in, _fmt(G.dth), nb, _fmt(step))
    side_txt = 'Halvmåne-/sidkant' if G.halfmoon else 'Sidkant'
    label = [f'{tag} 01 Svep  t={_fmt(G.T_SWEEP)}  {mat}  1 st', how,
             f'Utbredning på mittytan (K 0.5). Nederkant = skärsida. {side_txt}: {G.LEDGE:.0f} mm avsats.' + notch_txt]
    return FlatDef(det='01', title='Svep', qty=1, material=mat, thickness=G.T_SWEEP, loops=[poly], bends=bends, label=label,
                   note=row, volume=volume(G.svep), bend_data=bend_data,
                   report=dict(lip=round(2 * sweep_halfwidth(G, 0), 1), top=round(2 * sweep_halfwidth(G, G.L_SW), 1), length=round(G.L_SW, 1),
                               **rep))


def svep_section(G, n=240):
    """The svep's cross-section (inner surface out and outer surface back) as a 2D polygon in (Y, Z)."""
    S = np.linspace(0, G.L_SW, n)
    return Polygon([G.inner_prof(s_) for s_ in S] + [G.outer_prof(s_) for s_ in S[::-1]])


def flat_valsmall(G, tag):
    """Check gauge for the rolled svep (shop pattern 'valsmall va900 ny'): floor and back-straight contact edges, arched."""
    sw = G.spec.get('sweep', {})
    vm = sw.get('valsmall_plate', {}) or {}
    t, mat = float(vm.get('t', 5.0)), vm.get('material', 'S355J2+N')
    F0 = G.inner_prof(0.0)
    fdir = G.inner_prof(1.0) - F0
    fdir /= np.linalg.norm(fdir)
    contact = min(float(vm.get('floor_contact', 280.7)), 0.8 * G.Lf)
    B0, B1 = G.inner_prof(G.Lf + G.La), G.inner_prof(G.L_SW)
    pts, info = valsmall(F0, fdir, B0, B1, G.ARC_C, floor_contact=contact)
    overlap = valsmall_clear(pts, svep_section(G))
    info['overlap_mm2'] = round(overlap, 2)
    label = [f'{tag} Valsmall  t={_fmt(t)}  {mat}  1 st  (verktyg, ingår ej i skopan)',
             'Läggs i den valsade svepen: raka kanter mot botten (%.0f mm från framkant) och mot bakre raka delen (%.0f mm).'
             % (contact, info['back_contact']),
             'Ri %.1f / %s° på svepets insida.' % (G.R_in, _fmt(G.dth))]
    P = Polygon(pts)
    return FlatDef(det='VM', title='Valsmall', qty=1, material=mat, thickness=t, loops=[pts], label=label,
                   note='Kontrollmall för valsad svep', volume=P.area * t, subdir='verktyg/', in_stycklista=False, report=info)


def _reach_x(solid, hi):
    """How far out along X a flat's edge is searched: the solid's own extent, never less than the old fixed limit (the
    limit alone cut PROFIL_S45's roof and Det 5 flats at 900 mm while the parts were 1100, 2026-12-04)."""
    return max(float(hi), float(max(abs(v) for v in (bbox(solid)[0][0], bbox(solid)[1][0]))) + 10.0)


# ---------------------------------------------------------------------------------------------- 02 Tak
def flat_tak(G, tag, mat):
    RI, KF, T = G.RI, G.KF, G.T_TAK
    OSSB90 = RI + T
    BA90 = math.pi / 2 * (RI + KF * T)
    y_b0 = G.L_MAIN - OSSB90
    hi = _reach_x(G.tak, 0.5 * G.W_CUT + 300.0)

    def roof_mid(u):
        return G.RB_top + u * G.d - (T / 2) * G.nu

    def fl_mid(v):
        return G.P0 - v * G.nu + (T / 2) * G.ub
    pts = []
    for u in np.linspace(0.3, y_b0, 260):
        xr = x_right(G.tak, *roof_mid(u), hi=hi)
        if xr is not None:
            pts.append((xr, u))
    rn = RI + KF * T
    for k_ in range(1, 30):
        ph = math.radians(90.0 * k_ / 30)
        q = G.CR + rn * (math.cos(ph) * G.nu + math.sin(ph) * G.d)
        xr = x_right(G.tak, *q, hi=hi)
        if xr is not None:
            pts.append((xr, y_b0 + BA90 * k_ / 30))
    for v in np.linspace(OSSB90, G.L_FL - 0.3, 120):
        xr = x_right(G.tak, *fl_mid(v), hi=hi)
        if xr is not None:
            pts.append((xr, y_b0 + BA90 + (v - OSSB90)))
    R_ = simplify(np.array(pts), 0.1)
    poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])
    yb = y_b0 + BA90 / 2
    hwb = np.interp(yb, R_[:, 1], R_[:, 0])
    tool = G.spec['bend']['roof']
    pd = '%s-stans, %s' % (tool.get('punch', 'R10'), tool.get('die', 'V160'))
    label = [f'{tag} 02 Tak  t={_fmt(T)}  {mat}  1 st',
             f'Fläns 90° ned i framkant ({pd}; Ri {RI:.0f} / K {KF}). Hak för sidoslit i framhörnen.']
    bd = [dict(part='02 Tak', angle=90.0, length=2 * hwb, ri=RI, k=KF, t=T, mat=mat, punch=tool.get('punch'), die=tool.get('die'),
               flange=G.L_FL - OSSB90 + BA90 / 2, other=y_b0 + BA90 / 2)]
    slots = [np.asarray(L_, float) for L_ in (getattr(G, 'ROOF_SLOTS', None) or [])]
    if slots:
        label = label + ['2 dräneringshål i taket (som SRF), %.0f x %.0f-%.0f, R%.0f' % (
            float(G.spec['roof']['slots']['length']), float(G.spec['roof']['slots']['w_back']),
            float(G.spec['roof']['slots']['w_front']), float(G.spec['roof']['slots'].get('r') or 0))]
    return FlatDef(det='02', title='Tak', qty=1, material=mat, thickness=T, loops=[poly] + slots,
                   bends=[((-hwb, yb), (hwb, yb), '90° ned (Ri %.0f)' % RI)], label=label, note='Fläns 90° ned, hak för sidoslit',
                   volume=volume(G.tak), bend_data=bd,
                   report=dict(back=round(2 * R_[0, 0], 1), bend=round(2 * hwb, 1), flange_edge=round(2 * R_[-1, 0], 1)))


# ---------------------------------------------------------------------------------------------- 05 Takförstärkning
def flat_takf(G, tag, mat):
    RI, KF, T, DEG = G.RI, G.KF, G.T_TAKF, G.DET5_DEG
    s1, s2, L1 = G.s1_, G.s2, G.L1
    t_end = G.DET5_FIT['t_end']                                    # square-cut ends, placed by contact (round 26)
    SB = (RI + T / 2) * math.tan(math.radians(DEG / 2))
    BA = math.radians(DEG) * (RI + KF * T)
    hi = _reach_x(G.takf, 0.5 * G.W_CUT + 300.0)
    pts = []
    for t in np.linspace(0, L1 - SB, 110):
        xr = x_right(G.takf, *(G.Q1 + max(t, 1e-3) * s1), hi=hi)
        if xr is not None:
            pts.append((xr, t))
    sg5 = 1.0 if s1[0] * s2[1] - s1[1] * s2[0] > 0 else -1.0
    a0 = -sg5 * np.array([-s1[1], s1[0]])
    rn = RI + KF * T
    for k_ in range(1, 15):
        ph = sg5 * math.radians(DEG * k_ / 15)
        rd = np.array([math.cos(ph) * a0[0] - math.sin(ph) * a0[1], math.sin(ph) * a0[0] + math.cos(ph) * a0[1]])
        xr = x_right(G.takf, *(G.C5 + rn * rd), hi=hi)
        if xr is not None:
            pts.append((xr, (L1 - SB) + BA * k_ / 15))
    for t in np.linspace(SB, t_end, 210):
        xr = x_right(G.takf, *(G.Q2 + min(t, t_end - 1e-3) * s2), hi=hi)
        if xr is not None:
            pts.append((xr, (L1 - SB) + BA + (t - SB)))
    R_ = simplify(np.array(pts), 0.1)
    y0_ = R_[0, 1]
    R_[:, 1] -= y0_
    poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])
    yb = (L1 - SB) + BA / 2 - y0_
    hwb = np.interp(yb, R_[:, 1], R_[:, 0])
    lh, ll = G.det5_legs
    tool = G.spec['bend']['roof']
    pd = '%s-stans, %s' % (tool.get('punch', 'R10'), tool.get('die', 'V160'))
    label = [f'{tag} 05 Takförstärkning  t={_fmt(T)}  {mat}  1 st',
             '%.0f-benet kant-mot-kant mot takflänsen, %.0f-benet upp mot takets undersida (mallens ben, ritade för t%.0f).'
             % (lh, ll, G.tpl['det5']['t_template']),
             f'Bock {DEG:.0f}° med {pd} (Ri {RI:.0f} / K {KF}).']
    legs = [round(yb, 1), round(R_[-1, 1] - yb, 1)]
    bd = [dict(part='05 Takförstärkning', angle=DEG, length=2 * hwb, ri=RI, k=KF, t=T, mat=mat, punch=tool.get('punch'),
               die=tool.get('die'), flange=min(legs), other=max(legs))]
    return FlatDef(det='05', title='Takförstärkning', qty=1, material=mat, thickness=T, loops=[poly],
                   bends=[((-hwb, yb), (hwb, yb), f'{DEG:.0f}° ({180 - DEG:.0f}° inv.)')], label=label,
                   note=f'Bock {DEG:.0f}° ({180 - DEG:.0f}° inv.), %.0f-benet mot flänsen' % lh, volume=volume(G.takf), bend_data=bd,
                   report=dict(edge_at_flange=round(2 * R_[0, 0], 1), bend=round(2 * hwb, 1), edge_at_roof=round(2 * R_[-1, 0], 1), legs=legs))


# ---------------------------------------------------------------------------------------------- 03 Sida med bockad halvmåne
class BentSide:
    """Flat of '03 Sida med bockad halvmåne' and the as-fabricated (square-cut, bent) solid built back from it.
    All flat coordinates are in the side plate's OUTER-face frame (r2 plb_bent.py)."""

    def __init__(self, G):
        self.G = G
        T_SIDE, theta_b, RI_B, KF_B = G.T_SIDE, G.theta_b, G.RI_B, G.KF_B
        self.BA = BA_B = theta_b * (RI_B + KF_B * T_SIDE)
        FN, lvec, g_f, n_out = G.FN, G.lvec, G.g_f, G.n_out

        def plane_X(M, Y, Z):
            return M[0] - (FN[1] * (Y - M[1]) + FN[2] * (Z - M[2])) / FN[0]

        def contact(M, Tf, n=3000):
            """flange face ∩ sweep inner surface: arrays (l, d) measured from the face's own tangent line"""
            out = []
            for s in np.linspace(0, G.L_SW, n):
                Y, Z = G.inner_prof(s)
                q = np.array([plane_X(M, Y, Z), Y, Z])
                out.append(((q - Tf) @ lvec, (q - Tf) @ g_f))
            a = np.array(out)
            return a[a[:, 1] > 0]
        co, ci = contact(G.M_out, G.Tf_o), contact(G.M_in, G.Tf_i)
        lg = np.linspace(min(co[:, 0].min(), ci[:, 0].min()), max(co[:, 0].max(), ci[:, 0].max()), 1500)

        def interp(c):
            o = np.argsort(c[:, 0])
            return np.interp(lg, c[o, 0], c[o, 1], left=0.0, right=0.0)
        D_l = np.minimum(interp(co), interp(ci))                  # square cut: the shorter face governs (outer face: acute side)
        keep = D_l > 0.05
        l_fa, l_fb = lg[keep][0], lg[keep][-1]
        o_s, ex_s, ey_s, n_s, loops_s = planar_outline(G.sidab, G.Pout, n_out)
        self.o_s, self.ex_s, self.ey_s, self.n_s = o_s, ex_s, ey_s, n_s

        def to2(q):
            return np.array([(q - o_s) @ ex_s, (q - o_s) @ ey_s])

        def to3(P):
            return o_s + P[0] * ex_s + P[1] * ey_s

        def outline_pts(loops):
            pts = []
            for L in loops[:1]:
                for _, sp, _r in L:
                    for q in sp:
                        v = to2(q)
                        if not pts or np.linalg.norm(v - pts[-1]) > 1e-6:
                            pts.append(v)
            return pts
        side_poly_o = Polygon(outline_pts(loops_s)).buffer(0)
        # square-cut side portion: inside BOTH face outlines (projected along the plate normal)
        _oi, _exi, _eyi, _ni, loops_i = planar_outline(G.sidab, G.P_inR, n_out)
        side_poly = side_poly_o.intersection(Polygon(outline_pts(loops_i)).buffer(0))
        side_poly = largest(side_poly)
        T2 = to2(G.Ts_o)
        l2 = to2(G.Ts_o + lvec) - T2
        l2 /= np.linalg.norm(l2)
        gs2 = to2(G.Ts_o + G.g_s) - T2
        gs2 /= np.linalg.norm(gs2)

        def flat_pt(l, off):                  # off: + into side body, - across the bend into the flange
            return T2 + l * l2 + off * gs2
        P_side = np.array(side_poly.exterior.coords)
        on_T = np.abs((P_side - T2) @ gs2) < 0.05
        ls_on = (P_side[on_T] - T2) @ l2
        l_sa, l_sb = ls_on.min(), ls_on.max()
        fl_poly = Polygon([flat_pt(l, -BA_B) for l in (l_fa, l_fb)][::-1] +
                          [flat_pt(l, -BA_B - d) for l, d in zip(lg[keep], D_l[keep])]).buffer(0)
        # bend-zone ends: per station across the bend, the l-range where both fibres are above the sweep
        w_b = (G.nf_out - math.cos(theta_b) * n_out) / math.sin(theta_b)

        def _inside_bucket(P):
            c_ = BRepClass3d_SolidClassifier(G.IN_inner, gp_Pnt(*map(float, P)), 1e-4)
            return c_.State() in (TopAbs_IN, TopAbs_ON)

        def _fibre(l, ph, r):
            return G.Cb + l * lvec + r * (math.cos(ph * theta_b) * n_out + math.sin(ph * theta_b) * w_b)

        def _ok(l, ph):
            return _inside_bucket(_fibre(l, ph, RI_B)) and _inside_bucket(_fibre(l, ph, RI_B + T_SIDE))

        def _edge(ph, sgn):
            lo, hi = 0.0, sgn * 900.0
            for _ in range(40):
                m_ = (lo + hi) / 2
                if _ok(m_, ph):
                    lo = m_
                else:
                    hi = m_
            return lo
        PH = np.linspace(0.0, 1.0, 13)
        LA = np.array([_edge(ph, -1) for ph in PH])
        LBv = np.array([_edge(ph, +1) for ph in PH])
        bend_quad = Polygon([flat_pt(l_, -ph * BA_B) for l_, ph in zip(LBv, PH)] +
                            [flat_pt(l_, -ph * BA_B) for l_, ph in zip(LA[::-1], PH[::-1])]).buffer(0)
        flat_union = unary_union([side_poly.buffer(0.3, join_style=2), bend_quad.buffer(0.3, join_style=2),
                                  fl_poly.buffer(0.3, join_style=2)]).buffer(-0.3, join_style=2)
        flat_union = largest(flat_union)
        self.FLAT = np.array(flat_union.exterior.coords)
        self.bend_a = flat_pt(float(np.interp(0.5, PH, LA)), -BA_B / 2)
        self.bend_b = flat_pt(float(np.interp(0.5, PH, LBv)), -BA_B / 2)
        self.W_from_bend = BA_B / 2 + D_l
        self.lg, self.keep, self.l_fa, self.l_fb = lg, keep, l_fa, l_fb
        # ---- as-fabricated solid from the flat (square-cut edges everywhere)
        def poly3(P2, M3):
            return face(poly_segs([M3(p_) for p_ in P2[:-1]]))

        def flange3(P):
            l = (np.asarray(P) - T2) @ l2
            off = (np.asarray(P) - T2) @ gs2
            d = -off - BA_B
            return G.Tf_o + l * lvec + d * g_f
        hs, hf = largest(side_poly), largest(fl_poly)
        side_fab = prism(poly3(clean2d(hs), to3), -T_SIDE * n_out)
        fl_fab = prism(poly3(clean2d(hf), flange3), T_SIDE * FN)
        _dir = lambda a: math.cos(a) * n_out + math.sin(a) * w_b
        _dl = math.radians(1.0)       # extend the bend 1 deg into both legs so the fuse sees overlapping volumes
        Cb = G.Cb
        shell_prof = [('A', Cb + RI_B * _dir(-_dl), Cb + RI_B * G.bis, Cb + RI_B * _dir(theta_b + _dl)),
                      ('L', Cb + RI_B * _dir(theta_b + _dl), Cb + (RI_B + T_SIDE) * _dir(theta_b + _dl)),
                      ('A', Cb + (RI_B + T_SIDE) * _dir(theta_b + _dl), Cb + (RI_B + T_SIDE) * G.bis, Cb + (RI_B + T_SIDE) * _dir(-_dl)),
                      ('L', Cb + (RI_B + T_SIDE) * _dir(-_dl), Cb + RI_B * _dir(-_dl))]
        trS = gp_Trsf()
        trS.SetTranslation(gp_Vec(*(-2000.0 * lvec)))
        shell = transform(prism(face(shell_prof), 4000.0 * lvec), trS)
        for h_ in (G.IN_inner, G.below_Dline, G.behind_butt_deep):
            shell = common(shell, h_)
        self.solid = fuse(fuse(side_fab, shell), fl_fab)
        self.data = dict(theta_deg=math.degrees(theta_b), BA=BA_B, Ri=RI_B, K=KF_B, l_range_flange=(l_fa, l_fb),
                         l_range_side=(l_sa, l_sb), bend_len=float(np.linalg.norm(self.bend_b - self.bend_a)),
                         flange_max_from_bend=float(self.W_from_bend.max()))

    def formable(self, th):
        ok = self.lg[(self.W_from_bend >= th) & self.keep]
        return (ok.min(), ok.max()) if len(ok) else (None, None)

    def flatdef(self, tag, mat):
        G, Bd = self.G, self.data
        P3 = simplify(np.vstack([self.FLAT, self.FLAT[:1]]), 0.02)
        tool = G.spec['bend']['halfmoon']
        die_v = float(str(tool.get('die', 'V160')).lstrip('Vv'))
        need = die_min_flange(die_v, Bd['theta_deg'])
        a_ok, b_ok = self.formable(need)
        k_src = 'K %.2f' % Bd['K'] + (' (DIN 6935)' if tool.get('k') is None else '')
        ri_t = Bd['Ri'] / G.T_SIDE
        label = [f'{tag} 03 Sida med bockad halvmåne  t={_fmt(G.T_SIDE)}  {mat}  2 st (spegelvänd 1 av 2)',
                 f'Bock {Bd["theta_deg"]:.1f}° längs {Bd["bend_len"]:.0f} mm. Halvmånen står på svepet med {G.LEDGE:.0f} mm avsats.',
                 'Utbredning på yttersidan, BA %.1f mm (%s-stans, %s: Ri %.0f / %s provisoriskt).'
                 % (self.BA, tool.get('punch', 'R25'), tool.get('die', 'V160'), Bd['Ri'], k_src),
                 'Ritad sedd från insidan (höger sida): flänsen bockas mot betraktaren. Vänster sida = spegelvänd.'
                 if self.n_s @ G.n_out < 0 else
                 'Ritad sedd från utsidan (höger sida): flänsen bockas bort från betraktaren. Vänster sida = spegelvänd.']
        if 'Hardox' in mat and ri_t < 3.5:
            label.append('Ri/t %.1f < SSAB 3.5 (Hardox 450): nästla med bocklinjen tvärs valsriktningen, slipa plasmakanterna vid bockändarna.' % ri_t)
        rep = dict(bend_deg=round(Bd['theta_deg'], 2), bend_len=round(Bd['bend_len'], 1), BA=round(self.BA, 2),
                   flange_max_from_bend=round(Bd['flange_max_from_bend'], 1),
                   formable_len_V160=round(b_ok - a_ok, 1) if a_ok is not None else 0.0, flange_len=round(self.l_fb - self.l_fa, 1),
                   short_ends=[round(a_ok - self.l_fa, 1), round(self.l_fb - b_ok, 1)] if a_ok is not None else None,
                   die_min_flange=round(need, 1))
        bd = [dict(part='03 Sida med bockad halvmåne', angle=Bd['theta_deg'], length=Bd['bend_len'], ri=Bd['Ri'], k=Bd['K'], t=G.T_SIDE,
                   mat=mat, punch=tool.get('punch'), die=tool.get('die'), flange=Bd['flange_max_from_bend'],
                   formable=rep['formable_len_V160'], short_ends=rep['short_ends'])]
        return FlatDef(det='03', title='Sida med bockad halvmåne', qty=2, material=mat, thickness=G.T_SIDE, loops=[P3],
                       bends=[(self.bend_a, self.bend_b, f'{Bd["theta_deg"]:.1f}° (Ri {Bd["Ri"]:.0f}, K {Bd["K"]})')], label=label,
                       note=f'Spegelvänt par; bock {Bd["theta_deg"]:.1f}° längs {Bd["bend_len"]:.0f} mm', volume=volume(self.solid),
                       bend_data=bd, report=rep)


# ---------------------------------------------------------------------------------------------- 09 Keps
def flat_keps(G, tag, mat):
    """Cut-ready keps flat. Tooling, Ri and K from spec keps.bend (Filip 2026-11-27: R10/V160, Ri 16, K 0.33, the whole
    bucket on one die setup). The tapered ends' short flange is reported per die; accepted conditions in spec accepted."""
    from .keps import keps_flat, notch_hulls, flange_profile, V2
    from ...geom.cad import cut
    kb = getattr(G, 'KEPS_BEND', None) or G.spec['keps'].get('bend', {})
    ri, kf = kb.get('ri', V2['ri']), kb.get('k', 0.385)
    tk, keep = getattr(G, 'KEPS_T', V2['t']), getattr(G, 'KEPS_KEEP', 'outer')
    punch, die = kb.get('punch', 'R10'), kb.get('die', 'V80')
    inv = getattr(G, 'TS_KEPS', G.TS).Inverted()
    removed = transform(cut(G.keps_rule, G.keps), inv)            # sidoslit notches (+ anything else cut after the rule)
    hulls, other = notch_hulls(removed, ri, tk, keep)
    if other:
        G.warnings.append('Keps: %d cut piece(s) off leg 1 (%s mm3) are not in the flat.' % (len(other), other))
    xt = getattr(G, 'keps_taper', G.stag_outer_local)
    F = keps_flat(G.L_KEPS, xt, G.keps_slots, ri, kf, hulls, t=tk, keep=keep)
    poly = F['poly']
    P = np.array(poly.exterior.coords)
    v = float(str(die).lstrip('Vv'))
    need = die_min_flange(v, F['angle'])
    xs, f1, f2 = flange_profile(poly, F['y_bend'])
    short = f2 < need
    def run_from(mask):
        n = 0
        for flag in mask:
            if not flag:
                break
            n += 1
        return n
    dx = (xs[-1] - xs[0]) / (len(xs) - 1)
    short_ends = [round(run_from(short) * dx, 1), round(run_from(short[::-1]) * dx, 1)]
    leg1_min = float(f1.min())
    slot_depth = max((s[2] for s in G.keps_slots), default=0.0)
    where = 'vid yttre stag' if G.stag_outer_local is not None else 'från'
    slot_txt = ('Urtag för öronen %.1f djup från kanten, ' % slot_depth) if G.keps_slots else 'Inga urtag (öronen vilar på kepsen), '
    label = [f'{tag} 09 Keps  t={_fmt(tk)}  {mat}  1 st',
             'Bock %.0f° med %s-stans, %s (Ri %s / K %s). Bocklinje mitt i bockzonen.'
             % (F['angle'], punch, die, _fmt(ri, 1), _fmt(kf, 3)),
             slot_txt + 'fas %.0f/%.0f %s x = ±%.1f, R15. Hak runt sidoslitarnas toppar.'
             % (V2['taper_drop'], V2['taper_run'], where, xt)]
    if max(short_ends) > 0:
        ok_die = ((G.spec.get('accepted') or {}).get('short_ends') or {}).get('09 Keps')
        ok_dies = [str(x).upper() for x in (ok_die if isinstance(ok_die, (list, tuple)) else [ok_die]) if x]
        verdict = 'lämna som de är' if str(die).upper() in ok_dies else 'ej bekräftat för %s' % die
        label.append('Avfasade ändar smalare än %s kräver (%.0f mm från bocklinjen) på %.0f / %.0f mm: %s.'
                     % (die, need, *short_ends, verdict))
    if leg1_min < need:
        G.warnings.append('Keps: leg 1 only %.1f mm from the bend line at the slots; %s needs %.1f: check the bend with the '
                          'press brake (a smaller die needs less flange) [keps.bend.die].' % (leg1_min, die, need))
    bd = [dict(part='09 Keps', angle=F['angle'], length=G.L_KEPS, ri=ri, k=kf, t=tk, mat=mat, punch=punch, die=die,
               flange=float(min(f1.max(), f2.max())), short_ends=short_ends if max(short_ends) > 0 else None)]
    return FlatDef(det='09', title='Keps', qty=1, material=mat, thickness=tk, loops=[P], bends=[(*F['bend'], '%.0f° (Ri %s, K %s)'
                   % (F['angle'], _fmt(ri, 1), _fmt(kf, 3)))], label=label,
                   note='Bock %.0f° (%s/%s); %s; fas %s x = ±%.1f' % (F['angle'], punch, die, 'urtag vid öronen' if G.keps_slots else 'inga urtag',
                                                                       where, xt),
                   volume=volume(G.keps), bend_data=bd,
                   report=dict(width=round(F['width'], 1), BA=round(F['BA'], 2), bend_deg=round(F['angle'], 2), die_min_flange=round(need, 1),
                               leg1_min_flange=round(leg1_min, 1), short_ends=short_ends, notches=len(hulls)))


# ---------------------------------------------------------------------------------------------- planar parts
def planar_flat(shape, det, title, qty, mat, t, label, note, pt=None, nrm=None, subdir='', volume_=None, report=None):
    o, ex_, ey_, n_, loops = planar_outline(shape, pt, nrm)
    polys, circles = loops2d(o, ex_, ey_, loops)
    polys = [simplify(np.vstack([P_, P_[:1]]), 0.02) for P_ in polys]
    return FlatDef(det=det, title=title, qty=qty, material=mat, thickness=t, loops=polys, circles=circles, label=label, note=note,
                   volume=volume(shape) if volume_ is None else volume_, subdir=subdir, report=report or {},
                   ref_area=plane_face_area(shape, pt, nrm))
