"""Review page: every preset as a 3D model to turn on a phone, with its key figures, checks and stycklista.

    python tools/review_page.py [--only TAG] [--jobs 3] [--out out/review_page]

Builds each preset with every check (the same pipeline as the CLI), meshes its parts and writes
out/review_page/index.html (from tools/review_page.html) and data/<tag>.json per bucket. Vertex positions are
quantised to 16 bits over the bucket's box (about 0.04 mm at 2.3 m) and loaded only when a bucket is picked. Publish the
folder as an artifact: index.html with data/*.json beside it.
"""
import argparse
import base64
import concurrent.futures as cf
import csv
import datetime
import glob
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

PRESETS = ['PL1600_S60', 'PL1800_S70', 'PL1200_S45', 'VA900_stor', 'VA500_S45', 'TAND5T_S40', 'TAND750_S40', 'TAND2000_S90']
CHECK_LABELS = {'clash': 'Krock', 'plate_fit': 'Plåtpassning', 'holes': 'Hål', 'bends': 'Bockning / valsning',
                'coupler': 'Fäste mot S-standarden', 'cutfiles': 'Skärfiler (DXF)', 'fusion_mock': 'Fusion-paket'}


def hash_name(tag):
    return tag.lower().replace('_', '-')


def _rows(fn):
    with open(fn, encoding='utf-8-sig') as fh:
        r = list(csv.reader(fh, delimiter=';'))
    return [dict(zip(['det', 'name', 'qty', 'material', 't', 'flat', 'kg', 'note'], row)) for row in r[1:] if row]


def build_one(preset, out_root, defl=0.8):
    from bucketgen import registry
    from bucketgen.pipeline import run
    from bucketgen.geom.occ_util import tris
    fam, spec = registry.resolve(preset=preset)
    out = os.path.join(out_root, 'build', preset)
    summary, B = run(spec, out, log=lambda *a, **k: None)
    rep = B.report
    pk = json.load(open(glob.glob(os.path.join(out, 'fusion', '*_parts.json'))[0], encoding='utf-8'))
    color = {p['name']: p.get('color', '#8c9199') for p in pk['parts']}
    mass = {p['name']: p.get('mass_kg') for p in pk['parts']}
    parts = []
    for name, p in B.parts.items():
        if p.placeholder:
            continue
        T = tris(p.solid, defl).astype(np.float64)
        if not len(T):
            continue
        parts.append(dict(name=name, det=name.split(' ')[0], material=p.material, t=p.thickness,
                          color=color.get(name, '#8c9199'), mass=mass.get(name), T=T))
    allp = np.concatenate([q['T'].reshape(-1, 3) for q in parts])
    lo, hi = allp.min(0), allp.max(0)
    span = np.where(hi - lo > 1e-9, hi - lo, 1.0)
    for q in parts:
        Q = np.round((q.pop('T').reshape(-1, 3) - lo) / span * 65535).astype('<u2')
        q['ntri'] = int(len(Q) // 3)
        q['q'] = base64.b64encode(Q.tobytes()).decode('ascii')
    cap = rep.get('capacity') or {}
    meta = rep.get('meta') or {}
    sp = rep.get('spec') or {}
    cp = sp.get('coupler') or {}
    checks = []
    for k, v in (rep.get('checks') or {}).items():
        notes = v.get('notes') or v.get('issues') or []
        if k == 'bends':
            notes = ['%s: %s' % (b['part'], '; '.join(b['notes'])) for b in v.get('bends', []) if b.get('notes')]
        if k == 'clash':
            notes = ['%s / %s: %.2f cm³ kontakt (gräns %.2f)' % (d['pair'][0], d['pair'][1], d['cm3'], d.get('limit_cm3', 0))
                     for d in (v.get('detail') or [])][:6]
        checks.append(dict(key=k, label=CHECK_LABELS.get(k, k), status=v.get('status'), notes=[str(n) for n in notes][:8]))
    sty = glob.glob(os.path.join(out, 'flats', '*_stycklista.csv'))
    data = dict(tag=B.tag, rev=B.rev, title=B.title, family=B.family, preset=preset, hash=hash_name(B.tag),
                frame='X across the width, Y towards the back, Z up; origin at the cutter front-bottom centre',
                lo=[round(float(x), 4) for x in lo], span=[round(float(x), 4) for x in span], parts=parts,
                figures=dict(mass=rep.get('mass_total'), struck=cap.get('struck_l'), heaped=cap.get('heaped_l'),
                             width=sp.get('width'), width_def=sp.get('width_def'),
                             coupler=(cp.get('size') or cp.get('type')), ear_inside_roof=meta.get('ear_rear_inside_roof'),
                             box=[round(float(x), 0) for x in (hi - lo)]),
                checks=checks, status=summary.get('status'), warnings=rep.get('warnings') or [], notes=rep.get('notes') or [],
                stycklista=_rows(sty[0]) if sty else [])
    os.makedirs(os.path.join(out_root, 'data'), exist_ok=True)
    fn = os.path.join(out_root, 'data', data['hash'] + '.json')
    with open(fn, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
    return dict(tag=B.tag, hash=data['hash'], title=B.title, family=B.family, status=summary.get('status'),
                mass=rep.get('mass_total'), file='data/%s.json' % data['hash'], size=os.path.getsize(fn),
                tris=sum(q['ntri'] for q in parts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'review_page'))
    a = ap.parse_args()
    presets = [p for p in PRESETS if a.only in p]
    os.makedirs(a.out, exist_ok=True)
    with cf.ProcessPoolExecutor(a.jobs) as ex:
        res = list(ex.map(build_one, presets, [a.out] * len(presets)))
    for r in res:
        print('%-14s %-5s %7.1f kg  %7d triangles  %5.2f MB' % (r['tag'], r['status'], r['mass'] or 0, r['tris'], r['size'] / 1e6))
    try:
        commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ''
    manifest = dict(built=datetime.date.today().isoformat(), commit=commit,
                    buckets=[{k: r[k] for k in ('tag', 'hash', 'title', 'family', 'status', 'mass', 'file')} for r in res])
    tpl = open(os.path.join(ROOT, 'tools', 'review_page.html'), encoding='utf-8').read()
    html = tpl.replace('/*MANIFEST*/null', json.dumps(manifest, ensure_ascii=False))
    with open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)
    print('wrote %s (%d buckets, commit %s)' % (os.path.join(a.out, 'index.html'), len(res), commit))


if __name__ == '__main__':
    main()
