#!/usr/bin/env python3
"""Regression of the rule-based engine against toolkit r2/r3 (Filip's criterion: +-0.5 mm / +-0.5 % mass, larger diffs explained).

    python tools/regression.py [--out out/regression]

References: PL1600 @1600 cutting width vs the r2 build; PL1800 S70 @1800 clear tips vs the r3 Fusion package (bodies) and
the r2 flats (r3's flats are not on Drive). Known, explained differences are listed in EXPLAINED and reported, not hidden.
"""
import argparse
import csv
import glob
import json
import os
import sys

import ezdxf
import numpy as np
from shapely.geometry import Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tests'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import specs                                    # noqa: E402
import compare_parts as CP                      # noqa: E402
from bucketgen.pipeline import run              # noqa: E402

GOLD = os.path.join(ROOT, 'tests', 'goldens')
TOL_MM, TOL_PCT = 0.5, 0.5

# Differences that are intended (rule changes since the golden), with the reason. Keyed by (case, part/flat prefix).
EXPLAINED = {
    ('PL1600', '09 Keps'): 'r3 keps rule (V2 section extruded, slots by the ear rule 72.8 deep, notched at the sidoslit tops) '
                           'replaces r2\'s V2 STEP stretched by 1.0007 along its length; new keps flat (Filip 2026-11-26)',
    ('PL1600', '08 S60 öra'): 'tail trimmed 10 mm before the roof\'s back end (Filip round 27: ears never past the roof; '
                              'V2\'s reached 52 mm past); grade S355J2+N (2026-11-26)',
    ('PL1600', '08 S60 ora'): 'tail trimmed 10 mm before the roof\'s back end (Filip round 27): 62.8 mm shorter, both holes kept',
    ('PL1600', '10 S60 stag'): 'outer stag midway between the ear and side mid-planes (Filip round 25, the S70 rule): '
                               '+-469.2 here (V2 bracket 345 inside) against r2/V2 +-467.5; inner pair unchanged',
    ('PL1600', '05 Takförstärkning'): 'Det 5 placed by contact so it fits as cut (Filip round 26: trimmed by hand today; the model shows it where the '
                                     'square-cut plate seats). Legs unchanged; the part moves a few mm, so its width between the tapered sides changes ~1 mm',
    ('PL1600', '05 Takforstarkning'): 'Det 5 placed by contact so it fits as cut (Filip round 26: trimmed by hand today; the model shows it where the '
                                     'square-cut plate seats). Legs unchanged; the part moves a few mm, so its width between the tapered sides changes ~1 mm',
    ('PL1800', '05 Takförstärkning'): 'Det 5 placed by contact so it fits as cut (Filip round 26: trimmed by hand today; the model shows it where the '
                                     'square-cut plate seats). Legs unchanged; the part moves a few mm, so its width between the tapered sides changes ~1 mm',
    ('PL1800', '05 Takforstarkning'): 'Det 5 placed by contact so it fits as cut (Filip round 26: trimmed by hand today; the model shows it where the '
                                     'square-cut plate seats). Legs unchanged; the part moves a few mm, so its width between the tapered sides changes ~1 mm',
    ('PL1800', '06 Sidoslit'): 'r3 sidoslit outline (vs r2 flats); bodies match r3',
    ('PL1800', '02 Tak'): 'roof notch follows the r3 sidoslit (vs r2 flats); body matches r3',
    ('PL1800', '09 Keps'): 'new keps flat (Filip 2026-11-26: R10/V80); body matches r3',
}


def dxf_outline(fn):
    doc = ezdxf.readfile(fn)
    polys = [np.array([(p[0], p[1]) for p in e.get_points()]) for e in doc.modelspace().query('LWPOLYLINE[layer=="CUT"]')]
    circles = [(c.dxf.center.x, c.dxf.center.y, c.dxf.radius) for c in doc.modelspace().query('CIRCLE[layer=="CUT"]')]
    polys.sort(key=lambda P: -Polygon(P).area)
    return polys, circles


def flat_key(fn, tag):
    b = os.path.basename(fn)[len(tag) + 1:]
    return b.split('_t')[0]           # e.g. '01_Svep'


def compare_flats(new_dir, gold_dir, tag_new, tag_gold):
    rows = []
    gold = {flat_key(f, tag_gold): f for f in glob.glob(os.path.join(gold_dir, '*.dxf'))}
    new = {flat_key(f, tag_new): f for f in glob.glob(os.path.join(new_dir, '*.dxf'))}
    for k in sorted(set(gold) | set(new)):
        if k not in gold or k not in new:
            rows.append(dict(flat=k, status='only in ' + ('new' if k in new else 'golden')))
            continue
        (pn, cn), (pg, cg) = dxf_outline(new[k]), dxf_outline(gold[k])
        A, B = Polygon(pn[0]), Polygon(pg[0])
        hd = A.exterior.hausdorff_distance(B.exterior)
        ext_n = pn[0].max(0) - pn[0].min(0)
        ext_g = pg[0].max(0) - pg[0].min(0)
        rows.append(dict(flat=k, hausdorff_mm=round(hd, 3), area_pct=round((A.area - B.area) / B.area * 100, 4),
                         ext_new=np.round(ext_n, 1).tolist(), ext_gold=np.round(ext_g, 1).tolist(),
                         holes=f'{len(cn)}/{len(cg)}', inner_loops=f'{len(pn) - 1}/{len(pg) - 1}'))
    return rows


def stycklista(fn):
    with open(fn, encoding='utf-8-sig') as fh:
        r = list(csv.reader(fh, delimiter=';'))
    return {row[0] + ' ' + row[1]: row for row in r[1:]}


def case(name, spec, gold_parts_dir, gold_parts_json, gold_flats_dir, tag_gold, out_root):
    out = os.path.join(out_root, spec['tag'] + '_' + spec['rev'])
    summary, B = run(spec, out, log=lambda *a: None)
    parts = {n: p.solid for n, p in B.parts.items()}
    prow = CP.compare(parts, gold_parts_dir, gold_parts_json)
    frow = compare_flats(os.path.join(out, 'flats'), gold_flats_dir, spec['tag'], tag_gold)
    res = dict(case=name, summary=summary, parts=prow, flats=frow, failures=[], explained=[])
    for r in prow:
        if 'status' in r:
            res['failures'].append('%s: %s' % (r['name'], r['status']))
            continue
        out_ = abs(r['dvol_pct']) > TOL_PCT or r['dcen_mm'] > TOL_MM
        key = next((v for (c, p), v in EXPLAINED.items() if c == name and r['name'].startswith(p)), None)
        if out_:
            (res['explained'] if key else res['failures']).append('%s: vol %+.3f %%, centroid %.3f mm%s'
                                                                 % (r['name'], r['dvol_pct'], r['dcen_mm'], (' — ' + key) if key else ''))
    for r in frow:
        k = r['flat'].replace('_', ' ')
        key = next((v for (c, p), v in EXPLAINED.items() if c == name and k.startswith(p)), None)
        if 'status' in r:
            (res['explained'] if key else res['failures']).append('flat %s: %s%s' % (r['flat'], r['status'], (' — ' + key) if key else ''))
            continue
        if r['hausdorff_mm'] > TOL_MM:
            (res['explained'] if key else res['failures']).append('flat %s: outline %.3f mm off%s' % (r['flat'], r['hausdorff_mm'],
                                                                                                    (' — ' + key) if key else ''))
    return res, B


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'regression'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    results = []
    r1, _ = case('PL1600', specs.pl1600(), os.path.join(GOLD, 'r2_PL1600'), 'PL1600_parts.json', os.path.join(GOLD, 'r2_PL1600', 'flats'),
                 'PL1600', a.out)
    results.append(r1)
    r2, _ = case('PL1800', specs.pl1800(), os.path.join(GOLD, 'r3_PL1800_S70'), 'PL1800_S70_parts.json',
                 os.path.join(GOLD, 'r2_PL1800_S70', 'flats'), 'PL1800_S70', a.out)
    results.append(r2)
    bad = 0
    for r in results:
        print('== %s  (status %s, mass %.1f kg, %.1f s)' % (r['case'], r['summary']['status'], r['summary']['mass_kg'], r['summary']['seconds']))
        print('  bodies:')
        CP.print_rows(r['parts'], TOL_PCT, TOL_MM)
        print('  flats (Hausdorff to golden outline):')
        for f in r['flats']:
            if 'status' in f:
                print('    %-34s %s' % (f['flat'], f['status']))
            else:
                print('    %-34s %7.3f mm  area %+8.4f %%  B x H %s vs %s  holes %s' % (f['flat'], f['hausdorff_mm'], f['area_pct'], f['ext_new'],
                                                                               f['ext_gold'], f['holes']))
        for e in r['explained']:
            print('  EXPLAINED  ' + e)
        for e in r['failures']:
            print('  FAIL       ' + e)
        bad += len(r['failures'])
    with open(os.path.join(a.out, 'regression.json'), 'w', encoding='utf-8') as fh:
        json.dump(results, fh, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    print('REGRESSION: %s (%d unexplained)' % ('OK' if not bad else 'FAIL', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
