"""The customer level (round 54, bucketgen/customer.py): a brief in a customer's words -> a buildable bucket. ~60 s."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bucketgen import registry                                 # noqa: E402
from bucketgen.customer import brief_to_spec, class_for_machine  # noqa: E402


def test_class_for_machine_by_the_load_table():
    """S-standard load table (library/couplers.json, round 12), S30 to 1 t and S30/180 to 2 t as the SRF plate table."""
    got = {t: class_for_machine(t) for t in (0.8, 1.5, 3, 6, 6.5, 9, 11, 14, 18, 25, 35, 60, 70)}
    assert got == {0.8: 'S30', 1.5: 'S30/180', 3: 'S40', 6: 'S40', 6.5: 'S40/240', 9: 'S45', 11: 'S45', 14: 'S60', 18: 'S60',
                   25: 'S70', 35: 'S80', 60: 'S90', 70: 'S90'}
    with pytest.raises(registry.SpecError, match='beyond the S couplers'):
        class_for_machine(80)


def test_tandskopa_for_an_8t_machine_grows_the_5t_profile():
    """No S45 tandskopa preset: TAND5T_S40's profile grown by the cube root of the machine weight (8 / 4.5 t), not
    TAND1200_S60's kept (562 kg for an 8 t machine)."""
    r = brief_to_spec(dict(type='tand', machine_t=8))
    f = r['figures']
    assert r['preset'] == 'TAND5T_S40' and r['cls'] == 'S45' and r['spec']['coupler']['size'] == 'S45'
    assert any('Profile grown x1.211 from TAND5T_S40' in n for n in r['notes'])
    assert 280 < f['mass_kg'] < 350 and 420 < f['heaped_2to1_l'] < 490, f
    assert abs(r['spec']['profile']['Ri'] - 360.0 * 1.211) < 0.5


def test_volume_on_the_suppliers_basis_solves_the_width():
    r = brief_to_spec(dict(type='tand', machine_t=14, volume_l=700))
    assert r['preset'] == 'TAND1200_S60' and r['cls'] == 'S60' and r['overrides'] == {}
    assert abs(r['figures']['heaped_2to1_l'] - 700) < 3.5 and 1100 < r['figures']['width'] < 1150, r['figures']


def test_planeringsskopa_on_s40_takes_the_class_scale_and_light_plates():
    """PL1200_S45 at the shop's S40 profile scale 0.7 with the light S40 plates (2-3.5 t, the SRF-fitted plate table)."""
    r = brief_to_spec(dict(type='planering', machine_t=3, width=1100))
    s = r['spec']
    assert r['preset'] == 'PL1200_S45' and r['cls'] == 'S40' and s['profile']['scale'] == 0.7 and s['width'] == 1100
    assert (s['thickness']['svep'], s['thickness']['sida'], s['thickness']['skar']) == (5.0, 4.0, 12.0)
    assert s['coupler'] == dict(s['coupler'], type='S_GRIND', size='S40') and s['keps']['enabled'] is False
    assert 100 < r['figures']['mass_kg'] < 140, r['figures']
    r = brief_to_spec(dict(type='planering', machine_t=6.5), quick=False)      # S40/240: no plate row, the S45 plates
    assert r['cls'] == 'S40/240' and r['spec']['profile']['scale'] == 0.75 and r['spec']['thickness']['skar'] == 20.0


def test_profilskopa_slope_and_refusals():
    r = brief_to_spec(dict(type='profil', coupler='S45', slope_deg=45, width=300), quick=False)
    assert r['preset'] == 'PROFIL_S45' and r['spec']['lean_deg'] == 45.0 and r['spec']['width'] == 300.0
    for brief, msg in ((dict(type='spade'), 'type: one of'), (dict(type='tand', width=900, volume_l=500), 'not both'),
                       (dict(type='tand', slope_deg=45), 'for a profilskopa'), (dict(type='profil', slope_deg=30), '0-50'),
                       (dict(type='tand', coupler='S55'), 'coupler: one of'),
                       (dict(type='tand', coupler={'pin_d': 60}), 'pin diameter, pin c/c and ear inside')):
        with pytest.raises(registry.SpecError, match=msg):
            brief_to_spec(brief, quick=False)


def test_customer_command_line():
    out = subprocess.run([sys.executable, '-m', 'bucketgen', 'customer', '--type', 'kabel', '--machine', '4'], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    assert r['preset'] == 'KABEL450_S60' and r['cls'] == 'S40' and r['tag'] == 'KABEL450_S40'
    assert any('No kabelskopa for S40' in n for n in r['notes'])


def test_planeringsskopa_keps_on_and_off():
    """Round 55: the keps is a baseline choice. S60 with keps is PL1600_S60 as it stands; without it the shop's own
    S_GRIND S60 plates; S30 has none; a tandskopa refuses the field."""
    r = brief_to_spec(dict(type='planering', machine_t=14, keps=True), quick=False, grow=False)
    assert r['preset'] == 'PL1600_S60' and r['overrides'] == {} and r['spec']['keps']['enabled'] is True
    r = brief_to_spec(dict(type='planering', machine_t=14, keps=False), quick=False, grow=False)
    assert r['spec']['keps']['enabled'] is False and r['spec']['coupler']['type'] == 'S_GRIND'
    assert r['spec']['coupler']['size'] == 'S60'
    r = brief_to_spec(dict(type='planering', machine_t=3, keps=True), quick=False, grow=False)
    assert r['cls'] == 'S40' and r['spec']['keps']['enabled'] is True
    for brief, msg in ((dict(type='planering', machine_t=0.8, keps=True), 'from S40 up'),
                       (dict(type='tand', machine_t=14, keps=True), 'planeringsskopa')):
        with pytest.raises(registry.SpecError, match=msg):
            brief_to_spec(brief, quick=False)


def test_narrow_type_widened_to_the_class_ears():
    """Round 55 (customer range): a kabelskopa on S70-S90 gets at least the ears' span + 58 (KABEL450_S60's spare);
    the S60 kabel stays 450; a width given below it is refused with the least width."""
    from bucketgen.customer import _ear_width
    assert [_ear_width(dict(coupler=dict(type='S_GRIND', size=c))) for c in ('S60', 'S70', 'S80', 'S90')] == [450, 570, 720, 900]
    assert brief_to_spec(dict(type='kabel', machine_t=14), quick=False)['spec']['width'] == 450.0
    r = brief_to_spec(dict(type='kabel', machine_t=35), quick=False)
    assert r['spec']['width'] == 720.0 and any('Width raised' in n for n in r['notes'])
    with pytest.raises(registry.SpecError, match='at least 570 mm'):
        brief_to_spec(dict(type='kabel', machine_t=25, width=500), quick=False)
