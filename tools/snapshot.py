"""Snapshot regression for the builds that have no r2/r3 golden (VA500, tandskopor, the S30-S50 PL classes, and since
filler 2026-12-04 the profilskopor, galler / såll and the S60 tand / kabel presets).

    python tools/snapshot.py             # build every case, compare with tests/snapshots/, exit 1 on a difference
    python tools/snapshot.py --bless     # build and store the snapshots (after a change Filip approved)
    python tools/snapshot.py --only tand # a subset (comma-separated: --only galler,sall)

A snapshot is a fingerprint of the deliverables, not the files: per 3D part the volume, centroid and mass; per flat DXF
the outer contour's area, perimeter, extents and centroid, the inner loops, the hole radii and the entity count per
layer; the total mass, capacity, check statuses and warnings. Tolerances follow the r2/r3 regression (+-0.5 mm,
+-0.5 %). Each case is a CLI build like tools/sweep.py, so it runs exactly what the shop gets.
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import sys

import ezdxf
import numpy as np
from shapely.geometry import Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sweep                                    # noqa: E402

SNAP = os.path.join(ROOT, 'tests', 'snapshots')
TOL_MM, TOL_PCT = 0.5, 0.5
_by_name = {c[0]: c for c in sweep.CASES}
CASES = [_by_name[n] for n in ('va500', 'va500_s40', 'tand5', 'tand5_noteeth', 'pl_s30', 'pl_s30_180', 'pl_s40',
                               'pl_s40_keps', 'pl_s45', 'pl_s50')] + [
    ('tand750', 'TAND750_S40', {}),
    ('tand2000', 'TAND2000_S90', {}),
] + [_by_name[n] for n in ('profil_s30', 'profil_s45', 'profil1700_s45', 'galler_s45', 'sall_s40',   # filler 2026-12-04:
                           'tand1200_s60', 'tand900_s60', 'kabel450_s60')]                       # the presets since


def _r(x, n=2):
    return [round(float(v), n) for v in x] if np.ndim(x) else round(float(x), n)


def dxf_print(fn):
    doc = ezdxf.readfile(fn)
    msp = doc.modelspace()
    layers = {}
    for e in msp:
        k = '%s:%s' % (e.dxf.layer, e.dxftype())
        layers[k] = layers.get(k, 0) + 1
    polys = []
    for e in msp.query('LWPOLYLINE[layer=="CUT"]'):
        P = np.array([(p[0], p[1]) for p in e.get_points()])
        if len(P) >= 3:
            polys.append(Polygon(P).buffer(0))
    polys.sort(key=lambda g: -g.area)
    holes = sorted(round(c.dxf.radius, 2) for c in msp.query('CIRCLE[layer=="CUT"]'))
    out = dict(layers=dict(sorted(layers.items())), holes=holes, inner_loops=max(len(polys) - 1, 0))
    if polys:
        g = polys[0]
        x0, y0, x1, y1 = g.bounds
        out.update(area=_r(g.area, 1), perimeter=_r(g.length, 2), ext=_r([x1 - x0, y1 - y0]),
                   centroid=_r([g.centroid.x - x0, g.centroid.y - y0]),
                   inner_area=_r(sum(p.area for p in polys[1:]), 1))
    return out


def fingerprint(out_dir, tag):
    rep = json.load(open(glob.glob(os.path.join(out_dir, '*_report.json'))[0], encoding='utf-8'))
    pk = json.load(open(glob.glob(os.path.join(out_dir, 'fusion', '*_parts.json'))[0], encoding='utf-8'))
    parts = {p['name']: dict(volume_cm3=_r(p.get('_check_volume', 0) / 1000.0, 2), mass=p.get('mass_kg'),
                             centroid=_r(p['_check_centroid']) if p.get('_check_centroid') else None)
             for p in pk['parts']}
    flats = {}
    for fn in sorted(glob.glob(os.path.join(out_dir, 'flats', '**', '*.dxf'), recursive=True)):
        rel = os.path.relpath(fn, os.path.join(out_dir, 'flats')).replace(os.sep, '/')
        flats[rel.replace(tag + '_', '', 1)] = dxf_print(fn)
    cap = rep.get('capacity') or {}
    return dict(mass_total=rep.get('mass_total'), struck_l=cap.get('struck_l'), heaped_l=cap.get('heaped_l'),
                checks={k: v.get('status') for k, v in rep.get('checks', {}).items()},
                warnings=len(rep.get('warnings', [])), parts=parts, flats=flats)


def _num_diff(a, b, path, pct=False):
    if a is None or b is None:
        return [] if a == b else ['%s: %s -> %s' % (path, a, b)]
    if isinstance(a, list):
        if len(a) != len(b):
            return ['%s: %s -> %s' % (path, a, b)]
        d = max(abs(x - y) for x, y in zip(a, b)) if a else 0
        return ['%s: %s -> %s (%.2f mm)' % (path, a, b, d)] if d > TOL_MM else []
    if pct:
        rel = abs(a - b) / max(abs(a), 1e-9) * 100
        return ['%s: %s -> %s (%.2f %%)' % (path, a, b, rel)] if rel > TOL_PCT and abs(a - b) > 0.05 else []
    return ['%s: %s -> %s' % (path, a, b)] if abs(a - b) > TOL_MM else []


def compare(old, new):
    d = []
    for k in ('mass_total', 'struck_l', 'heaped_l'):
        d += _num_diff(old.get(k), new.get(k), k, pct=True)
    for k in sorted(set(old['checks']) | set(new['checks'])):
        if k not in old['checks']:                            # a check added after the snapshot: no reference yet
            continue
        if old['checks'].get(k) != new['checks'].get(k):
            d.append('check %s: %s -> %s' % (k, old['checks'].get(k), new['checks'].get(k)))
    if old['warnings'] != new['warnings']:
        d.append('warnings: %d -> %d' % (old['warnings'], new['warnings']))
    for grp, pct_keys in (('parts', ('volume_cm3', 'mass')), ('flats', ('area', 'perimeter', 'inner_area'))):
        o, n = old[grp], new[grp]
        for name in sorted(set(o) | set(n)):
            if name not in o or name not in n:
                d.append('%s %s: only in %s' % (grp, name, 'new' if name in n else 'snapshot'))
                continue
            for k in sorted(set(o[name]) | set(n[name])):
                a, b, p = o[name].get(k), n[name].get(k), '%s %s.%s' % (grp, name, k)
                if k in ('layers', 'holes', 'inner_loops'):
                    if a != b:
                        d.append('%s: %s -> %s' % (p, a, b))
                else:
                    d += _num_diff(a, b, p, pct=k in pct_keys)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bless', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'snapshot'))
    a = ap.parse_args()
    names = [n for n in a.only.split(',')] if a.only else ['']
    cases = [c for c in CASES if any(n in c[0] for n in names)]
    os.makedirs(SNAP, exist_ok=True)
    bad = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(sweep.run_case, c, a.out, 1200): c for c in cases}
        for f in cf.as_completed(futs):
            c, rec = futs[f], f.result()
            name = c[0]
            if 'error' in rec:
                print('%-16s CRASH %s' % (name, rec['error']))
                bad += 1
                continue
            new = fingerprint(os.path.join(a.out, name), name.upper())
            fn = os.path.join(SNAP, name + '.json')
            if a.bless:
                json.dump(dict(case=name, preset=c[1], overrides=c[2], **new), open(fn, 'w', encoding='utf-8'),
                          indent=1, ensure_ascii=False)
                print('%-16s blessed (%d parts, %d flats)' % (name, len(new['parts']), len(new['flats'])))
                continue
            if not os.path.exists(fn):
                print('%-16s NO SNAPSHOT (run --bless)' % name)
                bad += 1
                continue
            diffs = compare(json.load(open(fn, encoding='utf-8')), new)
            print('%-16s %s' % (name, 'OK' if not diffs else '%d DIFFERENCES' % len(diffs)))
            for x in diffs[:40]:
                print('    ' + x)
            bad += bool(diffs)
    print('SNAPSHOT: %d cases, %d not matching' % (len(cases), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
