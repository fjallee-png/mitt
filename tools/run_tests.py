"""Run the test suite in parallel: one pytest process per test file, the same tests as `python -m pytest tests` (filler 9).

    python tools/run_tests.py [--jobs N] [-k EXPR] [tests/test_x.py ...]

Files start longest first, by the last run's times (out/test_times.json); a failing file's pytest output is printed in
full. Exit code 0 when every file passes. The suite in series takes about 10 minutes; this runner, on 4 cores, about 3.
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMES = os.path.join(ROOT, 'out', 'test_times.json')


def run(path, extra):
    t = time.time()
    r = subprocess.run([sys.executable, '-m', 'pytest', path, '-q', '-p', 'no:cacheprovider'] + extra, cwd=ROOT,
                       capture_output=True, text=True)
    return path, r.returncode, time.time() - t, r.stdout + r.stderr


def counts(out):
    """'3 passed', '1 failed, 2 passed' ... from pytest's last summary line."""
    last = [ln for ln in out.strip().splitlines() if re.search(r'\d+ (passed|failed|error|skipped|deselected)', ln)]
    return last[-1].strip('= ').split(' in ')[0] if last else '?'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    ap.add_argument('-k', default=None)
    ap.add_argument('files', nargs='*')
    a = ap.parse_args()
    files = a.files or sorted(glob.glob(os.path.join(ROOT, 'tests', 'test_*.py')))
    try:
        with open(TIMES, encoding='utf-8') as fh:
            prev = json.load(fh)
    except (OSError, ValueError):
        prev = {}
    files.sort(key=lambda f: -prev.get(os.path.basename(f), 0.0))
    extra = ['-k', a.k] if a.k else []
    t0, bad, times = time.time(), [], dict(prev)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(run, f, extra) for f in files]
        for fu in cf.as_completed(futs):
            path, code, dt, out = fu.result()
            name = os.path.basename(path)
            times[name] = round(dt, 1)
            ok = code in (0, 5)                                   # 5: nothing collected (a -k filter)
            print('%-28s %6.1f s  %s%s' % (name, dt, counts(out), '' if ok else '   FAILED'), flush=True)
            if not ok:
                bad.append((name, out))
    os.makedirs(os.path.dirname(TIMES), exist_ok=True)
    with open(TIMES, 'w', encoding='utf-8') as fh:
        json.dump(times, fh, indent=1, sort_keys=True)
    for name, out in bad:
        print('\n' + '=' * 30 + ' ' + name + ' ' + '=' * 30 + '\n' + out)
    print('TESTS: %d files, %d failed, %.0f s on %d jobs' % (len(files), len(bad), time.time() - t0, a.jobs))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
