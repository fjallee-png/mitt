"""Swedish Windows: paths and tags with å ä ö (Filip 2026-12-03: the installer turned Ö into a division sign).
The rules are in bucketgen/textsafe.py; these tests hold the engine, the add-in bridge and the installer to them."""
import glob
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bucketgen import registry                       # noqa: E402
from bucketgen.textsafe import ascii_name             # noqa: E402


def test_ascii_name():
    assert ascii_name('08 S60 öra') == '08_S60_ora'
    assert ascii_name('PL1600_GÖTEBORG') == 'PL1600_GOTEBORG'
    assert ascii_name('Sållstång ÅÄÖ åäö') == 'Sallstang_AAO_aao'
    assert ascii_name('Kåre Ørsted é') == 'Kare_Orsted_e'
    assert ascii_name('PL1800_S70') == 'PL1800_S70'                 # ASCII names never change


def test_build_in_a_swedish_folder(tmp_path):
    """A full build (every check) into 'Ritningar Övrigt/Kunder åäö', tag with Ö: every file name ASCII, the STEP written
    and read back through OpenCascade, the DXF labels keep their å ä ö, the Fusion mock passes."""
    from bucketgen.pipeline import run
    from bucketgen.geom.occ_util import read_step, solids
    out = tmp_path / 'Ritningar Övrigt' / 'Kunder åäö ÅÄÖ'
    fam, spec = registry.resolve(preset='TAND5T_S40', overrides={'tag': 'TAND_GÖTEBORG'})
    summary, B = run(spec, str(out))
    assert summary['status'] in ('OK', 'WARN') and summary['file_tag'] == 'TAND_GOTEBORG'
    assert B.report['checks']['fusion_mock']['status'] == 'OK'
    names = [os.path.relpath(p, out) for p in glob.glob(str(out / '**' / '*'), recursive=True) if os.path.isfile(p)]
    assert names and all(n.isascii() for n in names), [n for n in names if not n.isascii()]
    step = out / 'TAND_GOTEBORG_r1.step'
    assert step.exists() and len(solids(read_step(str(step)))) == len([p for p in B.parts.values() if not p.placeholder])
    assert not glob.glob(str(out / '_bg_occ_*'))                    # no temporary file left behind
    dxf = glob.glob(str(out / 'flats' / '*_06_Sidoslit_*.dxf'))[0]
    txt = open(dxf, encoding='utf-8', errors='replace').read()
    assert 'TAND_GÖTEBORG' in txt or 'TAND_G\\U+00D6TEBORG' in txt  # the label keeps the tag as typed


def test_addin_reads_settings_with_a_bom(tmp_path, monkeypatch):
    """Windows PowerShell 5 / Notepad write UTF-8 with a BOM; a Python path under a user folder with ö."""
    sys.path.insert(0, os.path.join(ROOT, 'fusion_addin', 'BucketGen'))
    from bgaddin import engine
    py = tmp_path / 'Användare Björn' / 'python.exe'
    py.parent.mkdir()
    py.write_text('')
    f = tmp_path / 'settings.json'
    f.write_bytes(b'\xef\xbb\xbf' + json.dumps({'python': str(py), 'engine_root': str(tmp_path), 'out_root': str(tmp_path / 'Ö')},
                                               ensure_ascii=False).encode('utf-8'))
    monkeypatch.setattr(engine, 'SETTINGS', str(f))
    s = engine.settings()
    assert s['python'] == str(py) and engine._env(s)['PYTHONUTF8'] == '1'


def test_installer_is_ascii_and_utf8():
    """Windows PowerShell 5 reads a .ps1 without a BOM as ANSI: the script must be ASCII. It must make the console and
    Python agree on UTF-8, and write settings.json without a BOM."""
    src = open(os.path.join(ROOT, 'install', 'install_windows.ps1'), 'rb').read()
    assert src.isascii()
    s = src.decode('ascii')
    assert '[Console]::OutputEncoding = $Utf8' in s and "$env:PYTHONUTF8 = '1'" in s
    assert 'WriteAllText' in s and 'Set-Content -Encoding UTF8' not in s
