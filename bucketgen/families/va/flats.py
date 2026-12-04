"""VA flat patterns (net shape; OmniWin applies kerf).

  * 01 Svep: analytic on the mid-surface (K 0.5), edges on the sides' outer planes, roll lines + roll notches
  * 02 Tak: sampled on the 3D roof (inner and outer face, the narrower wins: notches are cut square and clear both faces)
  * 13 Slitlist: developed strip on its mid-surface with roll lines
  * planar parts (sida, sidoskär, sidoslit, skär, öra): true shape of the 3D plate
  * VM Valsmall: check gauge for the rolled svep (flats/verktyg/)
"""
import math

import numpy as np
from shapely.geometry import Polygon

from ...geom.cad import volume
from ...geom.flats import simplify, x_right
from ...geom.rolling import notch_positions, cut_notches, valsmall, valsmall_clear, NOTCH
from ...model import FlatDef
from ..pl.flats import planar_flat, _fmt, _reach_x


def svep_halfwidth(G, s):
    P, _ = G.prof(s)
    return G.Xout(P[0], P[1])


def flat_svep(G, tag, mat):
    S = np.linspace(0, G.L_SW, 900)
    hw = np.array([svep_halfwidth(G, s) for s in S])
    right = simplify(np.stack([hw, S], 1), 0.02)
    poly = np.vstack([right, (right * [-1, 1])[::-1]])
    sw = G.spec['sweep']
    bought = sw.get('forming', 'rolled') == 'bought'       # Filip round 25: thick Hardox svep ordered pre-bent
    bends = []
    for s_, txt in ((G.Lf, 'radie start' if bought else 'valsstart'), (G.Lf + G.La, 'radie slut' if bought else 'valsslut')):
        h = svep_halfwidth(G, s_)
        bends.append(((-h, s_), (h, s_), txt))
    wroll = 2 * max(svep_halfwidth(G, s_) for s_ in np.linspace(G.Lf, G.Lf + G.La, 60))
    bd = [dict(part='01 Svep', angle=90.0, length=wroll, ri=G.Ri, k=0.5, t=G.T_SV, mat=mat, kind='bought' if bought else 'rolled',
               plate_width=float(2 * hw.max()))]
    notch_txt, rep = '', {}
    if sw.get('roll_notches', True) and not bought:           # the notches mark our own roll passes
        step = float(sw.get('notch_step_deg', NOTCH['step_deg']))
        pos, pitch = notch_positions(G.Lf, G.Lf + G.La, G.Rm, step)
        poly = cut_notches(poly, lambda s_: svep_halfwidth(G, s_), pos)
        notch_txt = ' Valsmarkeringar %gx%g mm i båda kanter var %s° (c/c %.1f), %d st/kant.' % (
            NOTCH['depth'], NOTCH['length'], _fmt(step), pitch, len(pos))
        rep = dict(roll_notches=len(pos), notch_pitch=round(pitch, 2))
    form = (('Köps förformad: Ri %.1f / 90° mellan linjerna (leverantören formar; underlag för beställning)' % G.Ri) if bought
            else ('Valsas Ri %.1f / 90° mellan linjerna' % G.Ri))
    label = [f'{tag} 01 Svep  t={_fmt(G.T_SV)}  {mat}  1 st', form,
             'Utbredning på mittytan (K 0.5). Nederkant = skärsida. Kanterna i liv med sidornas utsidor.' + notch_txt]
    return FlatDef(det='01', title='Svep', qty=1, material=mat, thickness=G.T_SV, loops=[poly], bends=bends, label=label,
                   note=('Köps förformad Ri %.1f/90°' if bought else 'Valsas Ri %.1f/90°') % G.Ri, volume=volume(G.svep), bend_data=bd,
                   report=dict(front=round(2 * svep_halfwidth(G, 0), 2), roll_start=round(2 * svep_halfwidth(G, G.Lf), 2),
                               top=round(2 * svep_halfwidth(G, G.L_SW), 2), length=round(G.L_SW, 2), **rep))


def svep_section(G, n=240):
    S = np.linspace(0, G.L_SW, n)
    return Polygon([G.inner_prof(s) for s in S] + [G.outer_prof(s) for s in S[::-1]])


def flat_valsmall(G, tag):
    vm = G.spec['sweep'].get('valsmall_plate', {}) or {}
    t, mat = float(vm.get('t', 5.0)), vm.get('material', 'S355J2+N')
    contact = min(float(vm.get('floor_contact', 280.7)), 0.8 * G.Lf)
    pts, info = valsmall((0.0, 0.0), (1.0, 0.0), (G.Y_back, G.Zc), (G.Y_back, G.Z_top_in), G.C, floor_contact=contact)
    info['overlap_mm2'] = round(valsmall_clear(pts, svep_section(G)), 2)
    label = [f'{tag} Valsmall  t={_fmt(t)}  {mat}  1 st  (verktyg, ingår ej i skopan)',
             'Läggs i den valsade svepen: raka kanter mot botten (%.0f mm från framkant) och mot bakre raka delen (%.0f mm).'
             % (contact, info['back_contact']),
             'Ri %.1f / 90° på svepets insida.' % G.Ri]
    return FlatDef(det='VM', title='Valsmall', qty=1, material=mat, thickness=t, loops=[pts], label=label,
                   note='Kontrollmall för valsad svep', volume=Polygon(pts).area * t, subdir='verktyg/', in_stycklista=False, report=info)


def flat_tak(G, tag, mat):
    d, nu, T, RI, KF = G.d, G.nu, G.T_TAK, G.RI, G.KF
    hi = _reach_x(G.tak, G.W / 2 + 200.0)
    e = 0.05

    def xr(Q):
        v = x_right(G.tak, float(Q[0]), float(Q[1]), hi=hi)
        return v

    def both(Qi, Qo):
        a, b_ = xr(Qi), xr(Qo)
        vals = [v for v in (a, b_) if v is not None]
        return min(vals) if vals else None
    pts = []
    for y in np.linspace(0.3, G.L1, 420):
        v = both(G.P_back + y * d + e * nu, G.P_back + y * d + (T - e) * nu)
        if v is not None:
            pts.append((v, y))
    for k in range(1, 30):
        ph = math.radians(90.0 * k / 30)
        rad = np.cos(ph) * nu + np.sin(ph) * d
        v = both(G.Cb + (RI + e) * rad, G.Cb + (RI + T - e) * rad)
        if v is not None:
            pts.append((v, G.L1 + G.BA * k / 30))
    for vv in np.linspace(0.0, G.L2 - 0.3, 160):
        v = both(G.P2 - vv * nu + e * d, G.P2 - vv * nu + (T - e) * d)
        if v is not None:
            pts.append((v, G.L1 + G.BA + vv))
    R_ = simplify(np.array(pts), 0.05)
    poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])
    yb = G.L1 + G.BA / 2
    hwb = float(np.interp(yb, R_[:, 1], R_[:, 0]))
    bd = G.spec['roof']['bend']
    label = [f'{tag} 02 Tak  t={_fmt(T)}  {mat}  1 st',
             'Fläns 90° ned i framkant (%s-stans, %s; Ri %.1f / K %s). Hak runt sidoskären.' % (bd['punch'], bd['die'], RI, KF)]
    bend_data = [dict(part='02 Tak', angle=90.0, length=2 * hwb, ri=RI, k=KF, t=T, mat=mat, punch=bd['punch'], die=bd['die'],
                      flange=G.L2 + G.BA / 2, other=G.L1 + G.BA / 2)]
    return FlatDef(det='02', title='Tak', qty=1, material=mat, thickness=T, loops=[poly],
                   bends=[((-hwb, yb), (hwb, yb), '90° ned (Ri %.1f)' % RI)], label=label, note='Fläns 90° ned, hak runt sidoskären',
                   volume=volume(G.tak), bend_data=bend_data,
                   report=dict(back=round(2 * R_[0, 0], 2), bend=round(2 * hwb, 2), flange_end=round(2 * R_[-1, 0], 2),
                               length=round(G.L1 + G.BA + G.L2, 2), bend_line=round(yb, 2)))


def flat_ribs(G, tag, mat):
    """One flat per cross rib: a trapezoid w along the bucket, its ends on the sides' outer planes at mid-thickness."""
    out = []
    if not G.ribs:                                            # wear ribs off (e.g. the tandskopa)
        return out
    w, t = G.rib_w, G.T_RIB
    plate = getattr(G, 'RIB_KIND', 'ribs') == 'plate'
    Lfo = getattr(G, 'RIB_FLOOR', None) or (G.Yc - G.Y0)
    R_sv = (G.R_out if hasattr(G, 'R_out') else G.Ri + G.T_SV)
    for i, ((sa, sb), sol) in enumerate(zip(G.rib_s, G.ribs)):
        La, Lb = G.rib_length(sa, t / 2), G.rib_length(sb, t / 2)
        poly = np.array([(-La / 2, 0.0), (La / 2, 0.0), (Lb / 2, w), (-Lb / 2, w)])

        def dev(s_):                                         # developed position: a rib is cut straight (its width is
            if not plate or s_ <= Lfo:                       # measured on the svep), the double bottom is rolled with the
                return s_ - sa                               # svep: on the radius it develops on its neutral axis (K 0.5)
            return max(0.0, Lfo - sa) + (s_ - max(sa, Lfo)) * (R_sv + t / 2) / R_sv
        # the part's own ends, read off the solid across its width at mid-thickness: on a PL with a half-moon side the
        # ribs and the double bottom end on the half-moon facets, inside the side planes (2026-12-04: the trapezoid
        # between the planes made PL1600_S60's ribs up to 33 % and PL1200_S45's double bottom 18 % too big in the files)
        hi = _reach_x(sol, max(La, Lb) / 2 + 50.0)
        half = []
        for s_ in np.linspace(sa + 0.05, sb - 0.05, 121 if plate else 41):
            xr = x_right(sol, *G.out_pt(s_, t / 2), hi=hi)
            if xr is not None:
                half.append((xr, dev(s_)))
        if len(half) >= 2:
            R_ = simplify(np.array([(half[0][0], 0.0)] + half[1:-1] + [(half[-1][0], dev(sb))]), 0.1)
            poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])                # as the roof flat: up the right, back down the left
        where = 'golvet' if sb <= Lfo else ('radien' if sa >= Lfo else 'golvet/radien')
        nm, det = ('Slitplåt botten', '14') if plate else ('Slitlist %02d' % (i + 1), '13')
        label = [f'{tag} {det} {nm}  t={_fmt(t)}  {mat}  1 st',
                 ('Dubbelbotten under svepet, %.0f-%.0f mm från svepets framkant (utsidan, utbredd); valsas med svepets radie '
                  'där den går runt radien' if plate else
                  'Tvärs under svepet, %.0f-%.0f mm från svepets framkant (utsidan, utbredd); på %s') % ((sa, sb) if plate else (sa, sb, where))]
        bd = []
        if plate and sb > Lfo + 1.0:                          # the double bottom goes round the radius: rolled with the svep
            deg = math.degrees((sb - max(sa, Lfo)) / R_sv)
            wroll = max(La, Lb)
            bd = [dict(part='14 Slitplåt botten', angle=round(deg, 2), length=wroll, ri=R_sv, k=0.5, t=t, mat=mat, kind='rolled',
                       plate_width=wroll)]
        allow = 0.0
        s_arc = max(0.0, sb - max(sa, Lfo))
        if not plate and s_arc > 0.0:                         # on the radius the rib is an arc strip r = 0..t outside the
            allow = Polygon(poly).area / w * s_arc * t * t / (2.0 * R_sv)   # svep: t x (1 + t/2R) per unit width there
        out.append(FlatDef(det=det, title=nm, qty=1, material=mat, thickness=t, loops=[poly], label=label, bend_data=bd,
                           note='%.0f mm från framkant' % sa, volume=volume(sol), volume_allowance=allow,
                           report=dict(s_from_front=round(sa, 1), length_front=round(La, 1), length_back=round(Lb, 1))))
    return out


def planar_parts(G, tag, m):
    """Planar parts: the plate's outer-face plane as the flat plane (mirrored pairs drawn once)."""
    n_out, P_out = G.n_out, np.array([G.Xout(0, 0, 0.0), 0, 0])
    P_in = np.array([G.Xout(0, 0, -G.T_SIDE), 0, 0])
    lab = lambda nm, t, mat, q, note: [f'{tag} {nm}  t={_fmt(t)}  {mat}  {q} st  ({note})']
    out = []
    out.append(planar_flat(G.side, '03', 'Sida', 2, m('03'), G.T_SIDE, lab('03 Sida', G.T_SIDE, m('03'), 2, 'spegelvänd 1 av 2'),
                           'Spegelvänt par; står på svepet, i liv med dess kant', P_out, n_out))
    if G.sidoskar is not None:                                   # Filip round 35: a sållskopa has none
        out.append(planar_flat(G.sidoskar, '12', 'Sidoskär', 2, m('12'), G.T_SK,
                               lab('12 Sidoskär', G.T_SK, m('12'), 2, 'spegelvänd 1 av 2; insida i liv med sidan'),
                               'Spegelvänt par; i sidans plan, insida i liv', P_in, -n_out))
    if getattr(G, 'HAS_SIDOSLIT', True):
        out.append(planar_flat(G.sidoslit, '06', 'Sidoslit', 2, m('06'), G.T_SL,
                               lab('06 Sidoslit', G.T_SL, m('06'), 2, 'spegelvänd 1 av 2; %g under svepets utsida' % G.T_RIB),
                               'Spegelvänt par; på sidans utsida', P_out, n_out))
    out.append(planar_flat(G.skar, '07', 'Skär', 1, m('07'), G.T_SKAR,
                           lab('07 Skär', G.T_SKAR, m('07'), 1, 'ovansida i liv med golvet, undersida i liv med slitlisterna'),
                           'Under sidoskärens nosar, %.0f djup' % (G.L_NOSE + G.Y0), np.array([0.0, -G.L_NOSE / 2, 0.0]), np.array([0, 0, 1.0])))
    if getattr(G, 'banana', None) is not None:
        tb = G.BANANA['t']
        out.append(planar_flat(G.banana, '17', 'Mittplåt', 1, m('17'), tb,
                               lab('17 Mittplåt', tb, m('17'), 1, 'centrerad mellan sidorna; stängerna genom spåren'),
                               'Bananplåt längs stånglinjen, centrerad', np.array([tb / 2, 0, 0]), np.array([1.0, 0, 0])))
    out.append(planar_flat(G.ear, '08', '%s öra' % G.coupler_name, 2, m('08'), G.EAR_T,
                           lab('08 %s öra' % G.coupler_name, G.EAR_T, m('08'), 2, 'hål c/c %.2f, Ø%.1f' % (G.EAR_CC, G.ear_holes[0][1])),
                           'Hål c/c %.2f (%s)' % (G.EAR_CC, G.coupler_name), np.array([G.EAR_IN / 2, 0, 0]), np.array([-1.0, 0, 0])))
    return out


# ---------------------------------------------------------------------------------------------- 05 Takförstärkning
def flat_takf(G, tag, mat):
    """The roof stiffener's flat, sampled on the modelled solid along its mid-line (legs) and on the neutral fibre of the
    bend (Ri/K of its tooling), as PL's Det 5."""
    from ...geom.flats import x_right
    from ...geom.cad import volume
    D = G.TAKF
    RI, KF, T, DEG = D['ri'], D['k'], D['t'], D['deg']
    s1, s2, L1, Q1, Q2, C5 = D['s1'], D['s2'], D['L1'], D['Q1'], D['Q2'], D['C5']
    t_end = float(D['t_end'])                                     # square-cut ends (Filip round 25: fits as cut)
    SB = (RI + T / 2) * math.tan(math.radians(DEG / 2))
    BA = D['BA']
    hi = _reach_x(G.takf, G.W / 2 + 300.0)
    pts = []
    for t in np.linspace(0, L1 - SB, 90):
        xr = x_right(G.takf, *(Q1 + max(t, 1e-3) * s1), hi=hi)         # just inside the square end
        if xr is not None:
            pts.append((xr, t))
    sg5 = 1.0 if s1[0] * s2[1] - s1[1] * s2[0] > 0 else -1.0
    a0 = -sg5 * np.array([-s1[1], s1[0]])
    rn = RI + KF * T
    for k_ in range(1, 15):
        ph = sg5 * math.radians(DEG * k_ / 15)
        rd = np.array([math.cos(ph) * a0[0] - math.sin(ph) * a0[1], math.sin(ph) * a0[0] + math.cos(ph) * a0[1]])
        xr = x_right(G.takf, *(C5 + rn * rd), hi=hi)
        if xr is not None:
            pts.append((xr, (L1 - SB) + BA * k_ / 15))
    for t in np.linspace(SB, t_end, 160):
        xr = x_right(G.takf, *(Q2 + min(t, t_end - 1e-3) * s2), hi=hi)
        if xr is not None:
            pts.append((xr, (L1 - SB) + BA + (t - SB)))
    R_ = simplify(np.array(pts), 0.1)
    y0_ = R_[0, 1]
    R_[:, 1] -= y0_
    poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])
    yb = (L1 - SB) + BA / 2 - y0_
    hwb = float(np.interp(yb, R_[:, 1], R_[:, 0]))
    lf, lr = D['legs']
    tool = D['bend']
    pd = '%s-stans, %s' % (tool.get('punch', 'R10'), tool.get('die', 'V80'))
    legs = [round(yb, 1), round(R_[-1, 1] - yb, 1)]
    label = [f'{tag} 05 Takförstärkning  t={_fmt(T)}  {mat}  1 st',
             '%.0f-benet under takflänsen, framkant i liv med flänsens utsida; %.0f-benet upp mot takets undersida '
             '(kilspalt %.1f mm utvändigt). Passar som skuren, ingen efterputs.' % (lf, lr, D['roof_wedge']),
             f'Bock {DEG:.0f}° med {pd} (Ri {_fmt(RI, 1)} / K {_fmt(KF, 3)}).']
    bd = [dict(part='05 Takförstärkning', angle=DEG, length=2 * hwb, ri=RI, k=KF, t=T, mat=mat, punch=tool.get('punch'),
               die=tool.get('die'), flange=min(legs), other=max(legs))]
    return FlatDef(det='05', title='Takförstärkning', qty=1, material=mat, thickness=T, loops=[poly],
                   bends=[((-hwb, yb), (hwb, yb), f'{DEG:.0f}° ({180 - DEG:.0f}° inv.)')], label=label,
                   note=f'Bock {DEG:.0f}°, {lf:.0f}-benet mot flänsen', volume=volume(G.takf), bend_data=bd,
                   report=dict(edge_at_flange=round(2 * R_[0, 0], 1), bend=round(2 * hwb, 1), edge_at_roof=round(2 * R_[-1, 0], 1),
                               legs=legs))
