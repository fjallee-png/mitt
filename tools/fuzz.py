"""Fuzz the generator: random parameter sets around every preset, within the registry's ranges, to find inputs that crash
the engine before Filip types them into the dialog.

    python tools/fuzz.py [--n 40] [--seed 1] [--jobs 4] [--full 0] [--out out/fuzz]

Each case resolves a preset with a few random overrides (width, profile lengths and angles, coupler class, thicknesses,
options) and runs the quick build (geometry, mass, capacity: what the dialog's Check does); `--full N` also runs the
complete build with every check on the first N cases that passed. A case is CRASH when the engine raises anything but
a SpecError (an input it refuses with a message is fine), FAIL when a full build's check fails. Writes out/fuzz/fuzz.json
and prints a summary grouped by the last line of each traceback.
"""
import argparse
import concurrent.futures as cf
import copy
import json
import os
import random
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# the knobs a customer turns, as (key, relative spread or explicit choices)
KNOBS = {
    'pl': [('width', 0.30), ('profile.floor_len', 0.35), ('profile.radius', 0.20), ('profile.roof_h', 0.40),
           ('profile.scale', [0.8, 0.9, 1.1, 1.2]), ('lean_deg', [3.0, 8.0, 15.0, 22.0, 30.0, 45.0]), ('wall_ref', ['ga', 'floor']),
           ('coupler.size', ['S30', 'S40', 'S45', 'S50', 'S60', 'S70']), ('thickness.svep', [6.0, 8.0, 10.0, 12.0]),
           ('side.construction', ['bent_halfmoon', 'welded_halfmoon', 'plain']), ('teeth.enabled', [True, False]),
           ('wear_ribs.enabled', [True, False]), ('width_def', ['cutting', 'clear_tips', 'clear_lip']),
           ('keps.enabled', [True, False]), ('sweep.forming', ['rolled', 'section']), ('plan_deg', [6.0, 10.5, 14.0]),
           ('coupler.type', ['PIN_ON']),
           # rounds 45-49 (profilskopor): the roof box, the drain slots, the straight cutter and how far it runs past the top
           ('roof.box', [0.3, 0.45, 0.6, 1.0, 1.3]), ('roof.slots.length', 0.40), ('sidoslit.kind', ['band', 'cutter']),
           ('sidoslit.protrude', 0.50)],
    'va': [('width', 0.30), ('profile.floor_len', 0.30), ('profile.Ri', 0.20), ('profile.back_len', 0.40),
           ('coupler.size', ['S30', 'S40', 'S45', 'S50', 'S60', 'S70']), ('thickness.svep', [8.0, 10.0, 12.0]),
           ('teeth.enabled', [True, False]), ('wear_ribs.kind', ['ribs', 'plate']), ('sweep.kind', ['plate', 'bars']),
           ('wear_ribs.enabled', [True, False]), ('roof.stiffener.enabled', [True, False]), ('coupler.type', ['PIN_ON']),
           ('screen.bar', ['kamprofil', 'round']), ('screen.gap', [45.0, 60.0, 75.0]), ('screen.banana.enabled', [True, False]),
           ('screen.bar_dome', ['in', 'out']),
           # rounds 50-51 (the S60 drafts): a given tooth spacing, the width between the sidoslit tips, the plan taper,
           # ribs thinner than the flush rule
           ('teeth.spacing', [150.0, 220.0, 263.0, 300.0, 400.0]), ('width_def', ['over_sidoskar_front', 'clear_sidoslit_tips']),
           ('taper.floor_deg', [0.0, 2.0, 5.0]), ('thickness.slitlist', [6.0, 12.0])],
}


def make_case(rng, preset, fam, spec):
    from bucketgen import registry
    ov = {}
    knobs = KNOBS[fam]
    for key, spread in rng.sample(knobs, k=min(len(knobs), rng.randint(2, 4))):
        cur = registry.get(spec, key)
        if isinstance(spread, list):
            ov[key] = rng.choice(spread)
        elif cur is not None:
            ov[key] = round(float(cur) * (1 + rng.uniform(-spread, spread)), 2)
    if 'coupler.size' in ov and (spec.get('coupler') or {}).get('type') != 'S_GRIND':
        ov.update({'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'coupler.ear_t': None,
                   'keps.enabled': False})
    if ov.get('coupler.type') == 'PIN_ON':                   # a machine's pins: 40-90, c/c 6-7 x the pin, stick 5 x the pin
        d = rng.choice([40.0, 50.0, 60.0, 70.0, 80.0, 90.0])
        ov.update({'coupler.pin_d': d, 'coupler.pin_cc': round(d * rng.uniform(6.0, 7.0), 1),
                   'coupler.ear_inside': round(d * 5.0, 1), 'coupler.ear_t': None, 'keps.enabled': False})
        ov.pop('coupler.size', None)
    if any(k.startswith('screen.') for k in ov):              # the bar knobs only mean something on a bar bottom
        ov['sweep.kind'] = 'bars'
    if ov.get('sweep.kind') == 'bars':
        ov['wear_ribs.enabled'] = False
    return ov


def run_case(args):
    preset, ov, full, out_root, i = args
    from bucketgen import registry
    from bucketgen.pipeline import family_module, run
    rec = dict(i=i, preset=preset, overrides=ov)
    try:
        fam, spec = registry.resolve(preset=preset, overrides=ov)
    except registry.SpecError as e:
        rec.update(result='REFUSED', message=str(e)[:200])
        return rec
    try:
        q = family_module(fam).quick(copy.deepcopy(spec))
        rec.update(result='OK', mass=q['mass_kg'], struck=q['capacity'].get('struck_l'), warnings=q['warnings'][:3])
        if full:
            summary, B = run(spec, os.path.join(out_root, 'case_%03d' % i), log=lambda *a, **k: None)
            rec.update(full=summary['status'], checks=summary['checks'])
            if summary['status'] == 'FAIL':
                rec['result'] = 'FAIL'
                rec['issues'] = {k: (v.get('notes') or v.get('issues') or v.get('pairs')
                                     or sorted({n for r in (v.get('bends') or []) for n in r.get('notes', [])}) or [])[:2]
                                 for k, v in B.report['checks'].items() if v.get('status') == 'FAIL'}
    except registry.SpecError as e:
        rec.update(result='REFUSED', message=str(e)[:200])
    except Exception as e:                                       # noqa: BLE001 - the point is to catch everything
        tb = traceback.format_exc().strip().splitlines()
        where = [ln.strip() for ln in tb if ln.strip().startswith('File "') and 'bucketgen' in ln][-1:]
        rec.update(result='CRASH', error='%s: %s' % (type(e).__name__, str(e)[:200]), where=where[0] if where else '')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=40)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--full', type=int, default=0)
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'fuzz'))
    a = ap.parse_args()
    from bucketgen import registry
    rng = random.Random(a.seed)
    presets = [(p, f) for f in registry.families() for p in registry.presets(f) if a.only in p]
    cases = []
    for i in range(a.n):
        preset, fam = presets[i % len(presets)]
        f_, spec = registry.resolve(preset=preset)
        cases.append((preset, make_case(rng, preset, fam, spec), i < a.full, a.out, i))
    os.makedirs(a.out, exist_ok=True)
    with cf.ProcessPoolExecutor(a.jobs) as ex:
        recs = list(ex.map(run_case, cases))
    json.dump(recs, open(os.path.join(a.out, 'fuzz.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    by = {}
    for r in recs:
        by.setdefault(r['result'], []).append(r)
    print('FUZZ: %d cases: %s' % (len(recs), ', '.join('%s %d' % (k, len(v)) for k, v in sorted(by.items()))))
    groups = {}
    for r in by.get('CRASH', []):
        groups.setdefault((r['error'].split(':')[0], r.get('where', '')), []).append(r)
    for (err, where), rs in groups.items():
        print('\nCRASH %s x%d  %s' % (err, len(rs), where))
        for r in rs[:3]:
            print('   %s %s -> %s' % (r['preset'], json.dumps(r['overrides'], ensure_ascii=False), r['error'][:160]))
    for r in by.get('FAIL', [])[:8]:
        print('\nFAIL %s %s %s' % (r['preset'], json.dumps(r['overrides'], ensure_ascii=False), json.dumps(r.get('issues'), ensure_ascii=False)[:300]))
    return 1 if by.get('CRASH') else 0


if __name__ == '__main__':
    sys.exit(main())
