"""Filler 4: the volumes and widths as reported - the 2:1 heap beside ISO 7451's 1:1, the assembly sheet's ordered width,
and the Fusion dialog's Check and build lines on both engines (a VA showed the PL's three widths as 0.0). ~15 s."""
import copy
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bucketgen import registry        # noqa: E402


def _quick(preset):
    from bucketgen.pipeline import family_module
    fam, s = registry.resolve(preset=preset)
    return family_module(fam).quick(copy.deepcopy(s))


def test_2to1_heap_is_struck_plus_half_the_iso_heap():
    """The 2:1 heap (CECE; SRF's and the drafts' basis) is the ISO 1:1 heap at half the height: half its volume. Round 51
    compared TAND1200_S60 on that basis by hand: 751 l (the draft says 731)."""
    for preset in ('PROFIL_S30', 'TAND900_S60'):
        cap = _quick(preset)['capacity']
        assert abs(cap['heaped_2to1_l'] - (cap['struck_l'] + cap['heap_l'] / 2)) <= 0.1, cap
        assert cap['struck_l'] < cap['heaped_2to1_l'] < cap['heaped_l']
    cap = _quick('TAND1200_S60')['capacity']
    assert abs(cap['heaped_2to1_l'] - 751.1) < 0.5, cap


def test_assembly_sheet_names_the_ordered_width():
    """The width as ordered comes first on the sheet, with how it is measured; the S60 tandskopor's 1200 clear between the
    sidoslit tips (round 51) is listed; a bucket without a sidoskär says 'sidorna'."""
    from bucketgen.export.pdf import main_dims
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND1200_S60')
    d = main_dims('va', s, VAGeometry(s).meta())
    assert d[0] == 'Nominell bredd 1200 mm: fritt mellan sidoslitarnas spetsar', d
    assert 'Fritt mellan sidoslitarnas spetsar 1200.0 mm' in d
    fam, s = registry.resolve(preset='GALLER_S45')
    d = main_dims('va', s, VAGeometry(s).meta())
    assert d[0].startswith('Nominell bredd') and d[0].endswith('över sidorna vid svepets framkant'), d
    assert not any('sidoslitarnas' in x or 'sidoskär' in x for x in d), d
    d = main_dims('pl', {'width': 1600.0, 'width_def': 'cutting'}, {'W_cut': 1600.0, 'clear_tips': 1572.4, 'clear_lip': 1500.0})
    assert d[0] == 'Nominell bredd 1600 mm: skärbredd (skärets längd)' and len(d) == 4


def _addin():
    sys.path.insert(0, os.path.join(ROOT, 'bucketgen', 'testing'))
    import addin_mock
    addin_mock.install()
    spec = importlib.util.spec_from_file_location('BucketGen_fmt', os.path.join(ROOT, 'fusion_addin', 'BucketGen', 'BucketGen.py'))
    BG = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(BG)
    return BG


def test_dialog_lines_on_both_engines():
    """Check and build lines: a PL keeps its three widths; a VA shows its own (over the sidoskär, between the sidoslit
    tips, inside at the front), never the PL's as 0.0; the build line says the width as ordered and how it is measured;
    both volumes; an engine without the 2:1 figure still reads."""
    from bucketgen.families.va.geometry import VAGeometry
    BG = _addin()
    fam, s = registry.resolve(preset='TAND1200_S60')
    m = VAGeometry(s).meta()
    cap = dict(struck_l=657.9, heaped_l=844.3, heaped_2to1_l=751.1)
    lines = BG._check_lines(dict(meta=m, capacity=cap, mass_kg=529.1, warnings=['w1']))
    assert lines[0].startswith('Over the sidoskär at the front ') and 'clear between the sidoslit tips 1200.0' in lines[0]
    assert ' 0.0 ' not in lines[0] + ' ' and lines[-1] == '! w1'
    assert lines[2] == 'Volume approx.: struck 658 l, heaped 844 l (ISO 7451, 1:1) / 751 l (2:1, as the suppliers quote)'
    pl = BG._width_line(dict(W_cut=1600.0, clear_tips=1572.4, clear_lip=1500.0))
    assert pl == 'Cutting width 1600.0 | clear tips 1572.4 | clear at lip 1500.0 mm'
    head = BG._result_head(dict(tag='TAND1200_S60', rev='r1', status='OK', mass_kg=529.1, width=None, width_nominal=1200.0,
                                width_def='clear_sidoslit_tips', capacity=cap))
    assert head[1] == 'Mass 529.1 kg, width 1200 mm (clear between the sidoslit tips)', head
    old = BG._result_head(dict(tag='PL1600_S60', rev='r1', status='OK', mass_kg=539.6, width=1600.0,
                               capacity=dict(struck_l=607.1, heaped_l=816.0)))
    assert old[1] == 'Mass 539.6 kg, cutting width 1600.0 mm' and old[2].endswith('(ISO 7451, 1:1)')


def test_customer_sheet_dimensions(tmp_path):
    """Filler 10: the customer's dimension sheet (måttskiss, UTKAST) is written with every build; its pin c/c is the ear
    plates' hole centres (TAND1200_S60: S60 480.25) and the tip to the front pin is the draft's comparison figure (1304,
    round 50); a PL's outline rounds are not taken for pins (PL1600_S60: 480.25, not the 319 of a round's axis)."""
    from bucketgen.pipeline import run, family_module
    from bucketgen.export.customer import pin_centres
    import numpy as np
    fam, s = registry.resolve(preset='TAND1200_S60')
    summary, B = run(s, str(tmp_path / 't1200'), do_checks=False, log=lambda *a, **k: None)
    d = B.customer_dims
    assert abs(d['pin_cc'] - 480.25) < 0.05 and abs(d['tip_front_pin'] - 1304.3) < 1.0, d
    assert abs(d['B'] - 1244.4) < 1.0 and abs(d['D'] - 1371.6) < 1.0 and abs(d['H'] - 1101.3) < 1.0, d
    assert (tmp_path / 't1200' / 'TAND1200_S60_r1_mattskiss.pdf').stat().st_size > 10000
    assert 'TAND1200_S60_r1_mattskiss.pdf' in summary['deliverables']
    fam, s = registry.resolve(preset='PL1600_S60')
    B = family_module(fam).build(s)
    ear = [p.solid for n, p in B.parts.items() if n.startswith('08')][0]
    pc = pin_centres(ear)
    assert len(pc) == 2 and abs(np.linalg.norm(np.subtract(pc[1], pc[0])) - 480.25) < 0.05, pc
