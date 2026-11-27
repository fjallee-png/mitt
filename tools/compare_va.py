"""Compare a VA build's flats with the shop's VA900 stor files (tests/goldens/va900_stor).

    python tools/compare_va.py [OUT_DIR]          # OUT_DIR of a VA900_stor build; builds one in out/compare_va if missing

Each flat is aligned on the shop outline (centroids, then the best rotation and mirror) and the largest deviation
(Hausdorff distance between the outlines) and the area difference are reported. Holes (CIRCLE) are carried through the
same alignment and matched to the shop file's holes: centre offset and diameter. Known, intended differences are listed
in EXPLAINED / EXPLAINED_HOLES; anything else above TOL_MM / TOL_HOLE_MM fails.
"""
import glob
import math
import os
import sys

import ezdxf
import numpy as np
from ezdxf import path as ezpath
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, snap, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
GOLD = os.path.join(ROOT, 'tests', 'goldens', 'va900_stor')
TOL_MM = 1.0
TOL_HOLE_MM = 0.05

REF = {'03_Sida': 'va900_stor_sida.dxf', '12_Sidoskar': 'va900_sidoskar.dxf', '06_Sidoslit': 'va900_sidoslit.dxf',
       '01_Svep': 'va900_stor_svep_ny.dxf', '02_Tak': 'va900_tak_bockat.dxf', '08_S70_ora': 's70_VA-planer_stor_bockat_tak.dxf',
       'VM_Valsmall': 'valsmall_va900_ny.dxf'}
EXPLAINED = {
    '12_Sidoskar': 'the shared edge with the side is the side\'s own curve (shop file: R~367 corner against the side\'s R~345, '
                   'up to 5 mm overlap)',
    '01_Svep': 'developed exactly from the tilted sides: the shop flat keeps the back straight parallel (820.75), draws '
               'the roll zone as two arcs and starts its notches 5.5 mm before the floor tangent; the top is trimmed to the '
               'roof underside (PL rule)',
    '02_Tak': 'flush with the sides\' outer planes and notched round the sidoskär (Filip: probably notched); the shop flat '
              'has its own taper and kink',
}
EXPLAINED_HOLES = {
    '08_S70_ora': 'rear pin hole 0.25 mm further back along the ear: pin centres 600.25, the Open-S nominal (Filip round 8); '
                  'the shop file has 600.00',
}


def outline_dxf(fn, layers=None, tol=0.05):
    msp = ezdxf.readfile(fn).modelspace()
    ls = []
    for e in msp:
        if e.dxftype() not in ('LINE', 'ARC', 'LWPOLYLINE', 'CIRCLE') or (layers and e.dxf.layer not in layers):
            continue
        if e.dxftype() == 'CIRCLE':
            continue
        try:
            pts = [(v.x, v.y) for v in ezpath.make_path(e).flattening(tol)]
        except Exception:
            continue
        if len(pts) > 1:
            ls.append(LineString(pts))
    u = unary_union(ls)
    ps = list(polygonize(u))
    if not ps:
        u = unary_union([snap(l, u, 0.05) for l in ls])
        ps = list(polygonize(u))
    return max(ps, key=lambda p: p.area)


def circles_dxf(fn, layers=None):
    msp = ezdxf.readfile(fn).modelspace()
    return [(e.dxf.center.x, e.dxf.center.y, 2 * e.dxf.radius) for e in msp
            if e.dxftype() == 'CIRCLE' and (not layers or e.dxf.layer in layers)]


def _fit_affine(A, Ar):
    """The rigid motion (with any mirror) that took polygon A to Ar: least squares over their corresponding vertices."""
    P, Q = np.array(A.exterior.coords), np.array(Ar.exterior.coords)
    X = np.hstack([P, np.ones((len(P), 1))])
    M, *_ = np.linalg.lstsq(X, Q, rcond=None)
    return lambda pts: np.hstack([np.asarray(pts, float).reshape(-1, 2), np.ones((len(pts), 1))]) @ M


def compare_holes(fn_build, fn_ref, A, Ar):
    """Shop holes vs build holes after the outline alignment: (max centre offset, max diameter difference, note)."""
    hb, hr = circles_dxf(fn_build, layers={'CUT'}), circles_dxf(fn_ref)
    if not hb and not hr:
        return None
    if len(hb) != len(hr):
        return dict(n_build=len(hb), n_ref=len(hr), centre_mm=float('inf'), dia_mm=float('inf'))
    T = _fit_affine(A, Ar)
    cb = T([h[:2] for h in hb])
    used, d_c, d_d = set(), 0.0, 0.0
    for x, y, d in hr:
        j = min((k for k in range(len(cb)) if k not in used), key=lambda k: math.hypot(*(cb[k] - (x, y))))
        used.add(j)
        d_c = max(d_c, math.hypot(*(cb[j] - (x, y))))
        d_d = max(d_d, abs(hb[j][2] - d))
    return dict(n_build=len(hb), n_ref=len(hr), centre_mm=round(d_c, 3), dia_mm=round(d_d, 3))


def _best_fit(A, B):
    """Rotate/mirror/translate A onto B: centroids, PCA angle, then a fine search. Returns (A', hausdorff)."""
    def pca(P):
        X = np.array(P.exterior.coords) - np.array(P.centroid.coords[0])
        w, v = np.linalg.eigh(X.T @ X)
        return math.degrees(math.atan2(v[1, -1], v[0, -1]))
    best = None
    for mir in (False, True):
        A0 = affinity.scale(A, -1, 1, origin='centroid') if mir else A
        base = pca(B) - pca(A0)
        cands = [base + flip + da for flip in (0, 180) for da in np.arange(-3, 3.01, 0.25)] + list(np.arange(0, 360, 2.0))
        for ang in cands:                                     # near the principal axes, plus a full turn (near-square parts)
            Ar = affinity.rotate(A0, ang, origin='centroid')
            Ar = affinity.translate(Ar, B.centroid.x - Ar.centroid.x, B.centroid.y - Ar.centroid.y)
            h = Ar.hausdorff_distance(B)
            if best is None or h < best[1]:
                best = (Ar, h, mir, ang)
    Ar, h, mir, ang = best
    A0 = affinity.scale(A, -1, 1, origin='centroid') if mir else A
    for step in (0.05, 0.01, 0.002):                          # refine rotation and translation
        improved = True
        while improved:
            improved = False
            for dang, dx, dy in ((step, 0, 0), (-step, 0, 0), (0, step * 10, 0), (0, -step * 10, 0), (0, 0, step * 10), (0, 0, -step * 10)):
                Ar2 = affinity.rotate(A0, ang + dang, origin='centroid')
                Ar2 = affinity.translate(Ar2, B.centroid.x - Ar2.centroid.x + dx, B.centroid.y - Ar2.centroid.y + dy)
                h2 = Ar2.hausdorff_distance(B)
                if h2 < h - 1e-6:
                    Ar, h, ang = Ar2, h2, ang + dang
                    B = affinity.translate(B, 0, 0)
                    improved = True
    return Ar, h


def compare(out_dir):
    flats = glob.glob(os.path.join(out_dir, 'flats', '*.dxf')) + glob.glob(os.path.join(out_dir, 'flats', 'verktyg', '*.dxf'))
    rows, fails = [], []
    for key, ref in REF.items():
        fn = [f for f in flats if f'_{key}_' in os.path.basename(f)]
        if not fn:
            fails.append(f'{key}: no flat in the build')
            continue
        A = outline_dxf(fn[0], layers={'CUT'})
        B = outline_dxf(os.path.join(GOLD, ref))
        Ar, h = _best_fit(A, B)
        da = (A.area - B.area) / B.area * 100
        ok = h <= TOL_MM
        holes = compare_holes(fn[0], os.path.join(GOLD, ref), A, Ar)
        hole_ok = holes is None or (holes['centre_mm'] <= TOL_HOLE_MM and holes['dia_mm'] <= TOL_HOLE_MM)
        rows.append(dict(part=key, hausdorff_mm=round(h, 3), area_pct=round(da, 3), ok=ok, explained=EXPLAINED.get(key, ''),
                         holes=holes, holes_ok=hole_ok, holes_explained=EXPLAINED_HOLES.get(key, '')))
        if not ok and key not in EXPLAINED:
            fails.append(f'{key}: {h:.2f} mm off the shop file')
        if not hole_ok and key not in EXPLAINED_HOLES:
            fails.append(f'{key}: holes off the shop file ({holes})')
    return rows, fails


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out', 'compare_va')
    if not glob.glob(os.path.join(out, 'flats', '*.dxf')):
        from bucketgen import registry, pipeline
        fam, spec = registry.resolve(preset='VA900_stor')
        pipeline.run(spec, out, do_checks=False)
    rows, fails = compare(out)
    for r in rows:
        print('  %-12s %8.3f mm  area %+7.3f %%  %s' % (r['part'], r['hausdorff_mm'], r['area_pct'],
                                                     'OK' if r['ok'] else ('EXPLAINED  ' + r['explained'] if r['explained'] else 'FAIL')))
        hl = r['holes']
        if hl:
            print('  %-12s holes %d/%d  centre %.3f mm  dia %.3f mm  %s'
                  % ('', hl['n_build'], hl['n_ref'], hl['centre_mm'], hl['dia_mm'],
                     'OK' if r['holes_ok'] else ('EXPLAINED  ' + r['holes_explained'] if r['holes_explained'] else 'FAIL')))
    print('VA COMPARISON: %s' % ('OK (0 unexplained)' if not fails else 'FAIL ' + '; '.join(fails)))
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
