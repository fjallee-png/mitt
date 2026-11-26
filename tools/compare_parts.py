#!/usr/bin/env python3
"""Compare the assembly bodies of a build with a golden Fusion package (parts.json + STEP bodies).

For every part: volume and centroid difference against the golden parts.json; where the golden package carries the
STEP body, also the symmetric-difference volume. Used for the r2/r3 regression (tolerance +-0.5 mm / +-0.5 %).
"""
import json
import math
import os

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.OCP.collections import List_TopoDS_Shape

from bucketgen.geom.occ_util import read_step, solids
from bucketgen.geom.cad import volume, centroid, cut


def fuzzy_cut(a, b, fuzz=1e-3):
    """Boolean cut with a fuzzy tolerance: identical bodies (all faces coincident) otherwise come back uncut."""
    op = BRepAlgoAPI_Cut()
    la, lb = List_TopoDS_Shape(), List_TopoDS_Shape()
    la.Append(a)
    lb.Append(b)
    op.SetArguments(la)
    op.SetTools(lb)
    op.SetFuzzyValue(fuzz)
    op.Build()
    return op.Shape()


def compare(parts, golden_dir, golden_json):
    """parts: name -> final-frame solid. Returns a list of row dicts."""
    G = json.load(open(os.path.join(golden_dir, golden_json), encoding='utf-8'))
    gold = {p['name']: p for p in G['parts']}
    rows = []
    for name in sorted(set(parts) | set(gold)):
        if name not in parts or name not in gold:
            rows.append(dict(name=name, status='missing in ' + ('build' if name not in parts else 'golden')))
            continue
        s, g = parts[name], gold[name]
        v, c = volume(s), centroid(s)
        dv = (v - g['_check_volume']) / g['_check_volume'] * 100
        dc = math.dist(c, g['_check_centroid'])
        row = dict(name=name, vol=v, vol_gold=g['_check_volume'], dvol_pct=dv, dcen_mm=dc)
        if g.get('kind') == 'step' and os.path.exists(os.path.join(golden_dir, g['file'])):
            gs = solids(read_step(os.path.join(golden_dir, g['file'])))
            gsh = gs[0] if len(gs) == 1 else None
            if gsh is not None:
                row['symdiff_mm3'] = volume(fuzzy_cut(s, gsh)) + volume(fuzzy_cut(gsh, s))
        rows.append(row)
    return rows


def print_rows(rows, tol_pct=0.5, tol_mm=0.5):
    bad = 0
    for r in rows:
        if 'status' in r:
            print('  %-24s %s' % (r['name'], r['status']))
            bad += 1
            continue
        ok = abs(r['dvol_pct']) <= tol_pct and r['dcen_mm'] <= tol_mm
        bad += not ok
        sd = ('  symdiff %10.1f mm3' % r['symdiff_mm3']) if 'symdiff_mm3' in r else ''
        print('  %-24s vol %+8.4f %%  centroid %7.3f mm%s  %s' % (r['name'], r['dvol_pct'], r['dcen_mm'], sd, 'ok' if ok else 'OUT'))
    return bad
