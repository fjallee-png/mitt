"""Rolling aids for a rolled svep: edge notches over the roll zone and a valsmall (check gauge).

Both follow the shop's VA900 stor files (Part Databas, 2026-11-12), which Filip asked to have on every rolled svep:
- notches 4 mm deep x 6 mm long on both edges. The first starts at the roll start, the last ends at the roll end, and the
  ones between are 50.6 mm apart: 5 deg of roll at the neutral radius (Ri 574.8 + t/2 = 579.8 -> 50.60 mm);
- valsmall "va900 ny": a plate arch that sits inside the rolled svep with two straight contact edges, the whole back
  straight and the first 280.7 mm of the floor from the front edge, joined by an outer arc (back top to the floor front)
  and an inner arc (roll end to the end of the floor contact). Sagitta / chord: outer 0.1898, inner 0.1688.
"""
import math

import numpy as np
from shapely.geometry import Polygon

NOTCH = dict(step_deg=5.0, depth=4.0, length=6.0)
VALSMALL = dict(floor_contact=280.7, sag_outer=0.1898, sag_inner=0.1688, arc_step_deg=3.0)


def notch_positions(s_start, s_end, r_neutral, step_deg=NOTCH['step_deg'], length=NOTCH['length']):
    """Start/end of every notch along the flat's length coordinate s (developed on the neutral fibre)."""
    pitch = r_neutral * math.radians(step_deg)
    out = [(s_start, s_start + length)]
    s = s_start + pitch
    while s + length < s_end - length - 0.5 * pitch:
        out.append((s, s + length))
        s += pitch
    out.append((s_end - length, s_end))
    return out, pitch


def cut_notches(poly_pts, halfwidth, positions, depth=NOTCH['depth']):
    """Subtract notches on both edges of a flat symmetric about x = 0 with its length along +y.
    halfwidth(s) is the edge half-width at s. Each notch spans [s0, s1] along the length and is `depth` deep square to the
    local edge, so sloping edges (PL's roll zone) get the same 4 mm as straight ones. Returns the outline (last != first)."""
    P = Polygon(poly_pts)
    for s0, s1 in positions:
        E0, E1 = np.array([halfwidth(s0), s0]), np.array([halfwidth(s1), s1])
        t = (E1 - E0) / np.linalg.norm(E1 - E0)
        n_in = np.array([-t[1], t[0]])                       # towards -x for the right edge (s increases along +y)
        for sgn in (1.0, -1.0):
            m = np.array([sgn, 1.0])
            q = [E0 - 50.0 * n_in, E1 - 50.0 * n_in, E1 + depth * n_in, E0 + depth * n_in]
            P = P.difference(Polygon([p * m for p in q]))
    if P.geom_type != 'Polygon':
        P = max(P.geoms, key=lambda g: g.area)
    return np.array(P.exterior.coords)[:-1]


def _arc(p0, p1, sagitta, bulge_dir, step_deg):
    """Circular arc from p0 to p1 bulging towards bulge_dir (a 2D vector) by the given sagitta."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    c = np.linalg.norm(p1 - p0)
    R = (c * c / 4 + sagitta * sagitta) / (2 * sagitta)
    mid = (p0 + p1) / 2
    n = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / c
    if n @ bulge_dir < 0:
        n = -n
    centre = mid - (R - sagitta) * n
    a0 = math.atan2(*(p0 - centre)[::-1])
    a1 = math.atan2(*(p1 - centre)[::-1])
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    k = max(2, int(abs(math.degrees(da)) / step_deg) + 1)
    return [centre + R * np.array([math.cos(a0 + da * i / k), math.sin(a0 + da * i / k)]) for i in range(k + 1)], R


def valsmall(F0, floor_dir, B0, B1, interior, floor_contact=VALSMALL['floor_contact'], sag_outer=VALSMALL['sag_outer'],
             sag_inner=VALSMALL['sag_inner'], arc_step_deg=VALSMALL['arc_step_deg']):
    """Gauge outline in the svep's section plane.
    F0: floor front point (inner surface); floor_dir: unit vector along the floor towards the roll;
    B0: roll end on the back straight; B1: top end of the back straight; interior: a point inside the bucket.
    Returns (points, info)."""
    F0, B0, B1 = (np.asarray(p, float) for p in (F0, B0, B1))
    F1 = F0 + floor_contact * np.asarray(floor_dir, float)
    mid = (F0 + B1) / 2
    bulge = np.asarray(interior, float) - mid
    outer, R_o = _arc(B1, F0, sag_outer * np.linalg.norm(B1 - F0), bulge, arc_step_deg)
    inner, R_i = _arc(F1, B0, sag_inner * np.linalg.norm(B0 - F1), bulge, arc_step_deg)
    pts = [F0] + inner[:-1] + [B0] + outer[:-1]
    return np.array(pts), dict(floor_contact=floor_contact, back_contact=float(np.linalg.norm(B1 - B0)),
                               R_outer=round(R_o, 2), R_inner=round(R_i, 2))


def valsmall_clear(points, svep_section, tol=0.05):
    """The gauge may only touch the svep: overlap area with the svep section (mm2)."""
    return Polygon(points).intersection(svep_section.buffer(-tol)).area
