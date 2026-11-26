"""Stycklista (CSV, ';', UTF-8 with BOM), quote basis and the build report."""
import csv
import json
import math
import os

import numpy as np
from shapely.geometry import Polygon

from ..model import DENSITY


def _ext_txt(ext):
    return ('%.1f x %.1f' % tuple(ext)) if ext else '—'


def rows(build):
    out = []
    for f in build.flats:
        if f.in_stycklista:
            out.append([f.det, f.title, f.qty, f.material, f.thickness, f.ext, f.volume, f.note])
    out += build.extra_rows
    return sorted(out, key=lambda r: (r[0], r[1]))


def write_stycklista(build, fn):
    with open(fn, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['Det', 'Benämning', 'Antal', 'Material', 't [mm]', 'Utbredning B x H [mm]', 'Vikt/st [kg]', 'Anm.'])
        for det, ben, q_, mat, t_, ext_, vol, anm in rows(build):
            t_txt = ('%g' % t_) if float(t_).is_integer() else ('%.1f' % t_)
            w.writerow([det, ben, q_, mat, t_txt, _ext_txt(ext_), '%.1f' % (vol * DENSITY), anm])


def _min_rect(poly):
    """Minimum-area bounding rectangle (B >= H not enforced): returns (long side, short side)."""
    r = Polygon(poly).minimum_rotated_rectangle
    c = np.array(r.exterior.coords)[:4]
    a, b = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[1])
    return max(a, b), min(a, b)


def quote_basis(build):
    """Geometry figures per flat and per thickness/material: cut length, pierces, net area, rectangular area.
    Cutting time is not estimated: it comes from OmniWin's plan report (plate-cutting-quote workflow)."""
    parts, groups = [], {}
    for f in build.flats:
        if not f.in_stycklista:
            continue
        outer = Polygon(f.loops[0])
        holes_poly = [Polygon(L) for L in f.loops[1:]]
        cut_len = sum(Polygon(L).exterior.length for L in f.loops) + sum(2 * math.pi * c[2] for c in f.circles)
        net = outer.area - sum(h.area for h in holes_poly) - sum(math.pi * c[2] ** 2 for c in f.circles)
        pierces = len(f.loops) + len(f.circles)
        lo, sh = _min_rect(f.loops[0])
        bb = f.ext or [lo, sh]
        rec = dict(det=f.det, title=f.title, qty=f.qty, material=f.material, t=f.thickness, cut_length_mm=round(cut_len, 1),
                   pierces=pierces, net_area_m2=round(net / 1e6, 4), rect_area_m2=round(bb[0] * bb[1] / 1e6, 4),
                   min_rect=[round(lo, 1), round(sh, 1)], mass_kg=round(f.volume * DENSITY, 1))
        parts.append(rec)
        k = (f.material, f.thickness)
        g = groups.setdefault(k, dict(material=f.material, t=f.thickness, pieces=0, cut_length_m=0.0, pierces=0, net_area_m2=0.0,
                                      rect_area_m2=0.0, mass_kg=0.0))
        g['pieces'] += f.qty
        g['cut_length_m'] += f.qty * cut_len / 1000
        g['pierces'] += f.qty * pierces
        g['net_area_m2'] += f.qty * net / 1e6
        g['rect_area_m2'] += f.qty * rec['rect_area_m2']
        g['mass_kg'] += f.qty * rec['mass_kg']
    for g in groups.values():
        for k in ('cut_length_m', 'net_area_m2', 'rect_area_m2', 'mass_kg'):
            g[k] = round(g[k], 3 if 'area' in k else 2)
    return dict(note='Geometry only. Cutting time from OmniWin plan reports; kerf applied by OmniWin.',
                parts=parts, per_thickness=sorted(groups.values(), key=lambda g: (g['t'], g['material'])))


def write_quote(build, fn_json, fn_csv):
    q = quote_basis(build)
    with open(fn_json, 'w', encoding='utf-8') as fh:
        json.dump(q, fh, indent=1, ensure_ascii=False)
    with open(fn_csv, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['Material', 't [mm]', 'Antal st', 'Skärlängd [m]', 'Håltagningar', 'Nettoyta [m²]', 'Rektangelyta [m²]', 'Vikt [kg]'])
        for g in q['per_thickness']:
            w.writerow([g['material'], '%g' % g['t'], g['pieces'], '%.2f' % g['cut_length_m'], g['pierces'], '%.3f' % g['net_area_m2'],
                        '%.3f' % g['rect_area_m2'], '%.1f' % g['mass_kg']])
    return q
