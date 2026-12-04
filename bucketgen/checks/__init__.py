"""Checks run on every build. Each returns a dict with 'status' in {'OK', 'WARN', 'FAIL'} plus details."""
import itertools
import json
import os
import subprocess
import sys

import numpy as np
from shapely.geometry import Polygon

from ..geom.cad import common, volume, bbox
from ..geom.bend import ssab_punch_force_t, die_min_flange

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'library')


def _lib(name):
    with open(os.path.join(LIB, name), encoding='utf-8') as fh:
        return json.load(fh)


SLIVER_T_MM = 0.3          # mean thickness (2 V / A) under which an overlap is a contact sliver, whatever its volume


def clash(build, limit_cm3, contacts=None):
    """All part pairs: bbox prefilter, then the common volume. An overlap is accepted as a contact sliver when its
    volume is within limit_cm3 or its mean thickness 2V/A is under SLIVER_T_MM (the arc-chord and tip slivers of the
    as-fabricated polygon flats grow with a custom profile; a real overlap is as thick as the plates)."""
    from ..geom.cad import area
    names = list(build.parts)
    bb = {k: bbox(v.solid) for k, v in build.parts.items()}
    out, thick, bad = [], [], []
    for a, b_ in itertools.combinations(names, 2):
        (a0, a1), (b0, b1) = bb[a], bb[b_]
        if (a1 < b0 - 1).any() or (b1 < a0 - 1).any():
            continue
        com = common(build.parts[a].solid, build.parts[b_].solid)
        v = volume(com)
        if v > _lib('limits.json')['clash_report_min_mm3']:
            ar = area(com)
            t_mean = 2 * v / ar if ar > 0 else 0.0
            out.append((a, b_, round(v / 1000, 2)))
            thick.append(dict(pair=[a, b_], cm3=round(v / 1000, 3), mean_t_mm=round(t_mean, 3)))
            key = '|'.join(sorted((a[:2], b_[:2])))
            lim_pair = max(limit_cm3, float((contacts or {}).get(key, 0.0)))     # known contacts by Det pair, e.g. '01|06'
            thick[-1]['limit_cm3'] = lim_pair
            if round(v / 1000, 2) > lim_pair and t_mean > SLIVER_T_MM:     # reported (rounded) value, as before
                bad.append(thick[-1])
    out.sort(key=lambda r: -r[2])
    return dict(status='OK' if not bad else 'FAIL', limit_cm3=limit_cm3, sliver_t_mm=SLIVER_T_MM, pairs=out,
                overlaps=bad, detail=sorted(thick, key=lambda r: -r['cm3']))


def _side(name):
    t = name.rsplit(' ', 1)[-1]
    return t if t in ('H', 'V') else None


def joints(build, tol_mm=None):
    """Every welded joint of the family's joint list touches (Filip round 44: within about 2 mm; the keps slots clear
    the ears by 1-2 mm by design). Joints name Det numbers ('02 Tak – 03 Sida', '09 Keps – 02 Tak / 08 Öra'); parts are
    found by their Det number, H pairs with H and V with V. Each part on the left must meet a part on the right; with
    one Det on the right, each of its parts must also meet a part on the left (each side plate meets the roof).
    2026-12-04: PROFIL_S45's roof stood 94-198 mm off its 45 deg sides and every check passed."""
    from ..geom.cad import min_distance
    tol = float(_lib('limits.json')['joint_gap_mm'] if tol_mm is None else tol_mm)
    by = {}
    for k in build.parts:
        by.setdefault(k[:2], []).append(k)
    sol = {k: v.solid for k, v in build.parts.items()}
    bb = {k: bbox(s) for k, s in sol.items()}
    cache = {}

    def lower(a, b):                                          # box gap: a lower bound of the distance
        (a0, a1), (b0, b1) = bb[a], bb[b]
        return float(np.linalg.norm(np.maximum(0.0, np.maximum(a0 - b1, b0 - a1))))

    def dist(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in cache:
            cache[key] = min_distance(sol[a], sol[b])
        return cache[key]

    def nearest(p, pool):
        sp = _side(p)
        best = (None, float('inf'))
        for q in sorted((q for q in pool if q != p and not (sp and _side(q) and _side(q) != sp)), key=lambda q: lower(p, q)):
            if lower(p, q) >= best[1] or best[1] <= tol:
                break
            d = dist(p, q)
            if d < best[1]:
                best = (q, d)
        return best

    def named(label):                                         # '11 Tandhållare' (not the '11 Tand' tips), else by Det
        hit = [k for k in build.parts if k.lower().startswith(label.lower())]
        return hit or by.get(label[:2], [])

    rows, bad = [], []
    for j in getattr(build, 'joints', None) or []:
        left, right = [s.strip() for s in j['joint'].split('–', 1)]
        A = named(left)
        labels = [s.strip() for s in right.split('/')]
        dets = [lb[:2] for lb in labels]
        Bs = [n for lb in labels for n in named(lb)]
        if not A or not Bs:
            continue                                          # a joint of parts this bucket does not have
        meets = [(p,) + nearest(p, Bs) for p in A]
        if len(dets) == 1:
            meets += [(q,) + nearest(q, A) for q in Bs]
        meets = [m for m in meets if m[1] is not None]
        if not meets:
            continue
        p, q, d = max(meets, key=lambda m: m[2])
        row = dict(joint=j['joint'], worst=[p, q], gap_mm=round(d, 2))
        rows.append(row)
        if d > tol:
            bad.append(row)
    return dict(status='OK' if not bad else 'FAIL', tol_mm=tol, open=bad, joints=rows)


def flat3d(build, tol_pct=None):
    """Each flat against its 3D part: the flat's area x t, plus the bend allowance theta*t^2*(0.5-K)*L per bend (the
    flat is developed on the neutral axis, the part's volume is its mid-surface times t), equals the part's volume
    within tol_pct. 2026-12-04: PROFIL_S45's roof and Det 5 flats were sampled only out to 900 mm while the parts were
    1100 mm (and should have been 1640): the cut files would have been short and nothing said so."""
    import math
    tol = float(_lib('limits.json')['flat3d_pct'] if tol_pct is None else tol_pct)
    rows, bad = [], []
    for f in build.flats:
        if not f.loops or not f.thickness or not f.volume or (f.subdir or '').startswith('verktyg'):
            continue
        a = Polygon(f.loops[0]).area - sum(Polygon(lp).area for lp in f.loops[1:]) - \
            sum(math.pi * r * r for _, _, r in (f.circles or []))
        name = '%s %s' % (f.det, f.title) + (' (%s)' % f.subdir.strip('/') if f.subdir else '')
        if f.ref_area:                                        # read off its part's face: the flat must be that face (its
            pct = 100.0 * (a - f.ref_area) / f.ref_area       # edges may be bevelled in 3D, e.g. the half-moon on the svep)
            row = dict(flat=name, diff_pct=round(pct, 2), against='3D face')
            rows.append(row)
            if abs(pct) > tol:
                bad.append(row)
            continue
        allow = float(f.volume_allowance or 0.0)
        for bd in f.bend_data or []:
            ang, k, L = bd.get('angle'), bd.get('k'), bd.get('length')
            if ang is None or k is None or not L:
                continue
            allow += math.radians(float(ang)) * f.thickness ** 2 * (0.5 - float(k)) * float(L)
        pct = 100.0 * (a * f.thickness + allow - f.volume) / f.volume
        row = dict(flat=name, diff_pct=round(pct, 2), against='3D volume')
        rows.append(row)
        if abs(pct) > tol:
            bad.append(row)
    return dict(status='OK' if not bad else 'FAIL', tol_pct=tol, off=bad, flats=rows)


def plate_fit(build):
    lim = _lib('limits.json')['plate']
    L, W = lim['length'] - 2 * lim['margin'], lim['width'] - 2 * lim['margin']
    rows, bad = [], 0
    for f in build.flats:
        r = Polygon(f.loops[0]).minimum_rotated_rectangle
        c = np.array(r.exterior.coords)[:4]
        a, b_ = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[1])
        lo, sh = max(a, b_), min(a, b_)
        ok = lo <= L and sh <= W
        bad += not ok
        tag_ = '' if not f.subdir else ' (verktyg)' if f.subdir.startswith('verktyg') else ' (alt)'
        rows.append(dict(part=f'{f.det} {f.title}' + tag_, min_rect=[round(lo, 1), round(sh, 1)], ok=ok))
    return dict(status='OK' if not bad else 'FAIL', usable=[L, W], parts=rows)


def holes(build, expected=None):
    """Every hole must be a single CIRCLE (never a polyline); optional expected centre distances per Det."""
    issues, rows = [], []
    for f in build.flats:
        for L in f.loops[1:]:
            P = np.asarray(L)
            c = P.mean(0)
            r = np.linalg.norm(P - c, axis=1)
            # a circle drawn as a polyline: every point on one radius and the area a circle's (round 49: a rounded slot's
            # points cluster in its corner arcs, which a spread test alone took for a circle)
            from shapely.geometry import Polygon as _Poly
            circ = len(P) > 8 and (r.max() - r.min()) < 0.03 * r.mean() and \
                abs(_Poly(P).area / (np.pi * r.mean() ** 2) - 1) < 0.03
            if circ:
                issues.append('%s %s: hole written as a polyline (r %.2f)' % (f.det, f.title, r.mean()))
        if expected and f.det in expected and len(f.circles) < 2:
            issues.append('%s %s: %d full hole(s) in the flat, the c/c needs 2 (a hole off the plate?)' % (f.det, f.title, len(f.circles)))
        if len(f.circles) >= 2 and expected and f.det in expected:
            cs = np.array([c[:2] for c in f.circles])
            d = max(np.linalg.norm(a - b) for a, b in itertools.combinations(cs, 2))
            ok = abs(d - expected[f.det]) <= 0.05
            rows.append(dict(part=f'{f.det} {f.title}', cc=round(float(d), 3), expected=expected[f.det], ok=ok))
            if not ok:
                issues.append('%s %s: hole c/c %.3f, expected %.3f' % (f.det, f.title, d, expected[f.det]))
    return dict(status='OK' if not issues else 'FAIL', issues=issues, centre_distances=rows)


def _roll_d_min(rolls, t):
    """Smallest diameter on the roll's rating plate for thickness t (the next thicker row if t is between rows)."""
    rows = (rolls.get('rating_plate') or {}).get('rows', [])
    cands = [r for r in rows if r['t'][0] <= t <= r['t'][1]] or [r for r in rows if r['t'][0] >= t]
    if not cands:
        return None
    t0 = min(r['t'][0] for r in cands)
    return min(r['d_min'] for r in cands if r['t'][0] == t0)


def bends(build):
    """For every bend the flats declare:
    - SSAB minimum punch radius Rp/t and die opening W/t (Hardox, Bending of Hardox 105-En-V3-2024 Table 2)
    - press force (SSAB c = 1 + 4t/W formula; matches the Amada chart within 1 % at Rm 450) against the press, and the
      force per metre against the lowest tool rating of the punch and die (Amada markings: R10, V80, V160 100 t/m)
    - die flange, and the bend length against the press and the longest die setup (3000 mm, Filip round 25)
    - rolled parts: the T28 rating plate (width, smallest diameter for the thickness) and the known Hardox job;
      bought pre-formed parts are listed, not checked.
    Conditions Filip has accepted (spec 'accepted') stay as notes and do not raise the status."""
    tool, mats = _lib('tooling.json'), _lib('materials.json')['grades']
    press_t, press_l = tool['press']['tonnage_t'], tool['press']['length_mm']
    die_l = tool['press'].get('die_length_mm', press_l)          # Filip round 25: 3000 mm of die at most
    acc = build.spec.get('accepted', {}) or {}
    rows, status = [], 'OK'

    def worse(s):
        nonlocal status
        order = {'OK': 0, 'WARN': 1, 'FAIL': 2}
        if order[s] > order[status]:
            status = s
    for f in build.flats:
        if f.subdir:
            continue
        for b in f.bend_data:
            mat = b['mat']
            g = mats.get(mat, {})
            t = b['t']
            row = dict(part=b['part'], angle=round(b['angle'], 2), length=round(b['length'], 1), t=t, material=mat,
                       punch=b.get('punch'), die=b.get('die'), notes=[])
            if b.get('kind') == 'bought':                 # Filip round 25: formed by the supplier (thick Hardox svep)
                row.update(width=round(b['length'], 1), ri=round(b['ri'], 1))
                row['notes'].append('bought pre-formed (Ri %.0f, %g deg, %.0f wide): formed by the supplier, not checked '
                                    'against the shop\'s rolls or press' % (b['ri'], b['angle'], b['length']))
                rows.append(row)
                continue
            if b.get('kind') == 'rolled':
                rolls = tool.get('rolls')
                w, ri = b['length'], b['ri']
                row.update(width=round(w, 1), ri=round(ri, 1))
                if not rolls:
                    row['notes'].append('rolled Ri %.1f over %.1f mm; plate rolls not in the library, not checked' % (ri, w))
                    rows.append(row)
                    continue
                pw = b.get('plate_width', w)
                row['plate_width'] = round(pw, 1)
                if pw > rolls['max_width_mm']:
                    row['notes'].append('plate %.0f mm wide > rolls %d mm' % (pw, rolls['max_width_mm']))
                    worse('FAIL')
                dmin = _roll_d_min(rolls, t)
                if dmin is None:
                    row['notes'].append('t%g is outside the roll\'s rating plate (max 12 mm): check before rolling' % t)
                    worse('WARN')
                else:
                    row['ri_min_plate'] = dmin / 2
                    if ri < dmin / 2:
                        row['notes'].append('Ri %.0f below the rating plate\'s smallest D %d for t%g' % (ri, dmin, t))
                        worse('WARN')
                rp = g.get('rp_mpa')
                if rp:
                    ref = max(rolls['references'], key=lambda r: r['rp_mpa'] * r['t_mm'] ** 2 * r['width_mm'])
                    idx = rp * t ** 2 * w / (ref['rp_mpa'] * ref['t_mm'] ** 2 * ref['width_mm'])
                    row['roll_index'] = round(idx, 3)
                    if idx > 1.01:
                        row['notes'].append('bending moment %.2f x the largest known roll job (%s %s t%g x %g mm): check the rolls'
                                            % (idx, ref['what'], ref['material'], ref['t_mm'], ref['width_mm']))
                        worse('WARN')
                rows.append(row)
                continue
            die = b.get('die')
            if b.get('kind') == 'section' and not die:
                die = build.spec.get('sweep', {}).get('die', 'V160')
                row['notes'].append('svep section-bend tooling assumed %s' % die)
            punch = b.get('punch')
            p_tool = (tool['punches'].get(punch) or {}) if punch else {}
            d_tool = (tool['dies'].get(die) or {}) if die else {}
            if die:
                v = float(str(die).lstrip('Vv'))
                rm = g.get('rm_mpa')
                if rm:
                    P = ssab_punch_force_t(b['length'], t, rm, v)
                    row['force_t'] = round(P, 1)
                    if P > press_t:
                        row['notes'].append('force %.0f t > press %d t' % (P, press_t))
                        worse('FAIL')
                    elif P > 0.85 * press_t:
                        if b['part'] in acc.get('near_press_limit', []):
                            row['notes'].append('force %.0f t within 15 %% of the press limit (estimate; accepted by Filip)' % P)
                        else:
                            row['notes'].append('force %.0f t within 15 %% of the press limit (estimate)' % P)
                            worse('WARN')
                    ratings = [x for x in (p_tool.get('allow_t_per_m'), d_tool.get('allow_t_per_m')) if x]
                    if ratings and b['length'] > 0:
                        tpm = P / (b['length'] / 1000.0)
                        lim = min(ratings)
                        row['t_per_m'] = round(tpm, 1)
                        row['tool_rating_t_per_m'] = lim
                        if tpm > lim:
                            typ = g.get('rm_typ_mpa')
                            extra = (' (%.0f t/m at Rm %d typical)' % (tpm * typ / rm, typ)) if typ else ''
                            msg = ('%.0f t/m at Rm %d > tool rating %d t/m (%s/%s marking)%s'
                                   % (tpm, rm, lim, punch or '-', die, extra))
                            if b['part'] in acc.get('over_tool_rating', []):
                                row['notes'].append(msg + '; accepted by Filip')
                            else:
                                row['notes'].append(msg)
                                worse('WARN')
                if b.get('flange') is not None and b.get('kind') != 'section':
                    need = die_min_flange(v, b['angle'])
                    row['min_flange'] = round(need, 1)
                    row['flange'] = round(b['flange'], 1)
                    if b['flange'] < need and not b.get('short_ends'):
                        row['notes'].append('flange %.1f < %.1f needed on %s' % (b['flange'], need, die))
                        worse('WARN')
                if b.get('short_ends'):
                    se = [float(x) for x in b['short_ends']]
                    msg = 'flange shorter than %s needs over the last %.0f / %.0f mm of the bend' % (die, se[0], se[1])
                    ok_die = (acc.get('short_ends') or {}).get(b['part'])        # accepted per part AND die (Filip)
                    ok_dies = [str(x).upper() for x in (ok_die if isinstance(ok_die, (list, tuple)) else [ok_die]) if x]
                    if str(die).upper() in ok_dies:
                        row['notes'].append(msg + ' (accepted by Filip on %s)' % die)
                    else:
                        row['notes'].append(msg + ((' (accepted on %s only)' % '/'.join(ok_dies)) if ok_dies else ''))
                        worse('WARN')
            if b['length'] > min(press_l, die_l):
                row['notes'].append('bend %.0f mm longer than the %s (%d mm)' % (
                    b['length'], 'press' if press_l <= die_l else 'longest die setup', min(press_l, die_l)))
                worse('FAIL')
            if 'Hardox' in mat:
                rp_ = p_tool.get('r') or b.get('ri')
                lims = [x for x in g.get('min_r_t_90', []) if x['t_range'][0] <= t <= x['t_range'][1]]
                if rp_ and lims:
                    lim_ = lims[0]
                    rt = rp_ / t
                    row['rp_t'] = round(rt, 2)
                    row['rp_t_min_across'] = lim_['across']
                    if rt < lim_['across']:
                        if b['part'] in acc.get('r_t_below_ssab', []):
                            row['notes'].append('Rp/t %.2f < SSAB %.1f (accepted by Filip; bend across the rolling direction)'
                                                % (rt, lim_['across']))
                        else:
                            row['notes'].append('Rp/t %.2f < SSAB %.1f' % (rt, lim_['across']))
                            worse('FAIL')
                    if die and lim_.get('w_t_min'):
                        wt = float(str(die).lstrip('Vv')) / t
                        row['w_t'] = round(wt, 1)
                        if wt < lim_['w_t_min']:
                            if b['part'] in acc.get('r_t_below_ssab', []):
                                row['notes'].append('W/t %.1f < SSAB %d (accepted with the radius)' % (wt, lim_['w_t_min']))
                            else:
                                row['notes'].append('W/t %.1f < SSAB %d' % (wt, lim_['w_t_min']))
                                worse('WARN')
                elif not lims:
                    row['notes'].append('no SSAB R/t figure in the library for %s t%g' % (mat, t))
                    worse('WARN')
            rows.append(row)
    return dict(status=status, press=dict(tonnage_t=press_t, length_mm=press_l, die_length_mm=die_l), bends=rows)


def _pin_on_check(build, cp_):
    """A direct pin-on bucket: the ears' inside spacing and pin centres as ordered, the boss ligament (UTKAST rule: at
    least half the pin, as the shop's S plates), and the ear plate within the 2000 x 4000 plate (plate fit covers that)."""
    notes, status = [], 'OK'
    res = dict(size='PIN', pin_d=cp_.get('pin_d'))
    ears = [p for n, p in build.parts.items() if n.startswith('08')]
    if len(ears) >= 2:
        bbs = [bbox(e.solid) for e in ears]
        right = min((bb for bb in bbs if bb[0][0] > 0), key=lambda bb: bb[0][0], default=None)
        left = max((bb for bb in bbs if bb[1][0] < 0), key=lambda bb: bb[1][0], default=None)
        if right is not None and left is not None:
            inside = float(right[0][0] - left[1][0])
            res['inside'] = round(inside, 2)
            if abs(inside - float(cp_['ear_inside'])) > 0.5:
                notes.append('ears %.2f apart inside, ordered %.2f' % (inside, float(cp_['ear_inside'])))
                status = 'FAIL'
    ear_flats = [f for f in build.flats if f.det == '08' and len(f.circles) >= 2]
    if not ear_flats:
        notes.append('the ear flat has fewer than 2 full pin holes')
        status = 'FAIL'
    else:
        f = ear_flats[0]
        cs = np.array([c[:2] for c in f.circles])
        cc = float(max(np.linalg.norm(a - b) for a, b in itertools.combinations(cs, 2)))
        res['pin_cc'] = round(cc, 3)
        if abs(cc - float(cp_['pin_cc'])) > 0.25:
            notes.append('pin c/c %.3f, ordered %.2f +-0.25' % (cc, float(cp_['pin_cc'])))
            status = 'FAIL'
        r_hole = max(c[2] for c in f.circles)
        from shapely.geometry import Point, Polygon
        outline = Polygon(f.loops[0])
        lig = min(outline.exterior.distance(Point(*c[:2])) for c in f.circles) - r_hole
        res['ligament'] = round(lig, 1)
        if lig < 0.5 * float(cp_['pin_d']) - 0.5:
            notes.append('boss ligament %.1f < half the pin (%.1f)' % (lig, 0.5 * float(cp_['pin_d'])))
            status = 'WARN'
    notes.append('pin-on ears drafted from the pin size (UTKAST): check against the machine\'s stick and link drawing')
    return dict(status=status, notes=notes, **res)


def coupler(build):
    """Ear spacing, pin centres, shaft holes and plate thickness against the Open-S standard (library/couplers.json)."""
    import re
    lib = _lib('couplers.json')
    cp_ = build.spec.get('coupler') or {}
    ctype = cp_.get('type', '')
    if ctype == 'PIN_ON':
        return _pin_on_check(build, cp_)
    m_ = re.match(r'S(\d+)', ctype)
    size = cp_.get('size') if ctype == 'S_GRIND' else ('S' + m_.group(1) if m_ else None)
    if not size or size not in lib['sizes']:
        return dict(status='OK', notes=['coupler %r not in the S table: not checked' % ctype])
    std = lib['sizes'][size]
    tol = lib['tolerances']
    ears = [p for n, p in build.parts.items() if n.startswith('08')]
    notes, status = [], 'OK'
    res = dict(size=size)
    if len(ears) >= 2:
        bbs = [bbox(e.solid) for e in ears]
        right = min((bb for bb in bbs if bb[0][0] > 0), key=lambda bb: bb[0][0], default=None)
        left = max((bb for bb in bbs if bb[1][0] < 0), key=lambda bb: bb[1][0], default=None)
        if right is not None and left is not None:
            inside = float(right[0][0] - left[1][0])
            res['L1_inside'] = round(inside, 2)
            lo, hi = std['L1'] + tol['L1'][0], std['L1'] + tol['L1'][1]
            if not lo - 1e-3 <= inside <= hi + 1e-3:
                notes.append('ear inside %.2f outside L1 %.1f (%.1f..%.1f)' % (inside, std['L1'], lo, hi))
                status = 'WARN'
    ear_flats = [f for f in build.flats if f.det == '08' and len(f.circles) >= 2]
    if not ear_flats and any(f.det == '08' for f in build.flats):
        notes.append('the ear flat has fewer than 2 full pin holes')
        status = 'FAIL'
    if ear_flats:
        f = ear_flats[0]
        cs = np.array([c[:2] for c in f.circles])
        cc = float(max(np.linalg.norm(a - b) for a, b in itertools.combinations(cs, 2)))
        res['L3_pin_cc'] = round(cc, 3)
        lo, hi = std['L3'] + tol['L3'][0], std['L3'] + tol['L3'][1]
        if not lo - 1e-3 <= cc <= hi + 1e-3:
            notes.append('pin c/c %.3f outside L3 %.2f +-0.25' % (cc, std['L3']))
            status = 'WARN'
        elif min(cc - lo, hi - cc) < 0.05:
            notes.append('pin c/c %.2f is at the edge of L3 %.2f +-0.25 (nominal %.2f): no margin for weld shrinkage'
                         % (cc, std['L3'], std['L3']))
        hole = 2 * max(c[2] for c in f.circles)
        res['hole_d'] = round(hole, 2)
        if hole < std['M1']:
            notes.append('shaft hole %.1f smaller than the %d f8 shaft' % (hole, std['M1']))
            status = 'WARN'
        res['ear_t'] = f.thickness
        if std.get('L5') is not None and f.thickness > std['L5']:     # S30/S40 (S-standard 2011) carry no L5
            notes.append('ear plate t%g > L5 max %d' % (f.thickness, std['L5']))
            status = 'WARN'
    res['standard'] = dict(L1=std['L1'], L3=std['L3'], M1='%d f8' % std['M1'], L5_max=std.get('L5'), L8_hardened_min=std.get('L8'))
    return dict(status=status, notes=notes, **res)


def fusion_mock(package_json, builder_py):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')   # part names carry å ä ö (Swedish Windows: cp1252)
    r = subprocess.run([sys.executable, os.path.join(here, 'testing', 'runmock.py'), package_json, builder_py],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    lines = [l for l in r.stdout.splitlines() if l.startswith(('MOCK_RESULT', '  OFF', 'Placement'))]
    ok = any(l.startswith('MOCK_RESULT: 0 of') for l in lines)
    return dict(status='OK' if ok else 'FAIL', lines=lines, stderr=r.stderr[-2000:] if not ok else '')
