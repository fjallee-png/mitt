"""BucketGen engine tests.  Run:  python -m pytest tests -q        (the regression test takes ~45 s)"""
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tests'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from bucketgen import registry                                       # noqa: E402
from bucketgen.geom.bend import din6935_k, bend_deduction, ssab_punch_force_t, die_min_flange   # noqa: E402


def test_din6935_k():
    assert din6935_k(25, 10) == 0.42          # PL1800 half-moon (r2: K 0.42)
    assert din6935_k(25, 8) == 0.45           # PL1600 half-moon (r2 keeps 0.45)
    assert din6935_k(60, 10) == 0.5           # Ri/t >= 5: neutral fibre in the middle


def test_verified_roof_pair_reproduces_template_flange():
    # Filip's verified pair R10/V160 -> Ri 16 / K 0.33: an OML flange of 120.67 + bd/2 develops back to 120.67 from the bend line
    ri, k, t = 16.0, 0.33, 10.0
    bd = bend_deduction(90, ri, t, k)
    oml = 120.67 + bd / 2
    from_bend_line = (oml - (ri + t)) + math.radians(90) * (ri + k * t) / 2
    assert abs(from_bend_line - 120.67) < 1e-9


def test_press_force_and_die_flange():
    assert 195 < ssab_punch_force_t(1800, 10, 1400, 160) < 210      # Hardox 450 t10, 1.8 m in V160: about 200 t (inference)
    assert abs(die_min_flange(160, 45.4) - 86.7) < 0.1             # skill: V160 needs about 87 mm at 45 deg


def test_registry_presets_resolve_and_validate():
    import specs
    for pre, ref in (('PL1600_S60', specs.pl1600()), ('PL1800_S70', specs.pl1800())):
        fam, s = registry.resolve(preset=pre)
        s.pop('preset')
        assert s.pop('sizing') == dict(basis='heaped', vary='width')   # away work: size to volume, off unless target_l
        assert s['sweep']['forming'] == 'rolled'               # Filip: mostly rolled; the regression keeps r2's 'either'
        s['sweep']['forming'] = ref['sweep']['forming']
        assert s['wear_ribs']['enabled'] is True               # Filip round 31: ribs from S40; r2/r3 had none
        s['wear_ribs'] = ref['wear_ribs']
        # Filip 2026-11-27 (round 8): keps on R10/V160 with the rest of the bucket, pins at the Open-S nominal +0.25.
        # The regression specs keep r2/r3's keps tooling and pin centres, which the goldens were made with.
        assert s['keps']['bend'] == dict(ri=16.0, k=0.33, punch='R10', die='V160')
        cc = s['coupler']['pin_cc']
        assert cc == {'PL1600_S60': 480.25, 'PL1800_S70': 600.25}[pre] and s['checks']['hole_cc'] == {'08': cc}
        s['keps']['bend'], s['checks']['hole_cc'] = ref['keps']['bend'], ref['checks']['hole_cc']
        # Filip round 12: S60 bracket 342 inside (V2 STEP 345), keps short ends and the PL1800 half-moon accepted on V160
        s['coupler'].pop('ear_inside') if pre == 'PL1600_S60' else None
        assert s['accepted']['short_ends']['09 Keps'] == 'V160'
        s['accepted']['short_ends'] = ref['accepted']['short_ends']
        if pre == 'PL1800_S70':
            assert s['accepted'].pop('over_tool_rating') == ['03 Sida med bockad halvmåne']
        # Filip 2026-11-27 (round 10): the presets carry their profile as inputs (the regression specs build from the
        # archive template; test_pl_profile_inputs_reproduce_the_templates ties the two together)
        for k in ('profile', 'front', 'sidoslit', 'halfmoon', 'roof'):
            assert k in s
            s.pop(k)
        if pre == 'PL1600_S60':
            ref = dict(ref, coupler={k: v for k, v in ref['coupler'].items()})
        assert s['checks'].pop('contacts') == {'01|06': 0.5}
        if 'pin_cc' in ref['coupler']:
            s['coupler']['pin_cc'] = ref['coupler']['pin_cc']
        else:
            s['coupler'].pop('pin_cc')
        assert fam == 'pl' and s == ref
    with pytest.raises(registry.SpecError):
        registry.resolve(preset='PL1800_S70', overrides={'width': 9000})
    with pytest.raises(registry.SpecError):
        registry.resolve(preset='PL1800_S70', overrides={'materials.01': 'Hardox 999'})
    sch = registry.schema()
    keys = {p['key'] for p in sch['families']['pl']['params']}
    assert {'width', 'width_def', 'coupler.type', 'side.construction'} <= keys


def test_keps_rule_rebuilds_v2():
    from bucketgen.families.pl.keps import keps_local, V2
    from bucketgen.geom.occ_util import read_step, solids
    from bucketgen.geom.cad import volume, cut
    K = solids(read_step(os.path.join(ROOT, 'bucketgen', 'families', 'pl', 'data', 'keps_v2.step')))
    slots = [(z0 - 2, z1 + 2, V2['slot_depth']) for z0, z1 in V2['ear_planes']]
    body, _ = keps_local(V2['length'], V2['taper_corner'], slots)
    assert volume(cut(body, K[8])) + volume(cut(K[8], body)) <= 0.2        # KEPS_RULE_CHECK: 0.0002 cm3


@pytest.fixture(scope='module')
def regression():
    import regression as R
    out = os.path.join(ROOT, 'out', 'pytest_regression')
    import specs
    r16, b16 = R.case('PL1600', specs.pl1600(), os.path.join(R.GOLD, 'r2_PL1600'), 'PL1600_parts.json',
                      os.path.join(R.GOLD, 'r2_PL1600', 'flats'), 'PL1600', out)
    r18, b18 = R.case('PL1800', specs.pl1800(), os.path.join(R.GOLD, 'r3_PL1800_S70'), 'PL1800_S70_parts.json',
                      os.path.join(R.GOLD, 'r2_PL1800_S70', 'flats'), 'PL1800_S70', out)
    return dict(PL1600=(r16, b16, out), PL1800=(r18, b18, out))


def test_regression_r2_r3(regression):
    for name, (r, b, out) in regression.items():
        assert not r['failures'], (name, r['failures'])
        assert r['summary']['checks']['fusion_mock'] == 'OK'
        assert r['summary']['checks']['clash'] == 'OK'
        assert r['summary']['checks']['plate_fit'] == 'OK'
    assert regression['PL1600'][0]['summary']['mass_kg'] == 462.5          # r2 462.7, +0.2 Det 5 uncut (round 26), -0.4 ear tails trimmed (round 27)


def test_holes_are_single_circles_at_pin_centres(regression):
    import ezdxf, glob
    for name, cc in (('PL1600', 480.0), ('PL1800', 600.0)):
        r, b, out = regression[name]
        fn = glob.glob(os.path.join(out, b.tag + '_' + b.rev, 'flats', '*_08_*.dxf'))[0]
        msp = ezdxf.readfile(fn).modelspace()
        circ = list(msp.query('CIRCLE[layer=="CUT"]'))
        assert len(circ) == 2
        d = math.dist((circ[0].dxf.center.x, circ[0].dxf.center.y), (circ[1].dxf.center.x, circ[1].dxf.center.y))
        assert abs(d - cc) < 0.05


def test_capacity_heap_matches_rectangle_formula(regression):
    cap = regression['PL1800'][1].report['capacity']
    assert abs(cap['heap_l'] - cap['heap_formula_l']) / cap['heap_formula_l'] < 0.01
    assert cap['struck_l'] > 0 and cap['heaped_l'] > cap['struck_l']


def test_keps_flat_matches_the_solid(regression):
    """Keps flat (R10/V80, Ri 13, K 0.35): developed width, slot depth and t * area vs the solid (bend-zone K correction)."""
    import math
    from shapely.geometry import Polygon
    from bucketgen.families.pl.keps import V2, legs, bend_angle_deg
    from bucketgen.geom.cad import volume
    for name in ('PL1600', 'PL1800'):
        r, b, out = regression[name]
        f = next(x for x in b.flats if x.det == '09')
        ri = b.spec['keps']['bend']['ri']
        L1, L2 = legs(ri)
        th, t, k = math.radians(bend_angle_deg()), V2['t'], b.spec['keps']['bend']['k']
        assert abs(f.report['width'] - (L1.s_free + th * (ri + k * t) + L2.s_free)) < 0.1
        A = Polygon(f.loops[0]).area
        L = b.geometry.L_KEPS
        vol = volume(b.geometry.keps)
        assert abs(t * A + th * t * t * (0.5 - k) * L - vol) / vol < 0.002
        assert f.report['notches'] == 2 and f.report['leg1_min_flange'] > f.report['die_min_flange']
        # slot depth in the flat = the 3D slot depth
        P = Polygon(f.loops[0])
        x_slot = (b.geometry.keps_slots[0][0] + b.geometry.keps_slots[0][1]) / 2
        from shapely.geometry import LineString
        cut_ = P.intersection(LineString([(x_slot, -5), (x_slot, 400)]))
        y_low = min(c[1] for g in getattr(cut_, 'geoms', [cut_]) for c in g.coords)
        assert abs(y_low - b.geometry.keps_slots[0][2]) < 0.05


def test_weld_rows_draft_until_confirmed(regression):
    from bucketgen.export.welds import weld_rows
    rows = weld_rows(regression['PL1800'][1])
    assert len(rows) == 11 and all(r['size'] not in ('', '—') for r in rows)
    assert all(r['status'] == 'riktvärde' for r in rows)                   # guideline sizes (welds.mode: guide)
    sizes = {r['joint']: r['size'] for r in rows}
    assert sizes['01 Svep – 03 Sida'] == 'a5' and sizes['06 Sidoslit – 03 Sida'] == 's10 genomsvetsad'


def test_keps_section_any_radius_keeps_v2_outline():
    import numpy as np
    from bucketgen.families.pl.keps import section, V2
    g = section(13.0 + 1e-9)                       # generic path at V2's radius = V2 as measured
    for k in ('leg1_inner', 'leg1_outer', 'leg2_inner', 'leg2_outer', 'bend_centre'):
        assert np.abs(np.array(g[k], float) - np.array(V2[k], float)).max() < 1e-6
    s = section(13.5)                               # Filip: Ri 13.5 - free edges stay, tangent points slide 0.26 mm
    assert s['leg1_inner'][1] == V2['leg1_inner'][1] and s['leg2_outer'][1] == V2['leg2_outer'][1]


def test_roll_check_flags_width_and_unknown_moment():
    import types
    from bucketgen import checks as C
    b = types.SimpleNamespace(spec={}, flats=[types.SimpleNamespace(subdir='', bend_data=[
        dict(part='01 Svep', angle=78, length=1346.5, plate_width=1747.4, ri=472.2, k=0.5, t=10, mat='Hardox 450', kind='rolled')])])
    r = C.bends(b)
    assert r['status'] == 'OK' and abs(r['bends'][0]['roll_index'] - 1346.5 / 1800) < 1e-3   # PL1800 vs the known job (Hardox 450 t10 x 1800)
    b.flats[0].bend_data[0].update(length=1900, plate_width=2100)
    r = C.bends(b)
    assert r['status'] == 'FAIL' and r['bends'][0]['roll_index'] > 1.01   # plate wider than the rolls, moment beyond the known job


def test_roll_notch_and_valsmall_rules_reproduce_the_stor_files():
    """Notches every 5 deg at the mid radius and the arch gauge, against va 900 stor svep ny / valsmall va900 ny."""
    from bucketgen.geom.rolling import notch_positions, valsmall
    pos, pitch = notch_positions(884.74, 1803.85, 574.83 + 5.0)
    ref = [2817.34, 2867.94, 2918.54, 2969.14, 3019.74, 3070.34, 3120.94, 3171.54, 3222.14, 3272.74, 3323.34, 3373.94,
           3424.54, 3475.14, 3525.74, 3576.34, 3626.94, 3677.59, 3730.30]
    assert len(pos) == len(ref) and abs(pitch - 50.60) < 0.01
    assert max(abs(a + 1932.60 - r) for (a, _), r in zip(pos, ref)) < 0.2
    _, info = valsmall((3804.30, 537.81), (1, 0), (5269.81, 1112.33), (5269.81, 1329.05), (4600, 900))
    assert abs(info['R_outer'] - 1254.97) < 0.5 and abs(info['R_inner'] - 1085.93) < 0.5


def test_rolled_svep_gets_notches_and_a_clear_valsmall():
    from shapely.geometry import Polygon
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import flat_svep, flat_valsmall
    fam, spec = registry.resolve(preset='PL1800_S70')
    spec.pop('preset')
    G = PLGeometry(spec)
    f = flat_svep(G, 'T', 'Hardox 450')
    n = f.report['roll_notches']
    assert n >= 10 and abs(f.report['notch_pitch'] - G.Rm * math.radians(5)) < 0.006
    spec['sweep']['roll_notches'] = False
    plain = flat_svep(G, 'T', 'Hardox 450')
    removed = Polygon(plain.loops[0]).area - Polygon(f.loops[0]).area
    assert 2 * n * 4 * 6 * 0.98 < removed < 2 * n * 4 * 6 / math.cos(math.radians(40))   # 4 deep square to the edge, 6 along s
    vm = flat_valsmall(G, 'T')
    assert vm.report['overlap_mm2'] == 0.0 and vm.subdir == 'verktyg/' and not vm.in_stycklista


def test_pl_profile_inputs_reproduce_the_templates():
    """Presets as profile inputs (round 10) rebuild their archive templates: every part within 0.2 % (symmetric
    difference), the fitted features within the stated mm (tools/fit_pl_profile.py)."""
    from fit_pl_profile import fit, compare
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import volume, centroid, bbox
    for pre, lim in (('PL1600_S60', dict(front=0.15, slit=0.6)), ('PL1800_S70', dict(front=0.35, slit=0.4))):
        spec, G_old, params, ref = fit(pre)
        rep, _ = compare(spec, G_old, params, ref)
        assert rep['front_edge_mm'] <= lim['front'] and rep['sidoslit_mm'] <= lim['slit'], rep
        assert rep['facet_angle_deg'] < 1e-4 and abs(rep['roof_main_mm']) < 0.02 and rep['tipB_mm'] < 0.02, rep
        # PL1800: the archive's own floor and roof (round 27 grew the preset 19.158 so the S70 ears end 10 mm before the rear)
        ov = {'profile.floor_len': 584.587, 'roof.length': 660.842} if pre == 'PL1800_S70' else {}
        fam, s_new = registry.resolve(preset=pre, overrides=ov)
        s_new.pop('preset')
        G_new = PLGeometry(s_new)                                    # the preset's own (rounded) inputs
        # (no boolean difference here: OCC's cut of near-coincident solids is unreliable; volume, centre of mass, extents)
        for nm in ('svep', 'sidab', 'sidoslit', 'tak', 'takf', 'skar', 'keps'):
            a, b = getattr(G_new, nm), getattr(G_old, nm)
            assert abs(volume(a) - volume(b)) <= 0.002 * volume(b), (pre, nm, volume(a), volume(b))
            assert np.linalg.norm(centroid(a) - centroid(b)) < 0.5, (pre, nm)
            assert np.abs(np.array(bbox(a)) - np.array(bbox(b))).max() < 0.6, (pre, nm)


def test_pl_custom_profile_long_sweep_low_roof():
    """A customer's 'long sweep, low roof' (Filip round 12): the cutter moves forward, the sides, sidoslit and svep
    stretch; the svep back, the arc, the roof's front and the coupler stay; the svep back follows the lower roof."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import volume, common
    fam, base = registry.resolve(preset='PL1600_S60')
    fam, s = registry.resolve(preset='PL1600_S60', overrides={'profile.floor_len': base['profile']['floor_len'] + 300.0,
                                                               'profile.roof_h': base['profile']['roof_h'] - 73.2579})
    for x in (base, s):
        x.pop('preset')
    G0, G = PLGeometry(base), PLGeometry(s)
    assert volume(common(G.svep, G.tak)) < 1.0                       # back ends 0.66 below the roof underside
    assert np.linalg.norm(G.ARC_C - G0.ARC_C) < 1e-9                 # the arc and the svep back stay
    lip_move = G0.lip_in - G.lip_in
    assert abs(np.linalg.norm(lip_move) - 300.0) < 1e-6 and lip_move[0] > 0   # the cutter moves 300 forward along the floor
    assert abs((G0.Z_TOP - G0.ARC_C[1]) - (G.Z_TOP - G.ARC_C[1]) - 73.2579) < 1e-3
    assert abs(G.P0[0] - G0.P0[0]) < 2.0                             # the roof front (and the bracket) stay; the roof is lower
    assert abs((G.P0[1] - G0.P0[1]) + 73.2579) < 1.5


def test_profile_chain_and_compound_rounding():
    """The fillet chain and the sidoslit's compound rounding reproduce PL1600's as-drawn arcs."""
    from bucketgen.families.pl import profile as PR
    top_a, top_b = np.array([451.7, 724.06]), np.array([366.89, 704.67])
    F, G_ = np.array([332.26, 644.54]), np.array([330.04, 414.77])
    d0, d1 = (top_b - top_a) / np.linalg.norm(top_b - top_a), (G_ - F) / np.linalg.norm(G_ - F)
    K = PR._hit(top_a, d0, F, d1)
    arcs, (Ca, Cb) = PR.compound_corner(K, d0, d1, 36.2, 90.3, float(np.linalg.norm(F - K)))
    assert np.linalg.norm(arcs[0][0] - [366.89, 704.67]) < 0.02 and np.linalg.norm(arcs[0][2] - [343.12, 686.59]) < 0.02
    assert np.linalg.norm(Ca - [374.96, 669.38]) < 0.02 and np.linalg.norm(Cb - [422.56, 643.66]) < 0.02
    pieces, corners, centres = PR.chain([785.45, 0.0], [dict(deg=150.48477, len=525.056878, r=264.813728), dict(deg=89.445996)],
                                        (np.array([0.0, 680.0]), np.array([1.0, 0.0])))
    assert [p[0] for p in pieces] == ['L', 'A', 'L']
    assert np.linalg.norm(pieces[0][2] - [464.38, 181.76]) < 0.05 and np.linalg.norm(centres[0][0] - [594.85, 412.22]) < 0.05


@pytest.mark.parametrize('size', ['S30', 'S40/240', 'S45', 'S60', 'S70'])
def test_s_class_ears_on_the_box_roof(size):
    """Shop ear plates per class (HR grindar): class pin c/c (Open-S nominal, 10 n + 0.25), inside L1 + 0.5, the seat
    on the roof top, two full pin holes in the cut flat."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import planar_flat
    from bucketgen.registry import _lib
    std = _lib('couplers.json')['sizes'][size]
    fam, s = registry.resolve(preset='PL1600_S60', overrides={'coupler.type': 'S_GRIND', 'coupler.size': size, 'coupler.pin_cc': None,
                                                              'keps.enabled': False, 'profile.scale': 0.8, 'width': 1200})
    s.pop('preset')
    G = PLGeometry(s)
    assert abs(G.EAR_CC - std['L3']) < 1e-9 and abs(G.EAR_IN - (std['L1'] + 0.5)) < 1e-9
    assert abs(float((G.PIN_FRONT - G.PIN_REAR) @ G.nu)) < 1e-6                     # pins level with the roof
    if size != 'S60':                                     # Filip round 12: the front pin centred on the roof flange,
        # unless the plate did not fit and the coupler went ahead (round 35: S45 at this scale, after its tail trim)
        assert abs(float((G.PIN_FRONT - G.P0) @ G.ub) - (G.T_TAK / 2 - G.EAR_FIT[1])) < 1e-6
        assert (G.EAR_FIT[1] > 0) == (size == 'S45')
    f = planar_flat(G.ear_flat_src, '08', 'öra', 2, 'S355J2+N', G.ear_t, [''], '')
    cs = np.array([c[:2] for c in f.circles])
    assert len(cs) == 2 and abs(np.linalg.norm(cs[0] - cs[1]) - std['L3']) < 1e-3
    assert all(abs(2 * c[2] - (std['M1'] + 0.5)) < 1e-6 for c in f.circles)


def test_keps_on_plain_ears_is_level_and_unslotted():
    """Filip round 14: a keps on plain (legless) ears has no slots; leg 1 lies level with the roof top against the
    flange front and the ears' overhanging seats rest on it. Not offered below S40."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import flat_keps
    from bucketgen.geom.cad import volume, common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    fam, s = registry.resolve(preset='PL1200_S45', overrides={'keps.enabled': True})
    s.pop('preset')
    G = PLGeometry(s)
    assert G.keps is not None and G.keps_slots == [] and G.stag_outer_local is None
    for e in G.ears:
        assert BRepExtrema_DistShapeShape(e, G.keps).Value() < 1e-6 and volume(common(e, G.keps)) < 1e-3
    assert abs(G.keps_taper - (G.X_EAR_MID + G.L_KEPS / 2) / 2) < 1e-9
    f = flat_keps(G, 'T', 'S355J2+N')
    assert f.bend_data[0]['die'] == 'V160' and abs(f.bend_data[0]['angle'] - 55.0) < 0.01
    assert 'Inga urtag' in f.label[2]
    fam, s = registry.resolve(preset='PL1200_S45', overrides={'keps.enabled': True, 'coupler.size': 'S30/180', 'profile.scale': 0.55,
                                                              'width': 1000})
    s.pop('preset')
    G = PLGeometry(s)
    assert G.keps is None and any('below S40' in w for w in G.warnings)


def test_small_classes_build_clean_after_the_sweep():
    """Sweep 2026-11-28: at profile.scale 0.5 the PL template's full-size Det 5 reached into the svep (11.8 cm3) - the
    roof flange and Det 5's legs now scale with the profile; S30/180 (c/c 230.25) had only the S30/150 plate (c/c 200),
    its rear hole off the plate - the plate is stretched between the pins."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import planar_flat
    from bucketgen.geom.cad import volume, common
    G_ = {'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'keps.enabled': False}
    for size, sc, w in (('S30', 0.5, 800), ('S30/180', 0.55, 1000)):
        fam, s = registry.resolve(preset='PL1200_S45', overrides=dict(G_, **{'coupler.size': size, 'profile.scale': sc, 'width': w}))
        s.pop('preset')
        G = PLGeometry(s)
        assert volume(common(G.svep, G.takf)) < 1.0
        f = planar_flat(G.ear_flat_src, '08', 'öra', 2, 'S355J2+N', G.ear_t, [''], '')
        cs = np.array([c[:2] for c in f.circles])
        assert len(cs) == 2 and abs(np.linalg.norm(cs[0] - cs[1]) - G.EAR_CC) < 1e-3


def test_s60_bracket_342_inside():
    """Filip round 12: the V2 S60 bracket moved to 342 inside (the S-standard's I); its gussets and keps slots follow."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import bbox
    fam, s = registry.resolve(preset='PL1600_S60')
    s.pop('preset')
    G = PLGeometry(s)
    (_, l1), (r0, _) = bbox(G.ears[0]), bbox(G.ears[1])
    assert abs((r0[0] - l1[0]) - 342.0) < 1e-6
    z = sorted((a + b) / 2 for a, b, _ in G.keps_slots)
    assert abs((z[1] - z[0]) - 362.0) < 1e-6                       # slot centres on the ear mid-planes (342 + 20)


def test_profile_scale_multiplies_lengths_only():
    from bucketgen.families.pl.profile import scaled
    fam, s = registry.resolve(preset='PL1800_S70', overrides={'profile.scale': 1.15})
    t = scaled(s)
    assert abs(t['profile']['floor_len'] - 1.15 * s['profile']['floor_len']) < 1e-9
    assert abs(t['profile']['radius'] - 1.15 * s['profile']['radius']) < 1e-9
    assert t['profile']['floor_deg'] == s['profile']['floor_deg'] and t['front']['segs'][0]['deg'] == s['front']['segs'][0]['deg']
    assert abs(t['sidoslit']['width'] - 1.15 * s['sidoslit']['width']) < 1e-9
    assert t['sidoslit']['top_above_roof'] == s['sidoslit']['top_above_roof'] and t['width'] == s['width']


def test_short_flange_ends_are_accepted_per_die():
    """Filip accepted the keps' tapered ends on V80 (round 3); on V160 the short zone is ten times longer: not carried over."""
    import types
    from bucketgen import checks as C
    bd = dict(part='09 Keps', angle=55, length=1670, ri=16, k=0.33, t=10, mat='S355J2+N', punch='R10', die='V160',
              flange=146.8, short_ends=[136.2, 136.2])
    for acc, status in (({}, 'WARN'), ({'09 Keps': 'V80'}, 'WARN'), ({'09 Keps': 'V160'}, 'OK')):
        b = types.SimpleNamespace(spec={'accepted': {'short_ends': acc}},
                                  flats=[types.SimpleNamespace(subdir='', bend_data=[dict(bd)])])
        r = C.bends(b)
        assert r['status'] == status, (acc, r)
        assert 'over the last 136 / 136 mm' in r['bends'][0]['notes'][-1]


def test_hole_centres_are_exact_for_a_closed_sampling():
    """A closed 3-degree sampling repeats its seam point: its mean sits r/121 off the centre (0.29 mm on Ø70.3)."""
    import numpy as np
    from bucketgen.geom.flats import circle_centre
    r, c = 35.15, np.array([1388.86, 2506.147])
    a = np.radians(np.arange(0, 360.001, 3.0)) + 0.7
    P = c + r * np.c_[np.cos(a), np.sin(a)]
    assert abs(np.linalg.norm(P.mean(0) - c) - r / 121) < 1e-6
    assert np.linalg.norm(circle_centre(P) - c) < 1e-9
    assert np.linalg.norm(circle_centre(P[::7][:-1] if len(P[::7]) > 3 else P) - c) < 1e-9     # uneven spacing too


def test_tool_rating_and_preheat_rules():
    """Per-metre tool load (Amada markings 100 t/m) and SSAB preheat bands."""
    import types
    from bucketgen import checks as C
    from bucketgen.export.welds import _grade_preheat
    b = types.SimpleNamespace(spec={}, flats=[types.SimpleNamespace(subdir='', bend_data=[
        dict(part='09 Keps', angle=55, length=1670, ri=13.5, k=0.385, t=10, mat='S355J2+N', punch='R10', die='V80', flange=None)])])
    r = C.bends(b)['bends'][0]
    assert abs(r['t_per_m'] - 120.5) < 0.2 and r['tool_rating_t_per_m'] == 100 and 'tool rating' in r['notes'][0]
    assert _grade_preheat('Hardox 450', 25) is None and _grade_preheat('Hardox 450', 25.1) == 125
    assert _grade_preheat('Hardox 500', 20) == 175 and _grade_preheat('Hardox 500', 30) == 175 and _grade_preheat('Hardox 500', 12) is None


def test_press_brake_bends_limited_to_the_3000_die():
    """Filip round 25: at most 3000 mm of die on the Amada, although the press is 4420 long."""
    import types
    from bucketgen import checks as C
    bd = dict(part='01 Svep', angle=6.5, length=2900.0, t=10, mat='Hardox 450', kind='section', punch='R25', die='V160', ri=25.0)
    b = types.SimpleNamespace(spec={}, flats=[types.SimpleNamespace(subdir='', bend_data=[dict(bd)])])
    r = C.bends(b)
    assert r['press']['die_length_mm'] == 3000
    assert not any('longest die' in n for n in r['bends'][0]['notes'])
    b.flats[0].bend_data[0]['length'] = 3100.0
    r = C.bends(b)
    assert r['status'] == 'FAIL' and any('longest die setup (3000 mm)' in n for n in r['bends'][0]['notes'])


def test_s60_outer_stag_midway_at_every_width():
    """Filip round 25: the S60 outer stag midway between the ear and side mid-planes (the S70 rule), keps taper with it."""
    from bucketgen.families.pl.geometry import PLGeometry
    for w, ref in ((1600, 468.42), (2000, 568.42)):
        fam, spec = registry.resolve(preset='PL1600_S60', overrides={'width': w})
        G = PLGeometry(spec)
        assert abs(G.X_GUSSET_OUT - (G.X_EAR_MID + G.X_SIDE_MID) / 2) < 1e-9
        assert abs(G.X_GUSSET_OUT - ref) < 0.05 and G.keps_taper == G.stag_outer_local == G.X_GUSSET_OUT
        assert not any('stag positions' in x for x in G.warnings)


def test_drafted_ear_plates_follow_the_s70_rules_and_the_standard():
    """S80/S90 have no shop drawing (Filip round 25): drafted by the rules that reproduce 's70 standardert' to 0.05 mm,
    within the S-standard's plate length, boss radius and pin height."""
    import json
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import make_ear_library as M
    from shapely.geometry import Polygon
    lib = os.path.join(ROOT, 'bucketgen', 'library')
    e70 = json.load(open(os.path.join(lib, 'ears', 'S70.json'), encoding='utf-8'))
    d70 = M.draft('S70', cc=e70['cc_drawn'])
    assert Polygon(d70['outline']).exterior.hausdorff_distance(Polygon(e70['outline']).exterior) < 0.05
    std = json.load(open(os.path.join(lib, 'couplers.json'), encoding='utf-8'))['sizes']
    for k in ('S80', 'S90'):
        d = json.load(open(os.path.join(lib, 'ears', k + '.json'), encoding='utf-8'))
        assert d == M.draft(k)                                       # the library file is the drafter's output
        assert d['drafted'] and d['length'] <= std[k]['K_max'] and -d['u_front'] <= std[k]['M2']
        assert d['seat_v'] >= std[k]['F_min'] and d['hole_d'] == std[k]['M1'] + 0.5 and d['cc_drawn'] == std[k]['L3']


def test_s40_keps_is_t6_on_v80_and_still_carries_the_ears():
    """Filip round 25: keps on S40 buckets t6 S355. The plain-ear keps keeps leg 1's upper face (the ears' seat, flush
    with the roof top) and its free edges; bent on R10/V80 by class (Ri 13 chart, K 0.41 DIN 6935, provisional)."""
    import math
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from shapely.geometry import Polygon
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import flat_keps
    from bucketgen.families.pl.keps import section
    from bucketgen.geom.cad import volume, common
    assert section(16.0, 10.0, 'inner')['bend_centre'] == pytest.approx(section(16.0)['bend_centre'], abs=1e-9)  # t10: either reference is V2
    ov = {'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'coupler.size': 'S40',
          'profile.scale': 0.7, 'width': 1200, 'keps.enabled': True, 'thickness.svep': 6, 'thickness.sida': 5,
          'thickness.tak': 6, 'thickness.takf': 6, 'thickness.slit': 12, 'thickness.skar': 15, 'skar_w': 150}
    fam, s = registry.resolve(preset='PL1200_S45', overrides=ov)
    G = PLGeometry(s)
    assert G.KEPS_T == 6.0 and G.KEPS_KEEP == 'inner' and G.KEPS_BEND['die'] == 'V80' and G.KEPS_BEND['k'] == 0.41
    assert BRepExtrema_DistShapeShape(G.keps, G.ears[1]).Value() < 1e-3 and volume(common(G.keps, G.ears[1])) < 1e-3
    f = flat_keps(G, 'T', 'S355J2+N')
    assert f.thickness == 6.0 and f.bend_data[0]['die'] == 'V80' and not f.bend_data[0].get('short_ends')
    pred = 6.0 * Polygon(f.loops[0]).area + math.radians(55.0) * 36.0 * (0.5 - 0.41) * f.bend_data[0]['length']
    assert abs(pred / volume(G.keps) - 1) < 2e-4
    ov['coupler.size'] = 'S45'                                        # other classes keep V2's t10 and the preset's pair
    fam, s = registry.resolve(preset='PL1200_S45', overrides=ov)
    G = PLGeometry(s)
    assert G.KEPS_T == 10.0 and G.KEPS_BEND['die'] == 'V160'


def test_x_right_finds_the_outer_edge_past_holes():
    """geom.flats.x_right (filler 8: one line intersection instead of a 36-step bisection): the largest X still inside,
    past an internal hole, and None outside."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir
    from bucketgen.geom.cad import cut
    from bucketgen.geom.flats import x_right
    box = BRepPrimAPI_MakeBox(gp_Pnt(-100, 0, 0), gp_Pnt(100, 50, 50)).Shape()
    assert abs(x_right(box, 25.0, 25.0, hi=300.0) - 100.0) < 1e-6
    holed = cut(box, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(40, -1, 25), gp_Dir(0, 1, 0)), 10.0, 52.0).Shape())   # hole x 30..50
    assert abs(x_right(holed, 25.0, 25.0, hi=300.0) - 100.0) < 1e-6
    assert x_right(holed, 25.0, 80.0, hi=300.0) is None


def test_pl_det5_fits_as_cut_by_contact():
    """Filip round 26: Det 5 is trimmed by hand today; the model places the square-cut plate so it seats without trimming:
    touching the roof, no overlap, the flat equal to the 3D (the legs are the template's). PL1800's short leg rises
    towards the back, so the flange rests on its inner corner there."""
    import math
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from shapely.geometry import Polygon
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.families.pl.flats import flat_takf
    from bucketgen.geom.cad import volume, common
    for pre, rising in (('PL1600_S60', False), ('PL1800_S70', True)):
        fam, s = registry.resolve(preset=pre)
        G = PLGeometry(s)
        assert (G.th1 > 0) == rising
        assert volume(common(G.takf, G.tak)) < 1e-3 and BRepExtrema_DistShapeShape(G.takf, G.tak).Value() < 1e-3
        f = flat_takf(G, 'T', 'S355J2+N')
        pred = G.T_TAKF * Polygon(f.loops[0]).area + math.radians(G.DET5_DEG) * G.T_TAKF ** 2 * (0.5 - G.KF) * f.bend_data[0]['length']
        assert abs(pred / volume(G.takf) - 1) < 1e-4
        assert [round(x) for x in f.report['legs']] == [round(x) for x in G.det5_legs]


def test_ear_plate_past_the_roof_warns():
    """Filip round 26: ear plates never go past the roof. Round 35: the tail is trimmed first, down to a symmetrical
    standard ear, then the coupler goes ahead of the front as far as needed to end 10 inside the roof's back end, at most
    2 x the pin; only beyond that - or a hook ear, or ahead_pins 0 - the bucket is too small and the build warns."""
    from bucketgen.families.va.geometry import VAGeometry
    fam, s = registry.resolve(preset='TAND5T_S40', overrides={'coupler.size': 'S45'})
    G = VAGeometry(s)
    assert abs(G.EAR_INSIDE_ROOF - 10.0) < 0.5 and not any('past the roof' in w for w in G.warnings)
    assert abs(G.EAR_FIT[0] - 50.0) < 0.5 and abs(G.EAR_FIT[1] - 24.0) < 1.0      # tail 93 -> 43 behind the pin, then 24 ahead
    fam, s = registry.resolve(preset='TAND5T_S40', overrides={'coupler.size': 'S45', 'coupler.ahead_pins': 0.0})
    G = VAGeometry(s)                                               # held centred on the flange: does not fit
    assert G.EAR_INSIDE_ROOF < -50 and any('never go past the roof' in w for w in G.warnings)
    fam, s = registry.resolve(preset='TAND5T_S40', overrides={'coupler.size': 'S60'})
    G = VAGeometry(s)                                               # a hook ear: trimmed to symmetrical, never moved ahead
    assert G.EAR_FIT[1] == 0.0 and G.EAR_FIT[0] > 100 and G.EAR_INSIDE_ROOF < -0.5
    assert any('never go past the roof' in w for w in G.warnings)
    fam, s = registry.resolve(preset='TAND5T_S40')
    G = VAGeometry(s)                                               # fits centred: not moved
    assert G.EAR_INSIDE_ROOF > 0 and not any('past the roof' in w for w in G.warnings)
    assert G.EAR_FIT == (0.0, 0.0)


def test_pl_ears_trimmed_then_ahead():
    """Filip round 35 on the PL: PL1200_S45's S45 plates reached 64 past the roof's back end (the old rule only warned,
    the boss being in the way); now the tail is trimmed to a symmetrical standard ear and the coupler goes 24 ahead."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, s = registry.resolve(preset='PL1200_S45')
    G = PLGeometry(s)
    assert abs(G.EAR_INSIDE_ROOF - 10.0) < 0.5 and not any('past the roof' in w for w in G.warnings)
    assert abs(G.EAR_FIT[0] - 50.0) < 0.5 and abs(G.EAR_FIT[1] - 24.0) < 1.0


def test_ear_plates_end_before_the_rear():
    """Filip round 27: PL1600 keeps its roof and the ear plates' load-spreading tail is trimmed 10 mm before the rear,
    both pin holes kept; PL1800 is grown so its S70 plates (whose rear end is the pin boss) end 10 mm before it."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, s = registry.resolve(preset='PL1600_S60')
    G = PLGeometry(s)
    assert abs(G.EAR_INSIDE_ROOF - 10.0) < 0.05 and any('tail trimmed' in n for n in G.notes)
    fam, s = registry.resolve(preset='PL1800_S70')
    G = PLGeometry(s)
    assert 10.0 <= G.EAR_INSIDE_ROOF < 11.0 and not any('past the roof' in w for w in G.warnings)
    assert s['roof']['length'] == 680.0


def test_conical_pl_sides_cut_square(tmp_path):
    """Away work (custom list point 4): a PL with steeply leaning sides (a trapezoid / profile bucket) builds clean: the
    sidoslit is cut square round the skär and along the svep, so it is a flat-cut plate (Fusion mock places it within
    1 mm) and does not overlap the svep."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='PL1200_S45', overrides={'lean_deg': 25.0, 'side.construction': 'plain', 'tag': 'PLC'})
    summary, B = run(spec, str(tmp_path))
    ch = B.report['checks']
    assert ch['clash']['status'] == 'OK' and ch['fusion_mock']['status'] == 'OK' and ch['cutfiles']['status'] == 'OK'
    assert any('cut square along the svep' in n for n in B.notes) and any('square to its faces round the sk' in n for n in B.notes)


def test_pl_wear_ribs_and_teeth(tmp_path):
    """Away work (custom list points 3-4): the VA wear ribs and teeth on a PL. Ribs flush with the skär's underside
    (t = skär - svep), the first 100 behind the lip, 60 apart, to the end of the radius; teeth inside the side plates over
    the whole adapter, on a system whose lip range takes the skär."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='PL1600_S60', overrides={'wear_ribs.enabled': True, 'teeth.enabled': True, 'tag': 'PLT'})
    summary, B = run(spec, str(tmp_path))
    assert summary['status'] == 'OK'
    G = B.geometry
    assert G.T_RIB == spec['thickness']['skar'] - spec['thickness']['svep'] and len(G.ribs) == 7 and G.rib_s[0][0] == 100.0
    assert G.teeth['system'] == 'J250' and G.teeth['n'] == 7          # J300 takes 30-40 mm; the PL1600 skär is t25
    assert sum(1 for f in B.flats if f.det == '13') == 7
    assert any(r[0] == '11' for r in B.extra_rows)


def test_pl_smaller_radius_keeps_the_sidoslit(tmp_path):
    """Away work: PL1800 with a smaller svep radius lowers the roof until the side's last front straight is shorter than
    the sidoslit's compound back rounding (sb 30); the outline crossed itself and the sidoslit came out empty (the build
    crashed in the flats). The rounding now scales to the straight that is there, with a note."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import volume
    fam, spec = registry.resolve(preset='PL1800_S70', overrides={'profile.radius': 422.2})
    G = PLGeometry(spec)
    assert volume(G.sidoslit) > 3e6
    assert any('back rounding scaled' in n for n in G.notes)
    fam, spec = registry.resolve(preset='PL1800_S70')
    assert not any('back rounding scaled' in n for n in PLGeometry(spec).notes)     # the preset itself is untouched


def test_steep_welded_halfmoon_is_square_edged(tmp_path):
    """Away fuzz: a profile bucket (27 deg sides) with a welded half-moon - the plate met the svep and the side at an angle
    and came out bevelled (Fusion mock 1.5 mm off). Square-edged inside its mating geometry now."""
    from bucketgen.pipeline import run
    # the retired PROFIL600_S30 (round 45: PROFIL_S30 is SRF's 900/200), as overrides on its base
    fam, spec = registry.resolve(preset='PL1200_S45', overrides={
        'width_def': 'clear_lip', 'width': 600.0, 'lean_deg': 27.0, 'plan_deg': 0.0, 'wall_ref': 'floor', 'profile.radius': 500.0,
        'coupler.size': 'S30', 'wear_ribs.enabled': None, 'side.construction': 'welded_halfmoon', 'tag': 'PHM'})
    summary, B = run(spec, str(tmp_path))
    assert B.report['checks']['fusion_mock']['status'] == 'OK' and B.report['checks']['clash']['status'] == 'OK'


def test_profilskopa_1700_reference_45deg(tmp_path):
    """PROFIL1700_S45, the round 30-38 bucket kept as reference (round 45). Filip round 30-31: profilskopa from market S45 references (Steelwrist VB8-S45: 1700/300, 45 deg, 400 l, 290 kg).
    wall_ref floor: the angles are taken from the floor, which stands level in the output (the skär's faces are
    horizontal); plan 0 puts the floor direction in the side plane (normal without a Y part), so the whole front edge
    cuts one 45 deg slope. Sized on the cutting edges: 300 over the skär, about 1700 over the sidoslits at the top."""
    from bucketgen.pipeline import run
    from bucketgen.geom.cad import bbox
    from bucketgen.geom.occ_util import tris
    from bucketgen.families.pl.geometry import wall_angles_ga
    assert wall_angles_ga({'plan_deg': 10.5, 'lean_deg': 3.0}, 12.0) == (10.5, 3.0)          # GA (templates) untouched
    p, l = wall_angles_ga({'plan_deg': 0.0, 'lean_deg': 45.0, 'wall_ref': 'floor'}, 12.0)
    assert abs(math.tan(math.radians(p)) - math.sin(math.radians(12.0))) < 1e-12
    assert abs(math.tan(math.radians(l)) - math.cos(math.radians(12.0))) < 1e-12
    fam, spec = registry.resolve(preset='PROFIL1700_S45')
    summary, B = run(spec, str(tmp_path))
    assert summary['status'] == 'OK'
    G = B.geometry
    assert abs(G.W_CUT - 300.0) < 1e-6

    def big_normal(name):
        part = next(q for n, q in B.parts.items() if q is not None and n.startswith(name))
        T = tris(getattr(part, 'solid', part), 2.0)
        nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        u, a = np.round(nrm / np.linalg.norm(nrm, axis=1)[:, None], 4), np.linalg.norm(nrm, axis=1)
        keys = {}
        for k, ar in zip(map(tuple, u), a):
            keys[k] = keys.get(k, 0.0) + ar
        return np.array(max(keys, key=keys.get))
    assert abs(abs(big_normal('07')[2]) - 1.0) < 1e-4                         # the floor (skär) stands level
    n = big_normal('03')
    assert abs(n[1]) < 1e-3 and abs(abs(n[0]) - abs(n[2])) < 1e-3              # 45 deg from the floor, no plan angle
    xs = [bbox(getattr(q, 'solid', q)) for q in B.parts.values() if q is not None]
    assert 1690.0 < max(hi[0] for lo, hi in xs) - min(lo[0] for lo, hi in xs) < 1710.0
    # round 44: the roof and Det 5 reach the 45 deg walls (they stopped at +-550, 94-198 mm short, ends open), which
    # closes the box behind Det 5: it is no longer counted as volume (349 / 423 l before), and the mass gains 17 kg
    assert 305.0 < B.report['capacity']['struck_l'] < 325.0 and 245.0 < B.report['mass_total'] < 262.0
    assert G.RIBS_ON and any(f.det == '13' and abs(f.thickness - 12.0) < 1e-9 for f in B.flats)
    ch = B.report['checks']
    assert ch['joints']['status'] == 'OK' and ch['flat3d']['status'] == 'OK', (ch['joints'], ch['flat3d'])
    lo, hi = bbox(next(q.solid for n, q in B.parts.items() if n.startswith('02')))
    assert hi[0] > 800.0 and lo[0] < -800.0
    assert next(f for f in B.flats if f.det == '02').ext[0] > 1600.0           # its cut file too (it was cut at 900)


def test_ribs_refused_on_halfmoon_profile_bucket():
    """Round 31 fuzz: a half-moon side on 45 deg walls with wear ribs - the half-moon facets leave the ribs on the radius
    no room. Refused with the real reason (it said 'the outline does not close ... change the profile inputs')."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, spec = registry.resolve(preset='PROFIL1700_S45', overrides={'side.construction': 'welded_halfmoon', 'wear_ribs.enabled': True})
    with pytest.raises(registry.SpecError, match='half-moon facets'):
        PLGeometry(spec)


def test_fuzz_finds_pl(tmp_path):
    """Away fuzz (tools/fuzz.py), PL: (1) PL1800 at floor 456: the steeper first front straight put the sidoslit band's
    lower line below the floor at the tip - empty sidoslit, crash in the flats; the tip moves back along the floor.
    (2) PL1600 at a 22 deg lean and floor 505: a notch at the keps' end left a 0.16 mm spike - a self-crossing CUT
    contour; the keps outline is opened by 0.2 mm."""
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import volume
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset='PL1800_S70', overrides={'profile.floor_len': 456.5})
    G = PLGeometry(spec)
    assert volume(G.sidoslit) > 3e6 and any('tip moved' in n for n in G.notes)
    fam, spec = registry.resolve(preset='PL1600_S60', overrides={'lean_deg': 22.0, 'profile.floor_len': 504.91, 'tag': 'FZK'})
    summary, B = run(spec, str(tmp_path))
    assert B.report['checks']['cutfiles']['status'] == 'OK'


def test_pl_roof_down_on_the_front_round_is_refused_clearly():
    """Away fuzz 6: PL1800 below radius ~400 puts the roof on the side's front-edge round; the sidoslit cannot close. A
    clear refusal that says what to change (and the change works)."""
    import pytest
    from bucketgen.families.pl.geometry import PLGeometry
    fam, spec = registry.resolve(preset='PL1800_S70', overrides={'profile.radius': 399.12})
    with pytest.raises(registry.SpecError, match='roof_h'):
        PLGeometry(spec)
    fam, spec = registry.resolve(preset='PL1800_S70', overrides={'profile.radius': 399.12, 'profile.roof_h': 300.0})
    PLGeometry(spec)


def test_pl_wear_ribs_by_class():
    """Filip round 31: cross wear ribs on a PL from S40 up (empty = the class rule); explicit values win."""
    from bucketgen.families.pl.geometry import PLGeometry
    G = {'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'keps.enabled': False,
         'wear_ribs.enabled': None}
    small = dict(G, **{'coupler.size': 'S30', 'profile.scale': 0.5, 'width': 800, 'thickness.svep': 4, 'thickness.sida': 4,
                       'thickness.tak': 4, 'thickness.takf': 4, 'thickness.slit': 10, 'thickness.skar': 10, 'skar_w': 150})
    fam, spec = registry.resolve(preset='PL1200_S45', overrides=small)
    assert not PLGeometry(spec).ribs
    fam, spec = registry.resolve(preset='PL1200_S45', overrides=dict(G, **{'coupler.size': 'S45'}))
    g = PLGeometry(spec)
    assert g.ribs and any('class rule' in n for n in g.notes)
    fam, spec = registry.resolve(preset='PL1600_S60')
    assert PLGeometry(spec).ribs
    fam, spec = registry.resolve(preset='PL1600_S60', overrides={'wear_ribs.enabled': False})
    assert not PLGeometry(spec).ribs


def test_pl_fixed_roof_longer_floor_has_no_gap_at_the_roof_front():
    """Filip's Fusion test 2.3 (round 39): PL1600_S60 with floor 595.09 / roof height 93.2579 keeps the fixed roof; the
    sidoslit's top front had ended 14 behind the roof's front, an open gap down to Det 5. Its upper straights now slide
    forward so it stands 34.9 ahead, as on the fitted preset (and on the preset itself nothing moves)."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, spec = registry.resolve(preset='PL1600_S60')
    G0 = PLGeometry(spec)
    assert not any('round 39' in n for n in G0.notes + G0.warnings)
    fam, spec = registry.resolve(preset='PL1600_S60', overrides={'profile.floor_len': 595.09, 'profile.roof_h': 93.2579})
    G = PLGeometry(spec)
    assert any('upper straights moved' in n for n in G.notes), G.notes
    assert not any('round 39' in w for w in G.warnings)
    pr = G.tpl['profile_rule']
    assert abs(pr['top_front_u'] - pr['roof_front_u'] - 34.8843) < 0.5, pr


def test_pin_on_teeth_warning_names_the_system_built():
    """Fusion test step 4 (2026-12-04 check): a pin-on PL1600 with teeth warned "J350 used" while the t25 skär got J250
    (J350's lip is 35-45). The warning now names the system actually built, and there is no "class system" note."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, spec = registry.resolve(preset='PL1600_S60', overrides={
        'teeth.enabled': True, 'coupler.type': 'PIN_ON', 'coupler.pin_d': 80.0, 'coupler.pin_cc': 500.0,
        'coupler.ear_inside': 400.0})
    G = PLGeometry(spec)
    assert G.teeth['system'] == 'J250'
    w = [x for x in G.warnings if 'No tooth system' in x]
    assert len(w) == 1 and 'J250 used (the largest that takes the t25 skär)' in w[0], G.warnings
    assert not any('J350' in x for x in G.warnings + G.notes), (G.warnings, G.notes)


def test_joint_and_flat_checks_catch_a_gap_and_a_short_flat():
    """Round 44: the two checks that would have caught PROFIL_S45 (its roof 94-198 mm off the walls, its roof and Det 5
    flats cut at 900 mm while the parts were 1100): a joint more than 2 mm apart fails, a touching one passes; a flat
    that is not its part fails."""
    from types import SimpleNamespace as NS
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    from bucketgen.checks import joints, flat3d
    from bucketgen.model import FlatDef

    def box(x0, x1):
        return NS(solid=BRepPrimAPI_MakeBox(gp_Pnt(x0, 0, 0), gp_Pnt(x1, 100, 10)).Shape())
    for gap, want in ((0.0, 'OK'), (1.5, 'OK'), (5.0, 'FAIL')):
        b = NS(parts={'02 Tak': box(0, 100), '03 Sida H': box(100 + gap, 110 + gap), '11 Tand 1': box(500, 510)},
               joints=[dict(joint='02 Tak – 03 Sida'), dict(joint='11 Tandhållare – 07 Skär')], flats=[])
        r = joints(b)
        assert r['status'] == want and [j['joint'] for j in r['joints']] == ['02 Tak – 03 Sida'], (gap, r)
    sq = [(0, 0), (100, 0), (100, 100), (0, 100)]
    ok = FlatDef(det='02', title='Tak', qty=1, material='S355', thickness=10.0, loops=[sq], volume=1e5)
    short = FlatDef(det='02', title='Tak', qty=1, material='S355', thickness=10.0, loops=[[(0, 0), (82, 0), (82, 100), (0, 100)]],
                    volume=1e5)
    assert flat3d(NS(flats=[ok]))['status'] == 'OK'
    r = flat3d(NS(flats=[short]))
    assert r['status'] == 'FAIL' and abs(r['off'][0]['diff_pct'] + 18.0) < 0.01


def test_halfmoon_rib_flats_end_on_the_facets():
    """Round 44, found by the new flat check: on a PL with a bent half-moon the ribs on the radius end on the half-moon
    facets, inside the side planes (as the svep does), but their flats were drawn between the side planes: PL1600_S60's
    ribs were up to a third too long in the cut files. The flats are now read off the ribs."""
    from bucketgen.families import pl
    from bucketgen.checks import flat3d
    fam, spec = registry.resolve(preset='PL1600_S60')
    B = pl.build(spec)
    G = B.geometry
    rows = [r for r in flat3d(B)['flats'] if r['flat'].startswith('13')]
    assert len(rows) == 7 and max(abs(r['diff_pct']) for r in rows) < 0.2, rows
    for f, (sa, sb) in zip([f for f in B.flats if f.det == '13'], G.rib_s):
        width = float(np.ptp(np.array(f.loops[0])[:, 0]))
        assert width <= max(G.rib_length(sa, G.T_RIB / 2), G.rib_length(sb, G.T_RIB / 2)) + 0.5   # never past the planes
    f5 = next(f for f in B.flats if f.title == 'Slitlist 05')
    assert float(np.ptp(np.array(f5.loops[0])[:, 0])) < G.rib_length(G.rib_s[4][1], G.T_RIB / 2) - 150.0


def test_va500_roof_flat_reaches_the_roof_ends():
    """Round 44, found by the new flat check: VA500's roof flat was sampled only out to W/2 + 200 = 450 mm while the roof
    reaches 480: the cut file was 889 mm wide instead of 961. The flats now follow the solids."""
    from bucketgen.families import va
    from bucketgen.checks import flat3d
    fam, spec = registry.resolve(preset='VA500_S45')
    B = va.build(spec)
    f = next(f for f in B.flats if f.det == '02')
    assert float(np.ptp(np.array(f.loops[0])[:, 0])) > 950.0
    assert next(r for r in flat3d(B)['flats'] if r['flat'] == '02 Tak')['diff_pct'] > -0.5


def test_no_keps_no_stags_and_double_bottom_flat_follows_the_plate():
    """Round 44 sweep, found by the new checks: (1) PL1800_S70 with the keps off still got its four stags, one standing
    78 mm off the roof: the stags brace the keps, so they go with it; (2) the double-bottom plate on a half-moon PL1200
    was drawn between the side planes (+18 % in its cut file): it is read off the plate, developed on its neutral axis
    where it is rolled with the svep."""
    from bucketgen.families import pl
    from bucketgen.checks import joints, flat3d
    fam, spec = registry.resolve(preset='PL1800_S70', overrides={'keps.enabled': False})
    B = pl.build(spec)
    assert not [k for k in B.parts if k.startswith('10')] and not [f for f in B.flats if f.det == '10']
    assert joints(B)['status'] == 'OK' and any('stags left out' in n for n in B.notes)
    fam, spec = registry.resolve(preset='PL1200_S45', overrides={'wear_ribs.kind': 'plate'})
    B = pl.build(spec)
    row = next(r for r in flat3d(B)['flats'] if r['flat'].startswith('14'))
    assert abs(row['diff_pct']) < 0.2, row


def _cutter_edge(B):
    """The cutter's cutting edge (its front edge on the outer face) in the level output frame: points, the skär tip."""
    from bucketgen.geom.occ_util import tris
    P = tris(B.parts['06 Sidoslit H'].solid, 1.0).reshape(-1, 3)
    sk = tris(B.parts['07 Skär'].solid, 1.0).reshape(-1, 3)
    sv = tris(B.parts['01 Svep'].solid, 2.0).reshape(-1, 3)
    fwd = 1.0 if sk[:, 1].mean() > sv[:, 1].mean() else -1.0
    return P, sk, fwd


@pytest.mark.parametrize('preset,width,over_tips,half_deg,tip_z,length,mass,srf_l,tube', [
    ('PROFIL_S45', 300.0, 1872.0, 47.0, 735.0, 936.0, (200.0, 220.0), (262.0, 327.0), (395.0, 574.0, 51.0)),
    ('PROFIL_S30', 200.0, 1121.0, 35.5, 640.0, 635.0, (80.0, 95.0), (90.0, 111.0), (275.0, 474.0, 35.0))])
def test_srf_profilskopa(tmp_path, preset, width, over_tips, half_deg, tip_z, length, mass, srf_l, tube):
    """Filip round 45: profilskopor after SRF's drawings (S45 1600/300 and S30/180 900/200): separate straight Hardox 500
    cutters on straight front edges, past the side tops; bent box roof with Det 5; the V and the length as drawn; every
    check OK. SRF lists 229 kg / 90 kg. Round 46 ("the drawing decides the cutter thickness and tip width"): the drawn
    bottom width is between the cutters' inner faces at the skär's top, the drawn tip width over their outer top corners
    at the drawn height (the plate cut square, its inner corner higher). Round 47 (Filip: the cutters go past the roof
    edge): the roof's front not ahead of SRF's tube front (round 48's shorter flange ends behind it, within the tube), its
    top within 25 of the tube's top, the cutters' tips 90+ above.
    Round 48 (Filip: the volume should correlate with SRF's): struck and heaped within 3 % of SRF's drawing (ISO 7451).
    Round 49: the cutter tips level as drawn (the flat the square-cut outer face, the inner corner bevelled), SRF's two
    roof slots in the roof and its flat."""
    from bucketgen.pipeline import run
    fam, spec = registry.resolve(preset=preset)
    summary, B = run(spec, str(tmp_path))
    assert summary['status'] == 'OK', B.report['checks']
    cap = B.report['capacity']
    assert mass[0] < B.report['mass_total'] < mass[1]
    assert abs(cap['struck_l'] / srf_l[0] - 1) < 0.03 and abs(cap['heaped_l'] / srf_l[1] - 1) < 0.03
    P, sk, fwd = _cutter_edge(B)
    ground = sk[:, 2].min()
    assert abs(sk[:, 2].max() - ground - 20.0) < 0.5                         # the skär (20 x 200) lies level
    o = P[np.argmax(np.abs(P[:, 0]))]                                          # the outer top corner
    assert abs(o[2] - ground - tip_z) < 3.0 and abs(2 * abs(o[0]) - over_tips) < 4.0   # drawn tip height and tip width
    T = B.geometry.T_SLIT
    assert abs(P[:, 2].max() - o[2]) < 0.3                                    # round 49: the tip level, as drawn
    fl06 = next(f for f in B.flats if f.det == '06')
    assert 'vågrät' in fl06.note and abs(fl06.ref_area * T / fl06.volume - 1) < 0.02   # flat: the outer face, square-cut
    roof = next(f for f in B.flats if f.det == '02')
    sl = spec['roof']['slots']
    assert len(roof.loops) == 3                                               # round 49: SRF's two roof slots
    for L in roof.loops[1:]:
        w_ = np.ptp(np.asarray(L)[:, 0])                                     # the rounded corners trim the widest point
        assert abs(np.ptp(np.asarray(L)[:, 1]) - sl['length']) < 0.5 and sl['w_front'] - sl['r'] < w_ <= sl['w_front'] + 0.01
    from bucketgen.geom.cad import bbox
    (s0, s1), (k0, k1) = bbox(B.parts['01 Svep'].solid), bbox(B.parts['07 Skär'].solid)
    assert abs(max(s1[1], k1[1]) - min(s0[1], k0[1]) - length) < 12.0         # skär tip to the svep's back, as drawn
    assert abs(B.geometry.CLEAR_TIPS - width) < 1e-6                         # inner faces at the skär's top, as drawn
    from bucketgen.geom.occ_util import tris
    R = tris(B.parts['02 Tak'].solid, 1.0).reshape(-1, 3)
    y_tip = sk[:, 1].min() if fwd < 0 else sk[:, 1].max()                   # the skär's tip
    front = (R[:, 1].min() - y_tip) if fwd < 0 else (y_tip - R[:, 1].max())  # the roof's front behind it
    yc, zc, rt = tube
    assert yc - rt - 3.0 < front < yc                                        # the roof's front within SRF's tube, not ahead
    assert 0.0 <= R[:, 2].max() - ground - (zc + rt) < 25.0                  # its top at the tube's top
    assert o[2] - R[:, 2].max() > 90.0                                       # the cutters stand clear past the roof
    assert abs(B.geometry.W_CUT - width - 2 * T / math.cos(math.radians(half_deg))) < 0.01   # the skär under the cutters
    # seen along the floor the cutter's outer face is the V's side, half_deg from the vertical (its corners: a planar part
    # tessellates to its corners only)
    tops, lows = P[P[:, 2] > ground + 0.6 * tip_z], P[P[:, 2] < ground + 0.3 * tip_z]
    t_, l_ = tops[np.argmax(np.abs(tops[:, 0]))], lows[np.argmax(np.abs(lows[:, 0]))]
    assert abs(math.degrees(math.atan2(abs(t_[0]) - abs(l_[0]), t_[2] - l_[2])) - half_deg) < 1.0
    segs = B.geometry.tpl['sidoslit']['segs']
    assert len(segs) == 4 and all(sg[0] == 'L' for sg in segs)                # a straight cutter: four straight sides
    assert B.report['checks']['joints']['status'] == 'OK' and B.report['checks']['flat3d']['status'] == 'OK'
    assert any(f.det == '06' and f.material == 'Hardox 500' for f in B.flats)


def test_cutter_needs_a_straight_front_edge():
    """sidoslit.kind cutter with the PL's rounded front edge is refused with what to change."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, spec = registry.resolve(preset='PL1200_S45', overrides={'sidoslit.kind': 'cutter', 'sidoslit.protrude': 150.0})
    with pytest.raises(registry.SpecError, match='straight side front edge'):
        PLGeometry(spec)


def test_holes_check_tells_a_polyline_circle_from_a_rounded_slot():
    """Round 49: a circle written as a polyline is still caught; a rounded trapezoid slot (its points clustered in the corner
    arcs) is not taken for one."""
    from bucketgen.checks import holes
    from bucketgen.model import FlatDef
    from shapely.geometry import Polygon
    outer = np.array([[0, 0], [1000, 0], [1000, 800], [0, 800]], float)
    circle = np.array([[300 + 40 * math.cos(a), 300 + 40 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    slot = np.array(Polygon([(555, 100), (645, 100), (661, 275), (539, 275)]).buffer(-20, quad_segs=8).buffer(20, quad_segs=8).exterior.coords)[:-1]
    class _B:
        flats = [FlatDef(det='02', title='Tak', qty=1, material='S355J2+N', thickness=6.0, loops=[outer, circle, slot], label=[])]
    issues = holes(_B())['issues']
    assert len(issues) == 1 and 'r 40.00' in issues[0]


@pytest.mark.parametrize('preset,mass,struck,back,teeth,pitch,width_key,width,rib_t', [
    ('TAND1200_S60', 529.1, 657.9, 1116.0, 5, 272.0, 'clear_sidoslit_tips', 1200.0, 12.0),
    ('TAND900_S60', 430.1, 485.2, 1116.0, 4, 263.0, 'clear_sidoslit_tips', 900.0, 12.0),
    ('KABEL450_S60', 285.9, 323.9, 1327.0, 0, None, 'over_sidoskar_front', 450.0, 6.0)])
def test_s60_buckets_from_the_drafts(tmp_path, preset, mass, struck, back, teeth, pitch, width_key, width, rib_t):
    """Filip rounds 50-51: S60 tandskopor (1200, 900) and a 450 kabelskopa from the drafts in Drive, built with our box
    roof, S60 ear plates and teeth rules: every check OK; the svep's back where drawn (from the skär's front); the teeth as
    drawn; the width as Filip set it (round 51: the tandskopor clear between the sidoslit tips, the kabel 450 over the band);
    ribs t12 / t6 as drawn, the skär below them accepted (a note, not a warning). Mass and struck pinned to the build (the
    drafts: 532.4 / 460 / 267.9 kg, struck 631 / 420 / 274 l - DECISIONS rounds 50-51 say why ours differ)."""
    from bucketgen.pipeline import run
    from bucketgen.geom.cad import bbox
    fam, spec = registry.resolve(preset=preset)
    summary, B = run(spec, str(tmp_path))
    assert summary['status'] == 'OK', B.report['checks']
    assert not B.warnings, B.warnings
    assert abs(B.report['mass_total'] / mass - 1) < 0.02 and abs(B.report['capacity']['struck_l'] / struck - 1) < 0.02
    P = {n: p.solid for n, p in B.parts.items() if not p.placeholder}
    sv, sk = bbox(P['01 Svep']), bbox(P['07 Skär'])
    assert abs(sv[1][1] - sk[0][1] - back) < 6.0                              # svep back from the skär's front, as drawn
    tx = sorted((bbox(s)[0][0] + bbox(s)[1][0]) / 2 for n, s in P.items() if n.startswith('11 Tand '))
    assert len(tx) == teeth and (not teeth or np.allclose(np.diff(tx), pitch, atol=0.5))
    assert abs(B.meta[width_key] - width) < 0.01
    assert all(abs(bbox(s)[1][2] - bbox(s)[0][2]) >= rib_t - 0.01 for n, s in P.items() if n.startswith('13'))
    assert B.spec['thickness']['slitlist'] == rib_t
    assert abs(B.meta['ear_cc'] - 480.25) < 0.01 and abs(B.meta['ear_inside'] - 342.0) < 0.01   # our S60 ear plates


def test_band_sidoslit_on_a_straight_front_edge_is_refused():
    """CI fuzz seed 11 (after filler 3 added sidoslit.kind to the knobs): PROFIL_S45 turned to a band sidoslit crashed
    with a bare ValueError (its single straight front edge has no round for the band); now a refusal that says what to
    use, the mirror of the cutter's."""
    from bucketgen.families.pl.geometry import PLGeometry
    fam, s = registry.resolve(preset='PROFIL_S45', overrides={'sidoslit.kind': 'band'})
    with pytest.raises(registry.SpecError, match='A band sidoslit .9 Sidoslit kind = Band. needs a side front edge with a round'):
        PLGeometry(s)
