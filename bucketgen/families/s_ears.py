"""Plain S-class ear plates on a box roof, shared by the PL and VA families (Filip rounds 11-14).

Shop ear plates per S class (HR > grindar -> library/ears/<class>.json): the seat on the roof's top face, both pins level
at the class c/c (the Open-S nominal, 10 n + 0.25), the ears' inside spacing L1 + 0.5, the front pin centred on the roof's
front flange (round 12); a drawing with a hook leg keeps the leg against the flange, as drawn. Hook legs are not used on
the smaller buckets (round 14).
"""
import json
import os
from types import SimpleNamespace

import numpy as np
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

from ..geom.cad import face, prism, cut, mirror_x, poly_segs
from ..registry import _lib, LIB


def roof_support(ear, roof, origin, along):
    """How far the ear plate's rear end stays inside the roof's back end along the roof (mm; negative: it overhangs and
    the rear boss has no roof under it). origin: a point on the roof's front; along: unit vector towards the back."""
    from ..geom.cad import reach
    return reach(roof, origin, along) - reach(ear, origin, along)


def fit_ears(cp, P0, ub, nu, t_tak, roof, margin=10.0, max_ahead_pins=2.0, **kw):
    """Seat S-class (or pin-on) ear plates so they end `margin` inside the roof's back end (Filip rounds 26-27), in the
    order Filip gave (round 35): placed centred on the roof flange (round 12); if the plate does not fit, its tail is
    trimmed - down to a symmetrical standard ear at most, its rear end the mirror of its front end; only if that still
    does not fit, the coupler moves ahead of the front by the rest, at most `max_ahead_pins` x the pin (round 34, as SB's
    gallerskopa). Hook ears are trimmed but never moved. An explicit cp['ahead_pins'] places it as given. Returns the
    s_grind_ears namespace with FIT = (tail trimmed, moved ahead) in mm."""
    origin, along = np.array([0.0, *np.asarray(P0, float)]), np.array([0.0, *np.asarray(ub, float)])
    R = s_grind_ears(cp, P0, ub, nu, t_tak, allow_ahead=True, **kw)
    R.FIT = (0.0, 0.0)
    if cp.get('ahead_pins') is not None:
        return R
    inside = roof_support(R.ears[1], roof, origin, along)
    if inside >= margin - 1e-6:
        return R
    u_lim = R.U_REAR_FULL + inside - margin                       # the plate's rear end allowed, in its own frame
    if u_lim >= R.U_REAR_SYM - 1e-6:
        R = s_grind_ears(cp, P0, ub, nu, t_tak, allow_ahead=True, tail_u=u_lim, **kw)
        R.FIT = (R.TAIL_TRIM, 0.0)
        R.notes.append('%s ear plates: the tail trimmed %.0f mm so they end %g inside the roof\'s back end (Filip rounds 27 '
                       'and 35; down to a symmetrical standard ear at most).' % (R.size, R.TAIL_TRIM, margin))
        return R
    short = R.U_REAR_SYM - u_lim                                    # still too long as a symmetrical ear
    if R.hook:
        R = s_grind_ears(cp, P0, ub, nu, t_tak, allow_ahead=True, tail_u=R.U_REAR_SYM, **kw)
        R.FIT = (R.TAIL_TRIM, 0.0)
        R.notes.append('%s hook ear plates trimmed to a symmetrical ear (tail %.0f mm); a hook ear is not moved ahead.'
                       % (R.size, R.TAIL_TRIM))
        return R
    pin_d = 2 * R.EAR_R - 0.5
    if R.U_FACE + short > max_ahead_pins * pin_d + 1e-6:
        # even the farthest ahead would not make it fit: the bucket is too small for the class - the plate stays centred
        # (trimmed to symmetrical) and the build warns, rather than hanging far over the front for nothing
        R = s_grind_ears(cp, P0, ub, nu, t_tak, allow_ahead=True, tail_u=R.U_REAR_SYM, **kw)
        R.FIT = (R.TAIL_TRIM, 0.0)
        R.notes.append('%s ear plates trimmed to a symmetrical standard ear (tail %.0f mm); they would need %.0f mm ahead of '
                       'the front, more than %g x the pin: not moved.' % (R.size, R.TAIL_TRIM, short, max_ahead_pins))
        return R
    u_face = R.U_FACE + short
    moved = short
    R = s_grind_ears(dict(cp, ahead_pins=u_face / pin_d), P0, ub, nu, t_tak, allow_ahead=True, tail_u=R.U_REAR_SYM, **kw)
    R.FIT = (R.TAIL_TRIM, moved)
    R.notes.append('%s ear plates trimmed to a symmetrical standard ear (tail %.0f mm) and the coupler moved %.0f mm ahead '
                   'of the front, as far as they need to end %g inside the roof\'s back end (Filip round 35: trim first, '
                   'then ahead; at most %g x the pin).' % (R.size, R.TAIL_TRIM, moved, margin, max_ahead_pins))
    return R


def _unify(s_):
    u_ = ShapeUpgrade_UnifySameDomain(s_, True, True, False)
    u_.Build()
    return u_.Shape()


def s_grind_ears(cp, P0, ub, nu, t_tak, leg_depth=None, leg_tip=15.0, leg_r=5.0, allow_ahead=False, tail_u=None):
    """cp: the spec's coupler dict (size, ear_t, ear_inside, pin_cc, hole_d). P0: the roof's front-top corner (Y, Z) - the
    outer face of the front flange meets the roof's top face; ub: unit along the roof towards the back; nu: roof normal,
    up. leg_depth: a leg down the front face of the roof flange, this deep below the roof's top face (Filip round 16, VA:
    the flange minus 15); its back face on the flange, its front edge tapering from the plate's front corner to `leg_tip`
    wide at the bottom (round 17: not blocky), corners rounded `leg_r`. Returns a namespace with the ear solids (left, right), names, flat source and the class data, plus notes and
    warnings."""
    ahead = cp.get('ahead_pins') if allow_ahead else None
    if cp.get('type') == 'PIN_ON':
        return _place(*_pin_on(cp), P0, ub, nu, t_tak, leg_depth, leg_tip, leg_r, ahead, tail_u)
    lib = _lib('couplers.json')
    size = cp['size']
    std = lib['sizes'][size]
    cls = size.split('/')[0]
    dflt = lib['ear_classes'][cls]
    with open(os.path.join(LIB, 'ears', dflt['ear'] + '.json'), encoding='utf-8') as fh:
        ear = json.load(fh)
    R = SimpleNamespace(notes=[], warnings=[], size=size, std=std)
    R.T_EAR = float(cp.get('ear_t') or dflt['t'])
    in_cls = std['L1'] + 0.5
    in_in = cp.get('ear_inside')
    if in_in is not None and abs(float(in_in) - in_cls) > 2.0:          # e.g. an S60 preset's 342 on an S45
        R.warnings.append('Ear inside %.1f does not belong to %s (%.1f): the class value is used.' % (float(in_in), size, in_cls))
        in_in = None
    R.EAR_IN = float(in_in if in_in is not None else in_cls)
    cc_in = cp.get('pin_cc')
    if cc_in is not None and abs(float(cc_in) - std['L3']) > 1.0:       # e.g. carried over from an S60 preset
        R.warnings.append('Pin centres %.2f do not belong to %s (%.2f): the class value is used.' % (float(cc_in), size, std['L3']))
        cc_in = None
    R.EAR_CC = float(cc_in if cc_in is not None else std['L3'])
    R.EAR_R = float(cp.get('hole_d') or (std['M1'] + 0.5)) / 2
    return _place(R, ear, dflt['ear'], size.replace('/', '-'), P0, ub, nu, t_tak, leg_depth, leg_tip, leg_r, ahead, tail_u)


PLATES = (10, 12, 15, 20, 25, 30, 35, 40, 45, 50, 60)


def pin_on_ear(pin_d, cc, pin_height=None, step_deg=3.0):
    """A direct pin-on ear plate drafted from the pin size (UTKAST: no machine drawing; rules taken from the shop's own
    S-class ear plates, library/ears/S40-S90): boss radius = the larger of the pin diameter and pin/2 + 25 (shop plates
    1.0-1.5 x the pin), the pin line `pin_height` above the roof's top (default 1.75 x the pin, shop 1.66-2.0), a waist
    between the pins as the drafted S80/S90 plates. Returns the ear dict in the library's frame."""
    import math
    d, cc = float(pin_d), float(cc)
    R = max(d, d / 2 + 25.0)
    seat = float(pin_height) if pin_height else round(1.75 * d, 1)
    if seat < R + 5:
        seat = R + 5.0                                             # the boss must clear the roof
    w = cc / 3.0
    th = math.degrees(math.acos(min(1.0, R / w))) if w > R else 0.0
    n = lambda a, b: max(2, int(math.ceil(abs(b - a) / step_deg)) + 1)
    front = [(R * math.cos(math.radians(a)), -R * math.sin(math.radians(a))) for a in np.linspace(180.0, th, n(180.0, th))]
    rear = [(cc - R * math.cos(math.radians(a)), -R * math.sin(math.radians(a))) for a in np.linspace(th, 180.0, n(th, 180.0))]
    waist = [(w, 0.0), (2 * w, 0.0)] if w > R else []
    out = np.array([(cc + R, seat), (-R, seat)] + front + waist + rear)
    return dict(size='PIN', source='Drafted for a direct pin-on bucket: pin %g, c/c %g (UTKAST; shape rules from the shop\'s '
                                   'S-class ear plates)' % (d, cc),
                drafted=True, outline=[[round(float(x), 4), round(float(y), 4)] for x, y in out], hole_d=d + 0.5,
                cc_drawn=round(cc, 4), pin_skew=0.0, seat_v=seat, u_front=-R, u_back=cc + R, hook_depth=0.0,
                length=round(cc + 2 * R, 3), height=round(R + seat, 3), turned_end_for_end=False, boss_r=R)


def _pin_on(cp):
    """PIN_ON: ears for a direct pin-on bucket from the machine's pin diameter, pin centres and stick width."""
    for k in ('pin_d', 'pin_cc', 'ear_inside'):
        if cp.get(k) is None:
            raise ValueError('coupler PIN_ON needs coupler.%s (the machine\'s %s)' % (k, {'pin_d': 'pin diameter',
                             'pin_cc': 'pin centres', 'ear_inside': 'stick width plus clearance, between the ears'}[k]))
    d = float(cp['pin_d'])
    ear = pin_on_ear(d, float(cp['pin_cc']), cp.get('pin_height'))
    R = SimpleNamespace(notes=[], warnings=[], size='PIN', std=None)
    t_in = cp.get('ear_t')
    R.T_EAR = float(t_in) if t_in is not None else float(min(PLATES, key=lambda t: abs(t - 0.45 * d)))
    R.EAR_IN = float(cp['ear_inside'])
    R.EAR_CC = float(cp['pin_cc'])
    R.EAR_R = float(cp.get('hole_d') or ear['hole_d']) / 2
    R.notes.append('Pin-on ears (UTKAST): pin %g, c/c %g, %g between the ears, t%g; boss R%g (%.2f x the pin), pin line %g '
                   'above the roof. Drafted by the shop\'s S-plate proportions; no machine drawing (away work 2026-11-29).'
                   % (d, R.EAR_CC, R.EAR_IN, R.T_EAR, ear['boss_r'], ear['boss_r'] / d, ear['seat_v']))
    if t_in is None:
        R.notes.append('Ear plate t%g = 0.45 x the pin, the shop\'s S-plate ratio (S60 25/60, S70 30/70, S90 45/90).' % R.T_EAR)
    return R, ear, 'drafted', 'pin%g' % d                  # file names stay ASCII (DXF names transliterate only å ä ö)


def _place(R, ear, plate_name, tag, P0, ub, nu, t_tak, leg_depth=None, leg_tip=15.0, leg_r=5.0, ahead_pins=None, tail_u=None):
    """Seat the ear plate `ear` (library frame) on the roof and cut its pin holes (shared by the S classes and pin-on)."""
    T_EAR, EAR_IN, size = R.T_EAR, R.EAR_IN, R.size
    R.V_SEAT = float(ear['seat_v'])
    # the rear boss's radius round the rear pin: drafted and pin-on plates carry it; for the shop's S plates the
    # S-standard's M2 holds (their outline reaches further behind the pin: that is the load-spreading tail, round 27)
    R.EAR_BOSS = float(ear['boss_r']) if ear.get('boss_r') else None
    R.hook = float(ear.get('hook_depth') or 0.0) > 0
    if R.hook:
        # a hook leg: its back face against the flange's front face, as drawn (the drawn pin is ahead of the flange)
        R.U_FACE = float(ear['u_front'])
        R.notes.append('%s ear with a hook leg: the leg against the flange as drawn, front pin %.1f ahead of the flange face.'
                       % (size, R.U_FACE))
    elif ahead_pins:
        # Filip round 32 (SB Gallerskopa S45): the coupler sits ahead of the front, the front pin about 2 x its diameter
        # ahead of the roof flange's front face; a shallower body then still carries the plate
        R.U_FACE = float(ahead_pins) * (2 * R.EAR_R - 0.5)
        R.notes.append('%s ears ahead of the roof front: the front pin %.1f (%g x the pin) ahead of the flange face.'
                       % (size, R.U_FACE, float(ahead_pins)))
    else:
        R.U_FACE = -t_tak / 2                                            # round 12: front pin centred on the roof flange
    if abs(R.EAR_CC - ear['cc_drawn']) > 1e-6 or abs(ear.get('pin_skew', 0.0)) > 1e-6:
        R.notes.append('%s ear (%s): pins level at c/c %.2f (drawing %.2f%s); the rear hole moves, its boss stays.'
                       % (size, ear['source'], R.EAR_CC, ear['cc_drawn'],
                          ', rear pin %.2f off level' % ear['pin_skew'] if abs(ear.get('pin_skew', 0.0)) > 1e-6 else ''))
    EO = np.array(ear['outline'])
    stretch = R.EAR_CC - float(ear['cc_drawn'])
    if stretch > 1.0:
        # a class longer than its drawn plate (S30/180 uses the S30/150 plate: c/c 230.25 against 200): the plate is
        # stretched between the pins, both bosses kept (sweep 2026-11-28; Filip round 25: OK)
        EO = EO.copy()
        EO[EO[:, 0] > float(ear['cc_drawn']) / 2, 0] += stretch
        R.notes.append('%s ear: no drawing of its own; the %s plate stretched %.2f between the pins (Filip round 25: OK).'
                       % (size, plate_name, stretch))
    # the symmetrical standard ear (Filip round 35): the plate's front end mirrored about the midpoint of the drawn pins,
    # its rear boss on the rear pin; a tail is trimmed down to it at most (the front end's reach behind the rear pin)
    from shapely.geometry import Polygon, box
    from shapely import affinity
    mid = (float(ear['cc_drawn']) + max(stretch, 0.0)) / 2.0
    P_full = Polygon(EO).buffer(0)
    front = P_full.intersection(box(-1e4, -1e4, mid, 1e4))
    R.SYM = front.union(affinity.scale(front, xfact=-1.0, yfact=1.0, origin=(mid, 0.0))).buffer(0)
    R.U_REAR_FULL, R.U_REAR_SYM = float(EO[:, 0].max()), float(R.SYM.bounds[2])
    R.TAIL_TRIM = 0.0
    if tail_u is not None and float(tail_u) < R.U_REAR_FULL - 1e-6:
        keep = box(-1e4, -1e4, max(float(tail_u), R.U_REAR_SYM - 1e-6), 1e4).union(R.SYM)
        Pt = P_full.intersection(keep)
        if Pt.geom_type != 'Polygon':
            Pt = max(Pt.geoms, key=lambda g: g.area)
        EO = np.array(Pt.exterior.coords)[:-1]
        R.TAIL_TRIM = R.U_REAR_FULL - float(EO[:, 0].max())
    R.leg_depth = None
    if leg_depth and float(ear.get('hook_depth') or 0.0) == 0.0:
        from shapely.geometry import Polygon
        u_front = float(EO[:, 0].min())
        if u_front < R.U_FACE - 1.0:
            w_tip = min(float(leg_tip), R.U_FACE - u_front)
            leg = Polygon([(u_front, R.V_SEAT - 1.0), (u_front, R.V_SEAT), (R.U_FACE - w_tip, R.V_SEAT + float(leg_depth)),
                           (R.U_FACE, R.V_SEAT + float(leg_depth)), (R.U_FACE, R.V_SEAT - 1.0)])
            if leg_r > 0:                                     # round the tip's two corners only
                from shapely.geometry import box
                v_cut = R.V_SEAT + float(leg_depth) - 3 * leg_r
                upper = leg.intersection(box(-1e4, -1e4, 1e4, v_cut))
                leg = upper.union(leg.buffer(-leg_r, join_style=1).buffer(leg_r, join_style=1))
            P = Polygon(EO).buffer(0).union(leg)
            EO = np.array(P.exterior.coords)[:-1]
            R.leg_depth = float(leg_depth)
            R.notes.append('%s ears with a leg down the roof flange: %.1f below the roof top, tapering from %.1f to %.1f wide '
                           '(rounds 16-17).' % (size, float(leg_depth), R.U_FACE - u_front, w_tip))
        else:
            R.warnings.append('%s ear does not reach ahead of the roof flange: no leg.' % size)
    P0, ub, nu = np.asarray(P0, float), np.asarray(ub, float), np.asarray(nu, float)

    def ear_pt(u, v, x):
        return np.array([x, *(P0 + (u - R.U_FACE) * ub + (R.V_SEAT - v) * nu)])
    R.ear_pt = ear_pt

    def ear_solid(x_in):
        sol = prism(face(poly_segs([ear_pt(u, v, x_in) for u, v in EO])), (T_EAR, 0, 0))
        for uc in (0.0, R.EAR_CC):
            cc_ = ear_pt(uc, 0.0, x_in - 1)
            sol = cut(sol, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*cc_), gp_Dir(1, 0, 0)), R.EAR_R, T_EAR + 2).Shape())
        return sol
    ear_R = _unify(ear_solid(EAR_IN / 2))
    ear_L = mirror_x(ear_R)
    R.tag = tag
    R.ears = [ear_L, ear_R]
    R.ear_names = {'08 %s öra H' % tag: ear_R, '08 %s öra V' % tag: ear_L}
    R.ear_flat_src = ear_R
    R.PIN_FRONT, R.PIN_REAR = ear_pt(0, 0, 0)[1:], ear_pt(R.EAR_CC, 0, 0)[1:]
    R.X_EAR_MID = EAR_IN / 2 + T_EAR / 2
    return R
