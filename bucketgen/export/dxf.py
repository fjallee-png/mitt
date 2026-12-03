"""Cut-ready DXF flats: R2010, mm ($INSUNITS 4), one part per file, net shape (OmniWin applies kerf).

Layers: CUT (closed LWPOLYLINE, holes as CIRCLE), BEND (bend lines + angle text), TEXT (label below the part).
Quantity, thickness and material in the file name; mirrored pairs drawn once (right side)."""
import os

import ezdxf
import numpy as np

TR = str.maketrans({'å': 'a', 'ä': 'a', 'ö': 'o', 'Å': 'A', 'Ä': 'A', 'Ö': 'O', ' ': '_', '+': '-'})


def _fmt(x):
    return ('%g' % x) if float(x).is_integer() else ('%.1f' % x)


def file_name(tag, flat):
    from ..textsafe import ascii_name
    nm = ascii_name(f'{flat.det} {flat.title}')
    mat = ascii_name(flat.material.replace(' ', '').replace('.', '')).replace('-', '+')   # 'S355J2+N' stays
    return f'{flat.subdir}{ascii_name(tag)}_{nm}_t{_fmt(flat.thickness)}_{mat}_x{flat.qty}.dxf'


def _dedupe(q, tol=0.01):
    """Consecutive points closer than tol dropped, and a closing point equal to the first: CAM imports (OmniWin,
    Intelli-MAX) turn them into zero-length moves (found by checks/cutfiles.py on 12 of 645 sweep files)."""
    keep = [q[0]]
    for p in q[1:]:
        if np.linalg.norm(p - keep[-1]) >= tol:
            keep.append(p)
    while len(keep) > 3 and np.linalg.norm(keep[-1] - keep[0]) < tol:
        keep.pop()
    return np.array(keep)


def write_dxf(fname, loops, bends=(), circles=(), label=()):
    allp = np.vstack([np.asarray(l) for l in loops] +
                     ([np.array([[c_[0] - c_[2], c_[1] - c_[2]], [c_[0] + c_[2], c_[1] + c_[2]]]) for c_ in circles] if circles else []))
    off = allp.min(0)
    doc = ezdxf.new('R2010', setup=True)
    doc.units = ezdxf.units.MM
    doc.header['$INSUNITS'] = 4
    doc.layers.add('CUT', color=7)
    doc.layers.add('BEND', color=1, linetype='DASHED')
    doc.layers.add('TEXT', color=3)
    msp = doc.modelspace()
    for l in loops:
        q = _dedupe(np.asarray(l, float) - off)
        msp.add_lwpolyline([tuple(map(float, v)) for v in q], close=True, dxfattribs={'layer': 'CUT'})
    for c_ in circles:
        msp.add_circle((float(c_[0] - off[0]), float(c_[1] - off[1])), float(c_[2]), dxfattribs={'layer': 'CUT'})
    for (a_, b_, note) in bends:
        msp.add_line(tuple(map(float, np.asarray(a_) - off)), tuple(map(float, np.asarray(b_) - off)), dxfattribs={'layer': 'BEND'})
        if note:
            m_ = (np.asarray(a_) + np.asarray(b_)) / 2 - off
            msp.add_text(note, height=12, dxfattribs={'layer': 'BEND'}).set_placement((float(m_[0]), float(m_[1]) + 6))
    y = -30.0
    for s in label:
        msp.add_text(s, height=18, dxfattribs={'layer': 'TEXT'}).set_placement((0.0, y))
        y -= 26
    doc.saveas(fname)
    ext = allp.max(0) - off
    return [round(float(ext[0]), 1), round(float(ext[1]), 1)]


def write_flats(build, out_dir):
    """Writes every FlatDef; fills flat.ext and flat.file. Returns the list of written paths."""
    paths = []
    for f in build.flats:
        fn = os.path.join(out_dir, file_name(build.tag, f))
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        f.ext = write_dxf(fn, f.loops, f.bends, f.circles, f.label)
        f.file = os.path.relpath(fn, out_dir)
        paths.append(fn)
    return paths
