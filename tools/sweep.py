"""Size sweep: build every family across S classes, widths and profile variants with all checks, each case as its own
CLI build (a crash cannot stop the others), and write a table of the results.

    python tools/sweep.py [--jobs 3] [--only SUBSTRING] [--out out/sweep]

Writes out/sweep/<case>/ (the full deliverables), out/sweep/sweep.json and docs/sweep_report.md. Exit code 0 when every
case built; the report lists crashes (with the last traceback line), failed or warned checks, warnings and timings.
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (case name, preset, overrides) - overrides as --set key=value (values JSON-parsed by the CLI)
G = {'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'wear_ribs.enabled': None}   # ribs by the class rule
CASES = [
    # ---- PL: the presets and their widths
    ('pl_1600_s60', 'PL1600_S60', {}),
    ('pl_1600_s60_w1400', 'PL1600_S60', {'width': 1400}),
    ('pl_1600_s60_w2000', 'PL1600_S60', {'width': 2000}),
    ('pl_1800_s70', 'PL1800_S70', {}),
    ('pl_1800_s70_w1600', 'PL1800_S70', {'width': 1600}),
    ('pl_1800_s70_w2200', 'PL1800_S70', {'width': 2200}),
    ('pl_1800_nokeps', 'PL1800_S70', {'keps.enabled': False}),
    ('pl_1600_section_svep', 'PL1600_S60', {'sweep.forming': 'section'}),
    ('pl_1600_welded_side', 'PL1600_S60', {'side.construction': 'welded_halfmoon'}),
    ('pl_1600_plain_side', 'PL1600_S60', {'side.construction': 'plain'}),
    ('pl_1600_long_low', 'PL1600_S60', {'profile.floor_len': 695.09, 'profile.roof_h': 120.0}),
    # ---- PL: S classes on scaled profiles (the plates table rows)
    ('pl_s30', 'PL1200_S45', dict(G, **{'coupler.size': 'S30', 'profile.scale': 0.5, 'width': 800, 'keps.enabled': False,
                                       'thickness.svep': 4, 'thickness.sida': 4, 'thickness.tak': 4, 'thickness.takf': 4,
                                       'thickness.slit': 10, 'thickness.skar': 10, 'skar_w': 150})),
    ('pl_s30_180', 'PL1200_S45', dict(G, **{'coupler.size': 'S30/180', 'profile.scale': 0.55, 'width': 1000, 'keps.enabled': False,
                                           'thickness.svep': 4, 'thickness.sida': 4, 'thickness.tak': 5, 'thickness.takf': 5,
                                           'thickness.slit': 10, 'thickness.skar': 12, 'skar_w': 150})),
    ('pl_s40', 'PL1200_S45', dict(G, **{'coupler.size': 'S40', 'profile.scale': 0.7, 'width': 1200, 'keps.enabled': False,
                                       'thickness.svep': 6, 'thickness.sida': 5, 'thickness.tak': 6, 'thickness.takf': 6,
                                       'thickness.slit': 12, 'thickness.skar': 15, 'skar_w': 150})),
    ('pl_s40_keps', 'PL1200_S45', dict(G, **{'coupler.size': 'S40', 'profile.scale': 0.7, 'width': 1200, 'keps.enabled': True,
                                            'thickness.svep': 6, 'thickness.sida': 5, 'thickness.tak': 6, 'thickness.takf': 6,
                                            'thickness.slit': 12, 'thickness.skar': 15, 'skar_w': 150})),
    ('pl_s40_240', 'PL1200_S45', dict(G, **{'coupler.size': 'S40/240', 'profile.scale': 0.75, 'width': 1300, 'keps.enabled': False})),
    ('pl_s45', 'PL1200_S45', {}),
    ('pl_s45_keps', 'PL1200_S45', {'keps.enabled': True}),
    ('pl_s50', 'PL1200_S45', dict(G, **{'coupler.size': 'S50', 'profile.scale': 0.85, 'width': 1400, 'keps.enabled': False})),
    ('pl_s60_grind', 'PL1600_S60', dict(G, **{'coupler.size': 'S60', 'keps.enabled': False})),
    ('pl_s70_grind', 'PL1800_S70', dict(G, **{'coupler.size': 'S70', 'keps.enabled': False})),
    ('pl_s30_keps_refused', 'PL1200_S45', dict(G, **{'coupler.size': 'S30', 'profile.scale': 0.5, 'width': 800, 'keps.enabled': True})),
    # ---- VA
    ('va900', 'VA900_stor', {}),
    ('va900_w700', 'VA900_stor', {'width': 700}),
    ('va900_w1100', 'VA900_stor', {'width': 1100}),
    ('va900_s60_grind', 'VA900_stor', {'coupler.type': 'S_GRIND', 'coupler.size': 'S60', 'coupler.pin_cc': None,
                                       'coupler.ear_inside': None, 'coupler.ear_t': None}),
    ('va900_noribs', 'VA900_stor', {'wear_ribs.enabled': False}),
    ('va500', 'VA500_S45', {}),
    ('va500_w400', 'VA500_S45', {'width': 400}),
    ('va500_w700', 'VA500_S45', {'width': 700}),
    ('va500_s40', 'VA500_S45', {'coupler.size': 'S40'}),
    ('va500_s50', 'VA500_S45', {'coupler.size': 'S50'}),
    ('va500_noleg', 'VA500_S45', {'coupler.leg': False}),
    # ---- tandskopa
    ('tand5', 'TAND5T_S40', {}),
    ('tand5_w500', 'TAND5T_S40', {'width': 520}),
    ('tand5_w757', 'TAND5T_S40', {'width': 777}),
    ('tand5_w900', 'TAND5T_S40', {'width': 920}),
    ('tand5_3teeth', 'TAND5T_S40', {'teeth.count': 3}),
    ('tand5_5teeth', 'TAND5T_S40', {'teeth.count': 5}),
    ('tand5_j250', 'TAND5T_S40', {'teeth.system': 'J250', 'thickness.skar': 25}),
    ('tand5_s45', 'TAND5T_S40', {'coupler.size': 'S45'}),
    ('tand5_s30', 'TAND5T_S40', {'coupler.size': 'S30'}),
    ('tand5_noteeth', 'TAND5T_S40', {'teeth.enabled': False}),
    ('tand5_nostiff', 'TAND5T_S40', {'roof.stiffener.enabled': False}),
    ('tand5_noribs', 'TAND5T_S40', {'wear_ribs.enabled': False}),
    ('tand2000', 'TAND2000_S90', {}),
    ('tand2000_s80', 'TAND2000_S90', {'coupler.size': 'S80'}),
    ('tand1200_s60', 'TAND1200_S60', {}),
    ('tand900_s60', 'TAND900_S60', {}),
    ('tand1200_s60_7teeth', 'TAND1200_S60', {'teeth.count': 7, 'teeth.spacing': None}),
    ('kabel450_s60', 'KABEL450_S60', {}),
    ('kabel450_s60_w600', 'KABEL450_S60', {'width': 600.0}),
    # ---- away work 2026-11-29: the new variants across sizes
    ('sall_s40', 'SALL_S40', {}),
    ('sall_s40_w500', 'SALL_S40', {'width': 500}),
    ('sall_s40_w1100', 'SALL_S40', {'width': 1100}),
    ('sall_s40_d25p75', 'SALL_S40', {'screen.bar': 'round', 'screen.gap': None, 'screen.bar_d': 25, 'screen.pitch': 75}),
    ('sall_s45', 'SALL_S40', {'coupler.size': 'S45'}),
    # ---- round 31: gallerskopa (kamprofil 50x27 through slots, banana plate)
    ('galler_s45', 'GALLER_S45', {}),
    ('galler_s45_gap75', 'GALLER_S45', {'screen.gap': 75}),
    ('galler_s45_w1600', 'GALLER_S45', {'width': 1600}),
    ('galler_s45_nobanana', 'GALLER_S45', {'screen.banana.enabled': False}),
    ('va500_bars', 'VA500_S45', {'sweep.kind': 'bars', 'wear_ribs.enabled': False}),
    ('va500_bars_round', 'VA500_S45', {'sweep.kind': 'bars', 'wear_ribs.enabled': False, 'screen.bar': 'round'}),
    ('profil_s30', 'PROFIL_S30', {}),
    ('profil_s30_w300', 'PROFIL_S30', {'width': 300}),
    ('profil_s30_s40', 'PROFIL_S30', {'width': 400, 'coupler.size': 'S40'}),
    ('profil1700_s45', 'PROFIL1700_S45', {}),
    ('profil_s45', 'PROFIL_S45', {}),
    ('profil_s45_w200', 'PROFIL_S45', {'width': 200}),
    ('profil_s45_s40', 'PROFIL_S45', {'coupler.size': 'S40', 'profile.scale': 0.8}),
    ('pl1200_lean15', 'PL1200_S45', {'lean_deg': 15}),
    ('pl1600_teeth_ribs', 'PL1600_S60', {'wear_ribs.enabled': True, 'teeth.enabled': True}),
    ('pl1800_teeth', 'PL1800_S70', {'teeth.enabled': True}),
    ('pl1200_double_bottom', 'PL1200_S45', {'wear_ribs.enabled': True, 'wear_ribs.kind': 'plate'}),
    ('va900_double_bottom', 'VA900_stor', {'wear_ribs.kind': 'plate'}),
    ('pl1600_pin80', 'PL1600_S60', {'coupler.type': 'PIN_ON', 'coupler.pin_d': 80, 'coupler.pin_cc': 500, 'coupler.ear_inside': 400,
                                    'coupler.ear_t': None}),
    ('va500_pin60', 'VA500_S45', {'coupler.type': 'PIN_ON', 'coupler.pin_d': 60, 'coupler.pin_cc': 420, 'coupler.ear_inside': 300}),
    ('tand5_pin50', 'TAND5T_S40', {'coupler.type': 'PIN_ON', 'coupler.pin_d': 50, 'coupler.pin_cc': 350, 'coupler.ear_inside': 250}),
    ('pl1600_sized_700', 'PL1600_S60', {'sizing.target_l': 700}),
    ('va500_sized_struck_400', 'VA500_S45', {'sizing.target_l': 400, 'sizing.basis': 'struck', 'sizing.vary': 'profile.floor_len'}),
]


def run_case(case, out_root, timeout):
    name, preset, ov = case
    out = os.path.join(out_root, name)
    cmd = [sys.executable, '-m', 'bucketgen', 'build', '--preset', preset, '--out', out, '--set', 'tag=' + name.upper()]
    for k, v in ov.items():
        cmd += ['--set', '%s=%s' % (k, json.dumps(v))]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        code, err = p.returncode, (p.stderr or '') + (p.stdout or '')
    except subprocess.TimeoutExpired:
        code, err = -9, 'timeout after %d s' % timeout
    dt = time.time() - t0
    rec = dict(case=name, preset=preset, overrides=ov, exit=code, seconds=round(dt, 1))
    reps = glob.glob(os.path.join(out, '*_report.json'))
    if reps:
        r = json.load(open(reps[0], encoding='utf-8'))
        rec.update(checks={k: v.get('status') for k, v in r.get('checks', {}).items()}, mass=r.get('mass_total'),
                   struck=(r.get('capacity') or {}).get('struck_l'), heaped=(r.get('capacity') or {}).get('heaped_l'),
                   warnings=r.get('warnings', []),
                   issues={k: ((v.get('notes') or v.get('issues') or []) +
                               ['%s: %s' % (b['part'], '; '.join(b['notes'])) for b in v.get('bends', [])
                                if b.get('notes') and not all('accepted' in n for n in b['notes'])])[:3]
                           for k, v in r.get('checks', {}).items() if v.get('status') not in ('OK', None)})
    if code not in (0, 2) or not reps:
        lines = [ln for ln in err.strip().splitlines() if ln.strip()]
        rec['error'] = lines[-1][:300] if lines else 'no output'
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'sweep'))
    ap.add_argument('--timeout', type=int, default=1200)
    a = ap.parse_args()
    cases = [c for c in CASES if a.only in c[0]]
    os.makedirs(a.out, exist_ok=True)
    recs = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run_case, c, a.out, a.timeout): c for c in cases}
        for f in cf.as_completed(futs):
            r = f.result()
            recs.append(r)
            st = 'CRASH' if 'error' in r else ','.join('%s:%s' % (k[:5], v) for k, v in (r.get('checks') or {}).items() if v != 'OK') or 'OK'
            print('%-24s %6.1fs  %-40s %s' % (r['case'], r['seconds'], st, r.get('error', '')), flush=True)
    prev_fn = os.path.join(a.out, 'sweep.json')
    if a.only and os.path.exists(prev_fn):                      # a partial rerun updates the earlier full run
        done = {r['case'] for r in recs}
        recs += [r for r in json.load(open(prev_fn, encoding='utf-8')) if r['case'] not in done]
    order = {c[0]: i for i, c in enumerate(CASES)}
    recs.sort(key=lambda r: order.get(r['case'], 999))
    json.dump(recs, open(os.path.join(a.out, 'sweep.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    write_report(recs, os.path.join(ROOT, 'docs', 'sweep_report.md'))
    bad = [r for r in recs if 'error' in r]
    print('SWEEP: %d cases, %d crashed, %d with a failed check' % (len(recs), len(bad),
          sum(1 for r in recs if 'FAIL' in (r.get('checks') or {}).values())))
    return 1 if bad else 0


def write_report(recs, fn):
    L = ['# Size sweep', '',
         'Every family built across S classes, widths and profile variants with all checks (`python tools/sweep.py`). One row '
         'per case; "checks" lists only the ones not OK. Masses in kg, volumes ISO 7451 struck / heaped in litres.', '',
         '| Case | Preset + overrides | Result | Checks not OK | Mass | Struck / heaped | Warnings | s |',
         '|---|---|---|---|---|---|---|---|']
    for r in recs:
        ov = ', '.join('%s=%s' % (k, v) for k, v in r['overrides'].items() if not k.startswith('coupler.pin') and
                       not k.startswith('coupler.ear_inside'))
        res = 'CRASH: ' + r['error'].replace('|', '/') if 'error' in r else 'built'
        chk = ', '.join('%s %s' % (k, v) for k, v in (r.get('checks') or {}).items() if v != 'OK') or '–'
        vol = '%s / %s' % (r.get('struck'), r.get('heaped')) if r.get('struck') is not None else '–'
        w = '; '.join(x.replace('|', '/') for x in (r.get('warnings') or []))[:240] or '–'
        L.append('| %s | %s %s | %s | %s | %s | %s | %s | %.0f |' % (r['case'], r['preset'], ('(' + ov + ')') if ov else '', res,
                                                                   chk, r.get('mass', '–'), vol, w, r['seconds']))
    issues = [(r['case'], k, v) for r in recs for k, v in (r.get('issues') or {}).items() if v]
    if issues:
        L += ['', '## Check notes on the cases not OK', '']
        for case, k, v in issues:
            L.append('- **%s / %s:** %s' % (case, k, '; '.join(str(x) for x in v)))
    open(fn, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    sys.exit(main())
