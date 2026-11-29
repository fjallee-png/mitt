"""Direct pin-on ears (away work 2026-11-29, custom list point 2): drafted from the machine's pin, c/c and stick width."""
from bucketgen import registry
from bucketgen.families.s_ears import pin_on_ear


def test_pin_on_ear_proportions():
    e = pin_on_ear(80, 500)
    assert e['boss_r'] == 80 and e['seat_v'] == 140.0 and e['hole_d'] == 80.5
    assert e['length'] == 660.0                          # c/c + 2 R
    small = pin_on_ear(40, 300)
    assert small['boss_r'] == 45.0                       # pin / 2 + 25 when larger than the pin
    assert pin_on_ear(60, 400, pin_height=40)['seat_v'] == 65.0   # never below the boss + 5


def test_pin_on_build_va(tmp_path):
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'coupler.type': 'PIN_ON', 'coupler.pin_d': 60, 'coupler.pin_cc': 420,
                                                                'coupler.ear_inside': 300, 'tag': 'VA_PIN'})
    summary, B = run(spec, str(tmp_path))
    c = B.report['checks']['coupler']
    assert c['status'] == 'OK' and c['inside'] == 300.0 and c['pin_cc'] == 420.0 and c['ligament'] >= 29.5
    assert B.report['checks']['holes']['status'] == 'OK'
    assert '08 Öra H' in B.parts and '08 Öra V' in B.parts             # VA names its ears without the class
    assert summary['status'] in ('OK', 'WARN')


def test_pin_on_needs_the_machine_data():
    import pytest
    from bucketgen.families.va.geometry import VAGeometry
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'coupler.type': 'PIN_ON', 'coupler.pin_cc': 420})
    with pytest.raises(ValueError, match='pin_d'):
        VAGeometry(spec)
