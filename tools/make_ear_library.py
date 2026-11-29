"""Ear plates per S class from the shop's drawings (bucketgen/library/ears/src, from HR › grindar) -> library/ears/<S>.json.

    python -I tools/make_ear_library.py             # S30-S70 from the shop drawings
    python -I tools/make_ear_library.py --drafted   # S80, S90 drafted from the S-standard (Filip round 26)

Each drawing holds one plate (S30, S70) or a plate and its mirror (S40-S60). The upright plate is the one whose holes
are nearer its top. Its outline is rotated so the pin line is level and stored in the engine's ear frame: u along the ear
from the front pin towards the rear pin, v downward from the pin line. The base is the lowest straight edge; seat_v is
its depth below the pins and u_front its front end. A plate without a hook leg is turned so its long slope runs down
towards the back (Filip 2026-11-27: it spreads the load over the unsupported roof); otherwise the drawing's left hole
is the front pin.
"""
import json
import math
import os
import sys

import ezdxf
import numpy as np
from ezdxf import path as ezpath
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, snap, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'bucketgen', 'library', 'ears', 'src')
OUT = os.path.join(ROOT, 'bucketgen', 'library', 'ears')
FILES = {'S30': 's30 standerd.dxf', 'S40': 'S40 grind.dxf', 'S45': 's45 grind.dxf', 'S50': 's50 grind.dxf',
         'S60': 's60 grind pl1600 bockat tak PLASMA.dxf', 'S70': 's70 standardert.dxf'}


def read(fn):
    msp = ezdxf.readfile(fn).modelspace()
    lines, holes = [], []
    for e in msp:
        t = e.dxftype()
        if t == 'CIRCLE':
            holes.append((e.dxf.center.x, e.dxf.center.y, 2 * e.dxf.radius))
            continue
        if t not in ('LINE', 'ARC', 'LWPOLYLINE', 'POLYLINE', 'SPLINE', 'ELLIPSE'):
            continue
        try:
            pts = [(v.x, v.y) for v in ezpath.make_path(e).flattening(0.05)]
        except Exception:
            continue
        if len(pts) > 1:
            lines.append(LineString(pts))
    polys = [p for p in polygonize(unary_union(lines)) if p.area > 1000]
    u = unary_union(lines)
    for tol in (0.05, 0.2, 0.5, 1.0):                         # drawings with small gaps between the edges
        polys += [p for p in polygonize(unary_union([snap(l, u, tol) for l in lines])) if p.area > 1000]
    return polys, holes


def plate(polys, holes):
    """The upright plate: two holes inside, holes nearer the top than the bottom."""
    best = None
    for P in polys:
        hs = [h for h in holes if P.buffer(1).contains(Point(h[0], h[1]))]
        hs = [h for h in hs if Polygon(np.array(P.exterior.coords)).contains(Point(h[0], h[1]))]
        if len(hs) != 2:
            continue
        y0, y1 = P.bounds[1], P.bounds[3]
        yh = (hs[0][1] + hs[1][1]) / 2
        if yh - y0 > y1 - yh:                                  # holes near the top: upright
            if best is None or P.area > best[0].area:
                best = (P, hs)
    return best


def build(size, fn):
    """The drawing's base stays level (the seat on the roof); the front pin is the origin. A drawing whose pins are not
    level with the base (S30: 1.2 mm over 200) is reported; the engine sets both pins level at the class c/c."""
    polys, holes = read(fn)
    P, hs = plate(polys, holes)
    hs = sorted(hs, key=lambda h: h[0])                        # front (left) first
    f, r = np.array(hs[0][:2]), np.array(hs[1][:2])
    pts = np.array(P.exterior.coords)
    uv = np.c_[pts[:, 0] - f[0], f[1] - pts[:, 1]]             # u back, v downward from the front pin
    # seat: the longest level edge below the pins
    edges = [(uv[i], uv[i + 1]) for i in range(len(uv) - 1)]
    level = [(a, b) for a, b in edges if abs(a[1] - b[1]) < 0.02 and a[1] > 5 and abs(b[0] - a[0]) > 30]
    a, b = max(level, key=lambda e: abs(e[1][0] - e[0][0]))
    seat_v = float((a[1] + b[1]) / 2)
    u_front, u_back = float(min(a[0], b[0])), float(max(a[0], b[0]))
    hook = float(max(0.0, uv[uv[:, 0] < u_front + 1e-6][:, 1].max() - seat_v)) if (uv[:, 0] < u_front - 1).any() else 0.0
    cc = float(np.linalg.norm(r - f))
    flipped = False
    if hook == 0.0 and -uv[:, 0].min() > (uv[:, 0].max() - cc) + 5.0:     # the plate reaches further past its left hole
        # Filip 2026-11-27: the long slope goes down towards the back, spreading the load over the unsupported roof; the
        # drawing has it at its left (front) hole, so the plate turns end for end: the right hole becomes the front pin
        uv = np.c_[cc - uv[:, 0], uv[:, 1]][::-1]
        u_front, u_back = cc - u_back, cc - u_front
        f, r = r, f
        flipped = True
    out = uv[:-1]
    return dict(size=size, source='HR/grindar/' + os.path.basename(fn), outline=[[round(float(x), 4), round(float(y), 4)] for x, y in out],
                hole_d=round(float(hs[0][2]), 3), cc_drawn=round(cc, 4), pin_skew=round(float(f[1] - r[1]), 3),
                seat_v=round(seat_v, 4), u_front=round(u_front, 4), u_back=round(u_back, 4), hook_depth=round(hook, 3),
                length=round(float(out[:, 0].max() - out[:, 0].min()), 3), height=round(float(out[:, 1].max() - out[:, 1].min()), 3),
                turned_end_for_end=flipped,
                frame='u from the front pin towards the rear pin, v downward from the pin line; seat (on the roof) at v = seat_v, '
                      'its front end at u_front; hook_depth > 0: a leg reaching below the seat in front of it')


# Classes without a shop drawing (Filip round 25: the 2000 l is for a 60 t machine, S90 by the load table): the plate is
# drafted from the S-standard 2011 row with the rules read off 's70 standardert' (redrafting S70 reproduces it, see
# tests): a boss of radius M2 - 5 round each pin (less if the plate would exceed K_max: S70's plate is exactly K_max), the seat F_min + 5 below the pin line, vertical ends, and a waist at the
# pin line over the middle third of the c/c, joined to the bosses by tangent lines. Filip round 26: the shop has never
# made S80/S90 plates; use the standard, and the non-critical contours (outside the pins, seat and boss radii) may be changed.
DRAFTED = ('S80', 'S90')


def draft(size, cc=None, step_deg=3.0):
    std = json.load(open(os.path.join(ROOT, 'bucketgen', 'library', 'couplers.json'), encoding='utf-8'))['sizes'][size]
    cc = float(cc if cc is not None else std['L3'])
    R = min(float(std['M2']) - 5.0, math.floor((float(std['K_max']) - cc)) / 2.0)   # within the standard's plate length
    seat = float(std['F_min']) + 5.0
    d = cc / 3.0
    th = math.degrees(math.acos(R / d))                        # tangent point from the waist end, from the pin line
    n = lambda a, b: max(2, int(math.ceil(abs(b - a) / step_deg)) + 1)
    front = [(R * math.cos(math.radians(a)), -R * math.sin(math.radians(a))) for a in np.linspace(180.0, th, n(180.0, th))]
    rear = [(cc - R * math.cos(math.radians(a)), -R * math.sin(math.radians(a))) for a in np.linspace(th, 180.0, n(th, 180.0))]
    out = [(cc + R, seat), (-R, seat)] + front + [(d, 0.0), (2 * d, 0.0)] + rear
    out = np.array(out)
    return dict(size=size, source='Drafted from the S-standard 2011 %s row (M1 %g, M2 %g, F_min %g, L3 %g, K_max %g) '
                                  'with the shape rules of HR/grindar/s70 standardert (Filip round 26: use the standard)' % (size, std['M1'], std['M2'], std['F_min'],
                                                                                         std['L3'], std['K_max']),
                drafted=True, outline=[[round(float(x), 4), round(float(y), 4)] for x, y in out],
                hole_d=float(std['M1']) + 0.5, cc_drawn=round(cc, 4), pin_skew=0.0, seat_v=seat, u_front=-R, u_back=cc + R,
                hook_depth=0.0, length=round(cc + 2 * R, 3), height=round(R + seat, 3), turned_end_for_end=False,
                frame='u from the front pin towards the rear pin, v downward from the pin line; seat (on the roof) at v = seat_v, '
                      'its front end at u_front; hook_depth > 0: a leg reaching below the seat in front of it')


def main():
    for size, name in FILES.items():
        fn = os.path.join(SRC, size + '.dxf')
        d = build(size, fn)
        d['source'] = 'HR/grindar/' + name
        with open(os.path.join(OUT, size + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(d, fh, indent=1)
        print('%-4s c/c %8.3f  hole %5.1f  seat %7.2f below the pins  seat u %7.2f..%7.2f  hook %6.1f  %6.1f x %5.1f  pin skew %.2f'
              % (size, d['cc_drawn'], d['hole_d'], d['seat_v'], d['u_front'], d['u_back'], d['hook_depth'], d['length'], d['height'], d['pin_skew']))


def main_drafted():
    for size in DRAFTED:
        d = draft(size)
        with open(os.path.join(OUT, size + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(d, fh, indent=1)
        print('%-4s drafted: c/c %.2f  hole %.1f  seat %.1f below the pins  %.1f x %.1f' % (size, d['cc_drawn'], d['hole_d'],
              d['seat_v'], d['length'], d['height']))


if __name__ == '__main__':
    sys.exit(main_drafted() if '--drafted' in sys.argv else main())
