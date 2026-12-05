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
    import json
    summary, B, out = va_build
    for k in ('clash', 'plate_fit', 'holes', 'coupler', 'fusion_mock'):
        assert summary['checks'][k] == 'OK', k
    # Filip 2026-11-27 (round 8): the roof on R10/V160 (one die setup), 50 t/m against the 100 t/m marking; pins 600.25
    rep = json.load(open(os.path.join(out, '%s_%s_report.json' % (B.tag, B.rev))))
    assert summary['status'] == 'OK' and summary['checks']['bends'] == 'OK'
    assert not [b for b in rep['checks']['bends']['bends'] if b['notes']]
    tak = next(b for b in rep['checks']['bends']['bends'] if b['part'] == '02 Tak')
    assert tak['t_per_m'] <= tak['tool_rating_t_per_m'] and tak['flange'] >= tak['min_flange']
    assert rep['checks']['coupler']['L1_inside'] == 452.0 and abs(rep['checks']['coupler']['L3_pin_cc'] - 600.25) < 1e-3
    m = B.meta
    assert abs(m['over_sidoskar_front'] - 905.6) < 1e-6                     # Filip's width definition
    assert abs(m['svep_front'] - 875.6) < 0.3                                # shop svep flat 875.60 at the front edge
    assert abs(m['Ri'] - 575.0) < 0.1 and abs(m['ear_cc'] - 600.25) < 1e-6         # Open-S nominal (Filip, round 8)


def test_va900_flats_match_the_shop_files(va_build):
    from compare_va import compare
    summary, B, out = va_build
    rows, fails = compare(out)
    assert not fails, fails
    h = {r['part']: r['hausdorff_mm'] for r in rows}
    assert h['03_Sida'] < 0.05          # tilted side develops back to the shop's true shape
    assert h['06_Sidoslit'] < 0.1
    assert h['08_S70_ora'] < 0.01
    ear = next(r for r in rows if r['part'] == '08_S70_ora')['holes']
    assert ear['n_build'] == ear['n_ref'] == 2 and abs(ear['centre_mm'] - 0.25) < 0.002   # only the rear hole: c/c 600.25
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


def test_va_profile_inputs_rebuild_the_stor_template():
    """Profile from inputs (families/va/profile.py): the fitted VA900 stor inputs rebuild the shop's side, sidoskär and
    sidoslit within 1 mm (the sidoskär's front arc is not a true circle in the shop file: best circle 0.42 mm), and the
    bucket built from them matches the template build part by part."""
    import copy
    import json
    import fit_va_profile as F
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.families.va.profile import make_template
    from bucketgen.geom.cad import volume
    t = json.load(open(os.path.join(ROOT, 'bucketgen', 'families', 'va', 'data', 'VA900_stor.json')))
    inp = F.fit_stor(t)
    res = F.compare(t, make_template(dict(inp, thickness=dict(svep=10.0, sida=10.0)), base=t))
    assert max(v['hausdorff'] for v in res.values()) < 1.0 and res['side']['hausdorff'] < 0.25
    fam, s = registry.resolve(preset='VA900_stor')
    s.pop('preset')
    s2 = copy.deepcopy(s)
    s2.update(inp)
    s2['roof'] = dict(s2['roof'], flat_to_bend=None, length=None, flange=140.0)   # the bend-line rule gives the shop's 770
    G0, G1 = VAGeometry(s), VAGeometry(s2)
    assert abs(G1.ROOF_FTB - 770.0) < 0.1 and not G1.square_edges
    for k in G0.parts_ga:
        assert abs(volume(G1.parts_ga[k]) / volume(G0.parts_ga[k]) - 1) < 0.002, k


def test_va500_small_trench_bucket_from_its_drawing():
    """VA500 vinklad (HR 2018) as profile inputs in today's construction: ~15 deg sides from the drawing's svep and roof
    flats, svep 465.6 wide at its front edge, plain S45 ears with the front pin on the roof flange, square-edged plates."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='VA500_S45')
    s.pop('preset')
    G = VAGeometry(s)
    assert 14.5 < G.tilt_deg < 15.1 and G.square_edges
    assert abs(G.widths()['svep_front'] - 465.6) < 0.1
    assert abs(G.EAR_CC - 430.25) < 1e-9 and abs(G.EAR_IN - 292.0) < 1e-9
    pin = G.ear_holes[0][0]
    assert abs(float((pin - G.Q0) @ (-G.d)) - G.T_TAK / 2) < 1e-6          # front pin on the flange's mid-plane
    assert G.Ri == 500.0 and abs(G.tpl['profile']['roof_front'][1] - 962.06) < 0.1
    # Filip round 16: a leg down the roof flange, the flange minus 15, touching it without overlap
    from bucketgen.geom.cad import volume, common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    assert any('leg down the roof flange: 115.8 below the roof top, tapering from 38.0 to 15.0' in n for n in G.notes)
    assert volume(common(G.ear, G.tak)) < 1e-3 and BRepExtrema_DistShapeShape(G.ear, G.tak).Value() < 1e-6


def test_tandskopa_5t_from_the_shop_files_with_teeth():
    """Tandskopa 5 ton (HR) on the VA engine: the profile inputs reproduce the shop's svep flat (1200 developed, 626.8 at
    the front, 600.1 at the roll start, 595.8 at the top) with the tilt of the side drawing's ellipse axis; two-strap
    J200 teeth on the t20 cutter plate, the outermost centred on the sidoslit, the rest evenly spaced (Filip round 19)."""
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.families.va import quick
    fam, s = registry.resolve(preset='TAND5T_S40')
    s.pop('preset')
    G = VAGeometry(s)
    assert abs(G.L_SW - 1200.3) < 1.0 and abs(G.Y0 + 101.15) < 1e-9
    w = G.widths()
    assert abs(w['svep_front'] - 626.8) < 0.3 and abs(w['svep_top'] - 595.8) < 0.3
    assert abs(2 * G.Xout(*G.prof(G.Lf)[0]) - 600.1) < 0.3
    T = G.teeth
    assert T['system'] == 'J200' and T['n'] == 4 and abs(T['Xc'] - G.Xout(-G.L_NOSE, -G.T_SKAR / 2, G.T_SL / 2)) < 1e-9
    assert abs(T['spacing'] - 2 * T['Xc'] / 3) < 1e-9
    assert abs((G.L_NOSE + G.Y0) - 150.71) < 0.05                   # the cutter plate: from the noses to the svep front
    q = quick(s)
    assert 180 < q['mass_kg'] < 215 and 220 < q['capacity']['struck_l'] < 245 and len(G.ribs) == 7   # round 23: S40, t10 ribs
    assert not G.warnings and G.coupler_std['size'] == 'S40'
    # round 21: the cutter plate fills the outer adapters; round 22: one sweeping front edge (R550)
    from bucketgen.geom.cad import bbox
    assert bbox(G.skar)[1][0] >= T['Xc'] + T['adapter']['width'] / 2 - 0.5
    assert s['front']['segs'][1]['r'] == 550.0
    # overnight 1: the roof stiffener (PL Det 5 rule): its flat has the shop's legs 90 / 161, a box under the roof front
    from bucketgen.families.va.flats import flat_takf
    from bucketgen.geom.cad import volume, common
    f5 = flat_takf(G, 'T', 'S355J2+N')
    assert f5.report['legs'] == [90.0, 161.0] and volume(common(G.takf, G.tak)) < 1e-3
    assert 10 < f5.report['edge_at_flange'] - f5.report['edge_at_roof'] < 16          # tapers like the shop's 747 -> 734
    # Filip round 25: it must fit as cut (the shop's flat was cut long and trimmed). Square-cut ends placed by contact:
    # touching the roof and the sides with no overlap, and the flat (t * area + the bend's K correction) is the solid
    import math
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from shapely.geometry import Polygon
    D = G.TAKF
    for other in (G.tak, G.side, G.sidoskar):
        assert volume(common(G.takf, other)) < 1e-3
    assert BRepExtrema_DistShapeShape(G.takf, G.tak).Value() < 1e-3 and BRepExtrema_DistShapeShape(G.takf, G.side).Value() < 1e-3
    A, W = Polygon(f5.loops[0]).area, f5.bend_data[0]['length']
    pred = D['t'] * A + math.radians(D['deg']) * D['t'] ** 2 * (0.5 - D['k']) * W
    assert abs(pred - volume(G.takf)) / volume(G.takf) < 1e-4
    assert 6.0 < D['roof_wedge'] < 7.0 and D['flange_gap'] < 1.5                      # weld wedge outside, seat under the flange


def test_tandskopa_2000l_draft_from_the_tube_eye_drawings():
    """Overnight draft: HR 'tandskopa 2000liter' (old tube-eye construction) in today's construction. The svep matches the
    shop flat's widths (1584 front, 1512 top); the R888 sweep is tangent; J350 teeth. Round 25: S90, svep bought pre-bent."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND2000_S90')
    s.pop('preset')
    G = VAGeometry(s)
    w = G.widths()
    assert abs(w['svep_front'] - 1584.0) < 0.3 and abs(w['svep_top'] - 1512.0) < 0.3 and not G.warnings
    assert G.teeth['system'] == 'J350' and G.teeth['n'] == 6 and abs((G.L_NOSE + G.Y0) - 401.31) < 0.05
    assert G.T_SKAR == G.T_SV + G.T_RIB                               # the cutter plate flush with the floor and the ribs
    # Filip round 25: a 60 t machine -> S90 (S-standard load table); the drafted plate stays on the roof (94.6 inside)
    assert G.coupler_std['size'] == 'S90' and G.EAR_IN == 752.0 and G.EAR_CC == 750.25 and G.EAR_T == 45.0
    assert 90 < G.EAR_INSIDE_ROOF < 100
    # the Hardox 15 svep is bought pre-bent: no roll notches, its bend data says so and the bends check only lists it
    from bucketgen.families.va.flats import flat_svep
    f = flat_svep(G, 'T', 'Hardox 450')
    assert f.bend_data[0]['kind'] == 'bought' and 'roll_notches' not in f.report and 'Köps förformad' in f.label[1]
    import types
    from bucketgen import checks as C
    r = C.bends(types.SimpleNamespace(spec=s, flats=[f]))
    assert r['status'] == 'OK' and 'bought pre-formed' in r['bends'][0]['notes'][0]


def test_preset_base_inheritance_and_the_750_tandskopa():
    """`base:` presets deep-merge onto their base (overnight 2026-11-28). TAND750_S40 = TAND5T_S40 at the width of the
    shop's 'svep 750 bred': its svep reproduces that flat (756.8 front, 730.1 roll start, 725.8 top)."""
    from bucketgen.families.va.geometry import VAGeometry
    a = registry.presets('va')['TAND750_S40']
    b = registry.presets('va')['TAND5T_S40']
    assert 'base' not in a and a['roof'] == b['roof'] and a['width'] == 776.96 and a['tag'] == 'TAND750_S40'
    fam, s = registry.resolve(preset='TAND750_S40')
    s.pop('preset')
    G = VAGeometry(s)
    w = G.widths()
    assert abs(w['svep_front'] - 756.8) < 0.3 and abs(w['svep_top'] - 725.8) < 0.3
    assert abs(2 * G.Xout(*G.prof(G.Lf)[0]) - 730.1) < 0.3 and G.teeth['n'] == 5


def test_tooth_system_beyond_the_class_table_is_never_silently_the_smallest():
    """Self-review 2026-11-28: a tandskopa on S80/S90 with no teeth.system fell back to J200 without a word. Now the
    largest system in the library, with a warning to choose one."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND2000_S90', overrides={'teeth.system': None})
    s.pop('preset', None)
    G = VAGeometry(s)
    assert G.teeth['system'] == 'J350'
    assert any('No tooth system for S90' in w for w in G.warnings)


def test_sallskopa_round_bars(tmp_path):
    """Away work (custom list point 1): the old S40 VA-model file's construction, kept as screen.bar = round: round bars
    Ø30 at 90 in R15.5 notches in the sides' svep edge instead of the svep plate; no svep flat, no valsmall, no ribs, no
    06 sidoslit; the bars as a cut list."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='SALL_S40', overrides={'screen.bar': 'round', 'screen.pitch': 90.0, 'screen.gap': None,
                                                           'sidoskar.enabled': True})     # the old model file had its band
    summary, B = run(spec, str(tmp_path))
    assert summary['status'] == 'OK'
    G = B.geometry
    assert G.SCREEN and len(G.bars) >= 10 and '01 Svep' not in B.parts and not any(n.startswith('06') for n in B.parts)
    assert not any(f.det in ('01', 'VM', '13', '06') for f in B.flats)
    rows = [r for r in B.extra_rows if r[0] == '16']
    assert sum(r[2] for r in rows) == len(G.bars) and all(r[4] == 30.0 for r in rows)
    s0 = G.bars[0][1] + G.Y0                                     # first bar centre from the side tip
    assert abs(s0 - 75.0) < 1e-6 and abs(G.bars[1][1] - G.bars[0][1] - 90.0) < 1e-6
    side = next(f for f in B.flats if f.det == '03')
    assert abs(side.ext[0] - 668.7) < 1.0                          # the shop's side plate: 668.7 x 557.1


def test_gallerskopa_kamprofil(tmp_path):
    """Filip round 31: kamprofil 50 x 27 (500 HBW) through slots in the sides, welded from outside, gap 60 (SB Gallerskopa
    S45); the side carries a band below the bar line; a banana plate (17) on the centre line from an inner width of 900."""
    from bucketgen.pipeline import run
    from bucketgen.geom.cad import volume, common
    from bucketgen.families.va.geometry import VAGeometry
    fam, spec = registry.resolve(preset='SALL_S40')
    summary, B = run(spec, str(tmp_path / 's40'))
    assert summary['status'] == 'OK'
    G = B.geometry
    assert G.BAR_KIND == 'kamprofil' and len(G.bars) == 10 and G.banana is None
    assert abs(G.BAR_P - 87.0) < 1e-9 and abs(G.BAR_GAP - 60.0) < 1e-9
    assert abs(G.bars[0][1] + G.Y0 - 73.5) < 1e-6                 # first bar: pitch - W/2 behind the tip
    # Borox profile 92 (H 50, W 27, W1 7, W2 21, R10): 1054 mm2 = 8.28 kg/m (Entrack's stock list: 24.0 kg / 3 m = 8.0)
    assert abs(G.BAR_AREA - 1054.3) < 2.0 and abs(G.BAR_R - 10.55) < 0.05 and G.BAR_DOME == 'out'
    # Filip round 33: rounded top outwards - the 7 foot inwards, the 27 shoulders 10 out from it (the narrowest gap), apex 50
    # out. Round 35, flush with the cutter: the apex 21 inside the cutter's underside (20 of side below the 1.0 slot), so
    # the foot sits 51 inside the svep line
    foot = [u for u, v in G.BAR_SECTION if abs(v + 51.0) < 1e-9]
    assert abs(max(foot) - min(foot) - 7.0) < 1e-6 and abs(max(v for u, v in G.BAR_SECTION) + 1.0) < 1e-9
    assert abs(max(abs(u) for u, v in G.BAR_SECTION if abs(v + 41.0) < 1e-6) - 13.5) < 1e-6
    # Filip round 35: no sidoskär on a sållskopa - the side (Hardox 450) takes its outline; the side's lower edge and the
    # cutter's ends flush with the cutter (its underside, the sides' outer faces)
    from bucketgen.geom.cad import bbox
    assert G.sidoskar is None and not any(n.startswith('12') for n in B.parts) and spec['materials']['03'] == 'Hardox 450'
    x_face = max(G.Xout(y, z) for y in (-G.L_NOSE, G.Y0) for z in (0.0, -G.T_SKAR))   # the side's outer plane at the cutter
    assert abs(bbox(G.side)[0][2] - bbox(G.skar)[0][2]) < 0.5 and abs(bbox(G.skar)[1][0] - x_face) < 0.5
    # the gap stays 60 at the shoulders round the radius too (pitch measured shoulder to shoulder)
    import numpy as np
    sh = [G._bar_frame(b[1])[0] + G.BAR_V_SH * G._bar_frame(b[1])[2] for b in G.bars]
    assert all(abs(np.linalg.norm(b_ - a_) - 87.0) < 0.05 for a_, b_ in zip(sh, sh[1:]))
    side = next(f for f in B.flats if f.det == '03')
    assert len(side.loops) == 1 + len(G.bars)                      # outer contour + one closed slot per bar
    assert all(volume(common(b[0], G.side)) < 1.0 for b in G.bars)
    rows = [r for r in B.extra_rows if r[0] == '16']
    assert sum(r[2] for r in rows) == 10 and all(r[3] == 'Hardox 500' and r[4] == 27.0 for r in rows)
    # Filip round 34: square-cut ends 10 out of the sides' outer faces (at the bar's shortest point), welded round
    from bucketgen.geom.cad import bbox
    assert G.BAR_STICK == 10.0 and all('10 utanför sidorna' in r[7] for r in rows)
    for bar, s_, L_ in G.bars:
        c, t, n = G._bar_frame(s_)
        x_face = max(G.Xout(*(c + u * t + v * n)) for u, v in G.BAR_SECTION)   # the side's outer face over the section
        assert abs(L_ / 2 - x_face - 10.0) < 1e-6 and abs(bbox(bar)[1][0] - L_ / 2) < 1e-3
    fam, spec = registry.resolve(preset='SALL_S40', overrides={'screen.bar_dome': 'in'})
    G2 = VAGeometry(spec)                                             # turned over: the rounded apex on the svep line
    assert G2.BAR_DOME == 'in' and abs(G2.BAR_AREA - G.BAR_AREA) < 1e-6
    assert all(volume(common(b[0], G2.side)) < 1.0 for b in G2.bars)
    fam, spec = registry.resolve(preset='GALLER_S45')
    summary, B = run(spec, str(tmp_path / 's45'))
    assert summary['status'] == 'OK' and not summary['warnings']
    G = B.geometry
    assert G.banana is not None and '17 Mittplåt' in B.parts
    # Filip round 34: the S45 plate does not fit on SALL_S40's roof centred on the flange (64 past its back end), so the
    # coupler moves ahead just far enough to end 10 inside it (under 2 x the pin)
    # Filip round 35: the S45 plate's tail trimmed to a symmetrical ear (50) first, then the coupler ahead - 13 since round
    # 36 lengthened the roof to the side band's back edge
    assert abs(G.EAR_INSIDE_ROOF - 10.0) < 0.5 and abs(G.EAR_FIT[0] - 50.0) < 0.5 and abs(G.EAR_FIT[1] - 13.4) < 1.0
    ban = next(f for f in B.flats if f.det == '17')
    assert len(ban.loops) == 1 + len(G.bars)
    assert all(volume(common(b[0], G.banana)) < 1.0 for b in G.bars)


def test_sallskopa_roof_meets_the_sides():
    """Filip round 36: without the sidoskär the roof and sides showed gaps front and back. Now the side stays under the
    roof (no 0.7 notch), the roof's back end is flush with the side band's outer line (no svep), and the side plate
    closes the end of the box under the roof front (flat, bend, flange, Det 5)."""
    import numpy as np
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.geom.cad import volume, common, bbox
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    fam, spec = registry.resolve(preset='GALLER_S45')
    G = VAGeometry(spec)
    assert volume(common(G.side, G.tak)) < 100.0
    assert abs(G.P_back[0] - (G.Y_back + G.T_SKAR)) < 1e-6 and abs(bbox(G.side)[1][1] - G.P_back[0]) < 0.5
    q = (np.asarray(G.P2) + np.asarray(G.P3)) / 2 - 6.0 * np.asarray(G.d)      # just behind the flange, inside the box
    x = G.Xout(q[0], q[1], -G.T_SIDE / 2)
    probe = BRepPrimAPI_MakeBox(gp_Pnt(x - 1, q[0] - 1, q[1] - 1), 2.0, 2.0, 2.0).Shape()
    assert volume(common(G.side, probe)) > 7.9                      # the side plate is there
    assert any('closes the end of the box' in n for n in G.notes)


def test_double_bottom_plate(tmp_path):
    """Away work (custom list point 6): wear_ribs.kind plate - one wear plate (14) over the ribs' span, rolled with the
    svep where it goes round the radius, so the roll check sees it."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'wear_ribs.kind': 'plate', 'tag': 'VDB'})
    summary, B = run(spec, str(tmp_path))
    assert '14 Slitplåt botten' in B.parts and not any(n.startswith('13') for n in B.parts)
    f = next(f for f in B.flats if f.det == '14')
    assert f.bend_data and f.bend_data[0]['kind'] == 'rolled'
    row = next(b for b in B.report['checks']['bends']['bends'] if b['part'].startswith('14'))
    assert 'roll_index' in row and B.report['checks']['clash']['status'] == 'OK'


def test_smaller_radius_keeps_a_sidoslit_band():
    """Away fuzz: the tandskopa 5 t at Ri 302 put the sidoslit's inner arc (R331) outside its outer edge (R322) and the
    sidoslit came out empty (crash in the flats). A degenerate band falls back to 10 % of the radius, with a note; the
    presets' bands (35-40 mm) are untouched."""
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.geom.cad import volume
    for ov in ({'profile.Ri': 301.85}, {'profile.Ri': 332.43, 'thickness.svep': 12.0}):   # outside; a 12 mm band (fuzz 4)
        fam, spec = registry.resolve(preset='TAND5T_S40', overrides=ov)
        G = VAGeometry(spec)
        assert volume(G.sidoslit) > 1e5 and any('inner arc' in n for n in G.notes)
    fam, spec = registry.resolve(preset='TAND5T_S40')
    assert not any('inner arc' in n for n in VAGeometry(spec).notes)


def test_fuzz_finds_va(tmp_path):
    """Away fuzz, VA: VA500 (15 deg sides) with teeth on S60. The tooth notch, cut along X, bevelled the leaning sidoskär
    (Fusion mock 1.2 mm off): it is square-edged again. The class system J300 does not take the t25 cutter plate: J250 is
    used, with a note (teeth.system keeps J300)."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'teeth.enabled': True, 'coupler.size': 'S60', 'tag': 'FZV'})
    summary, B = run(spec, str(tmp_path))
    assert B.report['checks']['fusion_mock']['status'] == 'OK'
    assert B.geometry.teeth['system'] == 'J250' and any('J250 used instead' in n for n in B.notes)


def test_fixed_roof_reaches_the_front_on_a_longer_floor():
    """Away fuzz: the tandskopa's fixed roof (455 + 80) on a 108 longer floor left its flange behind the side's front, cutting
    through the side plates (5.3 cm3). The roof is lengthened to clear, with a warning; the preset is untouched."""
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.geom.cad import volume, common
    fam, spec = registry.resolve(preset='TAND5T_S40', overrides={'profile.floor_len': 499.96})
    G = VAGeometry(spec)
    assert volume(common(G.tak, G.side)) < 100.0 and any('Roof lengthened' in w for w in G.warnings)
    fam, spec = registry.resolve(preset='TAND5T_S40')
    assert not any('Roof lengthened' in w for w in VAGeometry(spec).warnings)


def test_front_round_fits_a_lower_roof():
    """Away fuzz 5: the tandskopa 5 t at Ri 293 lowered the roof until the side's front-edge round (R550) needed more
    straight than the last leg had; the outline crossed itself and the sidoskär came out empty. The round shrinks to fit,
    with a note; an empty plate is now a clear error naming the part, never a crash in the flats."""
    from bucketgen.families.va.geometry import VAGeometry, _no_empty_parts
    from bucketgen.geom.cad import volume
    fam, spec = registry.resolve(preset='TAND5T_S40', overrides={'profile.Ri': 293.34})
    G = VAGeometry(spec)
    assert volume(G.sidoskar) > 1e6 and any('reduced to R' in n for n in G.notes)
    fam, spec = registry.resolve(preset='TAND5T_S40')
    assert not any('reduced to R' in n for n in VAGeometry(spec).notes)
    from OCP.TopoDS import TopoDS_Shape
    with pytest.raises(registry.SpecError, match='empty'):
        _no_empty_parts({'06 Sidoslit H': TopoDS_Shape()})


def test_roof_stiffener_legs_by_rule():
    """Fuzz round 7 found the stiffener crashing without legs; Filip round 31: it is always fitted (it closes the box), so
    empty legs follow the draft rule flange + 10 / 2 x flange (the tandskopa's 90 / 161 on its 80 flange); given legs win."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, spec = registry.resolve(preset='VA500_S45')
    G = VAGeometry(spec)
    assert G.takf is not None and G.TAKF['legs'] == (130.0, 240.0) and any('draft rule' in n for n in G.notes)
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'roof.stiffener.leg_flange': 100.0,
                                                                 'roof.stiffener.leg_roof': 200.0})
    assert VAGeometry(spec).TAKF['legs'] == (100.0, 200.0)
    fam, spec = registry.resolve(preset='VA500_S45', overrides={'roof.stiffener.enabled': False})
    assert VAGeometry(spec).takf is None


def test_clear_sidoslit_tips_width_and_its_limits():
    """Filler 2 (self-review of rounds 50-51): the sidoslit-tips widths are reported only where a sidoslit exists (a
    kamprofil bottom has none); width_def clear_sidoslit_tips refuses a kamprofil bucket with a plain reason; a given
    teeth.spacing that puts the outer adapters past the bucket's outside is a warning (it was a note calling them centred
    on the sidoslit); the shop rule's own reach past the outside stays a note."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND1200_S60')
    m = VAGeometry(s).meta()
    assert abs(m['clear_sidoslit_tips'] - 1200.0) < 0.01                  # Filip round 51: 1200 inner face to inner face
    assert 24.0 < m['over_sidoslit_tips'] - m['clear_sidoslit_tips'] < 24.1  # 2 x t12 on the leaning, tapered side
    fam, s = registry.resolve(preset='GALLER_S45')
    G = VAGeometry(s)
    assert not G.HAS_SIDOSLIT and 'clear_sidoslit_tips' not in G.meta() and 'over_sidoslit_tips' not in G.meta()
    fam, s = registry.resolve(preset='GALLER_S45', overrides={'width_def': 'clear_sidoslit_tips'})
    with pytest.raises(registry.SpecError, match='kamprofil bottom has none'):
        VAGeometry(s)
    fam, s = registry.resolve(preset='TAND900_S60', overrides={'teeth.spacing': 300.0})
    G = VAGeometry(s)
    assert any(w.startswith('teeth.spacing 300 x 4 puts the outer J300 adapters') for w in G.warnings)
    fam, s = registry.resolve(preset='TAND900_S60', overrides={'teeth.spacing': None})
    G = VAGeometry(s)
    assert not G.warnings and any(n.startswith('The outer J300 adapters (centred on the sidoslit') for n in G.notes)


def test_side_taper_that_closes_the_bucket_is_refused():
    """Filler 3 fuzz: a 5° plan taper with a level roof taper leans the kabel's sides in 11° with height; they crossed
    below the roof, the roof came out a 16 mm sliver (or empty: a crash in the ears' fit) and the build said OK. Now a
    refusal that says why and what to change; 2° still builds."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='KABEL450_S60', overrides={'taper.floor_deg': 5.0})
    with pytest.raises(registry.SpecError, match='The side taper closes the bucket'):
        VAGeometry(s)
    fam, s = registry.resolve(preset='KABEL450_S60', overrides={'taper.floor_deg': 2.0})
    assert VAGeometry(s).meta()['inner_top_front'] > 200.0


def test_bar_band_stops_at_the_sidoskar():
    """Filler 3 fuzz: a kamprofil bottom on TAND1200_S60 (svep 45 ahead of the side tip): the side's bar band started
    inside the sidoskär's nose (1.0 cm3 a side, a clash FAIL). It stops at the sidoskär, as it does at the roof."""
    from bucketgen.families.va.geometry import VAGeometry
    from bucketgen.geom.cad import volume, common
    fam, s = registry.resolve(preset='TAND1200_S60', overrides={'sweep.kind': 'bars', 'width_def': 'over_sidoskar_front',
                                                               'wear_ribs.enabled': False})
    G = VAGeometry(s)
    assert G.sidoskar is not None and volume(common(G.side, G.sidoskar)) < 1e-3


def test_rib_thickness_without_a_shop_width_takes_the_nearest():
    """Filler 3's wider fuzz (seeds 1-8): t6 / t12 ribs on a VA preset without wear_ribs.width stopped on a bare ValueError
    (5 of 192 cases). Round 54 (open question 5, by extrapolation): the nearest thickness's width with a warning, as the
    PL; a given width wins without one."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND750_S40', overrides={'thickness.slitlist': 6.0})
    G = VAGeometry(s)
    assert G.rib_w == 80.0 and any(w.startswith('Wear ribs t6: no shop width for that thickness; the t10 width 80') for w in G.warnings)
    fam, s = registry.resolve(preset='TAND750_S40', overrides={'thickness.slitlist': 26.0})
    assert VAGeometry(s).rib_w == 100.0                                   # nearest t30
    fam, s = registry.resolve(preset='TAND750_S40', overrides={'thickness.slitlist': 6.0, 'wear_ribs.width': 80.0})
    G = VAGeometry(s)
    assert G.rib_w == 80.0 and not any(w.startswith('Wear ribs t6') for w in G.warnings)
    # the PL shares the rule and keeps its warning (PL1200_S45's t14 ribs, skär 20 - svep 6): the snapshots caught it lost
    from bucketgen.families.pl.geometry import PLGeometry
    fam, s = registry.resolve(preset='PL1200_S45')
    assert any(w.startswith('Wear ribs t14: no shop width for that thickness; the t15 width 80') for w in PLGeometry(s).warnings)
