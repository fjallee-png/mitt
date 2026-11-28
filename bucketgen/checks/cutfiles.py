"""Cut-file hygiene: the DXF flats as OmniWin / Intelli-MAX will import them (filler item 3, 2026-11-28).

Reads every written DXF back (what the shop gets, not the engine's polygons) and checks what makes CAM import fail or
cut wrong. It assigns no cutting process (Filip round 1: routing is done in OmniWin) and judges no geometry rule.
  - the file: ezdxf audit clean, units mm ($INSUNITS 4), drawing at the origin (no negative coordinates)
  - CUT layer: only closed LWPOLYLINEs and CIRCLEs; no text; no zero-length or sub-0.01 mm segments; no repeated points
  - contours: each polygon valid (no self-intersection); one outer contour; every inner loop and hole inside it;
    no two contours touching or overlapping (a web under 0.5 mm cannot be cut and is almost always a modelling error)
  - duplicates: no contour or hole drawn twice
Reported per file: contour and hole counts, the narrowest web between contours (mm) and the cut length (mm), which is a
geometry figure (round 1: quotes use geometry; cutting time comes from OmniWin).
"""
import glob
import os

import ezdxf
import numpy as np
from shapely.geometry import Point, Polygon

MIN_SEG_MM = 0.01
MIN_WEB_MM = 0.5


def _file(fn):
    issues, info = [], {}
    try:
        doc = ezdxf.readfile(fn)
    except Exception as e:                                  # unreadable: nothing else can be checked
        return ['cannot be read: %s' % e], info
    aud = doc.audit()
    if aud.has_errors:
        issues.append('ezdxf audit: %d error(s)' % len(aud.errors))
    if doc.header.get('$INSUNITS', 0) != 4:
        issues.append('$INSUNITS %s, not 4 (mm)' % doc.header.get('$INSUNITS'))
    msp = doc.modelspace()
    polys, holes, cut_len = [], [], 0.0
    for e in msp:
        lay, typ = e.dxf.layer, e.dxftype()
        if lay != 'CUT':
            continue
        if typ == 'LWPOLYLINE':
            P = np.array([(p[0], p[1]) for p in e.get_points()])
            if not e.closed:
                issues.append('open polyline on CUT (%d points)' % len(P))
            if len(P) < 3:
                issues.append('degenerate polyline on CUT (%d points)' % len(P))
                continue
            seg = np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1)
            if (seg < MIN_SEG_MM).any():
                issues.append('%d segment(s) shorter than %.2f mm (repeated points)' % (int((seg < MIN_SEG_MM).sum()), MIN_SEG_MM))
            cut_len += float(seg.sum())
            g = Polygon(P)
            if not g.is_valid:
                issues.append('self-intersecting contour (%d points)' % len(P))
                g = g.buffer(0)
            polys.append(g)
        elif typ == 'CIRCLE':
            c, r = e.dxf.center, float(e.dxf.radius)
            if r <= 0:
                issues.append('circle with radius %g' % r)
                continue
            holes.append((float(c.x), float(c.y), r))
            cut_len += 2 * np.pi * r
        elif typ in ('TEXT', 'MTEXT'):
            issues.append('text on the CUT layer')
        else:
            issues.append('%s on the CUT layer (only closed polylines and circles are cut)' % typ)
    xs = [v for g in polys for v in g.exterior.coords]
    ext_min = np.min(np.array(xs), 0) if xs else np.zeros(2)
    if holes:
        hmin = np.min(np.array([(x - r, y - r) for x, y, r in holes]), 0)
        ext_min = np.minimum(ext_min, hmin)
    if (ext_min < -0.01).any():
        issues.append('drawing reaches negative coordinates (%.2f, %.2f)' % tuple(ext_min))
    if not polys:
        issues.append('no contour on CUT')
        return issues, info
    polys.sort(key=lambda g: -g.area)
    outer, inner = polys[0], polys[1:]
    shapes = [('loop', g) for g in inner] + [('hole', Point(x, y).buffer(r, 64)) for x, y, r in holes]
    web = float('inf')
    for k, (kind, g) in enumerate(shapes):
        if not outer.contains(g):
            issues.append('%s %d not inside the outer contour' % (kind, k + 1))
        web = min(web, outer.exterior.distance(g))
        for kind2, g2 in shapes[k + 1:]:
            if g.equals_exact(g2, 1e-3) or (abs(g.area - g2.area) < 1e-3 and g.centroid.distance(g2.centroid) < 1e-3):
                issues.append('%s drawn twice' % kind)
                continue
            web = min(web, g.distance(g2))
    if shapes and web < MIN_WEB_MM:
        issues.append('contours %.2f mm apart (< %.1f): touching or overlapping' % (web, MIN_WEB_MM))
    info = dict(contours=len(polys), holes=len(holes), min_web_mm=(round(web, 1) if shapes else None),
                cut_length_mm=round(cut_len, 0))
    return issues, info


def cutfiles(flats_dir):
    """Every DXF under flats_dir. FAIL on any issue: a bad file stops at the CAM import or cuts the wrong part."""
    rows, bad = [], 0
    for fn in sorted(glob.glob(os.path.join(flats_dir, '**', '*.dxf'), recursive=True)):
        issues, info = _file(fn)
        rows.append(dict(file=os.path.relpath(fn, flats_dir).replace(os.sep, '/'), issues=issues, **info))
        bad += bool(issues)
    return dict(status='FAIL' if bad else 'OK', files=rows,
                notes=['%s: %s' % (r['file'], '; '.join(r['issues'])) for r in rows if r['issues']][:20])
