"""Derive a PL preset's profile inputs from its archive template, rebuild the template from them, and report how closely
each feature comes back.

    python tools/fit_pl_profile.py [PRESET ...]          # default: PL1600_S60 PL1800_S70

Prints the YAML sections (profile, front, sidoslit, halfmoon, roof) for the preset and the deviations of the rebuilt
front edge, sidoslit, half-moon plane and roof against the archive template (the r2/r3 geometry).
"""
import copy
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bucketgen import registry                                    # noqa: E402
from bucketgen.families.pl.geometry import PLGeometry              # noqa: E402
from bucketgen.families.pl import profile as PR                    # noqa: E402

SECTIONS = ('profile', 'front', 'sidoslit', 'halfmoon', 'roof')


def _ang(v):
    return math.degrees(math.atan2(v[1], v[0]))


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def circle_fit(P):
    P = np.asarray(P, float)
    m = P.mean(0)
    Q = P - m
    sol, *_ = np.linalg.lstsq(np.c_[2 * Q, np.ones(len(Q))], (Q ** 2).sum(1), rcond=None)
    return m + sol[:2], float(np.sqrt(sol[2] + sol[:2] @ sol[:2]))


def legacy_geometry(preset):
    fam, spec = registry.resolve(preset=preset)
    spec.pop('preset')
    legacy = copy.deepcopy(spec)
    for k in SECTIONS:
        legacy.pop(k, None)
    return spec, PLGeometry(legacy)


def densify(pieces, step=0.5):
    """Ordered points along ('L', a, b) / ('A', a, m, b) pieces."""
    out = []
    for p in pieces:
        if p[0] == 'L':
            n = max(2, int(np.linalg.norm(p[2] - p[1]) / step))
            out += [p[1] + (p[2] - p[1]) * t for t in np.linspace(0, 1, n)]
        else:
            c, r = circle_fit([p[1], p[2], p[3]])
            a0, am, a1 = (math.atan2(q[1] - c[1], q[0] - c[0]) for q in (p[1], p[2], p[3]))
            turn = 1 if PR._cross(p[2] - p[1], p[3] - p[2]) > 0 else -1
            da = a1 - a0
            if turn > 0:
                while da <= 0:
                    da += 2 * math.pi
            else:
                while da >= 0:
                    da -= 2 * math.pi
            n = max(3, int(abs(da) * r / step))
            out += [c + r * np.array([math.cos(a0 + da * t), math.sin(a0 + da * t)]) for t in np.linspace(0, 1, n)]
    return np.array(out)


def fit(preset):
    spec, G = legacy_geometry(preset)
    V, f, g, k, n = G.side_frame(G.p)
    uv = lambda P3: np.array([(np.asarray(P3) - V) @ f, (np.asarray(P3) - V) @ g])
    d3 = lambda q: G.det3_to3d(np.asarray(q, float))
    on_inner = lambda Y, Z: uv(np.array([G.Xface(G.p, Y, Z, G.T_SIDE), Y, Z]))
    t = G.T_SWEEP
    # ---------------------------------------------------------------- profile (GA)
    roof_deg = math.degrees(math.atan2(G.d[1], -G.d[0]))
    zr = G.RB_bot[1] + (G.Yb_in - G.RB_bot[0]) * G.d[1] / G.d[0]
    prof = dict(floor_len=round(G.Lf, 6), floor_deg=round(math.degrees(G.a12), 6), radius=round(G.Rm - t / 2, 6),
                roof_h=round(zr - G.ARC_C[1], 6), roof_deg=round(roof_deg, 6), back_rule=G.tpl['profile']['back_rule'])
    if prof['back_rule'] == 'template':
        prof['back_gap'] = round(prof['roof_h'] - G.Lb_tpl, 6)          # svep back this far below the roof underside
    # ---------------------------------------------------------------- front edge (side plane)
    fp = [(s[0],) + tuple(uv(d3(q)) for q in s[1:]) for s in G.tpl['side_front']['segs']]
    lip_u = on_inner(*G.lip_in)[0]
    A = fp[0][1]
    segs, corner = [], A
    i = 0
    while i < len(fp):
        p = fp[i]
        d = _unit(p[2] - p[1])
        if i == len(fp) - 1:
            segs.append(dict(deg=round(_ang(d), 6)))
            break
        if fp[i + 1][0] == 'A':
            ar, ln2 = fp[i + 1], fp[i + 2]
            d2 = _unit(ln2[2] - ln2[1])
            K = PR._hit(p[1], d, ln2[1], d2)
            turn = abs(math.atan2(PR._cross(d, d2), d @ d2))
            tl = (np.linalg.norm(K - ar[1]) + np.linalg.norm(K - ar[3])) / 2     # tangent fillet through both ends
            r = tl / math.tan(turn / 2)
            segs.append(dict(deg=round(_ang(d), 6), len=round(float(np.linalg.norm(K - corner)), 6), r=round(r, 6)))
            corner = K
            i += 2
        else:
            K = p[2]
            segs.append(dict(deg=round(_ang(d), 6), len=round(float(np.linalg.norm(K - corner)), 6), r=0.0))
            corner = K
            i += 1
    front = dict(start=round(float(A[0] - lip_u), 6), segs=segs)
    # ---------------------------------------------------------------- sidoslit (side plane)
    ss = G.tpl['sidoslit']
    if ss['kind'] == 'segs':
        P = densify([(s[0],) + tuple(uv(d3(q)) for q in s[1:]) for s in ss['segs']])
    else:
        P = np.array([uv(d3(q)) for q in ss['pts']])
    fdense = densify(fp)
    fline = LineString(fdense)
    # the free outline: drop the points on the front edge and on the bottom (v ~ 0)
    keep = np.array([fline.distance(Point(*q)) > 0.3 and q[1] > 0.3 for q in P])
    idx = np.where(keep)[0]
    # rotate so the free run is contiguous
    P2 = np.roll(P, -idx[0], axis=0) if not keep[0] else P
    keep2 = np.array([fline.distance(Point(*q)) > 0.3 and q[1] > 0.3 for q in P2])
    runs = np.split(np.arange(len(P2)), np.where(np.diff(keep2.astype(int)) != 0)[0] + 1)
    free = max((r for r in runs if keep2[r[0]]), key=len)
    Q = P2[free]
    if Q[0][1] > Q[-1][1]:                       # walk from the tip (low) to the top
        Q = Q[::-1]
    simp = np.array(LineString(Q).simplify(0.08).coords)
    straights = [(a, b) for a, b in zip(simp[:-1], simp[1:]) if np.linalg.norm(b - a) > 25.0]
    st_dirs = [_unit(b - a) for a, b in straights]
    D, E = uv(d3(G.D)), uv(d3(G.Ept))
    roof_dir = _unit(E - D)
    i_low = max((j for j in range(len(straights)) if 130 < _ang(st_dirs[j]) < 170),
                key=lambda j: np.linalg.norm(straights[j][1] - straights[j][0]))
    i_top = max(range(len(straights)), key=lambda j: st_dirs[j] @ -roof_dir)
    lower, top = straights[i_low], straights[i_top]
    ups = straights[i_low + 1:i_top]
    d_l = st_dirs[i_low]
    pieces_f, corners_f, centres_f = PR.chain(A, segs, (D, roof_dir))
    Cf, Rf = centres_f[0]
    rho = abs(PR._cross(d_l, Cf - lower[0]))
    rho_up = abs(PR._cross(st_dirs[i_low + 1], Cf - ups[0][0]))

    def line_of(a, b):
        return LineString([a - (b - a) * 50, b + (b - a) * 50])

    def rounding_r(a_seg, b_seg):
        """Circle fit to the outline between two straights, without the points that lie on either line."""
        ia = int(np.argmin(np.linalg.norm(Q - a_seg[1], axis=1)))
        ib = int(np.argmin(np.linalg.norm(Q - b_seg[0], axis=1)))
        la, lb = line_of(*a_seg), line_of(*b_seg)
        pts = [q for q in Q[max(ia - 2, 0):ib + 3] if la.distance(Point(*q)) > 0.15 and lb.distance(Point(*q)) > 0.15]
        return circle_fit(pts) if len(pts) >= 3 else (None, 0.0)
    tipB = uv(d3(G.tipB))
    tip_seg = (tipB + np.array([0.0, 0.0]), tipB + np.array([0.0, 5.0]))
    _, tip_r = rounding_r(tip_seg, lower)
    upper = []
    K0 = PR._hit(lower[0], d_l, ups[0][0], st_dirs[i_low + 1])
    _, k0_r = rounding_r(lower, ups[0])
    kprev = K0
    for j, (a, b) in enumerate(ups):
        d = st_dirs[i_low + 1 + j]
        if j < len(ups) - 1:
            dn = st_dirs[i_low + 2 + j]
            Kj = PR._hit(a, d, ups[j + 1][0], dn)
            _, rj = rounding_r((a, b), ups[j + 1])
            top_n = PR._left(roof_dir) * (1 if PR._left(roof_dir)[1] > 0 else -1)
            below = float((top[0] - Kj) @ top_n)              # corner below the top edge (the nose follows the roof)
            upper.append(dict(deg=round(_ang(d), 6), below_top=round(below, 6), r=round(float(rj), 6)))
            kprev = Kj
        else:
            upper.append(dict(deg=round(_ang(d), 6)))
    d_top = st_dirs[i_top]
    _, top_r = rounding_r(ups[-1], top)
    nrm = PR._left(roof_dir) * (1 if PR._left(roof_dir)[1] > 0 else -1)
    top_off = float((top[0] - D) @ nrm)
    # compound rounding: top straight -> ra -> rb -> the front edge's last straight
    last_dir = PR._dir(segs[-1]['deg'])
    lastL = [p for p in pieces_f if p[0] == 'L'][-1]
    lline = line_of(lastL[1], lastL[2])
    i0 = int(np.argmin(np.linalg.norm(Q - top[1], axis=1)))
    comp = [q for q in Q[i0:] if line_of(*top).distance(Point(*q)) > 0.15 and lline.distance(Point(*q)) > 0.15
            and np.linalg.norm(q - top[1]) < 250]
    comp = np.array(comp)
    best = None
    for s_ in range(3, len(comp) - 3):
        c1, r1 = circle_fit(comp[:s_ + 1])
        c2, r2 = circle_fit(comp[s_:])
        e = np.abs(np.linalg.norm(comp[:s_ + 1] - c1, axis=1) - r1).max() + np.abs(np.linalg.norm(comp[s_:] - c2, axis=1) - r2).max()
        if best is None or e < best[0]:
            best = (e, r1, r2, c2)
    K_back = PR._hit(top[1], _unit(top[0] - top[1]), lastL[1], last_dir)
    Tb = lastL[1] + last_dir * float((best[3] - lastL[1]) @ last_dir)          # foot of the rb centre on the front edge
    sb = float(np.linalg.norm(Tb - K_back))
    up1_offset = abs(PR._cross(st_dirs[i_low + 1], Cf - ups[0][0]))
    print('  sidoslit check: rho (lower) %.3f, rho (upper 1) %.3f, front fillet R %.3f' % (rho, rho_up, Rf))
    tipB = uv(d3(G.tipB))
    slit = dict(width=round(Rf - rho, 6), tip_len=round(float(tipB[0] - A[0]), 6), tip_r=round(float(tip_r), 6),
                low_deg=round(_ang(d_l), 6), upper=upper, top_r=round(float(top_r), 6),
                top_above_roof=round(top_off - G.T_TAK, 6), back_r=[round(best[1], 6), round(best[2], 6), round(sb, 6)])
    if abs(up1_offset - rho) > 0.01:
        slit['up1_offset'] = round(float(up1_offset), 6)
    if abs(k0_r - rho) > 0.05:
        slit['k0_r'] = round(float(k0_r), 6)
    # ---------------------------------------------------------------- half-moon (side plane + angle)
    nI, PI, FN, FC = G.n_out, G.P_inR, G.FN, G.FC
    lv = np.cross(nI, FN)
    lv /= np.linalg.norm(lv)
    L0 = np.linalg.solve(np.array([nI, FN, lv]), np.array([nI @ PI, FN @ FC, lv @ PI]))
    a2, b2 = uv(L0), uv(L0 + lv)
    dl = _unit(b2 - a2)
    Tuv = on_inner(*G.T_in)
    Buv = on_inner(G.Yb_in, G.ARC_C[1])
    ch = Buv - Tuv
    m = PR._left(_unit(ch))
    if m @ (-Tuv) > 0:
        m = -m
    o_T = PR._cross(dl, Tuv - a2) / PR._cross(dl, m) * -1
    o_B = PR._cross(dl, Buv - a2) / PR._cross(dl, m) * -1
    hm = dict(off_floor=round(float(o_T), 6), off_back=round(float(o_B), 6),
              deg=round(math.degrees(math.acos(abs(float(nI @ FN)))), 6))
    # ---------------------------------------------------------------- roof: front-top corner behind the sidoslit top
    P0u = on_inner(*G.P0)[0]
    d_ul = st_dirs[i_top - 1]
    K_top = PR._hit(ups[-1][0], d_ul, top[0], d_top)
    turn = abs(math.atan2(PR._cross(d_ul, d_top), d_ul @ d_top))
    T_top = K_top - d_ul * float(top_r) * math.tan(turn / 2)       # where the top rounding leaves the last upper straight
    roof = dict(front_behind_slit=round(float(T_top[0] - P0u), 6))
    out = dict(profile=prof, front=front, sidoslit=slit, halfmoon=hm, roof=roof)
    return spec, G, out, dict(P=P, fp=fp, FN=FN, FC=FC, L_MAIN=G.L_MAIN, d=G.d, RB_bot=G.RB_bot, tipB=tipB, uv=uv)


def compare(spec, G, params, ref):
    s2 = copy.deepcopy(spec)
    s2.update(copy.deepcopy(params))
    G2 = PLGeometry(s2)
    V, f, g, k, n = G2.side_frame(G2.p)
    uv2 = lambda P3: np.array([(np.asarray(P3) - V) @ f, (np.asarray(P3) - V) @ g])
    d3 = lambda q: G2.det3_to3d(np.asarray(q, float))
    rep = {}
    fp2 = [(s[0],) + tuple(uv2(d3(q)) for q in s[1:]) for s in G2.tpl['side_front']['segs']]
    a, b = LineString(densify(ref['fp'])), LineString(densify(fp2))
    end = ref['fp'][-1][-1]                                     # the template stops below the roof: compare up to there
    b = b.intersection(Point(*end).buffer(np.linalg.norm(end - densify(fp2)[0]) + 1e-6)) if False else b
    pa_ = densify(ref['fp'])
    db = densify(fp2)
    db = db[db[:, 1] <= end[1] + 1e-6]
    rep['front_edge_mm'] = round(max(LineString(pa_).hausdorff_distance(LineString(db)), 0.0), 4)
    sl = densify([(s[0],) + tuple(uv2(d3(q)) for q in s[1:]) for s in G2.tpl['sidoslit']['segs']])
    pa, pb = Polygon(ref['P']).buffer(0), Polygon(sl).buffer(0)
    rep['sidoslit_mm'] = round(pa.exterior.hausdorff_distance(pb.exterior), 4)
    rep['sidoslit_area_mm2'] = round(pb.area - pa.area, 2)
    rep['facet_angle_deg'] = round(math.degrees(math.acos(min(1.0, abs(float(G2.FN @ ref['FN']))))), 6)
    rep['facet_offset_mm'] = round(float((ref['FC'] - G2.FC) @ G2.FN), 4)
    rep['roof_dir_deg'] = round(math.degrees(math.acos(min(1.0, float(G2.d @ ref['d'])))), 6)
    rep['roof_line_mm'] = round(float((G2.RB_bot - ref['RB_bot']) @ np.array([G2.d[1], -G2.d[0]])), 4)
    rep['roof_main_mm'] = round(G2.L_MAIN - ref['L_MAIN'], 4)
    rep['tipB_mm'] = round(float(np.linalg.norm(uv2(G2.det3_to3d(G2.tipB)) - ref['tipB'])), 4)
    return rep, G2


def yaml_block(params):
    import yaml
    clean = json.loads(json.dumps(params))
    return yaml.safe_dump(clean, sort_keys=False, default_flow_style=None, width=140)


def main(presets):
    for pre in presets:
        spec, G, params, ref = fit(pre)
        print('=' * 100)
        print(pre)
        print(yaml_block(params))
        rep, _ = compare(spec, G, params, ref)
        print('rebuilt vs template:', rep)


if __name__ == '__main__':
    main(sys.argv[1:] or ['PL1600_S60', 'PL1800_S70'])
