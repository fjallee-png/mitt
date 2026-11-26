"""Inventory archive DXFs before fitting a new family: texts, dimensions, holes, outlines, and a picture.

    python tools/dxf_inventory.py FILE.dxf [FILE2.dxf ...] [--png grid.png] [--entities]

Per file it prints the DXF version, entity counts per layer, every TEXT/MTEXT, every DIMENSION
(measured value), circles (diameter), and the connected outlines (chains) with extents, length and
whether they close. --entities also lists every line (length, angle), arc (centre, R, sweep) and
polyline vertex with bulge arcs. --png draws all files into one grid with their overall sizes.

Run it on downloaded files with `python -I`, from outside the download folder (untrusted input).
"""
import argparse
import collections
import math
import os

import ezdxf
from ezdxf import bbox
from ezdxf import path as ezpath

GEOM = ('LINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'LWPOLYLINE', 'POLYLINE', 'SPLINE')


def _pts(e, tol=0.05):
    try:
        return [(v.x, v.y) for v in ezpath.make_path(e).flattening(tol)]
    except Exception:
        return []


def texts_and_dims(msp):
    for e in msp.query('TEXT MTEXT'):
        t = e.plain_text() if e.dxftype() == 'MTEXT' else e.dxf.text
        p = e.dxf.insert
        print('  TEXT  %-14s (%9.1f %9.1f) %r' % (e.dxf.layer, p.x, p.y, t.replace('\n', ' | ')[:90]))
    for e in msp.query('DIMENSION'):
        try:
            m = e.get_measurement()
        except Exception:
            continue
        if isinstance(m, float):
            m = '%.2f deg' % math.degrees(m) if e.dimtype in (2, 5) else '%.2f' % m
        p = e.dxf.get('text_midpoint', e.dxf.get('defpoint'))
        print('  DIM   type %d  %-12s at (%9.1f %9.1f)' % (e.dimtype, m, p.x, p.y))
    for e in msp.query('CIRCLE'):
        c = e.dxf.center
        print('  HOLE  %-14s centre (%9.2f %9.2f) D %.3f' % (e.dxf.layer, c.x, c.y, 2 * e.dxf.radius))


def chains(msp, min_len=30.0, tol=0.05):
    """Connected curves by shared end points; closed when every end point is shared."""
    segs = [(e.dxf.layer, p) for e in msp if e.dxftype() in GEOM and e.dxftype() != 'CIRCLE' for p in [_pts(e)] if len(p) > 1]
    key = lambda q: (round(q[0] / tol), round(q[1] / tol))
    adj = collections.defaultdict(list)
    for i, (_, p) in enumerate(segs):
        adj[key(p[0])].append(i)
        adj[key(p[-1])].append(i)
    seen, rows = set(), []
    for i in range(len(segs)):
        if i in seen:
            continue
        stack, comp = [i], []
        while stack:
            j = stack.pop()
            if j in seen:
                continue
            seen.add(j)
            comp.append(j)
            for q in (segs[j][1][0], segs[j][1][-1]):
                stack += [k for k in adj[key(q)] if k not in seen]
        P = [q for j in comp for q in segs[j][1]]
        xs, ys = [q[0] for q in P], [q[1] for q in P]
        L = sum(math.dist(a, b) for j in comp for a, b in zip(segs[j][1], segs[j][1][1:]))
        ends = collections.Counter(key(q) for j in comp for q in (segs[j][1][0], segs[j][1][-1]))
        closed = all(v % 2 == 0 for v in ends.values())
        layers = dict(collections.Counter(segs[j][0] for j in comp))
        if L >= min_len:
            rows.append((min(xs), min(ys), max(xs), max(ys), len(comp), L, closed, layers))
    rows.sort(key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
    for r in rows:
        print('  CHAIN (%9.1f %9.1f)-(%9.1f %9.1f)  %7.1f x %7.1f  n %3d  L %8.1f  %s %s'
              % (r[0], r[1], r[2], r[3], r[2] - r[0], r[3] - r[1], r[4], r[5], 'closed' if r[6] else 'OPEN', r[7]))


def entities(msp):
    for e in msp:
        t = e.dxftype()
        if t == 'LINE':
            s, en = e.dxf.start, e.dxf.end
            print('  L  (%9.2f %9.2f)->(%9.2f %9.2f) len %8.2f ang %8.3f [%s]'
                  % (s.x, s.y, en.x, en.y, math.dist(s, en), math.degrees(math.atan2(en.y - s.y, en.x - s.x)), e.dxf.layer))
        elif t == 'ARC':
            c, sp, ep = e.dxf.center, e.start_point, e.end_point
            print('  A  c (%9.2f %9.2f) R %8.2f sweep %7.2f (%9.2f %9.2f)->(%9.2f %9.2f) [%s]'
                  % (c.x, c.y, e.dxf.radius, (e.dxf.end_angle - e.dxf.start_angle) % 360, sp.x, sp.y, ep.x, ep.y, e.dxf.layer))
        elif t == 'ELLIPSE':
            c, M = e.dxf.center, e.dxf.major_axis
            print('  E  c (%9.2f %9.2f) a %.2f ratio %.5f major axis %.2f deg [%s]'
                  % (c.x, c.y, math.hypot(M.x, M.y), e.dxf.ratio, math.degrees(math.atan2(M.y, M.x)), e.dxf.layer))
        elif t == 'LWPOLYLINE':
            pts = list(e.get_points('xyb'))
            print('  PL closed=%s n=%d [%s]' % (e.closed, len(pts), e.dxf.layer))
            for i, (x, y, b) in enumerate(pts):
                if i == len(pts) - 1 and not e.closed:
                    print('     (%9.2f %9.2f)' % (x, y))
                    break
                nx, ny, _ = pts[(i + 1) % len(pts)]
                ch = math.dist((x, y), (nx, ny))
                arc = ''
                if b:
                    th = 4 * math.atan(b)
                    arc = '  arc %.2f deg R %.2f' % (math.degrees(th), ch / (2 * math.sin(th / 2)))
                print('     (%9.2f %9.2f) chord %8.2f%s' % (x, y, ch, arc))


def grid_png(files, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cols = min(3, len(files))
    rows = math.ceil(len(files) / cols)
    fig, axs = plt.subplots(rows, cols, figsize=(6 * cols, 4.6 * rows), dpi=90, squeeze=False)
    for ax in axs.flat:
        ax.axis('off')
    for ax, fn in zip(axs.flat, files):
        msp = ezdxf.readfile(fn).modelspace()
        for e in msp:
            if e.dxftype() in GEOM:
                p = _pts(e, 0.2)
                if len(p) > 1:
                    xs, ys = zip(*p)
                    ax.plot(xs, ys, lw=0.8, color='k')
        ext = bbox.extents(msp)
        ax.set_aspect('equal')
        ax.set_title('%s\n%.1f x %.1f' % (os.path.basename(fn), ext.size.x, ext.size.y), fontsize=9)
    fig.tight_layout()
    fig.savefig(out, facecolor='white')
    print('wrote', out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--png')
    ap.add_argument('--entities', action='store_true')
    a = ap.parse_args()
    for fn in a.files:
        doc = ezdxf.readfile(fn)
        msp = doc.modelspace()
        print('=' * 100)
        print('%s | %s | $INSUNITS %s | %d blocks' % (os.path.basename(fn), doc.dxfversion, doc.header.get('$INSUNITS'), len(doc.blocks)))
        cnt = collections.Counter((e.dxf.layer, e.dxftype()) for e in msp)
        per = collections.defaultdict(dict)
        for (lay, t), n in cnt.items():
            per[lay][t] = n
        for lay in sorted(per):
            print('  layer %-16s %s' % (lay, dict(sorted(per[lay].items()))))
        texts_and_dims(msp)
        chains(msp)
        if a.entities:
            entities(msp)
    if a.png:
        grid_png(a.files, a.png)


if __name__ == '__main__':
    main()
