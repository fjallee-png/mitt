"""One build, end to end: geometry -> cut data, STEP, Fusion package, tables -> checks -> zips + report.

    from bucketgen.pipeline import run
    summary = run(spec, out_dir)
"""
import importlib
import json
import os
import shutil
import time
import zipfile

import numpy as np

from .export.dxf import write_flats
from .export.step import write_assembly
from .export.fusion import write_package, BUILDER
from .export.tables import write_stycklista, write_quote
from . import checks as C


def family_module(name):
    return importlib.import_module(f'bucketgen.families.{name}')


def _zipdir(src, dst):
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(src):
            if '__pycache__' in d:
                continue
            for f in fs:
                z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), src))


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


def run(spec, out_dir, do_checks=True, log=print):
    t0 = time.time()
    sz = spec.get('sizing') or {}
    if sz.get('target_l'):
        from .sizing import size_to_volume
        log(f"Sizing {spec['tag']}: {sz.get('vary') or 'width'} for {sz['target_l']:g} l {sz.get('basis') or 'heaped'}")
        r = size_to_volume(spec, sz['target_l'], basis=sz.get('basis') or 'heaped', vary=sz.get('vary') or 'width', log=log)
        spec = r['spec']
        spec['_sizing_warnings'] = r['warnings']
    fam = family_module(spec['family'])
    log(f"Building {spec['tag']} ({spec['family']}/{spec['template']}, {spec['rev']}) -> {out_dir}")
    B = fam.build(spec)
    sr = spec.get('sizing_result')
    if sr:
        B.notes.append('Sized to volume: %s = %g gives %.1f l %s (target %g l, %d quick builds)'
                       % (sr['vary'], sr['value'], sr['volume_l'], sr['basis'], sr['target_l'], sr['steps']))
        B.warnings += spec.pop('_sizing_warnings', [])
    tag, rev = B.tag, B.rev
    from .textsafe import ascii_name
    ftag, frev = ascii_name(tag), ascii_name(rev)          # file names: ASCII (bucketgen/textsafe.py)
    os.makedirs(out_dir, exist_ok=True)
    flats_dir = os.path.join(out_dir, 'flats')
    if os.path.isdir(flats_dir):
        shutil.rmtree(flats_dir)
    os.makedirs(flats_dir)
    write_flats(B, flats_dir)
    write_stycklista(B, os.path.join(flats_dir, f'{ftag}_{frev}_stycklista.csv'))
    write_assembly(os.path.join(out_dir, f'{ftag}_{frev}.step'), {n: p.solid for n, p in B.parts.items() if not p.placeholder})
    fz = os.path.join(out_dir, 'fusion')
    pack = write_package(B, fz)
    quote = write_quote(B, os.path.join(out_dir, f'{ftag}_{frev}_quote.json'), os.path.join(flats_dir, f'{ftag}_{frev}_underlag_offert.csv'))
    cap = fam.capacity(B) if hasattr(fam, 'capacity') else None
    B.report = dict(capacity=cap)
    from .export.pdf import bend_sheets, assembly_drawing
    bend_sheets(B, os.path.join(out_dir, f'{ftag}_{frev}_bockunderlag.pdf'))
    assembly_drawing(B, os.path.join(out_dir, f'{ftag}_{frev}_sammanstallning.pdf'))
    from .export.customer import customer_sheet                     # filler 10: the customer's dimension sheet (UTKAST)
    B.customer_dims = customer_sheet(B, os.path.join(out_dir, f'{ftag}_{frev}_mattskiss.pdf'),
                                     mass=round(sum(e['mass_kg'] for e in pack['parts']), 1))
    log('  geometry + exports %.1f s' % (time.time() - t0))
    chk = {}
    if do_checks:
        t1 = time.time()
        cs = spec.get('checks', {})
        chk['clash'] = C.clash(B, cs.get('clash_max_cm3', 0.25), cs.get('contacts'))
        from .checks.cutfiles import cutfiles
        chk['cutfiles'] = cutfiles(flats_dir)                 # the written DXFs as the CAM will import them
        chk['plate_fit'] = C.plate_fit(B)
        chk['joints'] = C.joints(B, cs.get('joint_gap_mm'))     # every welded joint touches (Filip round 44)
        chk['flat3d'] = C.flat3d(B, cs.get('flat3d_pct'))      # every flat is its 3D part (round 44)
        hole_cc = dict(cs.get('hole_cc') or {})
        cp_ = spec.get('coupler') or {}
        if cp_.get('type') == 'S_GRIND':                    # the S class sets the ear pins, whatever the preset said
            from .registry import _lib
            hole_cc['08'] = float(getattr(B.geometry, 'EAR_CC', None) or _lib('couplers.json')['sizes'][cp_['size']]['L3'])
        elif cp_.get('type') == 'PIN_ON':
            hole_cc['08'] = float(cp_['pin_cc'])
        chk['holes'] = C.holes(B, hole_cc or None)
        chk['bends'] = C.bends(B)
        chk['coupler'] = C.coupler(B)
        chk['fusion_mock'] = C.fusion_mock(os.path.join(fz, f'{ftag}_parts.json'), os.path.join(BUILDER, 'PL_bucket_builder.py'))
        log('  checks %.1f s' % (time.time() - t1))
    _zipdir(flats_dir, os.path.join(out_dir, f'{ftag}_{frev}_flats.zip'))
    _zipdir(fz, os.path.join(out_dir, f'{ftag}_{frev}_fusion.zip'))
    mass = round(sum(e['mass_kg'] for e in pack['parts']), 1)
    flats = {}
    for f in B.flats:
        key = f'{f.det} {f.title}' + ('' if not f.subdir else ' (verktyg)' if f.subdir.startswith('verktyg') else ' (alt)')
        flats[key] = dict(file=f.file, flat=f.ext, qty=f.qty, material=f.material, t=f.thickness, **f.report)
    from .export.welds import weld_rows
    report = dict(tag=tag, rev=rev, family=B.family, model=B.model, title=B.title, mass_total=mass, welds=weld_rows(B),
                  meta={k: round(float(v), 3) for k, v in B.meta.items()}, flats=flats, capacity=cap,
                  quote_per_thickness=quote['per_thickness'], checks=chk, warnings=B.warnings, notes=B.notes, spec=spec)
    report = _clean(report)
    with open(os.path.join(out_dir, f'{ftag}_{frev}_report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    status = 'OK'
    for c in chk.values():
        if c['status'] == 'FAIL':
            status = 'FAIL'
        elif c['status'] == 'WARN' and status == 'OK':
            status = 'WARN'
    # width: the PL's cutting width (None on a VA); width_nominal / width_def: the width as ordered and how it is measured
    summary = dict(tag=tag, rev=rev, file_tag=ftag, status=status, mass_kg=mass, width=B.meta.get('W_cut'), clear_tips=B.meta.get('clear_tips'),
                   width_nominal=B.spec.get('width'), width_def=B.spec.get('width_def'),
                   capacity=cap, checks={k: v['status'] for k, v in chk.items()},
                   clash=chk.get('clash', {}).get('pairs'), mock=chk.get('fusion_mock', {}).get('lines'),
                   warnings=B.warnings,
                   deliverables=[f'{ftag}_{frev}.step', f'{ftag}_{frev}_flats.zip', f'{ftag}_{frev}_fusion.zip', f'{ftag}_{frev}_report.json',
                                 f'flats/{ftag}_{frev}_stycklista.csv', f'flats/{ftag}_{frev}_underlag_offert.csv',
                                 f'{ftag}_{frev}_bockunderlag.pdf', f'{ftag}_{frev}_sammanstallning.pdf',
                                 f'{ftag}_{frev}_mattskiss.pdf'],
                   seconds=round(time.time() - t0, 1))
    summary = _clean(summary)
    with open(os.path.join(out_dir, f'{ftag}_{frev}_summary.json'), 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, indent=1, ensure_ascii=False)
    B.report = report
    return summary, B
