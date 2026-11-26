#!/usr/bin/env python3
"""PL 'utan rör' grading buckets: one command builds the assembly STEP, ready-to-cut flat DXFs, stycklista, report and
Fusion 360 package, then runs the clash check and the Fusion mock test.

  python3 run.py --width 1600                                   # PL1600 profile + S60, cutter 1600 (r1 behaviour)
  python3 run.py --model PL1800 --clear-tips 1800 --rev r1      # PL1800 (pl 1800 s70 ny) + S70, 1800 between sidoslit tips
Options: --ledge 10  --ri-roof 16 --k-roof 0.33  --ri-hm 25 [--k-hm (DIN 6935)]  --det5-deg 30 (PL1800)  --skip-checks
"""
import argparse, os, sys, subprocess, json, shutil, zipfile
ROOT = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(ROOT, 'lib')
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--model', default='PL1600', choices=['PL1600', 'PL1800'], help='PL1600 (MALL profile + S60) or PL1800 (pl 1800 s70 ny + S70)')
ap.add_argument('--width', type=float, help='cutting width = cutter length = width over the sidoslit outer planes at the cutter front edge [mm]')
ap.add_argument('--clear-tips', type=float, help='nominal width = clear width between the sidoslit inner faces at their bottom tips [mm]')
ap.add_argument('--det5-deg', type=float, default=30.0, help='PL1800: Det 5 bend angle [deg] (template set: 30)')
ap.add_argument('--tag', help='file prefix (default PL<width>)')
ap.add_argument('--rev', default='r1', help='revision tag in file names (default r1)')
ap.add_argument('--out', help='output folder (default ./<tag>_<rev>)')
ap.add_argument('--ledge', type=float, default=10.0, help='sweep edge outside the side plates and half-moon flanges [mm]')
ap.add_argument('--ri-roof', type=float, default=16.0); ap.add_argument('--k-roof', type=float, default=0.33)
ap.add_argument('--ri-hm', type=float, default=25.0); ap.add_argument('--k-hm', type=float, help='half-moon K (default: DIN 6935 for Ri/t)')
ap.add_argument('--skip-checks', action='store_true')
a = ap.parse_args()
if (a.width is None) == (a.clear_tips is None): ap.error('give exactly one of --width or --clear-tips')
if a.k_hm is None and a.model == 'PL1600': a.k_hm = 0.45
nominal = a.width if a.width is not None else a.clear_tips
tag = a.tag or ('PL%d' % round(nominal) + ('_S70' if a.model == 'PL1800' else ''))
out = os.path.abspath(a.out or os.path.join(os.getcwd(), f'{tag}_{a.rev}'))
os.makedirs(out, exist_ok=True)
env = dict(os.environ, PL_LEDGE=repr(a.ledge), PL_RI_ROOF=repr(a.ri_roof), PL_K_ROOF=repr(a.k_roof), PL_RI_HM=repr(a.ri_hm),
           PLB_REV=a.rev, PLB_DATA=os.path.join(ROOT, 'data'), PLB_LIB=LIB, PLB_MODEL=a.model, PL_DET5_DEG=repr(a.det5_deg))
for k_ in ('PL_WCUT', 'PL_CLEAR_TIPS', 'PL_K_HM'): env.pop(k_, None)
if a.width is not None: env['PL_WCUT'] = repr(a.width)
else: env['PL_CLEAR_TIPS'] = repr(a.clear_tips)
if a.k_hm is not None: env['PL_K_HM'] = repr(a.k_hm)
what = f'cutting width {a.width:.1f} mm' if a.width is not None else f'{a.clear_tips:.1f} mm between the sidoslit tips'
print(f'Building {tag} ({a.model}, {a.rev}) at {what} -> {out}', flush=True)
subprocess.run([sys.executable, os.path.join(LIB, 'plb_export.py'), out, tag], env=env, check=True, stdout=subprocess.DEVNULL)
fz = os.path.join(out, 'fusion')
shutil.copytree(os.path.join(ROOT, 'fusion', 'PL_bucket_builder'), os.path.join(fz, 'PL_bucket_builder'), dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__'))
open(os.path.join(fz, 'README.txt'), 'w', encoding='utf-8').write(
    open(os.path.join(ROOT, 'fusion', 'README_template.txt'), encoding='utf-8').read().replace('{TAG}', tag).replace('{REV}', a.rev)
    .replace('{TITLE}', 'utan rör + S70' if a.model == 'PL1800' else 'utan rör + S60').replace('{COUPLER}', 'S70' if a.model == 'PL1800' else 'S60'))
checks = {}
if not a.skip_checks:
    r = subprocess.run([sys.executable, os.path.join(LIB, 'plb_clash.py'), os.path.join(out, f'{tag}_clash.json')], env=env, capture_output=True, text=True)
    checks['clash'] = json.load(open(os.path.join(out, f'{tag}_clash.json')))
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'test', 'runmock.py'), os.path.join(fz, f'{tag}_parts.json'),
                        os.path.join(fz, 'PL_bucket_builder', 'PL_bucket_builder.py')], env=env, capture_output=True, text=True)
    checks['fusion_mock'] = [l for l in r.stdout.splitlines() if l.startswith(('MOCK_RESULT', '  OFF', 'Placement'))]
def zipdir(src, dst):
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(src):
            if '__pycache__' in d: continue
            for f in fs: z.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), src))
zipdir(os.path.join(out, 'flats'), os.path.join(out, f'{tag}_{a.rev}_flats.zip'))
zipdir(fz, os.path.join(out, f'{tag}_{a.rev}_fusion.zip'))
rep = json.load(open(os.path.join(out, f'{tag}_report.json')))
summary = dict(tag=tag, model=a.model, rev=a.rev, width=rep['meta'].get('W_cut'), clear_tips=rep['meta'].get('clear_tips'),
               mass_kg=rep['mass_total'], parameters=rep['meta'],
               bent_side=rep.get('03 Sida med bockad halvmåne'), checks=checks,
               deliverables=[f'{tag}_{a.rev}.step', f'{tag}_{a.rev}_flats.zip', f'{tag}_{a.rev}_fusion.zip', f'flats/{tag}_{a.rev}_stycklista.csv'])
json.dump(summary, open(os.path.join(out, f'{tag}_summary.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False))
