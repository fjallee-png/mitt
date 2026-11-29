"""VA side-view profile from inputs (Filip round 9-14: sizes are custom per order; the shop templates become input sets).

Side view: Y back, Z up, origin at the side plates' front tip on the svep's inner floor (the VA GA frame). Every outline is
the side-view projection; the engine tilts it into the side plane (geometry.VAGeometry).

Inputs (spec keys; fitted to the shop's VA900 stor by tools/fit_va_profile.py, which rebuilds it within 1 mm):
  profile:  Ri (svep inside radius), floor_len (tip -> start of the radius, inner floor), floor_rise (arc centre above
            Ri, default 0), back_len (inner back straight from the end of the radius up to the roof underside),
            roof_deg (roof underside line, rising towards the front)
  front:    segs: straights from the tip (0, 0) at absolute angles, len to the next virtual corner, r the fillet there;
            the last runs to the roof line (as PL's front.segs)
  sidoskar: nose_len (noses ahead of the tip), bottom_z, nose_h (nose vertical to its virtual corner), nose_r,
            segs: straights after the nose (deg, len, r; the last runs to the face, its r the round onto the face),
            face_ahead (the face perpendicular to the roof, this far ahead of the side's top-front corner along the roof
            line) or face_depth (the last straight meets the face this far below the roof underside), face_r (face onto the top edge), top_above (top edge parallel to the roof underside, this far above it),
            top_r (top edge onto the side's last straight, continued up to the top)
  sidoslit: front_y, front_z (front edge vertical to its virtual corner with the tongue), front_r, tongue_deg, top_r,
            inner_r, inner_c (inner arc centre from the svep centre), end_r; outer edge: the svep's outside + proud
            (= wear-rib thickness), the bottom on the same offset under the floor
"""
import math

import numpy as np

from ..pl.profile import _dir, _hit, _left, fillet_corner, _arc_mid

STEP_DEG = 3.0


def _arc_poly(p0, mid, p1, centre, r, step=STEP_DEG):
    """Points of the arc p0 -> mid -> p1 (p0 excluded) at most `step` degrees apart."""
    a0 = math.atan2(p0[1] - centre[1], p0[0] - centre[0])
    am = math.atan2(mid[1] - centre[1], mid[0] - centre[0])
    a1 = math.atan2(p1[1] - centre[1], p1[0] - centre[0])
    ccw = lambda a, b: (b - a) % (2 * math.pi)
    sweep = ccw(a0, a1) if ccw(a0, am) <= ccw(a0, a1) else -ccw(a1, a0)
    n = max(2, int(math.ceil(abs(math.degrees(sweep)) / step)))
    return [centre + r * np.array([math.cos(a0 + sweep * i / n), math.sin(a0 + sweep * i / n)]) for i in range(1, n + 1)]


def _poly(pieces):
    """('L', a, b) / ('A', a, mid, b, centre, r) pieces -> point list (closing point dropped by the caller)."""
    pts = [np.asarray(pieces[0][1], float)]
    for p in pieces:
        if p[0] == 'L':
            pts.append(np.asarray(p[2], float))
        else:
            pts += _arc_poly(p[1], p[2], p[3], p[4], p[5])
    out = [pts[0]]
    for q in pts[1:]:
        if np.linalg.norm(q - out[-1]) > 1e-6:
            out.append(q)
    return out


def _line_circle_hit(P, d, C, r, last):
    """Crossing of the line P + s d with the circle (C, r): the first along d (entering), or the last (leaving).
    A line that only touches the circle (a tangent end) is accepted within 0.05 mm."""
    w = P - C
    b = 2 * float(w @ d)
    c = float(w @ w) - r * r
    disc = b * b - 4 * c
    if disc < 0:
        if disc < -4 * (2 * r * 0.05):
            raise ValueError('arc r%.1f does not reach the line' % r)
        disc = 0.0
    s = (-b + math.sqrt(disc)) / 2 if last else (-b - math.sqrt(disc)) / 2
    return P + s * d


def corner_path(corners, dirs, radii, notes=None):
    """Polyline through the corner points (first and last are the ends) with a round at each inner corner: a number is
    a tangent fillet of that radius; {r, c: [dY, dZ]} is an arc of radius r centred at the corner + c, the lines running
    to where they cross it (a shop drawing's arc that is not tangent)."""
    pieces, cur = [], np.asarray(corners[0], float)
    for i in range(1, len(corners) - 1):
        K = np.asarray(corners[i], float)
        rr = radii[i - 1]
        if isinstance(rr, dict):
            r = float(rr['r'])
            cen = K + np.asarray(rr['c'], float)
            ends = rr.get('ends', 'll')                                     # which crossing: f(irst) / l(ast) along each line
            T1 = _line_circle_hit(K, dirs[i - 1], cen, r, last=ends[0] == 'l')
            T2 = _line_circle_hit(K, dirs[i], cen, r, last=ends[1] == 'l')
            turn = math.atan2(float(dirs[i - 1][0] * dirs[i][1] - dirs[i - 1][1] * dirs[i][0]), float(dirs[i - 1] @ dirs[i]))
            pieces += [('L', cur, T1), ('A', T1, _arc_mid(cen, r, T1, T2, turn), T2, cen, r)]
            cur = T2
            continue
        r_ = float(rr or 0.0)
        if r_ > 0:
            # the round's tangents must fit on both legs: a lower roof can leave the last leg shorter than a big round needs
            # (the tandskopa 5 t's R550 at Ri 293: the side's front edge ran past the roof line; away fuzz). Shrink it to fit.
            turn_ = abs(math.atan2(float(dirs[i - 1][0] * dirs[i][1] - dirs[i - 1][1] * dirs[i][0]), float(dirs[i - 1] @ dirs[i])))
            tl = r_ * math.tan(turn_ / 2) if turn_ > 1e-9 else 0.0
            room = min(float(np.linalg.norm(K - cur)), float(np.linalg.norm(np.asarray(corners[i + 1], float) - K)))
            if tl > room - 1.0 and turn_ > 1e-9:
                r_new = max(room - 1.0, 0.0) / math.tan(turn_ / 2)
                if notes is not None:
                    notes.append('Front edge round R%g reduced to R%.1f: the straight beside it is only %.0f long here.'
                                 % (r_, r_new, room))
                r_ = r_new
        f = fillet_corner(K, dirs[i - 1], dirs[i], r_)
        if f is None:
            pieces.append(('L', cur, K))
            cur = K
            continue
        T1, mid, T2, cen, _ = f
        pieces += [('L', cur, T1), ('A', T1, mid, T2, cen, r_)]
        cur = T2
    pieces.append(('L', cur, np.asarray(corners[-1], float)))
    return [p for p in pieces if p[0] == 'A' or np.linalg.norm(np.asarray(p[2]) - np.asarray(p[1])) > 1e-7]


def _line_circle_fillet(P, d, side, C, R, r, outside=True, pick=None):
    """Fillet of radius r between the line P + s d (material on `side`: +1 left of d, -1 right) and the circle (C, R)
    (material outside the circle when `outside`). Returns centre, tangent point on the line, tangent point on the circle."""
    n = _left(d) * side
    Q = P + n * r                                              # the centre's line
    Rc = R + r if outside else R - r
    w = Q - C
    b = 2 * float(w @ d)
    c = float(w @ w) - Rc * Rc
    disc = b * b - 4 * c
    if disc < 0:
        raise ValueError('fillet r%.1f does not reach the arc' % r)
    ss = [(-b - math.sqrt(disc)) / 2, (-b + math.sqrt(disc)) / 2]
    s = pick(ss) if pick else min(ss)
    cen = Q + s * d
    Tl = cen - n * r
    u = (cen - C) / np.linalg.norm(cen - C)
    Tc = C + u * R
    return cen, Tl, Tc


def _circle_circle_fillet(C1, R1, out1, C2, R2, out2, r, pick):
    """Fillet circle of radius r tangent to (C1, R1) and (C2, R2): its centre at R1 + r (out1) or R1 - r from C1, etc."""
    a = R1 + r if out1 else R1 - r
    b = R2 + r if out2 else R2 - r
    D = C2 - C1
    dist = float(np.linalg.norm(D))
    x = (a * a - b * b + dist * dist) / (2 * dist)
    h = math.sqrt(max(a * a - x * x, 0.0))
    e = D / dist
    cands = [C1 + e * x + _left(e) * h, C1 + e * x - _left(e) * h]
    cen = pick(cands)
    t1 = C1 + (cen - C1) / np.linalg.norm(cen - C1) * R1
    t2 = C2 + (cen - C2) / np.linalg.norm(cen - C2) * R2
    return cen, t1, t2


def make_template(spec, base=None):
    """Template dict (profile, side, sidoskar, sidoslit, sidoslit_proud, tilt) from the spec's profile inputs. `base` is
    the stored template the ear and roof data come from."""
    pr, fr, sk, sl = spec['profile'], spec['front'], spec['sidoskar'], spec['sidoslit']
    tpl_notes = []
    Ri, Lf = float(pr['Ri']), float(pr['floor_len'])
    C = np.array([Lf, Ri + float(pr.get('floor_rise') or 0.0)])
    Y_back = C[0] + Ri
    d_back = _dir(180.0 - float(pr['roof_deg']))                    # roof line, forward-up
    roof_back = np.array([Y_back, C[1] + float(pr['back_len'])])
    roof_line = (roof_back, d_back)
    # ---- side front edge: chain from the tip to the roof line
    fsegs = fr['segs']
    dirs = [_dir(s['deg']) for s in fsegs]
    corners = [np.zeros(2)]
    for i, s in enumerate(fsegs):
        corners.append(_hit(corners[-1], dirs[i], *roof_line) if i == len(fsegs) - 1 else corners[-1] + dirs[i] * float(s['len']))
    front = corner_path(corners, dirs, [s.get('r') for s in fsegs[:-1]], notes=tpl_notes)
    roof_front = corners[-1]
    # side outline: roof front -> roof back -> back straight -> arc -> floor -> tip -> front edge
    q = math.pi / 4
    ap = lambda R, ph: C + R * np.array([math.sin(ph), -math.cos(ph)])
    side_pieces = [('L', roof_front, roof_back), ('L', roof_back, ap(Ri, math.pi / 2)),
                   ('A', ap(Ri, math.pi / 2), ap(Ri, q), ap(Ri, 0.0), C, Ri), ('L', ap(Ri, 0.0), np.zeros(2))] + front
    side = _poly(side_pieces)[:-1]
    # ---- sidoskär: nose, front straights, face, top, back onto the side's last straight
    def _sidoskar(len_scale):                         # len_scale: the first straight's length factor (1: as given)
        up = np.array([0.0, 1.0])
        K0 = np.array([-float(sk['nose_len']), float(sk.get('bottom_z') or 0.0)])
        K = [K0, K0 + up * float(sk['nose_h'])]
        D = [up]
        for s in sk['segs'][:-1]:
            D.append(_dir(s['deg']))
            K.append(K[-1] + D[-1] * float(s['len']) * (len_scale if s is sk['segs'][0] else 1.0))
        D.append(_dir(sk['segs'][-1]['deg']))
        n_roof = _left(-d_back)                                           # roof normal, up (left of the backward direction)
        if n_roof[1] < 0:
            n_roof = -n_roof
        if sk.get('face_ahead') is not None:
            f_ahead = float(sk['face_ahead'])
        else:
            # face_depth: the last straight meets the face this far below the roof underside line (the roof flange's depth)
            h = float(sk['face_depth'])
            s_ = float((roof_front - n_roof * h - K[-1]) @ n_roof) / float(D[-1] @ n_roof)
            f_ahead = float((K[-1] + s_ * D[-1] - roof_front) @ d_back)
        face_pt = roof_front + d_back * f_ahead
        face_dir = n_roof                                                 # up along the face
        K.append(_hit(K[-1], D[-1], face_pt, face_dir))
        D.append(face_dir)
        top_pt = roof_front + n_roof * float(sk['top_above'])
        K.append(_hit(K[-1], face_dir, top_pt, -d_back))
        D.append(-d_back)
        d_last = dirs[-1]                                                 # the side's last straight, upwards
        K.append(_hit(K[-1], -d_back, roof_front, d_last))
        D.append(-d_last)
        K.append(roof_front)
        radii = [sk['nose_r']] + [s.get('r') for s in sk['segs']] + [sk['face_r'], sk['top_r']]
        sk_out = corner_path(K, D, radii, notes=tpl_notes)
        # back down the side's front edge (reversed) to the tip, then the bottom to the nose
        rev = []
        for p in reversed(front):
            rev.append(('L', p[2], p[1]) if p[0] == 'L' else ('A', p[3], p[2], p[1], p[4], p[5]))
        skar_pieces = sk_out + rev + [('L', np.zeros(2), np.array([0.0, K0[1]])), ('L', np.array([0.0, K0[1]]), K0)]
        sidoskar = _poly(skar_pieces)[:-1]
        return sidoskar, face_pt, face_dir, f_ahead

    sidoskar, face_pt, face_dir, f_ahead = _sidoskar(1.0)
    up = np.array([0.0, 1.0])
    # ---- sidoslit
    proud = float(sl.get('proud') or spec['thickness']['slitlist'])          # flush with the wear ribs
    t_sv = float(spec['thickness']['svep'])
    Ro = Ri + t_sv + proud
    zb = C[1] - Ro                                                    # bottom: the outer arc's lowest line
    fy, fz = float(sl['front_y']), float(sl['front_z'])
    Fk = np.array([fy, fz])
    dt = _dir(sl['tongue_deg'])
    T_front = fillet_corner(Fk, up, dt, float(sl['front_r']))
    Rin, re, rt = float(sl['inner_r']), float(sl['end_r']), float(sl['top_r'])
    # the band between the outer arc (Ro about C) and the inner arc (Rin about C + inner_c) must stay a band: a smaller
    # svep radius than the preset's (Ri 302 on the tandskopa 5 t, away fuzz) put the inner arc outside the outer one and the
    # sidoslit came out empty. Keep at least 10 % of Ro (the tandskopa has 38 of 380) and say so.
    off_c = float(np.hypot(*sl['inner_c']))
    if Ro - (Rin + off_c) < re:                     # too thin for the end round (12 mm failed, R21.6); the presets keep 35-40
        Rin_new = Ro - off_c - 0.1 * Ro
        tpl_notes.append('Sidoslit inner arc R%.1f does not fit inside the svep outside + proud (R%.1f): R%.1f used, a band of '
                         '10 %% of the radius (set sidoslit.inner_r).' % (Rin, Ro, Rin_new))
        Rin = Rin_new
    ea = math.radians(float(sl['end_deg']))
    cen_e = C + (Ro - re) * np.array([math.cos(ea), math.sin(ea)])            # end round, tangent inside the outer arc
    Ci = C + np.array(sl['inner_c'], float)                                  # inner arc centre from the svep centre
    te_out = C + Ro * np.array([math.cos(ea), math.sin(ea)])
    te_in = Ci + (cen_e - Ci) / np.linalg.norm(cen_e - Ci) * Rin         # onto the end round (tangent when they touch)
    # tongue top: line (Fk, dt), material on its right (below); inner circle, material outside it
    cen_t, Tl, Tc = _line_circle_fillet(Fk, dt, -1, Ci, Rin, rt, outside=True)
    ang = lambda P, c: math.atan2(P[1] - c[1], P[0] - c[0])
    if T_front is None:                                               # a sharp front corner (front_r 0)
        front_pieces = [('L', np.array([fy, zb]), Fk)]
        after_front = Fk
    else:
        front_pieces = [('L', np.array([fy, zb]), T_front[0]),
                        ('A', T_front[0], T_front[1], T_front[2], T_front[3], float(sl['front_r']))]
        after_front = T_front[2]
    slit_pieces = [('L', np.array([C[0], zb]), np.array([fy, zb]))] + front_pieces + [
                   ('L', after_front, Tl),
                   ('A', Tl, _arc_mid(cen_t, rt, Tl, Tc, -1), Tc, cen_t, rt)]
    # inner arc from Tc to te_in (going down-back then up: counter-clockwise about Ci)
    a0, a1 = ang(Tc, Ci), ang(te_in, Ci)
    while a1 <= a0:
        a1 += 2 * math.pi
    slit_pieces.append(('A', Tc, Ci + Rin * np.array([math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2)]), te_in, Ci, Rin))
    slit_pieces.append(('A', te_in, _arc_mid(cen_e, re, te_in, te_out, -1), te_out, cen_e, re))
    b0, b1 = ang(te_out, C), ang(np.array([C[0], zb]), C)
    while b1 >= b0:
        b1 -= 2 * math.pi
    slit_pieces.append(('A', te_out, C + Ro * np.array([math.cos((b0 + b1) / 2), math.sin((b0 + b1) / 2)]), np.array([C[0], zb]), C, Ro))
    sidoslit = _poly(slit_pieces)[:-1]
    tpl = dict(base or {})
    tpl.update(
        source='profile inputs (bucketgen/families/va/profile.py)',
        profile=dict(Ri=Ri, C=C.tolist(), Y_back=Y_back, Z_top=float(roof_back[1]), roof_back=roof_back.tolist(),
                     roof_front=roof_front.tolist(), svep_t=t_sv, side_t=float(spec['thickness']['sida'])),
        side=[p.tolist() for p in side], sidoskar=[p.tolist() for p in sidoskar], sidoslit=[p.tolist() for p in sidoslit],
        sidoslit_proud=proud,
        face=dict(point=face_pt.tolist(), dir=face_dir.tolist(), ahead=f_ahead),
    )
    tpl['tilt'] = None                                                # the tilt follows from spec taper, no template fit
    tpl['notes'] = tpl_notes
    return tpl
