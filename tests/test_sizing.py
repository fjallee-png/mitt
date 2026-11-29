"""Size to volume (away work, custom list point 5): solve one parameter for an ISO 7451 volume."""
import pytest

from bucketgen import registry
from bucketgen.sizing import size_to_volume


def test_width_for_heaped_volume():
    fam, spec = registry.resolve(preset='PL1600_S60')
    r = size_to_volume(spec, 700, basis='heaped', vary='width')
    assert r['converged'] and abs(r['volume_l'] - 700) <= 0.003 * 700
    assert 1350 < r['value'] < 1500                     # 1600 holds 809 l heaped: a narrower bucket
    assert r['spec']['width'] == r['value'] and r['spec']['sizing_result']['vary'] == 'width'
    assert len(r['iterations']) <= 5


def test_profile_length_for_struck_volume():
    fam, spec = registry.resolve(preset='VA500_S45')
    r = size_to_volume(spec, 400, basis='struck', vary='profile.floor_len')
    assert r['converged'] and abs(r['volume_l'] - 400) <= 1.2
    assert r['spec']['width'] == spec['width']          # the width stays


def test_unreachable_target_warns_at_the_bound():
    fam, spec = registry.resolve(preset='TAND5T_S40')
    r = size_to_volume(spec, 50000, vary='width')
    assert not r['converged'] and r['value'] == 2000.0 and 'outside' in r['warnings'][0]


def test_template_preset_has_no_profile_to_vary():
    fam, spec = registry.resolve(preset='VA900_stor')
    with pytest.raises(registry.SpecError, match='template'):
        size_to_volume(spec, 900, vary='profile.floor_len')
