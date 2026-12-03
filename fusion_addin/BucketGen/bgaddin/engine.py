"""Talks to the BucketGen engine, which runs in its own Python (never inside Fusion's): schema, check and build.

The build streams JSON lines ({"progress": ...} then {"summary": ...}); a reader thread queues them and the add-in pumps
adsk.doEvents() between reads so Fusion stays responsive. All Fusion API calls stay on the main thread.
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS = os.path.join(HERE, 'settings.json')
NO_WINDOW = 0x08000000 if sys.platform == 'win32' else 0          # CREATE_NO_WINDOW: no console flashing up


class EngineError(RuntimeError):
    pass


def settings():
    if not os.path.exists(SETTINGS):
        raise EngineError('settings.json is missing next to the add-in. Run install\\install_windows.ps1 from the BucketGen '
                          'repository (it creates the Python environment and this file), or copy settings.example.json.')
    with open(SETTINGS, encoding='utf-8-sig') as fh:      # Windows PowerShell 5 and Notepad may write a BOM
        s = json.load(fh)
    for k in ('python', 'engine_root', 'out_root'):
        if not s.get(k):
            raise EngineError('settings.json: "%s" is not set' % k)
    if not os.path.exists(s['python']):
        raise EngineError('settings.json: python not found at %s' % s['python'])
    return s


def _env(s):
    env = dict(os.environ)
    env['PYTHONPATH'] = s['engine_root'] + os.pathsep + env.get('PYTHONPATH', '')
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'                       # every file the engine opens is UTF-8, whatever the Windows code page
    for k in ('PYTHONHOME',):                     # Fusion's own Python must not leak into the engine's
        env.pop(k, None)
    return env


def _run(s, args, timeout=600):
    r = subprocess.run([s['python'], '-m', 'bucketgen'] + args, cwd=s['engine_root'], env=_env(s), capture_output=True,
                       text=True, encoding='utf-8', timeout=timeout, creationflags=NO_WINDOW)
    if r.returncode not in (0, 2):
        raise EngineError((r.stderr or r.stdout or 'engine failed').strip()[-2000:])
    return r.stdout


def schema(s):
    return json.loads(_run(s, ['schema'], timeout=120))


def check(s, job_path):
    out = _run(s, ['check', '--params', job_path], timeout=300)
    return json.loads(out.strip().splitlines()[-1])


def build(s, job_path, out_dir, on_progress, pump, cancelled):
    """Run a build; on_progress(msg) for each progress line; pump() keeps Fusion alive; cancelled() -> bool.
    Returns the summary dict."""
    p = subprocess.Popen([s['python'], '-m', 'bucketgen', 'build', '--params', job_path, '--out', out_dir, '--json-progress'],
                         cwd=s['engine_root'], env=_env(s), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding='utf-8', creationflags=NO_WINDOW)
    q = queue.Queue()

    def reader(stream, tag):
        for line in iter(stream.readline, ''):
            q.put((tag, line.rstrip('\n')))
        q.put((tag, None))
    threading.Thread(target=reader, args=(p.stdout, 'out'), daemon=True).start()
    threading.Thread(target=reader, args=(p.stderr, 'err'), daemon=True).start()
    summary, err, done = None, [], 0
    while done < 2:
        if cancelled():
            p.kill()
            raise EngineError('build cancelled')
        try:
            tag, line = q.get(timeout=0.05)
        except queue.Empty:
            pump()
            continue
        if line is None:
            done += 1
            continue
        if tag == 'err':
            err.append(line)
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if 'progress' in msg:
            on_progress(msg['progress'])
        elif 'summary' in msg:
            summary = msg['summary']
        elif 'error' in msg:
            err.append(msg['error'])
        pump()
    p.wait()
    if summary is None:
        raise EngineError('\n'.join(err[-30:]) or 'the engine stopped without a summary')
    return summary


def write_job(job, folder):
    os.makedirs(folder, exist_ok=True)
    fn = os.path.join(folder, '%s_%s_job.json' % (job.get('tag', 'bucket'), job.get('rev', 'r1')))
    with open(fn, 'w', encoding='utf-8') as fh:
        json.dump(job, fh, indent=1, ensure_ascii=False)
    return fn


def timestamp():
    return time.strftime('%Y%m%d-%H%M%S')
