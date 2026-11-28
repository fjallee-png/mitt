"""The snapshot comparison (tools/snapshot.py) flags real changes and passes identical builds. Fast: no build."""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import snapshot as S  # noqa: E402


def _snap():
    return json.load(open(os.path.join(S.SNAP, 'tand5.json'), encoding='utf-8'))


def test_identical_passes():
    s = _snap()
    assert S.compare(s, copy.deepcopy(s)) == []


def test_changes_are_flagged():
    s = _snap()
    part = next(iter(s['parts']))
    flat = next(k for k, v in s['flats'].items() if 'area' in v)
    cases = [
        lambda n: n['parts'][part].__setitem__('volume_cm3', n['parts'][part]['volume_cm3'] * 1.01),   # +1 % volume
        lambda n: n['parts'][part].__setitem__('centroid', [c + 1.0 for c in n['parts'][part]['centroid']]),
        lambda n: n['flats'][flat].__setitem__('ext', [n['flats'][flat]['ext'][0] + 0.8, n['flats'][flat]['ext'][1]]),
        lambda n: n['flats'][flat].__setitem__('holes', n['flats'][flat]['holes'] + [5.0]),
        lambda n: n['flats'].pop(flat),
        lambda n: n['checks'].__setitem__('clash', 'FAIL'),
    ]
    for mutate in cases:
        n = copy.deepcopy(s)
        mutate(n)
        assert S.compare(s, n), mutate


def test_within_tolerance_passes():
    s = _snap()
    n = copy.deepcopy(s)
    part = next(iter(n['parts']))
    n['parts'][part]['volume_cm3'] *= 1.002                       # 0.2 % < 0.5 %
    n['parts'][part]['centroid'] = [c + 0.3 for c in n['parts'][part]['centroid']]
    assert S.compare(s, n) == []


def test_every_case_has_a_snapshot():
    for c in S.CASES:
        assert os.path.exists(os.path.join(S.SNAP, c[0] + '.json')), c[0]
