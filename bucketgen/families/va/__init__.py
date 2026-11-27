"""VA / smal trench buckets (rule based on VA900 stor, Filip 2026-11-27). Rule book: docs/families/va.md."""
import numpy as np

from ...geom.cad import common, cut, halfspace, volume, prism, face, poly_segs
from ...geom.occ_util import solids
from ...model import AsmPart, Build, DENSITY
from .flats import flat_svep, flat_tak, flat_ribs, flat_valsmall, planar_parts
from .geometry import VAGeometry

FAMILY = 'va'


def _mat(spec, det):
    return spec['materials'][det]


def build(spec):
    G = VAGeometry(spec)
    tag, rev = spec['tag'], spec['rev']
    B = Build(family=FAMILY, model=spec['template'], tag=tag, rev=rev, title=spec.get('title') or 'VA', spec=spec)
    B.notes += G.notes
    B.warnings += G.warnings
    m = lambda det: _mat(spec, det)
    # ------------------------------------------------------------ flats
    B.flats.append(flat_svep(G, tag, m('01')))
    if spec['sweep'].get('valsmall', True):
        vm = flat_valsmall(G, tag)
        B.flats.append(vm)
        if vm.report['overlap_mm2'] > 1.0:
            B.warnings.append('Valsmall overlaps the svep by %.0f mm2' % vm.report['overlap_mm2'])
    B.flats.append(flat_tak(G, tag, m('02')))
    B.flats += planar_parts(G, tag, m)
    rf = flat_ribs(G, tag, m('13'))
    if rf is not None:
        B.flats.append(rf)
    # ------------------------------------------------------------ assembly in the final frame
    th = spec['thickness']
    thick = {'01': th['svep'], '02': th['tak'], '03': th['sida'], '06': th['sidoslit'], '07': th['skar'], '08': G.EAR_T,
             '12': th['sidoskar'], '13': th['slitlist']}
    plate_like = {'03', '06', '07', '08', '12'}
    for name, sh in G.parts_ga.items():
        det = name[:2]
        B.parts[name] = AsmPart(name=name, solid=G.final(sh), material=m(det), thickness=thick[det],
                                kind='plate' if det in plate_like else 'step')
    B.parts_ga_fab = dict(G.parts_ga)
    B.meta = {k: float(v) for k, v in G.meta().items()}
    w = G.widths()
    B.notes.append('Widths: over the sidoskär %.1f at the svep front edge, %.1f at the nose tips; inside %.1f at the svep front '
                   'edge, %.1f at the nose tips, %.1f at the top front; svep %.1f at the front edge.'
                   % (w['over_sidoskar_front'], w['over_sidoskar_nose'], w['inner_front'], w['inner_nose'], w['inner_top_front'],
                      w['svep_front']))
    if spec['wear_ribs'].get('enabled', True):
        B.warnings.append('Wear ribs: %d x %g mm at x = %s is an assumption (Filip has not given the layout yet)'
                          % (len(G.ribs), G.rib_w, ', '.join('%.0f' % x for x in G.rib_xs)) if G.ribs else 'No wear ribs')
    B.geometry = G
    B.joints = joints(spec, G)
    return B


def joints(spec, G):
    """Weld joints by rule (VA900 stor, Filip 2026-11-27). Sizes: library/welds.json 'va' or the draft rule (export/welds.py)."""
    th = spec['thickness']
    sv, sd, tk, sl, sk, ska, rb = th['svep'], th['sida'], th['tak'], th['sidoslit'], th['sidoskar'], th['skar'], th['slitlist']
    two = '2-sidig'
    j = [dict(joint='01 Svep – 03 Sida', kind='fillet', t=(sv, sd), sides=two,
              type='Sidan står på svepets insida, i liv med svepets kant; utvändigt täckt av sidosliten'),
         dict(joint='12 Sidoskär – 03 Sida', kind='butt', t=(sk, sd), sides='inifrån',
              type='Stumfog mot sidans framkant, insida i liv; sidoskären %g mm utanför sidan' % (sk - sd)),
         dict(joint='12 Sidoskär – 07 Skär', kind='fillet', t=(sk, ska), sides=two, type='Sidoskärens nos står på skäret'),
         dict(joint='07 Skär – 01 Svep', kind='butt_step', t=(ska, sv), sides='ovan stum, under käl',
              type='Stumfog mot svepets framkant, ovansida i liv med golvet'),
         dict(joint='06 Sidoslit – 03 Sida', kind='fillet', t=(sl, sd), sides=two,
              type='På sidans utsida, %g mm under svepets utsida (i liv med slitlisterna)' % rb),
         dict(joint='02 Tak – 03 Sida', kind='corner', t=(tk, sd), sides=two,
              type='Taket på sidornas överkant, i liv med ytterytorna; hak runt sidoskären'),
         dict(joint='02 Tak – 01 Svep', kind='fillet', t=(tk, sv), sides=two, type='Svepets överkant mot takets undersida'),
         dict(joint='02 Tak – 12 Sidoskär', kind='fillet', t=(tk, sk), sides=two, type='Taket och flänsen mot sidoskärens överdel'),
         dict(joint='08 Öra – 02 Tak', kind='fillet', t=(G.EAR_T, tk), sides=two, type='Öronen på taket, frambenet mot flänsens framsida')]
    if G.ribs:
        j.append(dict(joint='13 Slitlist – 01 Svep', kind='fillet', t=(rb, sv), sides=two, type='Längs svepets utsida, från skäret'))
        j.append(dict(joint='13 Slitlist – 07 Skär', kind='butt', t=(rb, ska), sides='utifrån', type='Mot skärets bakkant, undersidor i liv'))
    return j


def capacity(B):
    return _capacity(B.geometry, B.parts_ga_fab)


def _capacity(G, parts_ga):
    """ISO 7451 struck and 1:1 heaped capacity from the real cavity. Strike plane through the cutting edge (skär front-top)
    and the roof flange's lower front edge."""
    A2 = np.array([-G.L_NOSE, 0.0])
    B2 = G.P3 + G.T_TAK * G.d
    prof = [A2, np.array([G.Yc, 0.0])] + G._arc_pts(G.Ri, 0, np.pi / 2)[1:] + \
        [np.array([G.Y_back, G.Z_top_in]), G.P1, G.P2, G.P3, B2]
    region = common(G.yz_prism(prof), G.between(-G.T_SIDE))
    void = region
    for sh in parts_ga.values():
        void = cut(void, sh)
    pieces = sorted(solids(void), key=volume, reverse=True)
    struck = volume(pieces[0]) if pieces else 0.0
    A = np.array([0.0, *A2])
    Bp = np.array([0.0, *B2])
    ex = np.array([1.0, 0, 0])
    n = np.cross(ex, Bp - A)
    n /= np.linalg.norm(n)
    inside_pt = np.array([0.0, G.Yc, G.Ri * 0.5])
    if (inside_pt - A) @ n > 0:
        n = -n
    x_in = lambda Q: G.Xout(Q[1], Q[2], -G.T_SIDE)
    corners = [np.array([x_in(A), A[1], A[2]]), np.array([x_in(Bp), Bp[1], Bp[2]]),
               np.array([-x_in(Bp), Bp[1], Bp[2]]), np.array([-x_in(A), A[1], A[2]])]
    c0 = np.mean(corners, 0)
    heap = halfspace(A, n)
    for i in range(4):
        E0, E1 = corners[i], corners[(i + 1) % 4]
        e = (E1 - E0) / np.linalg.norm(E1 - E0)
        mm = np.cross(n, e)
        if (c0 - E0) @ mm < 0:
            mm = -mm
        heap = common(heap, halfspace(E0, mm - n))
    hv = volume(heap)
    a = float(np.linalg.norm(Bp - A))
    b = float(np.mean([np.linalg.norm(corners[0] - corners[3]), np.linalg.norm(corners[1] - corners[2])]))
    return dict(standard='ISO 7451 (1:1 heap)', struck_l=round(struck / 1e6, 1), heaped_l=round((struck + hv) / 1e6, 1),
                heap_l=round(hv / 1e6, 1), opening_a=round(a, 1), opening_b_mean=round(b, 1),
                heap_formula_l=round((min(a, b) ** 2 * max(a, b) / 4 - min(a, b) ** 3 / 12) / 1e6, 1),
                pockets_excluded_l=round(sum(volume(p) for p in pieces[1:]) / 1e6, 2))


def quick(spec):
    """Geometry, mass and capacity without flats (the dialog's Check)."""
    G = VAGeometry(spec)
    mass = sum(volume(s) for s in G.parts_ga.values()) * DENSITY
    return dict(meta={k: float(v) for k, v in G.meta().items()}, mass_kg=round(mass, 1), capacity=_capacity(G, G.parts_ga),
                warnings=G.warnings, notes=G.notes)
