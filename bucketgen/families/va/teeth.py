"""Teeth on the cutter plate (07 Skär) of a VA-construction tandskopa (Filip round 19).

Two-strap weld-on adapters straddle the cutter plate's front edge: the top strap on its top face, the bottom strap
under it, the nose ahead of it carrying the tooth. The outermost adapters are centred on the sidoslit's mid-plane (at
the cutter plate's front edge), the rest evenly spaced between them; the count is given or the smallest that keeps the
spacing within the system's largest spacing. The sidoskär noses are notched round the outer adapters' top straps.
Adapters and tips are bought parts: shown in the assembly, listed in the stycklista, no cut data.
"""
import math
import os
import json

import numpy as np


LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'library', 'teeth.json')


def load_lib():
    with open(LIB, encoding='utf-8') as fh:
        return json.load(fh)


def build_teeth(G, tp):
    """G: VAGeometry after the skär and sidoskär exist. tp: spec['teeth']. Returns a dict with the solids and the data."""
    lib = load_lib()
    std = getattr(G, 'coupler_std', None)
    size = std['size'].split('/')[0] if std else getattr(G, 'coupler_name', None)
    notes, warnings = [], []
    sysname = tp.get('system')
    fallback = False
    if not sysname:
        if (size or '') in lib['by_class']:
            sysname = lib['by_class'][size]
        else:                                    # a class beyond the table (S80/S90): never silently the smallest system
            sysname = max(lib['systems'], key=lambda k: int(''.join(ch for ch in k if ch.isdigit()) or 0))
            fallback = True
    t = G.T_SKAR
    fits = lambda k: lib['systems'][k]['adapter']['lip_t'][0] - 1.0 <= t <= lib['systems'][k]['adapter']['lip_t'][1] + 1.0
    if not tp.get('system') and not fits(sysname):
        ok = [k for k in lib['systems'] if fits(k)]
        if ok:                                          # the class's system does not take this cutter plate (as on the PL)
            alt = max(ok, key=lambda k: int(''.join(ch for ch in k if ch.isdigit()) or 0))
            if not fallback:
                notes.append('%s (the %s class system) takes a %g-%g mm lip; the cutter plate is t%g: %s used instead '
                             '(set teeth.system to keep %s with a thicker plate).'
                             % (sysname, size, *lib['systems'][sysname]['adapter']['lip_t'], t, alt, sysname))
            sysname = alt
    if fallback:                                        # named after the choice above: the system actually built
        warnings.append('No tooth system for %s in library/teeth.json: %s used (the largest that takes the t%g cutter '
                        'plate); choose one per order (teeth.system; Filip round 26).' % (size or 'this coupler', sysname, t))
    S = lib['systems'][sysname]
    A, T = S['adapter'], S['tip']
    lo, hi = A['lip_t']
    if not (lo - 1.0 <= t <= hi + 1.0):
        warnings.append('Cutter plate t%g is outside the %s adapter range %g-%g mm: choose a tooth system for that '
                        'thickness [teeth.system] or a cutter in the range [thickness.skar].' % (t, sysname, lo, hi))
    Yf, Zt, Zb = -G.L_NOSE, 0.0, -t                     # cutter plate front edge, top (flush with the floor), bottom
    Zm = (Zt + Zb) / 2
    st, Lt, Lb = A['strap_t'], A['top_strap'], A['bottom_strap']
    Ln = A['length'] - Lb                               # nose ahead of the cutter plate's front edge
    Hn, w = A['nose_h'], A['width']
    ch = min(10.0, st)                                  # strap end chamfers
    prof = [(Yf + Lt, Zt), (Yf + Lt - ch, Zt + st), (Yf, Zt + st), (Yf - Ln, Zm + Hn / 2), (Yf - Ln, Zm - Hn / 2),
            (Yf, Zb - st), (Yf + Lb - ch, Zb - st), (Yf + Lb, Zb), (Yf, Zb), (Yf, Zt)]
    Lp, wt, e = T['length'], T['width'], T['edge_t']
    tip_prof = [(Yf - Ln, Zm + Hn / 2), (Yf - Ln - Lp, Zm + e / 2), (Yf - Ln - Lp, Zm - e / 2), (Yf - Ln, Zm - Hn / 2)]
    # outermost centred on the sidoslit's mid-plane at the cutter plate's front edge; or a given spacing, centred (Filip round
    # 50: the S60 tandskopa drafts space 5 teeth at 272, 4 at 263, the outer ones inside the sides)
    Xc = G.Xout(Yf, Zm, G.T_SL / 2)
    n = tp.get('count')
    smax = float(tp.get('max_spacing') or S['max_spacing'])
    pitch = tp.get('spacing')
    if pitch:
        if not n:
            n = max(2, int(math.floor(2 * Xc / float(pitch) + 1e-9)) + 1)
        Xc = float(pitch) * (int(n) - 1) / 2.0
        rule = 'spaced %g, centred' % float(pitch)
    else:
        rule = 'outermost centred on the sidoslit'
    if not n:
        n = max(2, int(math.ceil(2 * Xc / smax - 1e-9)) + 1)
    n = int(n)
    xs = np.linspace(-Xc, Xc, n)
    spacing = float(2 * Xc / (n - 1)) if n > 1 else 0.0
    adapters, tips = [], []
    for x in xs:
        adapters.append(G.yz_prism(prof, x - w / 2, x + w / 2))
        tips.append(G.yz_prism(tip_prof, x - wt / 2, x + wt / 2))
    # the sidoskär nose (+X side) notched round the outer adapter's top strap, 2 mm clear
    c = 2.0
    box = [(Yf - 1.0, Zt - 1.0), (Yf + Lt + c, Zt - 1.0), (Yf + Lt + c, Zt + st + c), (Yf - 1.0, Zt + st + c)]
    notch = G.yz_prism(box, Xc - w / 2 - c, Xc + w / 2 + c)
    lip_end = G.Xout(Yf, Zm, G.T_SK - G.T_SIDE)
    over = Xc + w / 2 - lip_end
    if over > 0.5:
        if pitch:                                       # a given spacing: the outer teeth past the bucket's outside
            warnings.append('teeth.spacing %g x %d puts the outer %s adapters (%.1f wide) %.1f mm past the sidoskär / '
                            'sidoslit outside (the cutter plate grows to carry them): a smaller spacing or fewer teeth '
                            'keeps them inside.' % (float(pitch), n, sysname, w, over))
        else:
            notes.append('The outer %s adapters (centred on the sidoslit, %.1f wide) reach %.1f mm past the sidoskär / '
                         'sidoslit outside.' % (sysname, w, over))
    notes.append('Teeth: %d x %s, two-strap adapters on the t%g cutter plate, %s (x = +-%.1f), '
                 'spacing %.1f; the sidoskär noses notched round the outer top straps (%.0f x %.0f) where they reach them. The J-system is Filip\'s choice '
                 '(round 25); adapter and tip dimensions partly estimated (library/teeth.json): check against the bought part.' % (n, sysname, t, rule, Xc, spacing, Lt + c, st + c))
    return dict(system=sysname, adapter=A, tip=T, n=n, xs=[float(x) for x in xs], spacing=spacing, adapters=adapters,
                tips=tips, notch=notch, Xc=float(Xc), reach=float(Ln + Lp), notes=notes, warnings=warnings, over_end=float(over))
