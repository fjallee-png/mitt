"""VA family: VA900 stor preset against the shop's Part Databas files (tests/goldens/va900_stor). ~60 s."""
import math
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from bucketgen import registry, pipeline        # noqa: E402


@pytest.fixture(scope='module')
def va_build():
    out = os.path.join(ROOT, 'out', 'pytest_va900')
    fam, spec = registry.resolve(preset='VA900_stor')
    summary, B = pipeline.run(spec, out, do_checks=True)
    return summary, B, out


def test_va900_builds_with_all_checks_ok(va_build):
    import json, glob
    summary, B, out = va_build
    for k in ('clash', 'plate_fit', 'holes', 'coupler', 'fusion_mock'):
        assert summary['checks'][k] == 'OK', k
    # the only open condition: the roof bend on R10/V80 is at the tools' 100 t/m rating (99 t/m at typical S355, 121 at max)
    rep = json.load(open(os.path.join(out, '%s_%s_report.json' % (B.tag, B.rev))))
    flagged = [b for b in rep['checks']['bends']['bends'] if b['notes']]
    assert [b['part'] for b in flagged] == ['02 Tak'] and 'tool rating 100 t/m' in flagged[0]['notes'][0]
    assert rep['checks']['coupler']['L1_inside'] == 452.0 and abs(rep['checks']['coupler']['L3_pin_cc'] - 600.0) < 1e-3
    m = B.meta
    assert abs(m['over_sidoskar_front'] - 905.6) < 1e-6                     # Filip's width definition
    assert abs(m['svep_front'] - 875.6) < 0.3                                # shop svep flat 875.60 at the front edge
    assert abs(m['Ri'] - 575.0) < 0.1 and abs(m['ear_cc'] - 600.0) < 1e-6


def test_va900_flats_match_the_shop_files(va_build):
    from compare_va import compare
    summary, B, out = va_build
    rows, fails = compare(out)
    assert not fails, fails
    h = {r['part']: r['hausdorff_mm'] for r in rows}
    assert h['03_Sida'] < 0.05          # tilted side develops back to the shop's true shape
    assert h['06_Sidoslit'] < 0.1
    assert h['08_S70_ora'] < 0.01
    assert h['VM_Valsmall'] < 0.5
    assert h['12_Sidoskar'] < 5.0 and h['01_Svep'] < 6.0 and h['02_Tak'] < 10.0     # explained differences (compare_va.EXPLAINED)


def test_va900_svep_notches_and_skar_flush(va_build):
    summary, B, out = va_build
    G = B.geometry
    sv = next(f for f in B.flats if f.det == '01')
    assert sv.report['roll_notches'] == 19 and abs(sv.report['notch_pitch'] - 50.6) < 0.05     # as "va 900 stor svep ny"
    th = B.spec['thickness']
    assert th['skar'] == th['svep'] + th['slitlist']                         # flush with the floor and the ribs
    assert abs(G.tpl['sidoslit_proud'] - th['slitlist']) < 0.05              # sidoslit flush with the ribs
    tilt = math.degrees(math.atan(math.hypot(G.b, G.c)))
    assert abs(tilt - 1.834) < 0.002


def test_va900_cross_ribs_follow_filips_layout(va_build):
    """Cross ribs, Hardox 500: the first 100 behind the skär, 60 between, to the end of the svep radius (Filip 2026-11-27)."""
    summary, B, out = va_build
    G, wr = B.geometry, B.spec['wear_ribs']
    s0 = [a for a, b in G.rib_s]
    assert s0[0] == wr['first_gap'] and all(abs(b_ - a_ - (G.rib_w + wr['gap'])) < 1e-9 for a_, b_ in zip(s0, s0[1:]))
    s_end = G.Yc + (G.Ri + G.T_SV) * math.pi / 2
    assert G.rib_s[-1][1] <= s_end < G.rib_s[-1][1] + wr['gap'] + G.rib_w
    assert B.spec['materials']['13'] == 'Hardox 500' and B.spec['materials']['07'] == 'Hardox 500'
    ribs = [f for f in B.flats if f.det == '13']
    assert G.rib_w == 80.0 and len(ribs) == len(G.ribs) == 12            # shop rule t20 -> 80 wide, 60 spacer
