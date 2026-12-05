"""BucketGen command line.

  python -m bucketgen presets                                   list presets
  python -m bucketgen schema [--out schema.json]                dialog schema (parameter definitions + presets)
  python -m bucketgen resolve --preset PL1800_S70 --set width=1850
  python -m bucketgen build --preset PL1800_S70 --set width=1850 --set tag=PL1850_S70 --out ./PL1850_S70_r1
  python -m bucketgen build --params job.json --out DIR         (the Fusion add-in writes job.json)
  python -m bucketgen size --preset PL1600_S60 --target 700 [--basis heaped|struck|heaped_2to1] [--vary width]
                                                                solve one parameter for an ISO 7451 volume
  (build with --set sizing.target_l=700 does the same, then builds the solved bucket)
  python -m bucketgen customer --type tand --machine 14 --volume 700 [--build OUT]
                                                                a customer's brief -> a bucket (bucketgen/customer.py)

--set key=value uses the dotted keys of params/<family>.yaml (e.g. coupler.ear_inside=452, thickness.svep=12).
Exit code 0 = build OK or WARN (read the warnings), 2 = a check failed, 1 = invalid input.
"""
import argparse
import json
import os
import sys

from . import registry


def _overrides(pairs):
    out = {}
    for s in pairs or []:
        if '=' not in s:
            raise registry.SpecError(f'--set needs key=value, got {s!r}')
        k, v = s.split('=', 1)
        try:
            v = json.loads(v)
        except json.JSONDecodeError:
            pass
        out[k.strip()] = v
    return out


def _spec(a):
    if a.params:
        with open(a.params, encoding='utf-8') as fh:
            job = json.load(fh)
        return registry.resolve(spec=job, overrides=_overrides(a.set))
    return registry.resolve(preset=a.preset, overrides=_overrides(a.set))


def main(argv=None):
    for st in (sys.stdout, sys.stderr):              # a Swedish console (cp850/cp1252) cannot show every character we print
        try:
            st.reconfigure(errors='replace')
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog='bucketgen', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('presets')
    s = sub.add_parser('schema')
    s.add_argument('--out')
    c = sub.add_parser('customer', help="a customer's brief -> a bucket (UTKAST, round 54)")
    c.add_argument('--type', required=True, help='planering, profil, tand, kabel, galler, sall or smal')
    c.add_argument('--machine', type=float, help='the machine weight, t (the class by the S-standard load table)')
    c.add_argument('--coupler', help='S30 ... S90 (instead of --machine)')
    c.add_argument('--pin', nargs=3, type=float, metavar=('PIN_D', 'PIN_CC', 'EAR_INSIDE'), help='pin-on instead')
    c.add_argument('--width', type=float)
    c.add_argument('--volume', type=float, help='litres (the width is solved)')
    c.add_argument('--basis', choices=['heaped_2to1', 'heaped', 'struck'], default='heaped_2to1')
    c.add_argument('--edge', choices=['teeth', 'plain'])
    c.add_argument('--wear', choices=['standard', 'ribs', 'double'], default='standard')
    c.add_argument('--slope', type=float, help='profilskopa: the ditch side\'s slope from the horizontal, degrees')
    c.add_argument('--build', metavar='OUT', help='also build the bucket into OUT (all files and checks)')
    for name in ('resolve', 'check', 'build', 'size'):
        p = sub.add_parser(name)
        if name == 'size':
            p.add_argument('--target', type=float, required=True, help='litres')
            p.add_argument('--basis', choices=['heaped', 'struck', 'heaped_2to1'])
            p.add_argument('--vary', help='the parameter to solve (default width)')
        p.add_argument('--preset')
        p.add_argument('--params')
        p.add_argument('--set', action='append')
        if name == 'build':
            p.add_argument('--out')
            p.add_argument('--skip-checks', action='store_true')
            p.add_argument('--json-progress', action='store_true', help='progress as JSON lines (for the add-in)')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'presets':
            for fam in registry.families():
                for n, p in registry.presets(fam).items():
                    print(f'{fam:6s} {n:16s} {p.get("template", "")}  {p.get("title", "")}')
            return 0
        if a.cmd == 'schema':
            js = json.dumps(registry.schema(), indent=1, ensure_ascii=False)
            if a.out:
                with open(a.out, 'w', encoding='utf-8') as fh:
                    fh.write(js)
            else:
                print(js)
            return 0
        if a.cmd == 'customer':
            from .customer import brief_to_spec
            coupler = dict(zip(('pin_d', 'pin_cc', 'ear_inside'), a.pin)) if a.pin else a.coupler
            r = brief_to_spec(dict(type=a.type, machine_t=a.machine, coupler=coupler, width=a.width, volume_l=a.volume,
                                   basis=a.basis, edge=a.edge, wear=a.wear, slope_deg=a.slope))
            out = {k: r[k] for k in ('preset', 'cls', 'overrides', 'notes', 'warnings', 'figures')}
            out['tag'] = r['spec']['tag']
            if a.build:
                from .pipeline import run
                summary, _ = run(r['spec'], a.build, log=print)
                out['build'] = dict(status=summary['status'], out=os.path.abspath(a.build), checks=summary['checks'])
            print(json.dumps(out, indent=1, ensure_ascii=False))
            return 0 if not a.build or out['build']['status'] != 'FAIL' else 2
        fam, spec = _spec(a)
        if a.cmd == 'resolve':
            print(json.dumps(spec, indent=1, ensure_ascii=False))
            return 0
        if a.cmd == 'size':
            from .sizing import size_to_volume
            r = size_to_volume(spec, a.target, basis=a.basis or registry.get(spec, 'sizing.basis') or 'heaped',
                               vary=a.vary or registry.get(spec, 'sizing.vary') or 'width', log=print)
            print(json.dumps({k: r[k] for k in ('vary', 'value', 'basis', 'volume_l', 'converged', 'warnings')}, ensure_ascii=False))
            return 0 if r['converged'] else 2
        if a.cmd == 'check':                    # geometry + capacity only (a few seconds): what the dialog's Check shows
            from .pipeline import family_module
            q = family_module(fam).quick(spec)
            out = dict(tag=spec['tag'], meta={k: round(v, 2) for k, v in q['meta'].items()}, mass_kg=q['mass_kg'],
                       capacity=q['capacity'], warnings=q['warnings'], notes=q['notes'])
            print(json.dumps(out, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
            return 0
        from .pipeline import run
        out = a.out or os.path.join(os.getcwd(), f'{spec["tag"]}_{spec["rev"]}')
        if a.json_progress:
            log = lambda msg: print(json.dumps({'progress': msg}, ensure_ascii=False), flush=True)
        else:
            log = print
        summary, _ = run(spec, out, do_checks=not a.skip_checks, log=log)
        summary['out'] = os.path.abspath(out)
        print(json.dumps({'summary': summary}, ensure_ascii=False) if a.json_progress else json.dumps(summary, indent=1, ensure_ascii=False))
        return 2 if summary['status'] == 'FAIL' else 0
    except registry.SpecError as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False) if getattr(a, 'json_progress', False) else f'error: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
