"""PL grading buckets ('planerings-/dikesskopor', 'utan rör'). Entry point: build(spec) -> Build."""
import math

from ...model import Build, AsmPart
from ...geom.cad import mirror_x, volume
from .geometry import PLGeometry
from .flats import flat_svep, flat_tak, flat_takf, flat_keps, flat_valsmall, BentSide, planar_flat, _fmt

FAMILY = 'pl'


def _mat(spec, det):
    if det == '11':
        return spec['materials'].get('11', 'Köpdel')                  # bought teeth
    if det in ('13', '14'):
        return spec['materials'].get(det) or spec['materials'].get('13', 'Hardox 500')   # wear ribs / double bottom
    return spec['materials'][det]


def build(spec):
    G = PLGeometry(spec)
    tag, rev = spec['tag'], spec['rev']
    th = spec['thickness']
    cn = G.coupler_name
    title = spec.get('title') or ('utan rör + %s' % cn)
    B = Build(family=FAMILY, model=spec['template'], tag=tag, rev=rev, title=title, spec=spec)
    B.notes += G.notes
    B.warnings += G.warnings
    m = lambda det: _mat(spec, det)
    # ------------------------------------------------------------ flats
    B.flats.append(flat_svep(G, tag, m('01')))
    sw = spec.get('sweep', {})
    if sw.get('forming') == 'rolled' and sw.get('valsmall', True):
        vm = flat_valsmall(G, tag)
        B.flats.append(vm)
        if vm.report['overlap_mm2'] > 1.0:
            B.warnings.append('Valsmall overlaps the svep by %.0f mm2: check its floor contact length' % vm.report['overlap_mm2'])
    B.flats.append(flat_tak(G, tag, m('02')))
    B.flats.append(flat_takf(G, tag, m('05')))
    construction = spec['side']['construction']
    side_fab = None
    alt = 'alternativ_svetsad_halvmane/'
    if construction == 'bent_halfmoon':
        bs = BentSide(G)
        B.flats.append(bs.flatdef(tag, m('03')))
        side_fab = bs.solid
        B.flats.append(planar_flat(G.sida_w, '03', 'Sida', 2, m('03'), G.T_SIDE,
                                   [f'{tag} 03 Sida (ALT svetsad halvmåne)  t={_fmt(G.T_SIDE)}  {m("03")}  2 st',
                                    'Kordakant står på halvmånens insida.'], '', G.Pout, G.n_out, subdir=alt))
        B.flats.append(planar_flat(G.mone_w, '04', 'Halvmåne', 2, m('03'), G.T_SIDE,
                                   [f'{tag} 04 Halvmåne (ALT)  t={_fmt(G.T_SIDE)}  {m("03")}  2 st',
                                    f'Står på svepet med {G.LEDGE:.0f} mm avsats; utsida mot avsatsen.'], '', G.M_out, G.FN, subdir=alt))
        for f in B.flats[-2:]:
            f.in_stycklista = False
    elif construction == 'welded_halfmoon':
        B.flats.append(planar_flat(G.sida_w, '03', 'Sida', 2, m('03'), G.T_SIDE,
                                   [f'{tag} 03 Sida  t={_fmt(G.T_SIDE)}  {m("03")}  2 st (spegelvänd 1 av 2)',
                                    'Kordakant står på halvmånens insida.'], 'Spegelvänt par; svetsad halvmåne', G.Pout, G.n_out))
        B.flats.append(planar_flat(G.mone_w, '04', 'Halvmåne', 2, m('03'), G.T_SIDE,
                                   [f'{tag} 04 Halvmåne  t={_fmt(G.T_SIDE)}  {m("03")}  2 st (spegelvänd 1 av 2)',
                                    f'Står på svepet med {G.LEDGE:.0f} mm avsats; utsida mot avsatsen.'], 'Spegelvänt par', G.M_out, G.FN))
    else:
        B.flats.append(planar_flat(G.sida_plain, '03', 'Sida', 2, m('03'), G.T_SIDE,
                                   [f'{tag} 03 Sida  t={_fmt(G.T_SIDE)}  {m("03")}  2 st (spegelvänd 1 av 2)',
                                    'Står på svepet längs hela kurvan, %.0f mm avsats.' % G.LEDGE], 'Spegelvänt par', G.Pout, G.n_out))
        B.warnings.append('Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint.')
    T = lambda k: th[k]
    lab = lambda nm, t, mat, q, note: [f'{tag} {nm}  t={_fmt(t)}  {mat}  {q} st  ({note})']
    if G.tpl['sidoslit'].get('cutter'):
        # round 49: the cutter's tip is level across its thickness (SRF's drawing): the flat is the outer face's outline,
        # cut square; the inner corner at the tip comes off as a bevel
        lean = 90.0 - G.CUTTER_BEVEL_DEG
        bev = 'Toppen fasas inifrån så den blir vågrät: innersidan %.1f mm kortare, ytterkanten orörd (%.0f° från vinkelrätt)' % (
            T('slit') * math.tan(math.radians(lean)), lean)
        B.flats.append(planar_flat(G.sidoslit, '06', 'Sidoslit', 2, m('06'), T('slit'),
                                   lab('06 Sidoslit', T('slit'), m('06'), 2, 'spegelvänd 1 av 2') + [bev],
                                   'Spegelvänt par; ' + bev, G.P_inR + T('slit') * G.n_out, G.n_out))
    else:
        B.flats.append(planar_flat(G.sidoslit, '06', 'Sidoslit', 2, m('06'), T('slit'), lab('06 Sidoslit', T('slit'), m('06'), 2, 'spegelvänd 1 av 2'),
                                   'Spegelvänt par', G.P_inR, G.n_out))
    sk = 'standard flatstål %sx%s' % (_fmt(T('skar')), _fmt(G.W_SKAR))
    B.flats.append(planar_flat(G.skar, '07', 'Skär', 1, m('07'), T('skar'), lab('07 Skär', T('skar'), m('07'), 1, sk),
                               'Flatstål %sx%s kapat %.0f' % (_fmt(T('skar')), _fmt(G.W_SKAR), G.W_CUT)))
    if G.coupler == 'S60_V2':
        note, row = 'hål c/c %.1f' % G.EAR_CC, 'Hål c/c %.1f' % G.EAR_CC
        yt_row, in_row = 'x = ±%.1f' % G.X_GUSSET_OUT, 'i öronens mittplan, x = ±%.1f' % G.X_EAR_MID
    elif G.coupler in ('S_GRIND', 'PIN_ON'):
        note = 'hål c/c %.2f, Ø%.1f' % (G.EAR_CC, 2 * G.EAR_R)
        row = 'Hål c/c %.2f, Ø%.1f (%s); invändigt %.1f' % (G.EAR_CC, 2 * G.EAR_R, 'direktmontage, UTKAST' if G.coupler == 'PIN_ON'
                                                              else 'HR grindar, ' + cn, G.EAR_IN)
        yt_row = in_row = ''
    else:
        note = 'hål c/c %.1f, Ø%.1f' % (G.EAR_CC, 2 * G.EAR_R)
        row = 'Hål c/c %.1f, Ø%.1f (nest P1800 30mm S70 Grindar)' % (G.EAR_CC, 2 * G.EAR_R)
        yt_row, in_row = 'x = ±%.1f' % G.X_GUSSET_OUT, 'i öronens mittplan, x = ±%.1f' % G.X_EAR_MID
    B.flats.append(planar_flat(G.ear_flat_src, '08', f'{cn} öra', 2, m('08'), G.ear_t, lab(f'08 {cn} öra', G.ear_t, m('08'), 2, note), row))
    for nm, rr in (('yttre', yt_row), ('inre', in_row)):
        src = G.gusset_flat_src.get(nm)
        if src is not None:
            B.flats.append(planar_flat(src, '10', f'{cn} stag {nm}', 2, m('10'), 10, lab(f'10 {cn} stag {nm}', 10, m('10'), 2, 'spegelvänd 1 av 2'), rr))
    if G.keps is not None:
        if getattr(G, 'keps_rule', None) is not None and G.keps_info.get('method') != 'v2_scaled':
            B.flats.append(flat_keps(G, tag, m('09')))
        else:
            B.extra_rows.append(['09', 'Keps (enl. V2 STEP, skalad)', 1, m('09'), 10, None, volume(G.keps), 'Längd %.0f' % G.L_KEPS])
    if G.ribs:
        from ..va.flats import flat_ribs
        B.flats += flat_ribs(G, tag, m('13'))
    if G.teeth:
        T_ = G.teeth
        B.extra_rows.append(['11', 'Tandhållare %s, 2-strap påsvetsad (köpdel)' % T_['system'], T_['n'], 'Köpdel', 0, None,
                             volume(T_['adapters'][0]), '%s; för skär t%g; c/c %.1f' % (T_['adapter']['part'], G.T_SKAR, T_['spacing'])])
        B.extra_rows.append(['11', 'Tand %s (köpdel)' % T_['system'], T_['n'], 'Köpdel', 0, None, volume(T_['tips'][0]), T_['tip']['part']])
    # ------------------------------------------------------------ assembly (final frame, sides as fabricated)
    parts = dict(G.parts_ga)
    if side_fab is not None:
        parts['03 Sida H'] = side_fab
        parts['03 Sida V'] = mirror_x(side_fab)
    mats = {'01': m('01'), '02': m('02'), '03': m('03'), '04': m('03'), '05': m('05'), '06': m('06'), '07': m('07'), '08': m('08'),
            '09': m('09'), '10': m('10'), '11': m('11'), '13': m('13'), '14': m('14')}
    thick = {'01': T('svep'), '02': T('tak'), '03': T('sida'), '04': T('sida'), '05': T('takf'), '06': T('slit'), '07': T('skar'),
             '08': G.ear_t, '09': getattr(G, 'KEPS_T', 10.0), '10': 10, '11': 0, '13': G.T_RIB, '14': G.T_RIB}
    plate_like = {'06', '07', '08', '10', '04'}
    if G.tpl['sidoslit'].get('cutter'):
        plate_like = plate_like - {'06'}                   # the bevelled tip: Fusion takes the body, not a straight extrusion
    for name, sh in parts.items():
        det = name[:2]
        B.parts[name] = AsmPart(name=name, solid=G.final(sh), material=mats[det], thickness=thick[det],
                                kind='plate' if det in plate_like else 'step')
    B.parts_ga_fab = dict(G.parts_ga)
    if side_fab is not None:
        B.parts_ga_fab['03 Sida H'] = side_fab
        B.parts_ga_fab['03 Sida V'] = mirror_x(side_fab)
    B.meta = {k: float(v) for k, v in G.meta().items()}
    B.notes.append('Width: cutting %.1f, clear between sidoslit tips %.1f, clear at the lip %.1f (input: %s).'
                   % (G.W_CUT, G.CLEAR_TIPS, G.CLEAR_LIP, spec['width_def']))
    B.geometry = G
    B.joints = joints(spec, G)
    return B


def joints(spec, G):
    """Weld joints by rule (Filip, PL1600/PL1800 Nov 2026): what meets what and how (type), the weld kind, the plate
    thicknesses that meet and the reachable sides. Sizes: Filip's confirmed table (library/welds.json) or the draft rule
    (export/welds.py), marked UTKAST until he confirms."""
    th = spec['thickness']
    sv, sd, sl, tk, tf, sk = th['svep'], th['sida'], th['slit'], th['tak'], th['takf'], th['skar']
    led = '%.0f' % G.LEDGE
    two, closed = '2-sidig', '1-sidig (lådan stängd)'
    j = [dict(joint='01 Svep – 03 Sida', kind='fillet', t=(sv, sd), sides=two,
              type='Hörnfog: sidan står på svepets insida, ytteryta %s mm innanför svepkanten' % led)]
    c = spec['side']['construction']
    if c == 'bent_halfmoon':
        j.append(dict(joint='01 Svep – 03 halvmånefläns', kind='fillet', t=(sv, sd), sides=two,
                      type='Flänsen står på svepkurvan, %s mm avsats; utvändig fog 34–53°, invändigt 5–7 mm fasgap' % led))
    elif c == 'welded_halfmoon':
        j += [dict(joint='01 Svep – 04 Halvmåne', kind='fillet', t=(sv, sd), sides=two,
                   type='Halvmånen står på svepet, %s mm avsats, utsida mot avsatsen' % led),
              dict(joint='03 Sida – 04 Halvmåne', kind='fillet', t=(sd, sd), sides=two, type='Sidans kordakant står på halvmånens insida')]
    j += [dict(joint='06 Sidoslit – 03 Sida', kind='butt', t=(sl, sd), sides='inifrån',
               type='Stumfog mot sidans framkant, svetsas inifrån; insida i liv med sidan'),
          dict(joint='06 Sidoslit – 07 Skär', kind='fillet', t=(sl, sk), sides=two, type='Sidosliten står på skäret'),
          dict(joint='07 Skär – 01 Svep', kind='butt_step', t=(sk, sv), sides='ovan stum, under käl',
               type='Stumfog mot svepläppen, ovansida i liv med golvets insida'),
          dict(joint='02 Tak – 03 Sida', kind='corner', t=(tk, sd), sides=two,
               type='Taket på sidornas överkant, i liv med ytterytorna; hak runt sidoslitarna'),
          dict(joint='05 Takförstärkning – 02 Tak', kind='fillet', t=(tf, tk), sides=closed,
               type='Benet mot flänsen kant-mot-kant, andra benet mot takets undersida'),
          dict(joint='05 Takförstärkning – 03 Sida', kind='fillet', t=(tf, sd), sides=closed, type='Mellan sidornas insidor'),
          dict(joint='08 Öra – 02 Tak', kind='fillet', t=(G.ear_t, tk), sides=two,
               type={'S70_P1800': 'Öronen på taket, kroken mot flänsens framsida',
                     'S_GRIND': 'Öronen står på taket, framkanten vid takets framhörn',
                     'PIN_ON': 'Öronen står på taket, framkanten vid takets framhörn'}.get(G.coupler, 'Enligt V2'))]
    if G.keps is not None:
        j.append(dict(joint='09 Keps – 02 Tak / 08 Öra', kind='fillet', t=(10.0, min(tk, G.ear_t)), sides=two,
                      type='Keps vid takets framhörn; urtag runt öronen'))
    if G.gussets:
        j.append(dict(joint='10 Stag – 09 Keps / 02 Tak', kind='fillet', t=(10.0, 10.0), sides=two,
                      type='Stag i öronens mittplan och mellan öra och sida'))
    if getattr(G, 'teeth', None):
        j.append(dict(joint='11 Tandhållare – 07 Skär', kind='fillet', t=(G.teeth['adapter']['strap_t'], sk), sides='runt båda banden',
                      type='%d st %s, 2-strap: övre och undre bandet runt om mot skäret' % (G.teeth['n'], G.teeth['system'])))
    if getattr(G, 'ribs', None):
        j.append(dict(joint='13 Slitlist – 01 Svep', kind='fillet', t=(G.T_RIB, sv), sides=two,
                      type='Tvärs under svepet, %d st, mellanrum %g mm' % (len(G.ribs), (spec.get('wear_ribs') or {}).get('gap') or 60.0)))
    return j


def capacity(B):
    from .cavity import capacity as _cap
    return _cap(B.geometry, B.parts_ga_fab)


def quick(spec):
    """Geometry, mass and capacity without flats (what the dialog's Check shows; a few seconds)."""
    from .cavity import capacity as _cap
    from ...model import DENSITY
    G = PLGeometry(spec)
    parts = dict(G.parts_ga)
    if spec['side']['construction'] == 'bent_halfmoon':      # the side as fabricated, as build() measures it
        side_fab = BentSide(G).solid
        parts['03 Sida H'], parts['03 Sida V'] = side_fab, mirror_x(side_fab)
    mass = sum(volume(s) for s in G.parts_ga.values()) * DENSITY
    return dict(meta={k: float(v) for k, v in G.meta().items()}, mass_kg=round(mass, 1), capacity=_cap(G, parts),
                warnings=G.warnings, notes=G.notes)
