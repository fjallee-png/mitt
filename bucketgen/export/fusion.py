"""Fusion 360 package: <TAG>_parts.json + STEP bodies for the bent parts + the builder script (r2 'package v4' format).

Plates: flat outline (cut contour) + placement frame; the builder sketches, extrudes and places them with a Move feature
(component left at the origin). Bent parts: STEP bodies in assembly coordinates. Every part carries its centroid and
volume so the builder can run a placement check at the end."""
import json
import os
import shutil

import numpy as np

from ..geom.cad import centroid, volume
from ..geom.flats import planar_outline, loops2d, simplify
from ..model import DENSITY
from .step import write_body, colour
from .dxf import TR

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(os.path.dirname(HERE), 'fusion_builder', 'PL_bucket_builder')


def write_package(build, fusion_dir):
    os.makedirs(fusion_dir, exist_ok=True)
    for f_ in os.listdir(fusion_dir):
        if f_.endswith('.step'):
            os.remove(os.path.join(fusion_dir, f_))
    from ..textsafe import ascii_name
    tag = build.tag
    params = {k: round(float(v), 3) for k, v in build.meta.items()}
    pack = {'title': f'{tag} {build.title} ({build.rev})', 'units': 'mm',
            'frame': 'X width, Y towards back, Z up; origin cutter front-bottom centre',
            'family': build.family, 'model': build.model, 'parameters': params,
            'spec': build.spec, 'parts': []}
    for nm, ap in build.parts.items():
        sh = ap.solid
        t_ = ap.thickness
        entry = {'name': nm, 'material': ap.material, 'thickness': int(t_) if float(t_).is_integer() else t_, 'color': colour(nm[:2])}
        if ap.kind == 'plate':
            o, ex_, ey_, n_, loops = planar_outline(sh)
            polys, circles = loops2d(o, ex_, ey_, loops)
            cen = centroid(sh)
            sgn = 1 if (cen - o) @ n_ > 0 else -1
            lps = [simplify(np.vstack([P_, P_[:1]]), 0.02) for P_ in polys]
            cir = [list(c_) for c_ in circles]
            if sgn < 0:
                ey_, n_ = -ey_, -n_
                lps = [L * [1, -1] for L in lps]
                cir = [[c_[0], -c_[1], c_[2]] for c_ in cir]
            entry.update(kind='plate', loops=[np.round(L, 3).tolist() for L in lps],
                         circles=[[round(c_[0], 3), round(c_[1], 3), round(c_[2], 3)] for c_ in cir],
                         origin=np.round(o, 4).tolist(), ex=np.round(ex_, 6).tolist(), ey=np.round(ey_, 6).tolist(),
                         ez=np.round(n_, 6).tolist())
            entry['extrude'] = round(float(t_), 3)
        else:
            fn = f'{ascii_name(tag)}_{ascii_name(nm)}.step'
            write_body(os.path.join(fusion_dir, fn), sh)
            entry.update(kind='step', file=fn)
        entry['_check_centroid'] = np.round(centroid(sh), 2).tolist()
        entry['_check_volume'] = round(volume(sh), 1)
        entry['mass_kg'] = round(volume(sh) * DENSITY, 1)
        if ap.placeholder:
            entry['placeholder'] = True
        pack['parts'].append(entry)
    with open(os.path.join(fusion_dir, f'{ascii_name(tag)}_parts.json'), 'w', encoding='utf-8') as fh:
        json.dump(pack, fh, indent=1, ensure_ascii=False, default=_json_default)
    dst = os.path.join(fusion_dir, 'PL_bucket_builder')
    shutil.copytree(BUILDER, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    with open(os.path.join(fusion_dir, 'README.txt'), 'w', encoding='utf-8') as fh:
        fh.write(README.format(TAG=tag, REV=build.rev, TITLE=build.title, N=len(pack['parts']),
                               STEPS=', '.join(p['name'] for p in pack['parts'] if p['kind'] == 'step'),
                               PLATES=', '.join(sorted({p['name'].rsplit(' ', 1)[0] if p['name'][-1] in 'HV1234' else p['name']
                                                        for p in pack['parts'] if p['kind'] == 'plate'}))))
    return pack


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


README = """{TAG} {TITLE} — Fusion 360 package ({REV})
=================================================

Contents
  PL_bucket_builder/        Fusion script folder (PL_bucket_builder.py + manifest)
  {TAG}_parts.json          Part list: plates as flat outlines + placement, bent parts as STEP references
  {TAG}_*.step              Bent parts as solid bodies in assembly coordinates ({STEPS})

Run (or use the BucketGen add-in, which does the same after building)
  1. Unzip anywhere, keeping all files in the same folder as {TAG}_parts.json.
  2. Fusion: Utilities > Add-Ins > Scripts and Add-Ins > Scripts tab > "+" > select the PL_bucket_builder folder.
  3. Select PL_bucket_builder and click Run, then pick {TAG}_parts.json.
  4. Read the final message: "Placement check: all {N} parts within 1.0 mm" means everything landed where the
     package says.

What you get
  * Plates ({PLATES}): a sketch "Flat <name>" (the cut contour), an extrusion, and a Move feature that puts the body in
    place. The sketch sits hidden at the origin; show it to edit the outline and the part updates in place.
  * Bent parts: imported solid bodies with their bend radii.
  * User Parameters "pkg_*": the design rules used to build this package (documentation only; regenerate to change).

Frame: X width, Y towards the back, Z up; origin at the centre of the cutting edge's front-bottom edge. Units mm.
"""
