"""VA / smal trench buckets (rule based on VA900 stor, Filip 2026-11-27). Rule book: docs/families/va.md."""
import numpy as np

from ...geom.cad import common, cut, halfspace, volume
from ...geom.occ_util import solids
from ...model import AsmPart, Build, DENSITY
from .flats import flat_svep, flat_tak, flat_ribs, flat_valsmall, planar_parts, flat_takf
from .geometry import VAGeometry

FAMILY = 'va'


def _mat(spec, det):
    if det == '16':                                                  # sållstänger: kamprofil 500 HBW (Filip round 31); round bar S355 (UTKAST)
        kp = ((spec.get('screen') or {}).get('bar') or 'kamprofil') == 'kamprofil'
        return spec['materials'].get('16') or ('Hardox 500' if kp else 'S355J2+N')   # 500 HBW: preheat as Hardox 500
    if det == '17':
        return spec['materials'].get('17') or spec['materials']['03']  # banana plate: the sides' grade (UTKAST)
    if det == '05':
        return spec['materials'].get('05') or spec['materials']['02']  # roof stiffener: the roof's grade (S355, Filip)
    if det == '14':
        return spec['materials'].get('14') or spec['materials']['13']  # double bottom: the wear ribs' grade
    return spec['materials'][det]


def build(spec):
    G = VAGeometry(spec)
    tag, rev = spec['tag'], spec['rev']
    B = Build(family=FAMILY, model=spec['template'], tag=tag, rev=rev, title=spec.get('title') or 'VA', spec=spec)
    B.notes += G.notes
    B.warnings += G.warnings
    m = lambda det: spec['materials'].get(det, 'Köpdel') if det == '11' else _mat(spec, det)
    # ------------------------------------------------------------ flats
    if not G.SCREEN:
        B.flats.append(flat_svep(G, tag, m('01')))
    if spec['sweep'].get('valsmall', True) and not G.SCREEN:
        vm = flat_valsmall(G, tag)
        B.flats.append(vm)
        if vm.report['overlap_mm2'] > 1.0:
            B.warnings.append('Valsmall overlaps the svep by %.0f mm2' % vm.report['overlap_mm2'])
    B.flats.append(flat_tak(G, tag, m('02')))
    if G.takf is not None:
        B.flats.append(flat_takf(G, tag, m('05')))
    B.flats += planar_parts(G, tag, m)
    B.flats += flat_ribs(G, tag, m('13'))
    # ------------------------------------------------------------ assembly in the final frame
    th = spec['thickness']
    thick = {'01': th['svep'], '02': th['tak'], '03': th['sida'], '06': th['sidoslit'], '07': th['skar'], '08': G.EAR_T,
             '12': th['sidoskar'], '13': th['slitlist'], '14': th['slitlist'], '11': 0, '16': getattr(G, 'BAR_D', 0),   # 13: ribs; 11: bought teeth; 16: bars
             '17': (getattr(G, 'BANANA', None) or {}).get('t', th['sida']),
             '05': G.TAKF['t'] if G.takf is not None else th['tak']}
    plate_like = {'03', '06', '07', '08', '12', '17'}
    for name, sh in G.parts_ga.items():
        det = name[:2]
        B.parts[name] = AsmPart(name=name, solid=G.final(sh), material=m(det), thickness=thick[det],
                                kind='plate' if det in plate_like else 'step')
    B.parts_ga_fab = dict(G.parts_ga)
    if G.bars and getattr(G, 'BAR_KIND', 'round') == 'kamprofil':   # profile stock: a cut list by length
        from collections import Counter
        lens = Counter(round(L_) for _, _, L_ in G.bars)
        for L_, n_ in sorted(lens.items()):
            B.extra_rows.append(['16', 'Sållstång kamprofil %gx%g' % (G.BAR_H, G.BAR_W), n_, m('16'), G.BAR_W, None, G.BAR_AREA * L_,
                                 'Kapas %d mm (vinkelrätt; %g utanför sidorna); genom spår i sidorna%s, %s, svetsas runt utifrån; c/c %.0f, spalt %.0f vid axlarna'
                                 % (L_, G.BAR_STICK, ' och mittplåten' if G.banana is not None else '',
                                    'rundade toppen inåt, fasade foten utåt' if G.BAR_DOME == 'in' else 'foten inåt, rundade toppen utåt',
                                    G.BAR_P, G.BAR_GAP)])
    elif G.bars:                                              # round bar stock: a cut list by length, no plasma flats
        from collections import Counter
        lens = Counter(round(L_) for _, _, L_ in G.bars)
        for L_, n_ in sorted(lens.items()):
            vol = np.pi * (G.BAR_D / 2) ** 2 * L_
            B.extra_rows.append(['16', 'Sållstång rund Ø%g' % G.BAR_D, n_, m('16'), G.BAR_D, None, vol,
                                 'Kapas %d mm; i halvrunda urtag i sidorna, c/c %g längs svepet' % (L_, G.BAR_P)])
    if G.teeth:
        T_ = G.teeth
        va = volume(T_['adapters'][0])
        vt = volume(T_['tips'][0])
        B.extra_rows.append(['11', 'Tandhållare %s, 2-strap påsvetsad (köpdel)' % T_['system'], T_['n'], 'Köpdel', 0, None, va,
                             '%s; för skär t%g; c/c %.1f' % (T_['adapter']['part'], G.T_SKAR, T_['spacing'])])
        B.extra_rows.append(['11', 'Tand %s (köpdel)' % T_['system'], T_['n'], 'Köpdel', 0, None, vt, T_['tip']['part']])
    B.meta = {k: float(v) for k, v in G.meta().items()}
    w = G.widths()
    B.notes.append('Widths: over the sidoskär %.1f at the svep front edge, %.1f at the nose tips; inside %.1f at the svep front '
                   'edge, %.1f at the nose tips, %.1f at the top front; svep %.1f at the front edge.'
                   % (w['over_sidoskar_front'], w['over_sidoskar_nose'], w['inner_front'], w['inner_nose'], w['inner_top_front'],
                      w['svep_front']))
    if G.ribs:
        wr = spec['wear_ribs']
        B.notes.append('Wear ribs: %d cross ribs %gx%g, the first %g mm behind the skär, %g mm apart, to the end of the radius.'
                       % (len(G.ribs), G.T_RIB, G.rib_w, wr['first_gap'], wr['gap']))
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
    if G.takf is not None:
        tf = G.TAKF['t']
        j.append(dict(joint='05 Takförstärkning – 02 Tak', kind='fillet', t=(tf, tk), sides='utvändigt',
                      type='Flänsens underkant på kortbenet, framkanten i liv med flänsens utsida (hörnsvets); långbenet '
                           'mot takets undersida, kilspalt utvändigt: sluten låda'))
    if G.teeth:
        j.append(dict(joint='11 Tandhållare – 07 Skär', kind='fillet', t=(G.teeth['adapter']['strap_t'], ska), sides='runt båda banden',
                      type='%d st %s, 2-strap: övre och undre bandet runt om mot skäret' % (G.teeth['n'], G.teeth['system'])))
    if G.ribs:
        j.append(dict(joint='13 Slitlist – 01 Svep', kind='fillet', t=(rb, sv), sides=two,
                      type='Tvärs under svepet, %d st, mellanrum %g mm' % (len(G.ribs), spec['wear_ribs']['gap'])))
    if G.sidoskar is None:                                       # Filip round 35: no sidoskär, the side is the front edge
        j = [x for x in j if '12 Sidoskär' not in x['joint']]
        j.append(dict(joint='03 Sida – 07 Skär', kind='fillet', t=(sd, ska), sides=two,
                      type='Sidans nos står på skäret, skärets ändar i liv med sidornas utsida'))
    if getattr(G, 'SCREEN', False):
        j = [x for x in j if '01 Svep' not in x['joint']]
        if getattr(G, 'BAR_KIND', 'round') == 'kamprofil':
            j.append(dict(joint='16 Sållstång – 03 Sida', kind='fillet', t=(min(G.BAR_W, sd), sd), sides='utifrån runt om',
                          type='%d kamprofil %gx%g genom spår i sidorna, ändarna %g utanför sidornas utsida, svetsas runt utifrån'
                               % (len(G.bars), G.BAR_H, G.BAR_W, G.BAR_STICK)))
            if G.banana is not None:
                j.append(dict(joint='16 Sållstång – 17 Mittplåt', kind='fillet', t=(min(G.BAR_W, G.BANANA['t']), G.BANANA['t']),
                              sides=two, type='Stängerna genom spår i mittplåten (centrerad mellan sidorna)'))
        else:
            j.append(dict(joint='16 Sållstång – 03 Sida', kind='fillet', t=(G.BAR_D, sd), sides=two,
                          type='%d stänger Ø%g i halvrunda urtag i sidornas svepkant, ändarna i liv med sidornas utsida' % (len(G.bars), G.BAR_D)))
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
    if getattr(G, 'SCREEN_DECK', None) is not None:                  # a bar bottom seated inside the svep line (round 35)
        void = cut(void, G.SCREEN_DECK)
    pieces = sorted(solids(void), key=volume, reverse=True)
    struck = volume(pieces[0]) if pieces else 0.0
    G._cavity_void = pieces[0] if pieces else None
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
                # the 2:1 heap (CECE; SRF's and the drafts' basis): the same heap at half the height, so half its
                # volume (every height scales with the slope)
                heaped_2to1_l=round((struck + hv / 2) / 1e6, 1),
                heap_l=round(hv / 1e6, 1), opening_a=round(a, 1), opening_b_mean=round(b, 1),
                heap_formula_l=round((min(a, b) ** 2 * max(a, b) / 4 - min(a, b) ** 3 / 12) / 1e6, 1),
                pockets_excluded_l=round(sum(volume(p) for p in pieces[1:]) / 1e6, 2))


def quick(spec):
    """Geometry, mass and capacity without flats (the dialog's Check)."""
    G = VAGeometry(spec)
    mass = sum(volume(s) for s in G.parts_ga.values()) * DENSITY
    return dict(meta={k: float(v) for k, v in G.meta().items()}, mass_kg=round(mass, 1), capacity=_capacity(G, G.parts_ga),
                warnings=G.warnings, notes=G.notes)
