"""The customer level's range: every bucket type at a row of machine weights, each brief built in full with every check
(round 54; docs/WEB.md's "validated public range"). Each case is its own process (a crash cannot stop the others).

    python tools/customer_range.py [--jobs 3] [--only TYPE] [--out out/customer_range]

Writes docs/customer_range.md: per type and machine the class, the preset it starts from, the growth, width, volume,
mass, the build's status and the checks that failed. Exit code 0 when every case built (FAILed checks included: they
mark the range's edge, they are not errors of the tool).
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

MACHINES = (1.0, 1.5, 3.0, 5.0, 6.5, 9.0, 14.0, 20.0, 25.0, 35.0, 50.0, 65.0)
TYPES = ('planering', 'profil', 'tand', 'kabel', 'galler', 'sall', 'smal')


def one(args):
    kind, t, out = args
    import io
    import contextlib
    from bucketgen import registry
    from bucketgen.customer import brief_to_spec
    from bucketgen.pipeline import run
    rec = dict(type=kind, machine_t=t)
    t0 = time.time()
    try:
        r = brief_to_spec(dict(type=kind, machine_t=t))
        grow = [n for n in r['notes'] if n.startswith('Profile grown')]
        rec.update(cls=r['cls'], preset=r['preset'], tag=r['spec']['tag'], grow=grow[0].split()[2] if grow else '',
                   width=r['figures']['width'], v21=r['figures']['heaped_2to1_l'], mass=r['figures']['mass_kg'])
        with contextlib.redirect_stdout(io.StringIO()):
            # a folder per case: two briefs can share a tag (3 t and 5 t both PLANERING1200_S40) and two processes
            # writing one folder interleaved a DXF (the first run's 'cut-file' FAILs)
            summary, B = run(r['spec'], os.path.join(out, '%s_%gt' % (kind, t)), log=lambda *a, **k: None)
        rec.update(status=summary['status'], failed=[k for k, v in summary['checks'].items() if v == 'FAIL'],
                   warned=[k for k, v in summary['checks'].items() if v == 'WARN'], warnings=len(summary.get('warnings') or []))
    except registry.SpecError as e:
        rec.update(status='REFUSED', message=str(e)[:160])
    except Exception as e:                                           # noqa: BLE001 - a crash is a finding
        rec.update(status='CRASH', message='%s: %s' % (type(e).__name__, str(e)[:160]))
    rec['seconds'] = round(time.time() - t0, 1)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'customer_range'))
    a = ap.parse_args()
    cases = [(k, t, a.out) for k in TYPES if a.only in k for t in MACHINES]
    os.makedirs(a.out, exist_ok=True)
    with cf.ProcessPoolExecutor(a.jobs) as ex:
        recs = list(ex.map(one, cases))
    with open(os.path.join(a.out, 'customer_range.json'), 'w', encoding='utf-8') as fh:
        json.dump(recs, fh, indent=1, ensure_ascii=False)
    lines = ['# The customer level\'s range (round 54)', '',
             'Every type at a row of machine weights, the default size (`python -m bucketgen customer --type T --machine M`), '
             'built in full with every check by `tools/customer_range.py`. FAIL marks the edge of what the shop can make '
             'from these presets (plate stock, rolls, press); a grown profile is an interpolation, UTKAST.', '',
             '| Type | Machine t | Class | From | Grown | Width | 2:1 l | kg | Build | Failed / warned checks |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for r in recs:
        if r['status'] in ('REFUSED', 'CRASH'):
            lines.append('| %s | %g | | | | | | | %s | %s |' % (r['type'], r['machine_t'], r['status'], r.get('message', '')))
            continue
        lines.append('| %s | %g | %s | %s | %s | %.0f | %.0f | %.0f | %s | %s |' % (
            r['type'], r['machine_t'], r['cls'], r['preset'], r['grow'], r['width'], r['v21'], r['mass'], r['status'],
            ', '.join(r['failed'] + ['(%s)' % w for w in r['warned']])))
    n = {s: sum(1 for r in recs if r['status'] == s) for s in ('OK', 'WARN', 'FAIL', 'REFUSED', 'CRASH')}
    lines += ['', 'Total %d: %s.' % (len(recs), ', '.join('%s %d' % kv for kv in n.items() if kv[1]))]
    with open(os.path.join(ROOT, 'docs', 'customer_range.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('CUSTOMER RANGE: %d cases: %s' % (len(recs), ', '.join('%s %d' % kv for kv in n.items() if kv[1])))
    for r in recs:
        if r['status'] in ('FAIL', 'CRASH', 'REFUSED'):
            print('  %-9s %5g t  %-7s %s %s' % (r['type'], r['machine_t'], r['status'], r.get('failed') or '', r.get('message', '')))
    return 1 if n['CRASH'] else 0


if __name__ == '__main__':
    sys.exit(main())
