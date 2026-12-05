"""PL profile from parameters (Filip 2026-11-27: "the scaling and stretching is often custom instructions from the customer").

The svep, the side plate's front edge, the roof line, the sidoslit and the half-moon plane are built from the spec's
`profile`, `front`, `sidoslit`, `halfmoon` and `roof` sections. make_template(spec) returns the template structure that
PLGeometry reads, so the construction code is unchanged and a preset's numbers reproduce its archive template.

Frames
  GA (side view): Y towards the back, Z up; the svep back is vertical, the floor rises `floor_deg` towards the back and
  the roof rises `roof_deg` towards the front. The arc angle follows: 90 - floor_deg.
  Side plane (the template's Det 3 frame): the side plate's inner face in true shape; u along the floor towards the lip,
  v up; origin at the virtual floor/back corner on the svep's inner surfaces. Front edge and sidoslit are drawn here,
  so their angles and radii are what the cut side plate shows.
"""
import math

import numpy as np

from .geometry import load_template, wall_angles_ga

TOL = 1e-9


def _dir(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def _cross(a, b):
    return float(a[0] * b[1] - a[1] * b[0])


def _hit(P, d, Q, e):
    """Intersection of the lines P + s d and Q + t e."""
    M = np.array([[d[0], -e[0]], [d[1], -e[1]]], float)
    s, _ = np.linalg.solve(M, np.asarray(Q, float) - np.asarray(P, float))
    return np.asarray(P, float) + s * np.asarray(d, float)


def _left(d):
    return np.array([-d[1], d[0]])


def _arc_mid(cen, r, p, q, turn):
    """Mid point of the arc from p to q around cen, turning left (turn > 0) or right."""
    a0 = math.atan2(p[1] - cen[1], p[0] - cen[0])
    a1 = math.atan2(q[1] - cen[1], q[0] - cen[0])
    da = a1 - a0
    if turn > 0:
        while da <= 0:
            da += 2 * math.pi
    else:
        while da >= 0:
            da -= 2 * math.pi
    am = a0 + da / 2
    return cen + r * np.array([math.cos(am), math.sin(am)])


def fillet_corner(K, d0, d1, r):
    """Fillet of radius r at the corner K between the incoming direction d0 and the outgoing d1.
    Returns (T1, mid, T2, centre, turn) or None for a sharp corner."""
    turn = math.atan2(_cross(d0, d1), float(d0 @ d1))
    if r <= 0 or abs(turn) < 1e-9:
        return None
    tl = r * math.tan(abs(turn) / 2)
    T1, T2 = K - d0 * tl, K + d1 * tl
    cen = T1 + _left(d0) * (r if turn > 0 else -r)
    return T1, _arc_mid(cen, r, T1, T2, turn), T2, cen, turn


def compound_corner(K, d0, d1, ra, rb, sb):
    """Two tangent arcs at the corner K: ra leaves the incoming line, rb lands on the outgoing line at distance sb past K.
    Returns [(T1, mid, J), (J, mid, T2)] and the centres."""
    turn = math.atan2(_cross(d0, d1), float(d0 @ d1))
    sg = 1.0 if turn > 0 else -1.0
    T2 = K + d1 * sb
    Cb = T2 + _left(d1) * sg * rb
    # Ca: at distance ra from the incoming line (same side as the turn), |Ca - Cb| = rb - ra
    Q = K + _left(d0) * sg * ra
    w = Q - Cb
    bq = 2 * float(w @ d0)
    cq = float(w @ w) - (rb - ra) ** 2
    disc = bq * bq - 4 * cq
    if disc < 0:
        raise ValueError('compound rounding %.1f/%.1f does not fit at this corner' % (ra, rb))
    lams = [(-bq - math.sqrt(disc)) / 2, (-bq + math.sqrt(disc)) / 2]
    lam = min(lams, key=lambda l_: abs(l_))
    Ca = Q + lam * d0
    T1 = K + lam * d0                                  # foot of Ca on the incoming line
    J = Cb + rb * (Ca - Cb) / np.linalg.norm(Ca - Cb)
    return [(T1, _arc_mid(Ca, ra, T1, J, turn), J), (J, _arc_mid(Cb, rb, J, T2, turn), T2)], (Ca, Cb)


def chain(start, segs, end_line):
    """Straights from `start` at absolute angles; segs = [{deg, len, r}], len to the next virtual corner, r the fillet
    there; the last straight runs to end_line = (point, direction). Returns pieces, corners, fillet centres."""
    dirs = [_dir(s['deg']) for s in segs]
    corners = [np.asarray(start, float)]
    for i, s in enumerate(segs):
        if i == len(segs) - 1:
            corners.append(_hit(corners[-1], dirs[i], *end_line))
        else:
            corners.append(corners[-1] + dirs[i] * float(s['len']))
    pieces, cur, centres = [], corners[0], []
    for i in range(1, len(corners) - 1):
        f = fillet_corner(corners[i], dirs[i - 1], dirs[i], float(segs[i - 1].get('r') or 0.0))
        if f is None:
            pieces.append(('L', cur, corners[i]))
            cur = corners[i]
            centres.append(None)
            continue
        T1, mid, T2, cen, _ = f
        pieces += [('L', cur, T1), ('A', T1, mid, T2)]
        cur = T2
        centres.append((cen, float(segs[i - 1]['r'])))
    pieces.append(('L', cur, corners[-1]))
    pieces = [p for p in pieces if p[0] == 'A' or np.linalg.norm(p[2] - p[1]) > 1e-7]
    return pieces, corners, centres


class SideFrame:
    """The side plate's inner face as a 2D frame (same formulas as PLGeometry.side_frame)."""

    def __init__(self, lip_mid, a_deg, Lf, Rm, t_svep, t_side, plan_deg, lean_deg, X0, C=None):
        a = math.radians(a_deg)
        self.a = a
        self.uf = np.array([math.cos(a), math.sin(a)])
        self.nf = np.array([-math.sin(a), math.cos(a)])
        self.lip_mid = np.asarray(lip_mid, float)
        self.C = np.asarray(C, float) if C is not None else self.lip_mid + self.uf * Lf + self.nf * Rm   # as PLGeometry reads them
        self.lip_in = self.lip_mid + self.nf * t_svep / 2
        self.R_in = Rm - t_svep / 2
        self.Yb_in = self.C[0] + self.R_in
        self.V_in = np.array([self.Yb_in, self.lip_in[1] + (self.Yb_in - self.lip_in[0]) * math.tan(a)])
        self.b, self.c, self.X0, self.t_side = -math.tan(math.radians(plan_deg)), math.tan(math.radians(lean_deg)), X0, t_side
        n = np.array([1.0, -self.b, -self.c])
        self.n = n / np.linalg.norm(n)
        self.V = np.array([self.xface(*self.V_in), *self.V_in])
        dY, dZ = -math.cos(a), -math.sin(a)
        f = np.array([self.b * dY + self.c * dZ, dY, dZ])
        self.f = f / np.linalg.norm(f)
        k = np.array([self.c, 0, 1.0])
        g = np.cross(self.n, self.f)
        g /= np.linalg.norm(g)
        self.g = -g if g @ k < 0 else g

    def xface(self, Y, Z, off=None):
        off = self.t_side if off is None else off
        return self.X0 + self.b * (Y - self.V_in[0]) + self.c * (Z - self.V_in[1]) - off / self.n[0]

    def p3(self, Y, Z):
        return np.array([self.xface(Y, Z), Y, Z])

    def uv(self, Y, Z):
        q = self.p3(Y, Z) - self.V
        return np.array([q @ self.f, q @ self.g])

    def to3(self, uv):
        return self.V + uv[0] * self.f + uv[1] * self.g

    def arcpt(self, deg):
        return self.C + self.R_in * np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


def roof_line_ga(F, prof, t_svep):
    """Roof underside in GA: through the back inner face at roof_h above the arc's back tangent, rising roof_deg forward."""
    Zr = F.C[1] + float(prof['roof_h'])
    r = math.radians(float(prof.get('roof_deg', 0.0)))
    d = np.array([-math.cos(r), math.sin(r)])            # towards the front
    return np.array([F.Yb_in, Zr]), d


SCALED = dict(profile=('floor_len', 'radius', 'roof_h'), front=('start', 'floor_ref'), segs=('len', 'r'),
              sidoslit=('width', 'tip_len', 'tip_r', 'top_r', 'up1_offset', 'k0_r'), upper=('len', 'below_top', 'r'),
              halfmoon=('off_floor', 'off_back'), roof=('front_behind_slit', 'length'))


def scaled(spec):
    """profile.scale: the shop's '+15 %' / '-6 %' variants. Every profile length is multiplied; angles, plates, the
    coupler, the width and the weld details (svep back gap, sidoslit top over the roof) stay."""
    s = float((spec.get('profile') or {}).get('scale') or 1.0)
    if abs(s - 1.0) < 1e-12:
        return spec
    import copy
    sp = copy.deepcopy(spec)
    for sec in ('profile', 'front', 'sidoslit', 'halfmoon', 'roof'):
        for k in SCALED[sec]:
            if sp[sec].get(k) is not None:
                sp[sec][k] = float(sp[sec][k]) * s
    for g in sp['front']['segs']:
        for k in SCALED['segs']:
            if g.get(k) is not None:
                g[k] = float(g[k]) * s
    for u in sp['sidoslit']['upper']:
        for k in SCALED['upper']:
            if u.get(k) is not None:
                u[k] = float(u[k]) * s
    sp['sidoslit']['back_r'] = [float(x) * s for x in sp['sidoslit']['back_r']]
    return sp


def make_template(spec):
    """Template structure for PLGeometry from the spec's profile sections (the style template supplies the rest)."""
    spec = scaled(spec)
    style = load_template(spec['template'])
    tpl = {k: v for k, v in style.items() if k not in ('side_pts', 'side_front', 'sidoslit', 'facet', 'profile')}
    th = spec['thickness']
    t_sv, t_si, t_tak = th['svep'], th['sida'], th['tak']
    prof, fr, ss, hm, rf = spec['profile'], spec['front'], spec['sidoslit'], spec['halfmoon'], spec['roof']
    a_deg = float(prof['floor_deg'])
    Rm = float(prof['radius']) + t_sv / 2
    Lf = float(prof['floor_len'])
    # Filip 2026-11-27 (round 12): a longer floor moves the cutter forward; the svep back, the arc, the roof and the
    # coupler stay. Anchor: the style's svep back (inner face) and the height of the arc's back tangent.
    sp_ = style['profile']
    C_s = np.asarray(sp_['C'], float)
    Yb_in_s = C_s[0] + float(sp_['Rm']) - float(style['thickness']['svep']) / 2
    a_ = math.radians(a_deg)
    uf_, nf_ = np.array([math.cos(a_), math.sin(a_)]), np.array([-math.sin(a_), math.cos(a_)])
    C_new = np.array([Yb_in_s - (Rm - t_sv / 2), C_s[1]])
    a_s = math.radians(float(sp_['a_floor_deg']))
    lip_calc_s = C_s - np.array([-math.sin(a_s), math.cos(a_s)]) * float(sp_['Rm']) - np.array([math.cos(a_s), math.sin(a_s)]) * float(sp_['Lf'])
    d_tpl = np.asarray(sp_['lip_mid'], float) - lip_calc_s       # the template's own rounding (PL1600: 0.009 mm), kept so a
                                                                 # preset rebuilds its template exactly

    def lip_for(L):
        return C_new - nf_ * Rm - uf_ * L + d_tpl
    lip_mid = lip_for(Lf)
    X0 = float(style['wall']['X0'])
    plan_ga, lean_ga = wall_angles_ga(spec, a_deg)
    F = SideFrame(lip_mid, a_deg, Lf, Rm, t_sv, t_si, plan_ga, lean_ga, X0, C=C_new)
    back_rule = prof.get('back_rule', 'roof_underside')
    tpl['profile'] = dict(lip_mid=list(map(float, lip_mid)), a_floor_deg=a_deg, Lf=Lf, C=C_new.tolist(), Rm=Rm,
                          th0_deg=270.0 + a_deg, dth_deg=90.0 - a_deg,
                          Lb=(float(prof['roof_h']) - float(prof['back_gap']) if prof.get('back_gap') is not None
                              else float(prof.get('back_len', prof['roof_h']))) if back_rule == 'template' else float(prof['roof_h']),
                          back_rule=back_rule)
    tpl['wall'] = dict(style['wall'], plan_deg=plan_ga, lean_deg=lean_ga)
    # --- side plane: floor line v = 0, back line through the origin, roof line
    lip_uv = F.uv(*F.lip_in)
    Bk_uv = F.uv(F.Yb_in, F.C[1])
    R0, rd = roof_line_ga(F, prof, t_sv)
    D_uv, E_uv = F.uv(*R0), F.uv(*(R0 + 500.0 * rd))
    roof_dir = (E_uv - D_uv) / np.linalg.norm(E_uv - D_uv)
    roof_line = (D_uv, roof_dir)
    # --- front edge: drawn for the floor length floor_ref; a longer or shorter floor re-aims the first straight from the
    # moved front corner to its upper corner, which stays with the roof (the side plate stretches)
    A = np.array([lip_uv[0] + float(fr['start']), 0.0])
    segs = [dict(g) for g in fr['segs']]
    L_ref = float(fr.get('floor_ref') or Lf)
    dlow = 0.0
    if abs(L_ref - Lf) > 1e-9:
        F_ref = SideFrame(lip_for(L_ref), a_deg, L_ref, Rm, t_sv, t_si, plan_ga, lean_ga, X0, C=C_new)
        A_ref = np.array([F_ref.uv(*F_ref.lip_in)[0] + float(fr['start']), 0.0])
        # the two frames share their origin (the virtual floor/back corner): the back and the floor line stay
        _, corners_ref, _ = chain(A_ref, segs, roof_line)
        K1 = corners_ref[1]
        v1 = K1 - A
        new0 = math.degrees(math.atan2(v1[1], v1[0]))
        dlow = new0 - float(segs[0]['deg'])
        segs[0]['deg'] = new0
        if len(segs) > 1:
            segs[0]['len'] = float(np.linalg.norm(v1))
    fpieces, fcorners, fcentres = chain(A, segs, roof_line)
    tpl['side_front'] = dict(segs=[_seg_out(p) for p in fpieces], ext_start=float(fr.get('ext_start', 150.0)),
                             ext_end=float(fr.get('ext_end', 260.0)), note='rule: Filip profile (front chain)')
    tpl['side_pts'] = dict(A=_det3(A), B=_det3(A - [100.0, 0.0]), Cc=_det3(Bk_uv), D=_det3(D_uv), Ept=_det3(E_uv))
    # --- sidoslit
    top_off = t_tak + float(ss['top_above_roof'])
    top_pt = D_uv + _left(roof_dir) * top_off * (1 if _left(roof_dir)[1] > 0 else -1)
    ss_eff = dict(ss, low_deg=float(ss['low_deg']) + dlow)          # the band follows the re-aimed first straight
    tpl_notes = []
    cutter = ss.get('kind') == 'cutter'
    if cutter:                                             # SRF's separate straight cutter (round 45)
        # round 46 (SRF's drawing: its tip width is over the outer top corners): the plate is cut square, so its outer
        # face's top stands t tan(lean) lower than the inner face's; the outline is raised that much to put the outer
        # corner on the level the plain outline gives (the inner corner then stands t sin(lean) above it)
        ss = dict(ss, raise_v=float(th['slit']) * math.tan(math.radians(float(spec['lean_deg']))))
        slit_pieces, tipB, top_front_u = cutter_outline(A, ss, fpieces, (D_uv + _left(roof_dir) * t_tak *
                                                         (1 if _left(roof_dir)[1] > 0 else -1), roof_dir))
        note = 'rule: straight cutter on the straight front edge, %g past the roof, outer top corner on the level line (SRF, round 45-46)' % float(
            ss.get('protrude') or 0.0)
    else:
        slit_pieces, tipB, top_front_u = sidoslit_outline(A, ss_eff, fpieces, fcentres, segs, (top_pt, -roof_dir),
                                                          notes=tpl_notes)
        note = 'rule: band along the front edge (Filip profile)'
    tpl['sidoslit'] = dict(kind='segs', segs=[_seg_out(p) for p in slit_pieces], tipB=_det3(tipB), note=note)
    if cutter:
        tpl['sidoslit']['cutter'] = True                   # geometry: the tip is cut level (round 49)
    # --- half-moon plane (facet)
    T_uv = F.uv(*F.arcpt(270.0 + a_deg))
    ch = Bk_uv - T_uv
    m = _left(ch / np.linalg.norm(ch))
    if m @ (np.array([0.0, 0.0]) - T_uv) > 0:          # normal towards the plate (away from the virtual corner)
        m = -m
    P1, P2 = T_uv + m * float(hm['off_floor']), T_uv + ch + m * float(hm['off_back'])
    L0, L1 = F.to3(P1), F.to3(P2)
    ld = (L1 - L0) / np.linalg.norm(L1 - L0)
    w = np.cross(ld, F.n)
    w /= np.linalg.norm(w)
    if w @ (F.V - L0) > 0:                             # w points away from the svep side (the virtual corner V)
        w = -w
    th = math.radians(float(hm['deg']))
    FN = -math.cos(th) * F.n + math.sin(th) * w
    FN /= np.linalg.norm(FN)
    tpl['facet'] = dict(FC=L0.tolist(), FN=FN.tolist(), note='rule: bend line from the svep arc chord + angle')
    # --- roof length: front-top corner behind the sidoslit's top front
    tpl['roof'] = dict(style['roof'])
    if rf.get('length') is not None:            # Filip round 12: the roof stays where it is unless specified
        tpl['roof']['main'] = _roof_main_len(spec, float(rf['length']))
        # Filip round 39 (Fusion test 2.3: floor +200, roof -100): with the roof fixed, the sidoslit's top front - its
        # last upper straight, drawn from a corner that follows the roof line - no longer met the flange (a 10 mm open
        # gap down to Det 5). Slide the upper straights so its top front stands front_behind_slit ahead of the roof's
        # front, as the preset was fitted
        if not cutter and rf.get('front_behind_slit') is not None and len(ss_eff['upper']) > 1 and \
                ss_eff['upper'][-2].get('below_top') is not None:
            bd_ = (lambda ri_, k_, t_: 2 * (ri_ + t_) - math.pi / 2 * (ri_ + k_ * t_))(
                spec['bend']['roof']['ri'], spec['bend']['roof']['k'], style['roof']['t_template'])
            L_main = tpl['roof']['main'] + bd_ / 2
            Yb_out = F.Yb_in + spec['thickness']['svep']
            nu_ = np.array([rd[1], -rd[0]]) if rd[0] < 0 else np.array([-rd[1], rd[0]])
            nu_ = nu_ if nu_[1] > 0 else -nu_
            RB_top = R0 + rd * ((Yb_out - R0[0]) / rd[0]) + t_tak * nu_
            u_front = F.uv(*(RB_top + rd * L_main))[0]
            want = u_front + float(rf['front_behind_slit'])
            tpl['_roof_front_u'] = float(u_front)
            if top_front_u < u_front - 0.5:                         # a gap: the band ends behind the roof's front
                # slide the upper straights forward, both angles kept (the top one parallel to the flange as fitted), by
                # moving the lower one sideways; the corner between them stays at its height below the roof (below Det 5),
                # so the band stays against the flange down to Det 5 (Filip round 39, Fusion test 2.3)
                rho0 = float(ss_eff.get('up1_offset')) if ss_eff.get('up1_offset') is not None else None
                Cf_, Rf_ = fcentres[0]
                rho0 = rho0 if rho0 is not None else Rf_ - float(ss_eff['width'])
                def tf(off):
                    return sidoslit_outline(A, dict(ss_eff, up1_offset=off), fpieces, fcentres, segs, (top_pt, -roof_dir))
                lo_, hi_ = rho0 - 300.0, rho0 + 300.0
                f_lo = tf(lo_)[2] - want
                for _ in range(60):
                    mid_ = 0.5 * (lo_ + hi_)
                    f_mid = tf(mid_)[2] - want
                    if (f_mid > 0) == (f_lo > 0):
                        lo_, f_lo = mid_, f_mid
                    else:
                        hi_ = mid_
                off1 = 0.5 * (lo_ + hi_)
                pcs1, tip1, tfu1 = tf(off1)
                if abs(tfu1 - want) < 0.5:
                    slit_pieces, tipB, top_front_u = pcs1, tip1, tfu1
                    tpl['sidoslit'] = dict(kind='segs', segs=[_seg_out(p) for p in slit_pieces], tipB=_det3(tipB),
                                           note='rule: band along the front edge (Filip profile)')
                    tpl_notes.append('Sidoslit\'s upper straights moved %.1f forward (angles kept) so its top front stands '
                                     '%.1f ahead of the fixed roof\'s front, as fitted - it had ended behind it (round 39).'
                                     % (abs(off1 - rho0), float(rf['front_behind_slit'])))
                else:
                    tpl_notes.append('WARNING: the sidoslit\'s top front ends %.1f behind the fixed roof\'s front and could not be '
                                     'brought forward (round 39): check the profile at the roof front.' % (u_front - top_front_u))
    if rf.get('flange') is not None:
        tpl['roof']['flange'] = float(rf['flange'])
    tpl['profile_rule'] = dict(roof_dir_uv=roof_dir.tolist(), top_front_u=float(top_front_u))
    if '_roof_front_u' in tpl:
        tpl['profile_rule']['roof_front_u'] = tpl.pop('_roof_front_u')
    tpl['notes'] = tpl_notes
    return tpl


def _det3(q):
    """Side-plane (u forward, v up) -> the template's Det 3 drawing convention (x towards the back, y up), which
    PLGeometry's side cut relies on (it extends the front edge with +x to mean 'behind the edge')."""
    return [-float(q[0]), float(q[1])]


def _seg_out(p):
    return [p[0]] + [_det3(q) for q in p[1:]]


def sidoslit_outline(A, ss, fpieces, fcentres, fsegs, top_line, notes=None):
    """Sidoslit in the side plane: bottom on the floor line, tip, band along the front edge's first straight and fillet,
    upper straights, top edge parallel to the roof, compound rounding onto the front edge's last straight, and back
    down along the front edge to A."""
    w = float(ss['width'])
    if not fcentres or fcentres[0] is None:
        # CI fuzz (seed 11, after filler 3 added sidoslit.kind to the knobs): a profilskopa's single straight front edge
        # turned to a band sidoslit was a bare ValueError (a crash); refuse it as the cutter's mirror case is refused
        from ...registry import SpecError
        raise SpecError('A band sidoslit (9 Sidoslit kind = Band) needs a side front edge with a round after its first '
                        'straight [front.segs: two or more straights with a radius]; on a straight front edge choose '
                        'Sidoslit kind = Straight cutter.')
    Cf, Rf = fcentres[0]
    rho = Rf - w
    d_low = _dir(float(ss['low_deg']))
    P_low = Cf + _left(d_low) * rho
    ups = ss['upper']
    d_up = [_dir(float(u['deg'])) for u in ups]
    P_up1 = Cf + _left(d_up[0]) * float(ss.get('up1_offset', rho))      # default: tangent to the band's arc
    tip = np.array([A[0] + float(ss['tip_len']), 0.0])
    K_tip = _hit(tip, np.array([0.0, 1.0]), P_low, d_low)
    # a much shorter floor re-aims the front edge's first straight steeper, and the band's lower line can meet the tip's
    # vertical below the floor (PL1800 at floor 456: -16 mm; the outline crossed itself, away fuzz). Move the tip back
    # along the floor to where the band's line stands tip_r + 5 above it.
    h_min = float(ss['tip_r']) + 5.0
    if K_tip[1] < h_min and abs(d_low[1]) > 1e-9:
        t_ = (h_min - P_low[1]) / d_low[1]
        K_tip = P_low + t_ * d_low
        if notes is not None:
            notes.append('Sidoslit tip moved %.1f along the floor: the band\'s lower line met the tip below the floor '
                         '(the front edge is steeper on this floor length).' % (K_tip[0] - tip[0]))
        tip = np.array([K_tip[0], 0.0])
    K0 = _hit(P_low, d_low, P_up1, d_up[0])
    Ks = [K0]
    n_top = _left(top_line[1])
    if n_top[1] < 0:
        n_top = -n_top                                   # up, away from the roof
    for i in range(len(ups) - 1):
        if ups[i].get('below_top') is not None:          # corner placed below the top edge: the nose follows the roof
            h = float((top_line[0] - Ks[-1]) @ n_top) - float(ups[i]['below_top'])
            Ks.append(Ks[-1] + d_up[i] * h / float(d_up[i] @ n_top))
        else:
            Ks.append(Ks[-1] + d_up[i] * float(ups[i]['len']))
    K_top = _hit(Ks[-1], d_up[-1], *top_line)
    d_top = top_line[1]
    last = fsegs[-1]
    d_fe = _dir(float(last['deg']))
    Lp = [p for p in fpieces if p[0] == 'L'][-1]
    K_back = _hit(top_line[0], d_top, Lp[1], d_fe)
    # corners in order with their incoming / outgoing directions and roundings
    corners = [(K_tip, np.array([0.0, 1.0]), d_low, float(ss['tip_r'])), (K0, d_low, d_up[0], float(ss.get('k0_r', rho)))]
    for i in range(1, len(ups)):
        corners.append((Ks[i], d_up[i - 1], d_up[i], float(ups[i - 1].get('r') or 0.0)))
    corners.append((K_top, d_up[-1], d_top, float(ss['top_r'])))
    pieces, cur = [('L', A, tip)], tip
    top_front_u = None
    for K, d0, d1, r in corners:
        f = fillet_corner(K, d0, d1, r)
        if f is None:
            pieces.append(('L', cur, K))
            cur = K
        else:
            T1, mid, T2, _, _ = f
            pieces += [('L', cur, T1), ('A', T1, mid, T2)]
            cur = T2
        if K is K_top:
            top_front_u = (f[0] if f is not None else K)[0]
    ra, rb, sb = (float(x) for x in ss['back_r'])
    # the compound rounding lands sb down the front edge's last straight; a lower roof (a smaller radius, a lower roof_h)
    # can leave that straight shorter than sb, and the outline would run past its start and cross itself (PL1800 at
    # radius 450: 7.5 mm left for sb 30). Scale the rounding to what is there, 1 mm short of the fillet.
    avail = float(np.linalg.norm(K_back - Lp[1]))
    if avail < 3.0:
        # the roof has come down onto the side's front-edge round: no straight is left to round the sidoslit's top onto
        # (PL1800 below radius ~400, away fuzz 6). A real limit of this profile: refuse with what to change.
        from ...registry import SpecError
        raise SpecError('The roof is down on the side\'s front-edge round (%.1f mm of its last straight left): the sidoslit '
                        'cannot close. Raise the roof (4 Roof height above the radius) [profile.roof_h], take a larger svep '
                        'radius (3 Svep inside radius) [profile.radius], or smaller front-edge rounds [front.segs.*.r].' % avail)
    if sb > avail - 1.0:
        f_ = max(avail - 1.0, 1.0) / sb
        ra, rb, sb = ra * f_, rb * f_, sb * f_
        (notes if notes is not None else []).append('Sidoslit back rounding scaled to %.0f %% (R%.1f / R%.1f over %.1f): the side\'s last front '
                              'straight is only %.1f long under this roof.' % (100 * f_, ra, rb, sb, avail))
    arcs, _ = compound_corner(K_back, d_top, -d_fe, ra, rb, sb)
    pieces.append(('L', cur, arcs[0][0]))
    pieces += [('A', *arcs[0]), ('A', *arcs[1])]
    Tb = arcs[1][2]
    # back along the front edge (reversed) from Tb down to A
    rev = []
    for p in reversed(fpieces):
        if p[0] == 'L':
            rev.append(('L', p[2], p[1]))
        else:
            rev.append(('A', p[3], p[2], p[1]))
    rev[0] = ('L', Tb, rev[0][2])
    pieces += rev
    pieces = [p for p in pieces if p[0] == 'A' or np.linalg.norm(np.asarray(p[2]) - np.asarray(p[1])) > 1e-7]
    return pieces, tip, top_front_u


def cutter_outline(A, ss, fpieces, roof_top):
    """Profile bucket (SRF's construction, Filip round 45): a separate straight cutter on the side's straight front edge,
    in the side plane. Its back edge is the front edge (the side plate butts onto it), its cutting edge `width` in front,
    standing on the floor line (the skär's top), running `protrude` along the edge past the roof's top line, cut level
    (parallel to the floor line) at the top. roof_top = (point, direction) of the roof's top line. Returns the closed
    outline (A, front foot, front top, back top, back to A), the front foot (tip) and top_front_u: where the cutting edge
    crosses the roof's top line."""
    if len(fpieces) != 1 or fpieces[0][0] != 'L':
        from ...registry import SpecError
        raise SpecError('A straight cutter (9 Sidoslit kind = Straight cutter) needs a straight side front edge: give the side '
                        'front edge one straight and no radius [front.segs], or choose Sidoslit kind = Band.')
    d = fpieces[0][2] - fpieces[0][1]
    d = d / np.linalg.norm(d)
    if d[1] <= 0:
        raise ValueError('cutter: the front edge must rise from the floor')
    n_f = np.array([d[1], -d[0]])                          # in the side plane, square to the edge, towards the front
    if n_f[0] < 0:
        n_f = -n_f
    w = float(ss['width'])
    F_ = np.asarray(A, float) + w * n_f
    tip = F_ - (F_[1] / d[1]) * d                          # the cutting edge's foot on the floor line
    K_back = _hit(A, d, *roof_top)                         # the side plate's top front corner (on the roof's top line)
    v_top = float(K_back[1] + float(ss.get('protrude') or 0.0) * d[1] + float(ss.get('raise_v') or 0.0))
    B_top = np.asarray(A, float) + (v_top - A[1]) / d[1] * d
    F_top = tip + (v_top - tip[1]) / d[1] * d
    top_front_u = float(_hit(tip, d, *roof_top)[0])
    pieces = [('L', np.asarray(A, float), tip), ('L', tip, F_top), ('L', F_top, B_top), ('L', B_top, np.asarray(A, float))]
    return pieces, tip, top_front_u


def _roof_main_len(spec, L_main):
    """Template 'main' (flat length at the style's t_template) for an outer-mould length L_main from the svep back."""
    style = load_template(spec['template'])
    bend = spec['bend']['roof']
    ri, k, t_tpl = bend['ri'], bend['k'], style['roof']['t_template']
    a_ = math.radians(90.0)
    bd = 2 * (ri + t_tpl) * math.tan(a_ / 2) - a_ * (ri + k * t_tpl)
    return float(L_main - bd / 2)


def _roof_main(spec, F, R0, rd, t_tak, u_target):
    """Template 'main' length (flat, at the style's t_template) that puts the roof's front-top corner at u_target."""
    style = load_template(spec['template'])
    bend = spec['bend']['roof']
    ri, k, t_tpl = bend['ri'], bend['k'], style['roof']['t_template']
    a_ = math.radians(90.0)
    bd = 2 * (ri + t_tpl) * math.tan(a_ / 2) - a_ * (ri + k * t_tpl)
    nu = np.array([rd[1], -rd[0]])
    if nu[1] < 0:
        nu = -nu
    Yb_out = F.Yb_in + spec['thickness']['svep']
    RB_bot = R0 + rd * ((Yb_out - R0[0]) / rd[0])
    RB_top = RB_bot + t_tak * nu
    u = lambda L: F.uv(*(RB_top + rd * L))[0]
    u0, u1 = u(0.0), u(1000.0)
    L_main = (u_target - u0) / (u1 - u0) * 1000.0
    return float(L_main - bd / 2)
