"""Checks run on every build. Each returns a dict with 'status' in {'OK', 'WARN', 'FAIL'} plus details."""
import itertools
import json
import math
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


def clash(build, limit_cm3):
    """All part pairs: bbox prefilter, then the common volume. Contact slivers up to limit_cm3 are accepted."""
    names = list(build.parts)
    bb = {k: bbox(v.solid) for k, v in build.parts.items()}
    out = []
    for a, b_ in itertools.combinations(names, 2):
        (a0, a1), (b0, b1) = bb[a], bb[b_]
        if (a1 < b0 - 1).any() or (b1 < a0 - 1).any():
            continue
        v = volume(common(build.parts[a].solid, build.parts[b_].solid))
        if v > _lib('limits.json')['clash_report_min_mm3']:
            out.append((a, b_, round(v / 1000, 2)))
    out.sort(key=lambda r: -r[2])
    worst = out[0][2] if out else 0.0
    return dict(status='OK' if worst <= limit_cm3 else 'FAIL', limit_cm3=limit_cm3, pairs=out)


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
            if len(P) > 8 and r.std() < 0.05 * r.mean():
                issues.append('%s %s: hole written as a polyline (r %.2f)' % (f.det, f.title, r.mean()))
        if len(f.circles) >= 2 and expected and f.det in expected:
            cs = np.array([c[:2] for c in f.circles])
            d = max(np.linalg.norm(a - b) for a, b in itertools.combinations(cs, 2))
            ok = abs(d - expected[f.det]) <= 0.05
            rows.append(dict(part=f'{f.det} {f.title}', cc=round(float(d), 3), expected=expected[f.det], ok=ok))
            if not ok:
                issues.append('%s %s: hole c/c %.3f, expected %.3f' % (f.det, f.title, d, expected[f.det]))
    return dict(status='OK' if not issues else 'FAIL', issues=issues, centre_distances=rows)


def bends(build):
    """SSAB R/t (Hardox), die flange, press tonnage and length for every bend the flats declare.
    Conditions Filip has accepted (spec 'accepted') stay as notes and do not raise the status."""
    tool, mats = _lib('tooling.json'), _lib('materials.json')['grades']
    press_t, press_l = tool['press']['tonnage_t'], tool['press']['length_mm']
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
                rmin = rolls['top_roll_d_mm'] / 2 * rolls.get('min_ri_factor', 1.2)
                row['ri_min_estimate'] = round(rmin, 1)
                if ri < rmin:
                    row['notes'].append('Ri %.0f below the estimated tightest radius %.0f (top roll about Ø%d)' % (ri, rmin, rolls['top_roll_d_mm']))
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
                        if b['part'] in build.spec.get('accepted', {}).get('near_press_limit', []):
                            row['notes'].append('force %.0f t within 15 %% of the press limit (estimate; accepted by Filip)' % P)
                        else:
                            row['notes'].append('force %.0f t within 15 %% of the press limit (estimate)' % P)
                            worse('WARN')
                if b.get('flange') is not None and b.get('kind') != 'section':
                    need = die_min_flange(v, b['angle'])
                    row['min_flange'] = round(need, 1)
                    row['flange'] = round(b['flange'], 1)
                    if b['flange'] < need and not b.get('short_ends'):
                        row['notes'].append('flange %.1f < %.1f needed on %s' % (b['flange'], need, die))
                        worse('WARN')
                if b.get('short_ends'):
                    row['notes'].append('flange tips shorter than the die needs: %s mm at the ends (r2: leave as they are)'
                                        % b['short_ends'])
            if b['length'] > press_l:
                row['notes'].append('bend %.0f mm longer than the press (%d mm)' % (b['length'], press_l))
                worse('FAIL')
            if 'Hardox' in mat and b.get('ri'):
                lims = [x for x in g.get('min_r_t_90', []) if x['t_range'][0] <= t <= x['t_range'][1]]
                rt = b['ri'] / t
                row['r_t'] = round(rt, 2)
                if lims:
                    row['r_t_min_across'] = lims[0]['across']
                    if rt < lims[0]['across']:
                        accepted = build.spec.get('accepted', {}).get('r_t_below_ssab', [])
                        if b['part'] in accepted:
                            row['notes'].append('Ri/t %.2f < SSAB %.1f (accepted by Filip; bend across the rolling direction)'
                                                % (rt, lims[0]['across']))
                        else:
                            row['notes'].append('Ri/t %.2f < SSAB %.1f' % (rt, lims[0]['across']))
                            worse('FAIL')
                else:
                    row['notes'].append('no SSAB R/t figure in the library for %s t%g' % (mat, t))
                    worse('WARN')
            rows.append(row)
    return dict(status=status, press=dict(tonnage_t=press_t, length_mm=press_l), bends=rows)


def fusion_mock(package_json, builder_py):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, os.path.join(here, 'testing', 'runmock.py'), package_json, builder_py],
                       capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.startswith(('MOCK_RESULT', '  OFF', 'Placement'))]
    ok = any(l.startswith('MOCK_RESULT: 0 of') for l in lines)
    return dict(status='OK' if ok else 'FAIL', lines=lines, stderr=r.stderr[-2000:] if not ok else '')
