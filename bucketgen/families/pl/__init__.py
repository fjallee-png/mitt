"""PL grading buckets ('planerings-/dikesskopor', 'utan rör'). Entry point: build(spec) -> Build."""
from ...model import Build, AsmPart
from ...geom.cad import mirror_x, volume
from .geometry import PLGeometry
from .flats import flat_svep, flat_tak, flat_takf, BentSide, planar_flat, _fmt

FAMILY = 'pl'


def _mat(spec, det):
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
    B.flats.append(planar_flat(G.sidoslit, '06', 'Sidoslit', 2, m('06'), T('slit'), lab('06 Sidoslit', T('slit'), m('06'), 2, 'spegelvänd 1 av 2'),
                               'Spegelvänt par', G.P_inR, G.n_out))
    sk = 'standard flatstål %sx%s' % (_fmt(T('skar')), _fmt(G.W_SKAR))
    B.flats.append(planar_flat(G.skar, '07', 'Skär', 1, m('07'), T('skar'), lab('07 Skär', T('skar'), m('07'), 1, sk),
                               'Flatstål %sx%s kapat %.0f' % (_fmt(T('skar')), _fmt(G.W_SKAR), G.W_CUT)))
    if G.coupler == 'S60_V2':
        note, row = 'hål c/c %.1f' % G.EAR_CC, 'Hål c/c %.1f' % G.EAR_CC
        yt_row, in_row = '', ''
    else:
        note = 'hål c/c %.1f, Ø%.1f' % (G.EAR_CC, 2 * G.EAR_R)
        row = 'Hål c/c %.1f, Ø%.1f (nest P1800 30mm S70 Grindar)' % (G.EAR_CC, 2 * G.EAR_R)
        yt_row, in_row = 'x = ±%.1f' % G.X_GUSSET_OUT, 'i öronens mittplan, x = ±%.1f' % G.X_EAR_MID
    B.flats.append(planar_flat(G.ear_flat_src, '08', f'{cn} öra', 2, m('08'), G.ear_t, lab(f'08 {cn} öra', G.ear_t, m('08'), 2, note), row))
    for nm, src, rr in (('yttre', G.gusset_flat_src['yttre'], yt_row), ('inre', G.gusset_flat_src['inre'], in_row)):
        B.flats.append(planar_flat(src, '10', f'{cn} stag {nm}', 2, m('10'), 10, lab(f'10 {cn} stag {nm}', 10, m('10'), 2, 'spegelvänd 1 av 2'), rr))
    if G.keps is not None:
        ki = G.keps_info
        B.extra_rows.append(['09', 'Keps (bockad, regel: V2-profil)', 1, m('09'), 10, None, volume(G.keps),
                             'Längd %.0f; urtag %.0f djup vid öronen; fas vid yttre stag (x = ±%.1f)'
                             % (G.L_KEPS, ki.get('slot_depth') or 0, G.stag_outer_local)])
    # ------------------------------------------------------------ assembly (final frame, sides as fabricated)
    parts = dict(G.parts_ga)
    if side_fab is not None:
        parts['03 Sida H'] = side_fab
        parts['03 Sida V'] = mirror_x(side_fab)
    mats = {'01': m('01'), '02': m('02'), '03': m('03'), '04': m('03'), '05': m('05'), '06': m('06'), '07': m('07'), '08': m('08'),
            '09': m('09'), '10': m('10')}
    thick = {'01': T('svep'), '02': T('tak'), '03': T('sida'), '04': T('sida'), '05': T('takf'), '06': T('slit'), '07': T('skar'),
             '08': G.ear_t, '09': 10, '10': 10}
    plate_like = {'06', '07', '08', '10', '04'}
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
    """Weld joints by rule (Filip, PL1600/PL1800 Nov 2026). Sizes come from library/welds.json (Filip's joint table)."""
    led = '%.0f' % G.LEDGE
    j = [dict(joint='01 Svep – 03 Sida', type='Hörnfog: sidan står på svepets insida, ytteryta %s mm innanför svepkanten' % led)]
    c = spec['side']['construction']
    if c == 'bent_halfmoon':
        j.append(dict(joint='01 Svep – 03 halvmånefläns', type='Flänsen står på svepkurvan, %s mm avsats; utvändig fog 34–53°, invändigt 5–7 mm fasgap' % led))
    elif c == 'welded_halfmoon':
        j += [dict(joint='01 Svep – 04 Halvmåne', type='Halvmånen står på svepet, %s mm avsats, utsida mot avsatsen' % led),
              dict(joint='03 Sida – 04 Halvmåne', type='Sidans kordakant står på halvmånens insida')]
    j += [dict(joint='06 Sidoslit – 03 Sida', type='Stumfog mot sidans framkant, svetsas inifrån; insida i liv med sidan'),
          dict(joint='06 Sidoslit – 07 Skär', type='Sidosliten står på skäret'),
          dict(joint='07 Skär – 01 Svep', type='Stumfog mot svepläppen, ovansida i liv med golvets insida'),
          dict(joint='02 Tak – 03 Sida', type='Taket på sidornas överkant, i liv med ytterytorna; hak runt sidoslitarna'),
          dict(joint='05 Takförstärkning – 02 Tak', type='Benet mot flänsen kant-mot-kant, andra benet mot takets undersida'),
          dict(joint='05 Takförstärkning – 03 Sida', type='Mellan sidornas insidor'),
          dict(joint='08 Öra – 02 Tak', type='Öronen på taket, kroken mot flänsens framsida' if G.coupler == 'S70_P1800' else 'Enligt V2'),
          dict(joint='09 Keps – 02 Tak / 08 Öra', type='Keps vid takets framhörn; urtag runt öronen'),
          dict(joint='10 Stag – 09 Keps / 02 Tak', type='Stag i öronens mittplan och mellan öra och sida')]
    return j


def capacity(B):
    from .cavity import capacity as _cap
    return _cap(B.geometry, B.parts_ga_fab)


def quick(spec):
    """Geometry, mass and capacity without flats (what the dialog's Check shows; a few seconds)."""
    from .cavity import capacity as _cap
    from ...model import DENSITY
    G = PLGeometry(spec)
    mass = sum(volume(s) for s in G.parts_ga.values()) * DENSITY
    return dict(meta={k: float(v) for k, v in G.meta().items()}, mass_kg=round(mass, 1), capacity=_cap(G, G.parts_ga),
                warnings=G.warnings, notes=G.notes)
