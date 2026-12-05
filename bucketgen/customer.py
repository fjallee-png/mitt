"""Customer level (rounds 53-54, UTKAST): a customer's idea in a few words -> a buildable bucket, by the shop's presets,
the S-standard load table and the class rules. For a seller's quick answer and, later, a web configurator; the Fusion
dialog stays the engineer's tool.

    from bucketgen.customer import brief_to_spec
    r = brief_to_spec(dict(type='tand', machine_t=14, volume_l=700))
    r['preset'], r['overrides'], r['spec'], r['notes'], r['figures']

    python -m bucketgen customer --type tand --machine 14 --volume 700 [--basis heaped_2to1] [--build OUT]

The brief (every field but type optional):
  type        planering | profil | tand | kabel | galler | sall | smal
  machine_t   the excavator's weight, t: the coupler class by the S-standard load table (library/couplers.json)
  coupler     S30 ... S90 (wins over machine_t), or pin-on as {pin_d, pin_cc, ear_inside}
  width       mm, in the type's own width definition (its preset's)
  volume_l    litres instead of a width (the width is solved), on `basis`: heaped_2to1 (the 2:1 heap the suppliers quote;
              the default), heaped (ISO 7451, 1:1) or struck
  edge        teeth | plain (default: the preset's)
  wear        standard | ribs | double (cross wear ribs, or a wear plate under the svep)
  slope_deg   profilskopa: the ditch side's slope from the horizontal (the sides lean 90 - slope from the vertical)
  keps        planeringsskopa: True / False (from S40)

What it decides (round 54, by extrapolation from the shop's own data; Filip may overrule each):
  - class: the smallest S class whose load-table maximum covers the machine (S30 2, S40 6, S40/240 7, S45 11, S60 18,
    S70 30, S80 40, S90 70 t); S30 up to 1 t and S30/180 to 2 t, and a planeringsskopa on S40 for 2-3.5 t gets the light
    S40 plates, as the SRF-fitted plate table (library/plates_by_class.json)
  - base: the type's preset of that class; between presets, the smaller class's profile widened (while that class is at
    least 45 % of the machine), else the larger's. Its profile is kept and the class rules give the ears. A
    planeringsskopa from S30 to S50 is PL1200_S45 at the shop's profile scale for the class (0.50 ... 0.85, the sweep's
    class variants) with the class's plates
  - size: the width as given; or the volume, the width solved; with neither, the class's width (PL S30-S50), the
    preset's (an exact class, a kabel or a smal), or the preset's volume carried by machine weight (litres per tonne)
"""
import copy
import math

from . import registry

TYPES = {           # the bucket kinds and their presets (TAND750 / TAND900 are width variants of TAND5T / TAND1200)
    'planering': ('pl', ['PL1200_S45', 'PL1600_S60', 'PL1800_S70'], 'planeringsskopa'),
    'profil': ('pl', ['PROFIL_S30', 'PROFIL_S45'], 'profilskopa'),
    'tand': ('va', ['TAND5T_S40', 'TAND1200_S60', 'TAND2000_S90'], 'tandskopa'),
    'kabel': ('va', ['KABEL450_S60'], 'kabelskopa'),
    'galler': ('va', ['GALLER_S45'], 'gallerskopa'),
    'sall': ('va', ['SALL_S40'], 'sållskopa'),
    'smal': ('va', ['VA500_S45', 'VA900_stor'], 'smalskopa'),
}
PRESET_CLASS = {'PL1600_S60': 'S60', 'PL1800_S70': 'S70', 'VA900_stor': 'S70'}   # presets with the shop's own coupler
CLASSES = ['S30', 'S30/180', 'S40', 'S40/240', 'S45', 'S50', 'S60', 'S70', 'S80', 'S90']
MID_T = {'S30': 1.0, 'S30/180': 1.5, 'S40': 4.5, 'S40/240': 6.5, 'S45': 9.0, 'S50': 9.0, 'S60': 14.5, 'S70': 24.0,
         'S80': 35.0, 'S90': 55.0}           # a typical machine per class, t (the middle of its band in the load table)
PL_SCALE = {'S30': 0.5, 'S30/180': 0.55, 'S40': 0.7, 'S40/240': 0.75, 'S45': 0.8, 'S50': 0.85}   # tools/sweep.py variants
PL_WIDTH = {'S30': 800, 'S30/180': 1000, 'S40': 1200, 'S40/240': 1300, 'S45': 1200, 'S50': 1400}
BASES = ('heaped_2to1', 'heaped', 'struck')


def class_for_machine(t):
    """The coupler class for a machine of t tonnes (S-standard load table, library/couplers.json)."""
    t = float(t)
    if t <= 0:
        raise registry.SpecError('machine_t: the machine\'s weight in tonnes, above 0')
    if t <= 1.0:
        return 'S30'
    if t <= 2.0:
        return 'S30/180'
    sizes = registry._lib('couplers.json')['sizes']
    for c in ('S40', 'S40/240', 'S45', 'S60', 'S70', 'S80', 'S90'):
        if t <= float(sizes[c]['machine_t_max']) + 1e-9:
            return c
    raise registry.SpecError('A %g t machine is beyond the S couplers (S90 takes up to 70 t): give the machine\'s pins for '
                             'a pin-on bucket (coupler: pin_d, pin_cc, ear_inside).' % t)


def _preset_class(name):
    f, s = registry.resolve(preset=name)
    return (s.get('coupler') or {}).get('size') or PRESET_CLASS[name]


def _choose_base(presets, cls):
    """The type's preset for class `cls`: one of that class (or of the same machine weight, S45 / S50); else the nearest
    smaller class's profile, grown to the machine (brief_to_spec), while the growth stays within S_MAX; else the nearest
    larger, re-classed as it is (shrinking a profile failed the checks). A larger profile kept for a smaller machine
    comes out deep and heavy (TAND1200_S60 for an 8 t machine: 562 kg)."""
    by = sorted(presets, key=lambda p: MID_T[_preset_class(p)])
    same = [p for p in by if MID_T[_preset_class(p)] == MID_T[cls]]
    if same:
        return same[0]
    below = [p for p in by if MID_T[_preset_class(p)] < MID_T[cls]]
    above = [p for p in by if MID_T[_preset_class(p)] > MID_T[cls]]
    if below and (MID_T[cls] / MID_T[_preset_class(below[-1])] <= S_MAX ** 3 + 1e-9 or not above):
        return below[-1]
    return above[0]


# the VA profile's lengths (families/va/profile.py inputs); angles, plate thicknesses, the band's height over the roof
# (a plate step) and the notch clearance stay
VA_LENGTHS = {'profile': ('Ri', 'floor_len', 'back_len', 'svep_ahead'),
              'sidoskar': ('nose_len', 'nose_h', 'nose_r', 'face_ahead', 'face_r', 'face_depth', 'top_r'),
              'sidoslit': ('front_y', 'front_z', 'front_r', 'top_r', 'inner_r', 'end_r'),
              'roof': ('flat_to_bend', 'length', 'flange', 'flange_behind_face')}
S_MAX = 1.35                    # the largest growth from a preset (the trials: x1.18 and x1.26 build with every check OK)


def scale_va(spec, s):
    """A VA spec grown by s in every length of its profile, and its width: a geometrically similar bucket (round 54). Only
    growth is used: shrinking TAND1200_S60 to x0.85 failed the Fusion placement check."""
    sp = copy.deepcopy(spec)
    for grp, keys in VA_LENGTHS.items():
        g = sp.get(grp) or {}
        for k in keys:
            if isinstance(g.get(k), (int, float)) and not isinstance(g.get(k), bool):
                g[k] = round(g[k] * s, 4)
    sl = sp.get('sidoslit') or {}
    if isinstance(sl.get('inner_c'), list):
        sl['inner_c'] = [round(c * s, 4) for c in sl['inner_c']]
    for grp in ('front', 'sidoskar'):
        for seg in ((sp.get(grp) or {}).get('segs') or []):
            if isinstance(seg.get('len'), (int, float)):
                seg['len'] = round(seg['len'] * s, 4)
            r = seg.get('r')
            if isinstance(r, (int, float)):
                seg['r'] = round(r * s, 4)
            elif isinstance(r, dict):
                r = dict(r, r=round(r['r'] * s, 4))
                if isinstance(r.get('c'), list):
                    r['c'] = [round(c * s, 4) for c in r['c']]
                seg['r'] = r
    st = (sp.get('roof') or {}).get('stiffener') or {}
    for k in ('leg_flange', 'leg_roof'):
        if isinstance(st.get(k), (int, float)):
            st[k] = round(st[k] * s, 4)
    sp['width'] = round(float(sp['width']) * s, 2)
    return sp


EAR_SPARE = 58.0     # KABEL450_S60: 450 wide over the S60 ears' 392 (round 50's drawing); round 55's builds


def _ear_width(spec):
    """The least width that holds a class's ears inside the sides: ear inside + 2 x ear plate + EAR_SPARE, rounded up to
    10 mm (S60 450, S70 570, S80 720, S90 900). None for a pin-on bucket (its ears are the machine's)."""
    cp = spec.get('coupler') or {}
    if cp.get('type') == 'PIN_ON' or not cp.get('size'):
        return None
    lib = registry._lib('couplers.json')
    size = cp['size']
    span = lib['sizes'][size]['L1'] + 0.5 + 2 * float(cp.get('ear_t') or lib['ear_classes'][size.split('/')[0]]['t'])
    return float(math.ceil((span + EAR_SPARE) / 10.0) * 10)


def brief_to_spec(brief, quick=True, log=None, grow=True):
    """Returns dict(preset, family, cls, overrides, spec, notes, warnings, figures) for a customer's brief (see the module
    text). Raises registry.SpecError with a plain reason when the brief cannot become a bucket. grow=False keeps the
    base's profile on a larger class (the configurator page: its sliders do the sizing, round 55)."""
    b = dict(brief or {})
    kind = (b.get('type') or '').strip().lower()
    if kind not in TYPES:
        raise registry.SpecError('type: one of %s' % ', '.join(TYPES))
    fam, presets, name = TYPES[kind]
    notes, ov = [], {}
    # ---- the coupler class
    cp = b.get('coupler')
    pin_on = isinstance(cp, dict)
    if pin_on:
        cls = None
    elif cp:
        cls = str(cp).upper().replace('-', '/')
        if cls not in CLASSES:
            raise registry.SpecError('coupler: one of %s, or pin-on as {pin_d, pin_cc, ear_inside}' % ', '.join(CLASSES))
    elif b.get('machine_t') is not None:
        cls = class_for_machine(b['machine_t'])
        notes.append('%g t machine: %s by the S-standard load table' % (float(b['machine_t']), cls))
    else:
        cls = None
    base = _choose_base(presets, cls) if cls else presets[len(presets) // 2]
    have = _preset_class(base)
    notes.append('Profile from %s (%s)%s' % (base, have, '' if cls in (None, have) else ', re-classed to %s by the class rules' % cls))
    if pin_on:
        for k in ('pin_d', 'pin_cc', 'ear_inside'):
            if cp.get(k) is None:
                raise registry.SpecError('A pin-on bucket needs the machine\'s pin diameter, pin c/c and ear inside width '
                                         '(coupler: pin_d, pin_cc, ear_inside)')
        ov.update({'coupler.type': 'PIN_ON', 'coupler.pin_d': float(cp['pin_d']), 'coupler.pin_cc': float(cp['pin_cc']),
                   'coupler.ear_inside': float(cp['ear_inside']), 'coupler.ear_t': None, 'keps.enabled': False})
        notes.append('Pin-on ears drafted from the pin (Ø%g, c/c %g)' % (float(cp['pin_d']), float(cp['pin_cc'])))
    elif cls and cls != have:
        ov.update({'coupler.type': 'S_GRIND', 'coupler.size': cls, 'coupler.pin_cc': None, 'coupler.ear_inside': None})
        if fam == 'pl':
            ov['keps.enabled'] = False                       # a keps is offered from S40, optional (round 14): off unless asked
            ov['wear_ribs.enabled'] = None                   # ribs by the class rule (from S40, round 31)
            if base == 'PL1200_S45' and cls in PL_SCALE:
                ov['profile.scale'] = PL_SCALE[cls]
                plates = registry._lib('plates_by_class.json')['classes']
                light = cls == 'S40' and b.get('machine_t') is not None and float(b['machine_t']) <= 3.5
                # S40/240 (6-7 t) has no row: the S45 plates, as the sweep's S40/240 variant keeps PL1200_S45's (the
                # SRF fit gives them for 5.5-10 t); the customer range found the KeyError (6.5 t)
                pc = plates['S40-light' if light else {'S40/240': 'S45'}.get(cls, cls)]
                for k in ('svep', 'sida', 'tak', 'takf', 'slit', 'skar'):
                    ov['thickness.' + k] = float(pc[k])
                ov['skar_w'] = float(pc['skar_w'])
                notes.append('Profile scale %.2f and the %s plates (the shop\'s class variants, the SRF-fitted plate table)'
                             % (PL_SCALE[cls], 'light S40' if light else cls))
    # ---- keps (planeringsskopor, offered from S40, round 14; the shop's own S60 / S70 couplers carry one)
    if b.get('keps') is not None:
        k = bool(b['keps'])
        if kind != 'planering':
            raise registry.SpecError('keps is offered on a planeringsskopa')
        if k and (cls or have) in ('S30', 'S30/180'):
            raise registry.SpecError('A keps is offered from S40 up (round 14)')
        own = bool((registry.resolve(preset=base)[1].get('keps') or {}).get('enabled'))
        if k != ov.get('keps.enabled', own):
            if base in PRESET_CLASS and not pin_on and 'coupler.type' not in ov:   # the shop's own coupler -> plain S ears
                ov.update({'coupler.type': 'S_GRIND', 'coupler.size': cls or have, 'coupler.pin_cc': None,
                           'coupler.ear_inside': None})
            ov['keps.enabled'] = k
            notes.append('Keps %s' % ('on' if k else 'off'))
    grow_ok, grow = grow, None
    if grow_ok and cls and not pin_on and cls != have and 'profile.scale' not in ov:
        if MID_T[cls] > MID_T[have]:
            # a larger machine than the preset's: the profile grows with the cube root of the machine weight, so the
            # volume follows the weight and the proportions stay (round 54, interpolation on the shop's preset)
            mt = float(b['machine_t']) if b.get('machine_t') is not None else MID_T[cls]
            s = (mt / MID_T[have]) ** (1.0 / 3.0)
            grow = round(min(s, S_MAX), 3) if s > 1.01 else None
            if grow:
                notes.append('Profile grown x%.3f from %s (the volume with the machine weight, %g t against %g t)%s'
                             % (grow, base, mt, MID_T[have], '; capped at x%.2f - check the size' % S_MAX if s > S_MAX else ''))
        elif MID_T[have] / MID_T[cls] > 1.8:
            notes.append('No %s for %s: %s\'s profile with %s ears - check the size against the machine' % (name, cls, base, cls))
    # ---- edge, wear, slope
    edge = (b.get('edge') or '').lower()
    if edge in ('teeth', 'tänder', 'tander'):
        ov['teeth.enabled'] = True
    elif edge in ('plain', 'slät', 'slat', 'none'):
        ov['teeth.enabled'] = False
    elif edge:
        raise registry.SpecError('edge: teeth or plain')
    wear = (b.get('wear') or 'standard').lower()
    if wear == 'ribs':
        ov['wear_ribs.enabled'] = True
    elif wear == 'double':
        ov.update({'wear_ribs.enabled': True, 'wear_ribs.kind': 'plate'})
    elif wear != 'standard':
        raise registry.SpecError('wear: standard, ribs or double')
    if b.get('slope_deg') is not None:
        if kind != 'profil':
            raise registry.SpecError('slope_deg is for a profilskopa (the ditch side\'s slope)')
        lean = 90.0 - float(b['slope_deg'])
        if not 0.0 <= lean <= 50.0:
            raise registry.SpecError('A ditch side of %g° needs the sides leaning %g° from the vertical; the generator takes '
                                     '0-50° (slopes from 40° to 90°)' % (float(b['slope_deg']), lean))
        ov['lean_deg'] = lean
    # ---- width or volume
    if b.get('width') is not None and b.get('volume_l') is not None:
        raise registry.SpecError('Give the width or the volume, not both: the other follows')
    volume, basis = b.get('volume_l'), b.get('basis') or 'heaped_2to1'
    if b.get('width') is not None:
        ov['width'] = float(b['width'])
    elif volume is None and 'profile.scale' in ov:
        ov['width'] = float(PL_WIDTH[cls])
    if grow and fam == 'pl':
        ov['profile.scale'] = grow
        if b.get('width') is None:
            ov['width'] = round(float(registry.resolve(preset=base)[1]['width']) * grow, 1)
    fam_, spec = registry.resolve(preset=base, overrides=ov)
    if grow and fam == 'va':
        sp = scale_va(spec, grow)
        if b.get('width') is not None:
            sp['width'] = float(b['width'])
        tp = sp.get('teeth') or {}
        if tp.get('enabled') and tp.get('spacing') is not None:     # a preset's drawn spacing: the shop rule at the new size
            sp['teeth'] = dict(sp['teeth'], spacing=None, count=None)
            notes.append('Teeth by the shop rule (the preset\'s drawn spacing is for its own width)')
        sp.pop('preset', None)
        fam_, spec = registry.resolve(spec=sp)
    warnings = []
    if volume is not None:
        if basis not in BASES:
            raise registry.SpecError('basis: %s' % ', '.join(BASES))
        from .sizing import size_to_volume
        r = size_to_volume(spec, float(volume), basis=basis, vary='width', log=log)
        spec = r['spec']
        warnings += r.get('warnings') or []
        notes.append('Width %.0f mm solved for %g l (%s)' % (r['value'], float(volume),
                     {'heaped_2to1': '2:1 heap', 'heaped': 'ISO 7451 heaped', 'struck': 'struck'}[basis]))
    w_min = _ear_width(spec) if fam == 'va' else None
    if w_min and float(spec['width']) < w_min:
        # a narrow type on a large class (customer range, round 55): the ears must fit between the sides. KABEL450_S60
        # is 450 over the S60 ears' 392 (58 to spare); 58 less than that clashed on S80 / S90 in full builds
        if b.get('width') is not None:
            raise registry.SpecError('A %s on %s needs at least %.0f mm width (the %s ears are %.0f mm over, plus %.0f '
                                     'mm to the sides): give the width %.0f or more' % (
                                         name, cls, w_min, cls, w_min - EAR_SPARE, EAR_SPARE, w_min))
        notes.append('Width raised %.0f -> %.0f mm: the %s ears need it (%.0f over, plus %.0f to the sides)%s' % (
            float(spec['width']), w_min, cls, w_min - EAR_SPARE, EAR_SPARE,
            '; the volume grows past the one asked for' if volume is not None else ''))
        spec['width'] = ov['width'] = w_min
    w = float(spec['width'])
    tag = '%s%d_%s' % (kind.upper(), round(w), (cls or 'PIN').replace('/', '-'))
    spec['tag'], spec['title'] = tag, '%s %d, %s (kund, utkast)' % (name, round(w), cls or 'direkt axel')
    figures = None
    if quick:
        from .pipeline import family_module
        q = family_module(fam).quick(copy.deepcopy(spec))
        cap = q['capacity']
        figures = dict(mass_kg=q['mass_kg'], struck_l=cap['struck_l'], heaped_l=cap['heaped_l'],
                       heaped_2to1_l=cap.get('heaped_2to1_l'), width=w, width_def=spec.get('width_def'))
        warnings += q['warnings']
    return dict(preset=base, family=fam, cls=cls, overrides=ov, spec=spec, notes=notes, warnings=warnings, figures=figures)
