"""Virtual prototype page: the generator's dialog in a browser, with the engine's builds behind it.

    python tools/prototype_page.py [--only TAG] [--jobs 3] [--out out/prototype] [--no-validate]

What it writes (publish the folder as an artifact: index.html with data/*.json and schema.json beside it):
  index.html          tools/prototype_page.html with the morph core (tools/prototype_core.js) inlined
  schema.json         python -m bucketgen schema: every parameter, its range, tab and group, every preset (the dialog)
  data/<tag>.json     per preset: the engine build (parts as oriented meshes, mass per part, checks, stycklista, flats,
                      bends), the datums the page stretches it by (floor line, arc, back, strike points, ear zone, inside
                      width) and the cavity's section at the centre plane
  validation.json     engine builds of changed presets next to what the page predicts for them (tools/prototype_check.js)

The page builds nothing itself: for a preset it shows the engine's build, and for changed inputs it stretches that build
the way the engine's rules stretch a bucket (a wider bucket moves the sides out and keeps the ears; a longer floor moves
the cutter forward and keeps the back, arc, roof and coupler; a higher roof lifts everything above the arc; a profile
scale scales the side view about the svep back). Mass and ISO 7451 volume follow from the stretched parts; the checks
that depend on the stretched sizes (rolls, press length and force, plate size, tooth pitch) are recomputed, the rest are
the preset's. The job file it writes is the add-in's, so the engine builds the exact bucket from it.
"""
import argparse
import base64
import concurrent.futures as cf
import datetime
import glob
import json
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from review_page import PRESETS, CHECK_LABELS, hash_name, _rows  # noqa: E402

# cases the page must predict: (preset, overrides) -> compared with full engine builds
VALIDATION = [
    ('PL1600_S60', {'width': 1800.0}),
    ('PL1600_S60', {'width': 1400.0}),
    ('PL1600_S60', {'profile.floor_len': 595.09, 'profile.roof_h': 93.2579}),    # Filip's custom check (2026-11-29)
    ('PL1600_S60', {'profile.scale': 1.1}),
    ('PL1800_S70', {'width': 2000.0}),
    ('PL1200_S45', {'width': 1000.0}),
    ('VA500_S45', {'width': 800.0}),
    ('VA500_S45', {'profile.floor_len': 644.51}),
    ('TAND5T_S40', {'width': 900.0}),
    ('VA900_stor', {'width': 1100.0}),
    ('PL1800_S70', {'profile.roof_h': 288.6629}),
    ('PL1200_S45', {'profile.floor_len': 345.09, 'width': 1100.0}),
    ('VA500_S45', {'profile.back_len': 261.774}),
    ('TAND5T_S40', {'profile.floor_len': 452.054}),
    ('TAND2000_S90', {'width': 1800.0, 'profile.floor_len': 760.54}),
    ('TAND1200_S60', {'width': 1000.0}),
    ('KABEL450_S60', {'width': 500.0}),
    ('PL1200_S45', {'coupler.size': 'S40'}),
    ('VA500_S45', {'coupler.size': 'S50', 'width': 600.0}),
    ('TAND5T_S40', {'coupler.size': 'S45'}),
    ('SALL_S40', {'width': 900.0}),
    ('PROFIL_S30', {'width': 300.0, 'coupler.size': 'S40'}),
    ('GALLER_S45', {'width': 1300.0}),                                           # round 31-36 gallerskopa
    ('PROFIL_S45', {'width': 400.0}),                                            # round 31 profilskopa
    ('PL1600_S60', {'profile.radius': 532.5}),
    ('PL1800_S70', {'profile.radius': 422.2}),
    # round 55, the configurator's keps choice: the shop's S60 without its keps, PL1200 with one, S40 with one
    ('PL1600_S60', {'coupler.type': 'S_GRIND', 'coupler.size': 'S60', 'coupler.pin_cc': None, 'coupler.ear_inside': None,
                    'keps.enabled': False}),
    ('PL1200_S45', {'keps.enabled': True, 'width': 1300.0}),
    ('PL1200_S45', {'coupler.size': 'S40', 'keps.enabled': True, 'profile.scale': 0.7, 'width': 1200.0}),
    ('VA500_S45', {'profile.Ri': 550.0}),
    ('TAND5T_S40', {'profile.Ri': 400.0}),
]


def mesh_oriented(shape, lin=0.3, ang=0.12):
    """Triangles (n, 3, 3) wound outward (reversed faces flipped), so a closed part's signed volume is its volume."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(shape, lin, False, ang, True)
    out = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        loc = TopLoc_Location()
        T = BRep_Tool.Triangulation_s(f, loc)
        if T is not None:
            tr = loc.Transformation()
            P = np.array([[q.X(), q.Y(), q.Z()] for q in (T.Node(i).Transformed(tr) for i in range(1, T.NbNodes() + 1))])
            idx = np.array([T.Triangle(i).Get() for i in range(1, T.NbTriangles() + 1)]) - 1
            if f.Orientation() == TopAbs_REVERSED:
                idx = idx[:, ::-1]
            out.append(P[idx])
        ex.Next()
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def signed_volume(T):
    return float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0)


def role(name, cx, ear_x):
    det = name[:2]
    if det in ('03', '04', '06', '12', '14', '15'):
        return 'side'
    if det == '08':
        return 'ear'
    if det == '10':
        return 'mid' if ear_x and abs(cx) > ear_x + 40 else 'ear'
    if det == '11':
        return 'tooth'
    return 'centre'


def _yz(v):
    return [round(float(v[0]), 4), round(float(v[1]), 4)]


def datums(B):
    """The page's stretch datums in the build frame (Y back, Z up, origin at the cutter's front-bottom centre)."""
    G = B.geometry
    fam = B.family
    if fam == 'pl':
        R = np.array([[G.ca, -G.sa], [G.sa, G.ca]])
        fin = lambda q: np.asarray(G.to_final_pt([0.0, *q]))[1:]
        rot = lambda d: R @ np.asarray(d, float)
        lip = fin(G.lip_in)
        uf, nf = rot(G.uf), rot(G.nf)
        arc0 = fin(G.T_in)                                            # inner floor meets the arc
        back0 = fin(G.Bk_in)                                          # the arc meets the back straight
        ub = rot(np.array([0.0, 1.0]))                                # the svep back is vertical in GA
        C = fin(G.ARC_C)
        A = fin(G.front_top)
        Bp = fin(G.P0 - G.L_FL * G.nu)
        scale_o = fin(np.array([G.Yb_in, G.ARC_C[1]]))
        width_in = float(G.CLEAR_LIP)
        width_def = B.spec['width_def']
        ref = dict(cutting=G.W_CUT, clear_tips=G.CLEAR_TIPS, clear_lip=G.CLEAR_LIP)
        # Filip round 12: a longer floor re-aims the side's first front straight from the moved lower corner to its upper
        # corner, which stays; the stretch fades from the floor to that corner's height (side plane v ~ height over the floor)
        sg = G.tpl['side_front']['segs']
        lines = [q for q in sg if q[0] == 'L']
        p0, p1 = np.asarray(lines[0][1], float), np.asarray(lines[0][2], float)
        if len(lines) > 1:
            q0, q1 = np.asarray(lines[1][1], float), np.asarray(lines[1][2], float)
            d0, d1 = p1 - p0, q1 - q0
            M = np.array([[d0[0], -d1[0]], [d0[1], -d1[1]]])
            try:
                t_, _ = np.linalg.solve(M, q0 - p0)
                corner = p0 + t_ * d0
            except np.linalg.LinAlgError:
                corner = p1
        else:
            corner = p1
        h_shear, floor_rule = float(corner[1]), 'shear'
        roof_slope, h_corner, roof_follows = 0.0, 0.0, 'back'
        wref = A                                                       # the width is held at the cutter front
    else:
        off = np.array([G.L_NOSE, G.T_SKAR])
        fin = lambda q: np.asarray(q, float) + off
        rot = lambda d: np.asarray(d, float)
        lip = fin([G.Y0, 0.0])
        uf, nf = np.array([1.0, 0.0]), np.array([0.0, 1.0])
        arc0 = fin([G.Yc, 0.0])
        back0 = fin([G.Y_back, G.Zc])
        ub = np.array([0.0, 1.0])
        C = fin(G.C)
        A = fin([-G.L_NOSE, 0.0])
        Bp = fin(G.P3 + G.T_TAK * G.d)
        scale_o = fin([G.Y_back, G.Zc])
        w = G.widths()
        width_in = float(w['inner_front'])
        width_def = B.spec['width_def']
        ref = dict(over_sidoskar_front=w['over_sidoskar_front'])
        wref = lip                                                     # over the sidoskär at the svep front
        # a longer VA floor moves the back away from the tip; the roof line keeps its angle through the moved back, so
        # the front edge's upper straight meets it higher: the roof front rises tan(roof) per mm (VA500: 0.49)
        roof_slope = float(G.d[1] / abs(G.d[0]))
        # does the roof's front (the strike point) stay with the cutter or with the back when the floor grows? (VA500's
        # roof stretches to its face rule; a tandskopa's roof has a fixed length.) Measured on the engine's own geometry.
        roof_follows = 'front'
        fl = (B.spec.get('profile') or {}).get('floor_len')
        if fl is not None:
            import copy
            from bucketgen import registry
            sp2 = copy.deepcopy(B.spec)
            registry.put(sp2, 'profile.floor_len', float(fl) + 10.0)
            G2 = type(G)(sp2)
            dB = float((G2.P3 - G.P3)[0])                                  # GA frame: origin at the tip, so the back moves +10
            roof_follows = 'back' if abs(dB - 10.0) < abs(dB) else 'front'
        segs = (B.spec.get('front') or {}).get('segs') or []
        h_corner = float(sum(float(g['len']) * math.sin(math.radians(float(g['deg']))) for g in segs[:-1] if g.get('len')))
        h_shear, floor_rule = None, 'shift'                            # VA: the side tip and front stay with the cutter; the
                                                                       # back moves (profile origin at the tip), the roof stretches
    # the side plates' inner plane in this frame, x = a + b y + c z (sampled from the engine's own side-face function)
    if fam == 'pl':
        xf = lambda Y, Z: G.Xface(G.p, Y, Z, G.T_SIDE)
    else:
        xf = lambda Y, Z: G.Xout(Y, Z, -G.T_SIDE)
    smp = [(0.0, 0.0), (1000.0, 0.0), (0.0, 1000.0), (500.0, 500.0)]
    rows = [(1.0, *fin(np.array(q))) for q in smp]
    side_plane = np.linalg.lstsq(np.array(rows), np.array([xf(*q) for q in smp]), rcond=None)[0]
    # wear ribs: the engine places whole ribs at a fixed pitch over the floor and the radius; the page estimates the count
    ribs = getattr(G, 'ribs', None) or []
    rib_pitch = (float(G.rib_w) + float((B.spec.get('wear_ribs') or {}).get('gap') or 60.0)) if ribs and getattr(G, 'rib_w', None) \
        and getattr(G, 'RIB_KIND', 'ribs') != 'plate' else None
    arc_rad = math.radians(float(G.dth)) if fam == 'pl' else math.pi / 2
    # filler 8: the engine's own rib rule (first gap, rib width, pitch, ribs while one still ends within the span to the
    # radius' end) so the page counts whole ribs as the engine does
    rib_end = rib_first = None
    if rib_pitch:
        rib_end = float(G.Lf + G.R_out * math.radians(G.dth)) if fam == 'pl' else float(G.Yc - G.Y0 + (G.Ri + G.T_SV) * math.pi / 2)
        rib_first = float(G.rib_s[0][0])
    h_top = float((Bp - arc0) @ nf)                                    # the floor stretch fades out at the roof's front
    return dict(lip=_yz(lip), uf=_yz(uf), nf=_yz(nf), arc0=_yz(arc0), back0=_yz(back0), ub=_yz(ub), C=_yz(C), A=_yz(A),
                B=_yz(Bp), scale_o=_yz(scale_o), h_top=round(h_top, 3), floor_rule=floor_rule,
                h_shear=round(h_shear, 3) if h_shear else None, wref=_yz(wref),
                side_plane=[round(float(x), 6) for x in side_plane],
                roof_slope=round(roof_slope, 6), h_corner=round(h_corner, 3), roof_follows=roof_follows,
                roof_dir=_yz(rot(G.d)), rib_pitch=rib_pitch, arc_rad=round(arc_rad, 6),
                rib_end=round(rib_end, 3) if rib_end is not None else None,
                rib_first=round(rib_first, 3) if rib_first is not None else None,
                rib_w=round(float(G.rib_w), 3) if rib_pitch else None, width_in=round(width_in, 3),
                width_def=width_def, width=float(B.spec['width']), width_ref={k: round(float(v), 3) for k, v in ref.items()})


def cavity_section(B, cap):
    """The struck cavity cut at X = 0, as polygons in (Y, Z) of the build frame (outer rings; holes are none)."""
    from section_view import section_polys
    G = B.geometry
    void = getattr(G, '_cavity_void', None)
    if void is None:
        return []
    polys = section_polys(G.final(void))
    return [[[round(x, 2), round(y, 2)] for x, y in list(P.exterior.coords)[:-1]] for P in polys if P.area > 1.0]


def build_one(preset, out_root, overrides=None, light=False):
    """Engine build (every check) of a preset, or with overrides; light=True returns only the figures."""
    from bucketgen import registry
    from bucketgen.pipeline import run
    from bucketgen.model import DENSITY
    fam, spec = registry.resolve(preset=preset, overrides=overrides or {})
    out = os.path.join(out_root, 'build', preset if not overrides else preset + '_' + str(abs(hash(json.dumps(overrides, sort_keys=True))) % 10 ** 8))
    summary, B = run(spec, out, log=lambda *a, **k: None, do_checks=not light)
    rep = B.report
    cap = rep.get('capacity') or {}
    if light:
        return dict(preset=preset, overrides=overrides, mass=rep.get('mass_total'), struck=cap.get('struck_l'),
                    heaped=cap.get('heaped_l'), status=summary.get('status'),
                    parts={n: round(float(p.solid and _vol(p.solid)) * DENSITY, 2) for n, p in B.parts.items() if not p.placeholder})
    pk = json.load(open(glob.glob(os.path.join(out, 'fusion', '*_parts.json'))[0], encoding='utf-8'))
    color = {p['name']: p.get('color', '#8c9199') for p in pk['parts']}
    mass = {p['name']: p.get('mass_kg') for p in pk['parts']}
    from review_page import section_cap
    D = datums(B)
    ear_x = 0.0
    parts = []
    for name, p in B.parts.items():
        if p.placeholder:
            continue
        T = mesh_oriented(p.solid)
        if not len(T):
            continue
        if name[:2] == '08':
            ear_x = max(ear_x, float(np.abs(T[:, :, 0]).max()))
        c, s = section_cap(p.solid)
        parts.append(dict(name=name, det=name.split(' ')[0], material=p.material, t=p.thickness, color=color.get(name, '#8c9199'),
                          mass=mass.get(name), vol=round(signed_volume(T), 1), cap=c, seg=s, T=T,
                          cx=float(T[:, :, 0].mean())))
    for q in parts:
        q['role'] = role(q['name'], q.pop('cx'), ear_x)
    allp = np.concatenate([q['T'].reshape(-1, 3) for q in parts])
    lo, hi = allp.min(0), allp.max(0)
    span = np.where(hi - lo > 1e-9, hi - lo, 1.0)
    for q in parts:
        Q = np.round((q.pop('T').reshape(-1, 3) - lo) / span * 65535).astype('<u2')
        q['ntri'] = int(len(Q) // 3)
        q['q'] = base64.b64encode(Q.tobytes()).decode('ascii')
    meta = rep.get('meta') or {}
    sp = rep.get('spec') or {}
    cp = sp.get('coupler') or {}
    checks = []
    for k, v in (rep.get('checks') or {}).items():
        notes = v.get('notes') or v.get('issues') or []
        if k == 'bends':
            notes = ['%s: %s' % (b['part'], '; '.join(b['notes'])) for b in v.get('bends', []) if b.get('notes')]
        if k == 'clash':
            notes = ['%s / %s: %.2f cm³ kontakt (gräns %.2f)' % (d['pair'][0], d['pair'][1], d['cm3'], d.get('limit_cm3', 0))
                     for d in (v.get('detail') or [])][:6]
        checks.append(dict(key=k, label=CHECK_LABELS.get(k, k), status=v.get('status'), notes=[str(n) for n in notes][:8]))
    bends = (rep.get('checks') or {}).get('bends', {}).get('bends', [])
    sty = glob.glob(os.path.join(out, 'flats', '*_stycklista.csv'))
    data = dict(tag=B.tag, rev=B.rev, title=B.title, family=B.family, preset=preset, hash=hash_name(preset),
                frame='X across the width, Y towards the back, Z up; origin at the cutter front-bottom centre',
                lo=[round(float(x), 4) for x in lo], span=[round(float(x), 4) for x in span], parts=parts,
                figures=dict(mass=rep.get('mass_total'), struck=cap.get('struck_l'), heaped=cap.get('heaped_l'),
                             heap=cap.get('heap_l'), opening_a=cap.get('opening_a'), opening_b=cap.get('opening_b_mean'),
                             width=sp.get('width'), width_def=sp.get('width_def'),
                             coupler=(cp.get('size') or cp.get('type')), ear_inside_roof=meta.get('ear_rear_inside_roof'),
                             box=[round(float(x), 0) for x in (hi - lo)]),
                datums=D, cavity=cavity_section(B, cap), ear_x=round(ear_x, 2),
                bends=[{k: b.get(k) for k in ('part', 'angle', 'length', 't', 'material', 'punch', 'die', 'force_t', 't_per_m',
                                              'tool_rating_t_per_m', 'plate_width', 'ri', 'roll_index', 'notes')} for b in bends],
                flats={k: dict(flat=v.get('flat'), qty=v.get('qty'), t=v.get('t'), material=v.get('material'))
                       for k, v in (rep.get('flats') or {}).items()},
                checks=checks, status=summary.get('status'), warnings=rep.get('warnings') or [], notes=rep.get('notes') or [],
                stycklista=_rows(sty[0]) if sty else [], spec=sp, classes=class_variants(preset),
                cls=preset_class(preset), keps=bool((sp.get('keps') or {}).get('enabled')),
                flatshapes=flat_shapes(os.path.join(out, 'flats'), B.tag))
    os.makedirs(os.path.join(out_root, 'data'), exist_ok=True)
    fn = os.path.join(out_root, 'data', data['hash'] + '.json')
    with open(fn, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
    return dict(tag=B.tag, preset=preset, hash=data['hash'], title=B.title, family=B.family, status=summary.get('status'),
                mass=rep.get('mass_total'), file='data/%s.json' % data['hash'], size=os.path.getsize(fn),
                tris=sum(q['ntri'] for q in parts))


KEPS_PRESETS = ('PL1200_S45', 'PL1600_S60', 'PL1800_S70')     # the planeringsskopor: a keps offered from S40 (round 14)
NO_KEPS = ('S30', 'S30/180')


def customer_table(available):
    """The configurator's baselines (round 55): per bucket type, per coupler class (and keps on a planeringsskopa), the
    preset and the overrides the customer level gives (bucketgen/customer.py, no growth: the page's sliders size it)."""
    from bucketgen import registry
    from bucketgen.customer import TYPES, CLASSES, brief_to_spec, MID_T, _ear_width
    names = {'planering': 'Planeringsskopa', 'profil': 'Profilskopa', 'tand': 'Tandskopa', 'kabel': 'Kabelskopa',
             'galler': 'Gallerskopa', 'sall': 'Sållskopa', 'smal': 'Smalskopa'}
    out = []
    for kind, (fam, presets, _) in TYPES.items():
        if not any(p in available for p in presets):
            continue
        rows = []
        for cls in CLASSES:
            opts = {}
            for keps in ((False, True) if kind == 'planering' and cls not in NO_KEPS else
                         ((False,) if kind == 'planering' else (None,))):
                try:
                    r = brief_to_spec(dict(type=kind, coupler=cls, keps=keps), quick=False, grow=False)
                except registry.SpecError:
                    continue
                if r['preset'] not in available:
                    continue
                opts['keps' if keps else 'plain'] = dict(preset=r['preset'], ov=r['overrides'],
                                                        w_min=_ear_width(r['spec']) if fam == 'va' else None)
            if opts:
                rows.append(dict(cls=cls, machine_t=MID_T[cls], **opts))
        out.append(dict(type=kind, name=names[kind], family=fam, classes=rows))
    sizes = registry._lib('couplers.json')['sizes']
    load = [[c, float(sizes[c]['machine_t_max'])] for c in ('S40', 'S40/240', 'S45', 'S60', 'S70', 'S80', 'S90')]
    return dict(types=out, load=[['S30', 1.0], ['S30/180', 2.0]] + load)


def preset_class(preset):
    from bucketgen.customer import PRESET_CLASS
    from bucketgen import registry
    f, s = registry.resolve(preset=preset)
    return (s.get('coupler') or {}).get('size') or PRESET_CLASS.get(preset)


def class_variants(preset):
    """The engine's ears (and keps / stag where the class has them) for every class in the registry, meshed in the build
    frame, so the page swaps in the exact parts when the class changes. A preset on the shop's own coupler (PL1600_S60,
    PL1800_S70, VA900_stor) gets the plain S-class ears. A planeringsskopa gets each class with and without a keps
    ('S60' and 'S60+keps'; round 55, the configurator's keps choice)."""
    from bucketgen import registry
    from bucketgen.model import DENSITY
    fam, spec = registry.resolve(preset=preset)
    own = (spec.get('coupler') or {}).get('type')
    if own != 'S_GRIND' and preset_class(preset) is None:
        return None
    pdef = next(p for p in registry.params(fam)['params'] if p['key'] == 'coupler.size')
    rib_rule = fam == 'pl' and (spec.get('wear_ribs') or {}).get('enabled') is None
    Gc = __import__('bucketgen.families.%s.geometry' % fam, fromlist=['x'])
    Gcls = getattr(Gc, 'PLGeometry' if fam == 'pl' else 'VAGeometry')
    out = {}
    combos = []
    for ch in pdef['choices']:
        if preset in KEPS_PRESETS:
            combos.append((ch['value'], False))
            if ch['value'] not in NO_KEPS:
                combos.append((ch['value'], True))
        else:
            combos.append((ch['value'], None))
    for size, keps in combos:
        key = size + ('+keps' if keps else '')
        ov = {'coupler.size': size}
        if own != 'S_GRIND':
            ov.update({'coupler.type': 'S_GRIND', 'coupler.pin_cc': None, 'coupler.ear_inside': None})
        if keps is not None:
            ov['keps.enabled'] = keps
        try:
            f_, sp = registry.resolve(preset=preset, overrides=ov)
            G = Gcls(sp)
        except Exception as e:                                  # a class the bucket cannot take: say why on the page
            out[key] = dict(error=str(e)[:300])
            continue
        parts, ear_x = [], 0.0
        # wear ribs by the class rule (wear_ribs.enabled empty: on from S40) come and go with the class: swapped too
        swap = ('08', '09', '10', '13') if rib_rule else ('08', '09', '10')
        for name, sh in G.parts_ga.items():
            if name[:2] not in swap:
                continue
            T = mesh_oriented(G.final(sh))
            if not len(T):
                continue
            if name[:2] == '08':
                ear_x = max(ear_x, float(np.abs(T[:, :, 0]).max()))
            V = T.reshape(-1, 3)
            lo, hi = V.min(0), V.max(0)
            span = np.where(hi - lo > 1e-9, hi - lo, 1.0)
            Q = np.round((V - lo) / span * 65535).astype('<u2')
            vol = signed_volume(T)
            t_ = {'08': getattr(G, 'ear_t', None) or getattr(G, 'EAR_T', None), '09': getattr(G, 'KEPS_T', None), '10': 10.0,
                  '13': getattr(G, 'T_RIB', None)}.get(name[:2])
            parts.append(dict(name=name, det=name[:2], t=t_, q=base64.b64encode(Q.tobytes()).decode('ascii'), ntri=int(len(Q) // 3),
                              lo=[round(float(x), 4) for x in lo], span=[round(float(x), 4) for x in span], vol=round(vol, 1),
                              mass=round(vol * DENSITY, 2), cx=float(T[:, :, 0].mean())))
        for q in parts:
            q['role'] = role(q['name'], q.pop('cx'), ear_x)
        meta = G.meta() if hasattr(G, 'meta') else {}
        out[key] = dict(parts=parts, ear_x=round(ear_x, 2), ribs=rib_rule, ear_inside_roof=meta.get('ear_rear_inside_roof'),
                         warnings=[w for w in G.warnings if 'ear' in w.lower() or 'öra' in w.lower() or 'keps' in w.lower()],
                         notes=[n for n in G.notes if ('ear' in n.lower() or 'keps' in n.lower())][:4])
    return out


def flat_shapes(flats_dir, tag):
    """The build's cut files as the page draws them: per DXF the CUT loops (polylines flattened to 0.2 mm) and circles,
    the BEND lines with their text, the det and the title as in the file name."""
    import ezdxf
    from ezdxf import path as ezpath
    out = []
    for fn in sorted(glob.glob(os.path.join(flats_dir, '*.dxf'))):
        base = os.path.basename(fn)[len(tag) + 1:-4]                       # DD_Title_t.._material_xN
        det, rest = base.split('_', 1)
        title = rest.rsplit('_t', 1)[0] if '_t' in rest else rest
        doc = ezdxf.readfile(fn)
        msp = doc.modelspace()
        loops, circles, bends, btxt = [], [], [], []
        for e in msp:
            lay, typ = e.dxf.layer, e.dxftype()
            if lay == 'CUT' and typ == 'CIRCLE':
                circles.append([round(e.dxf.center.x, 1), round(e.dxf.center.y, 1), round(e.dxf.radius, 2)])
            elif lay == 'CUT' and typ in ('LWPOLYLINE', 'POLYLINE'):
                pts = [(round(v.x, 1), round(v.y, 1)) for v in ezpath.make_path(e).flattening(0.2)]
                loops.append([c for q in pts for c in q])
            elif lay == 'BEND' and typ == 'LINE':
                bends.append([round(e.dxf.start.x, 1), round(e.dxf.start.y, 1), round(e.dxf.end.x, 1), round(e.dxf.end.y, 1)])
            elif lay == 'BEND' and typ in ('TEXT', 'MTEXT'):
                btxt.append(e.plain_text() if typ == 'MTEXT' else e.dxf.text)
        if loops:
            xs = [v for L in loops for v in L[0::2]]
            ys = [v for L in loops for v in L[1::2]]
            out.append(dict(det=det, title=title, file=os.path.basename(fn), loops=loops, circles=circles, bends=bends,
                            bend_text=btxt[:6], ext=[round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)]))
    return out


def _vol(s):
    from bucketgen.geom.cad import volume
    return volume(s)


def _validate(args):
    preset, ov, out_root = args
    ov = {k: v for k, v in ov.items() if v is not None}
    try:
        r = build_one(preset, out_root, ov, light=True)
    except Exception as e:                                         # a case the engine refuses is reported, not fatal
        r = dict(preset=preset, overrides=ov, error=str(e))
    return r


KUND_KEYS = {'pl': ('width', 'profile.floor_len', 'profile.roof_h', 'profile.radius', 'profile.scale'),
             'va': ('width', 'profile.floor_len', 'profile.back_len', 'profile.Ri')}
# Round 58: the customer files carry only what the preview reads. The engine's recipe (template, grades, welds, bend
# tooling, sidoslit and roof details), the bend and flat data, part grades and thicknesses and the internal notes stay
# at home: the customer file is shared outside the shop. tests/test_prototype.py checks the page reads nothing else.
KEEP = ('family', 'frame', 'lo', 'span', 'figures', 'datums', 'cavity', 'ear_x', 'cls', 'keps')
PART_KEEP = ('name', 'det', 'role', 'mass', 'vol', 'ntri', 'q', 'lo', 'span')
VARIANT_KEEP = ('ear_x', 'ribs', 'ear_inside_roof', 'error')
SPEC_KEYS = ('width_def', 'width', 'profile.radius', 'profile.Ri', 'profile.floor_len', 'profile.roof_h',
             'profile.back_len', 'profile.scale', 'thickness.svep', 'thickness.tak', 'thickness.sida', 'thickness.takf',
             'thickness.slit', 'thickness.skar', 'thickness.sidoslit', 'thickness.sidoskar', 'thickness.slitlist',
             'roof.stiffener.t', 'coupler.ear_t', 'keps.t', 'coupler.size', 'keps.enabled', 'teeth.max_spacing')


def pick_keys(d, keys):
    """The dotted keys of a nested spec that are present (None included), as a nested dict."""
    out = {}
    for k in keys:
        src, path = d, k.split('.')
        for part in path:
            if not isinstance(src, dict) or part not in src:
                break
            src = src[part]
        else:
            dst = out
            for part in path[:-1]:
                dst = dst.setdefault(part, {})
            dst[path[-1]] = src
    return out


def _lean_parts(parts):
    """Geometry, mass and the part's role and number (the core's stretch and class swap); of the grade only whether it is
    Hardox (drawn as bare steel)."""
    out = []
    for p in parts:
        q = {k: p[k] for k in PART_KEEP if k in p}
        if 'hardox' in str(p.get('material') or '').lower():
            q['material'] = 'Hardox'
        out.append(q)
    return out


GEIST_RANGE = ('U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, '
               'U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD')   # Google Fonts' latin subset


def embed_json(path, obj):
    """A data file as a JSON script tag the page reads by id ('d:' + path). Every '<' is written as the JSON escape
    \\u003c (JSON has '<' only inside strings, where the escape reads back the same), so neither '</script' nor '<!--'
    can upset the tag."""
    text = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return '<script type="application/json" id="d:%s">%s</script>' % (path, text)


def render_thumb(d, w=320, h=210, ss=2):
    """A picture card for the Skopguiden (round 60): the engine build drawn from the 3D view's start angle (az 35, el 26),
    flat-shaded with its light, painted graphite with the Hardox parts bare steel, on a transparent ground. Painter's
    order, drawn at ss x and scaled down for smooth edges. Returns PNG bytes."""
    from io import BytesIO
    from PIL import Image, ImageDraw
    pos, col = [], []
    for p in d['parts']:
        q = np.frombuffer(base64.b64decode(p['q']), dtype='<u2').astype(float).reshape(-1, 3)
        lo, sp = np.array(p.get('lo') or d['lo']), np.array(p.get('span') or d['span'])
        pos.append(lo + q / 65535.0 * sp)
        col += [(0xb9, 0xbd, 0xc3) if p.get('material') == 'Hardox' else (0x4a, 0x50, 0x58)] * (len(q) // 3)
    P = np.vstack(pos).reshape(-1, 3, 3)
    a, e = math.radians(35), math.radians(26)
    v = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    r = np.array([math.cos(a), math.sin(a), 0.0])
    u = np.cross(v, r)
    L = -0.40 * r + 0.55 * u + 0.73 * v
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    k = np.abs(n @ L)
    shade = 0.34 + 0.56 * k + 0.10 * k * k
    X, Y, Z = P @ r, -(P @ u), (P @ v).mean(axis=1)
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
    sc = 0.92 * min(w / (x1 - x0), h / (y1 - y0)) * ss
    ox, oy = (w * ss - (x1 - x0) * sc) / 2 - x0 * sc, (h * ss - (y1 - y0) * sc) / 2 - y0 * sc
    img = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    for i in np.argsort(Z):
        c = tuple(int(min(255, ch * shade[i])) for ch in col[i]) + (255,)
        pts = [(X[i, j] * sc + ox, Y[i, j] * sc + oy) for j in range(3)]
        dr.polygon(pts, fill=c, outline=c)
    out = BytesIO()
    img.resize((w, h), Image.LANCZOS).save(out, 'PNG', optimize=True)
    return out.getvalue()


def standalone_kund(out_kund, tpl, man, K, name_fmt='Holmbergs_Skopkonfigurator_%s.html'):
    """The customer page as one file for people without the artifact (round 57): the data the customer's choices can
    reach (each baseline preset and its class's coupler parts, with and without keps), the core, the viewer and the
    font in the page, so it opens from a double-click and works offline. Written as
    Holmbergs_Skopkonfigurator_<date>.html."""
    files = set()
    for t in K['types']:
        for r in t['classes']:
            for o in (r.get('plain'), r.get('keps')):
                if not o:
                    continue
                f = man['presets'][o['preset']]['file']
                files.add(f)
                d = json.load(open(os.path.join(out_kund, f), encoding='utf-8'))
                for key in (r['cls'], r['cls'] + '+keps'):
                    if key in d.get('classFiles', {}):
                        files.add(d['classFiles'][key])
    data = '\n'.join(embed_json(f, json.load(open(os.path.join(out_kund, f), encoding='utf-8'))) for f in sorted(files))
    fonts = os.path.join(ROOT, 'tools', 'fonts')
    woff = base64.b64encode(open(os.path.join(fonts, 'geist-latin.woff2'), 'rb').read()).decode()
    face = ("<style>/* Geist, Copyright 2026 The Geist Project Authors (https://github.com/vercel/geist-font), SIL Open Font "
            "License 1.1: the licence is at the end of this file */\n@font-face{font-family:'Geist';font-style:normal;"
            "font-weight:400 600;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}</style>"
            % (woff, GEIST_RANGE))
    head = [l for l in tpl.split('\n') if 'fonts.googleapis.com' in l or 'fonts.gstatic.com' in l or 'claude:viewport' in l]
    html = tpl
    for l in head:
        html = html.replace(l + '\n', '')
    html = html.replace('/*MANIFEST*/null', json.dumps(dict(man, standalone=True), ensure_ascii=False)).replace('<!--DATA-->', data)
    lic = open(os.path.join(fonts, 'OFL-Geist.txt'), encoding='utf-8').read().replace('</', '<\\/')
    doc = ('<!doctype html>\n<html lang="sv">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, '
           'initial-scale=1, viewport-fit=cover">\n' + face + '\n' + html +
           '\n<script type="text/plain" id="geist-licence">\n' + lic + '</script>\n</html>\n')
    name = name_fmt % man['built']
    with open(os.path.join(out_kund, name), 'w', encoding='utf-8') as fh:
        fh.write(doc)
    print('wrote %s (%d data files, %.1f MB)' % (os.path.join(out_kund, name), len(files), len(doc.encode()) / 1e6))
    return name


def write_kund(out_kund, out_proto, res, K, commit, vsum):
    """The customer page (round 56): out_kund/index.html and out_kund/data. Each baseline preset's engine build trimmed to
    what the core reads (no caps, stycklista, checks, flat shapes), its class variants one file each, fetched when the
    customer picks that class; the manifest carries the customer table, each preset's input set and the slider limits."""
    from bucketgen import registry
    sch = registry.schema()['families']
    used = sorted({o['preset'] for t in K['types'] for r in t['classes'] for o in (r.get('plain'), r.get('keps')) if o})
    by = {r['preset']: r for r in res}
    os.makedirs(os.path.join(out_kund, 'data'), exist_ok=True)
    presets, files = {}, []
    for name in used:
        r = by[name]
        d = json.load(open(os.path.join(out_proto, r['file']), encoding='utf-8'))
        slug = r['file'].split('/')[-1][:-5]
        lean = {k: d[k] for k in KEEP if k in d}
        lean['spec'] = pick_keys(d['spec'], SPEC_KEYS)
        lean['parts'] = _lean_parts(d['parts'])
        lean['classes'], lean['classFiles'] = {}, {}
        for key, v in (d.get('classes') or {}).items():
            safe = key.replace('/', '-').replace('+keps', 'k')
            rel = 'data/%s/%s.json' % (slug, safe)
            v = dict({k: v[k] for k in VARIANT_KEEP if k in v}, **({'parts': _lean_parts(v['parts'])} if v.get('parts') else {}))
            os.makedirs(os.path.join(out_kund, 'data', slug), exist_ok=True)
            with open(os.path.join(out_kund, rel), 'w', encoding='utf-8') as fh:
                json.dump(v, fh, ensure_ascii=False, separators=(',', ':'))
            lean['classes'][key], lean['classFiles'][key] = None, rel
            files.append(rel)
        rel = 'data/%s.json' % slug
        with open(os.path.join(out_kund, rel), 'w', encoding='utf-8') as fh:
            json.dump(lean, fh, ensure_ascii=False, separators=(',', ':'))
        files.append(rel)
        fam = r['family']
        params = {q['key']: q for q in sch[fam]['params']}
        presets[name] = dict(family=fam, file=rel, job=dict(pick_keys(sch[fam]['presets'][name], SPEC_KEYS), family=fam),
                             limits={k: [params[k].get('min'), params[k].get('max')] for k in KUND_KEYS[fam] if k in params})
    man = dict(built=datetime.date.today().isoformat(), commit=commit, kund=K, presets=presets,
               validation={k: vsum[k] for k in ('cases', 'max_err_pct')} if vsum else None,
               keys=KUND_KEYS)
    tpl = open(os.path.join(ROOT, 'tools', 'kund_page.html'), encoding='utf-8').read()
    for mark, f in (('/*CORE*/', 'prototype_core.js'), ('/*VIEW*/', 'view3d.js')):
        tpl = tpl.replace(mark, open(os.path.join(ROOT, 'tools', f), encoding='utf-8').read())
    html = tpl.replace('/*MANIFEST*/null', json.dumps(man, ensure_ascii=False)).replace('<!--DATA-->', '')
    with open(os.path.join(out_kund, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)
    with open(os.path.join(out_kund, 'files.json'), 'w', encoding='utf-8') as fh:
        json.dump(sorted(files), fh, indent=0)
    standalone_kund(out_kund, tpl, man, K)
    # Skopguiden (round 60): the same data and core, a simple four-step page for people who are not used to such tools
    g = open(os.path.join(ROOT, 'tools', 'enkel_page.html'), encoding='utf-8').read()
    for mark, f in (('/*CORE*/', 'prototype_core.js'), ('/*VIEW*/', 'view3d.js')):
        g = g.replace(mark, open(os.path.join(ROOT, 'tools', f), encoding='utf-8').read())
    thumbs = {}
    for t in K['types']:
        row = next((r for r in t['classes'] if r['cls'] == 'S60'), t['classes'][0])
        o = row.get('plain') or row.get('keps')
        d = json.load(open(os.path.join(out_kund, man['presets'][o['preset']]['file']), encoding='utf-8'))
        thumbs[t['type']] = 'data:image/png;base64,' + base64.b64encode(render_thumb(d)).decode()
    standalone_kund(out_kund, g, dict(man, thumbs=thumbs), K, 'Holmbergs_Skopguiden_%s.html')
    size = sum(os.path.getsize(os.path.join(out_kund, f)) for f in files)
    print('wrote %s (%d presets, %d data files, %.1f MB, page %.0f kB)' % (
        os.path.join(out_kund, 'index.html'), len(used), len(files), size / 1e6, len(html.encode()) / 1e3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'prototype'))
    ap.add_argument('--no-validate', action='store_true')
    ap.add_argument('--html-only', action='store_true', help='only rewrite index.html from the data already built')
    ap.add_argument('--kund-out', default='', help='the customer page (default: out/kund beside --out)')
    a = ap.parse_args()
    presets = [p for p in PRESETS if a.only in p]
    os.makedirs(a.out, exist_ok=True)
    mf = os.path.join(a.out, 'buckets.json')
    if a.html_only:
        res, val = json.load(open(mf, encoding='utf-8')), []
    else:
        with cf.ProcessPoolExecutor(a.jobs) as ex:
            res = list(ex.map(build_one, presets, [a.out] * len(presets)))
            val = [] if a.no_validate else list(ex.map(_validate, [(p, o, a.out) for p, o in VALIDATION if a.only in p]))
        with open(mf, 'w', encoding='utf-8') as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
    for r in res:
        print('%-14s %-5s %7.1f kg  %7d triangles  %5.2f MB' % (r['tag'], r['status'], r['mass'] or 0, r['tris'], r['size'] / 1e6))
    if val:
        with open(os.path.join(a.out, 'validation.json'), 'w', encoding='utf-8') as fh:
            json.dump(val, fh, ensure_ascii=False, indent=1)
    from bucketgen import registry
    with open(os.path.join(a.out, 'schema.json'), 'w', encoding='utf-8') as fh:
        json.dump(registry.schema(), fh, ensure_ascii=False, separators=(',', ':'))
    try:
        commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ''
    vsum = None
    vf = os.path.join(a.out, 'validation.json')
    if os.path.exists(vf):
        chk = subprocess.run(['node', os.path.join(ROOT, 'tools', 'prototype_check.js'), a.out, '--json'], capture_output=True, text=True)
        try:
            vsum = json.loads(chk.stdout.strip().splitlines()[-1])
        except Exception:
            vsum = None
    K = customer_table([r['preset'] for r in res])
    manifest = dict(built=datetime.date.today().isoformat(), commit=commit, validation=vsum,
                    buckets=[{k: r[k] for k in ('tag', 'preset', 'hash', 'title', 'family', 'status', 'mass', 'file')} for r in res])
    tpl = open(os.path.join(ROOT, 'tools', 'prototype_page.html'), encoding='utf-8').read()
    core = open(os.path.join(ROOT, 'tools', 'prototype_core.js'), encoding='utf-8').read()
    html = tpl.replace('/*MANIFEST*/null', json.dumps(manifest, ensure_ascii=False)).replace('/*CORE*/', core)
    with open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)
    print('wrote %s (%d buckets, commit %s)' % (os.path.join(a.out, 'index.html'), len(res), commit))
    if vsum:
        print('validation:', json.dumps(vsum))
    write_kund(a.kund_out or os.path.join(os.path.dirname(a.out.rstrip('/')), 'kund'), a.out, res, K, commit,
               vsum)


if __name__ == '__main__':
    main()
