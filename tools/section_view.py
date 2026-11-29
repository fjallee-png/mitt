"""Section drawings cut from the built solids (not redrawn), for the docs.

    python tools/section_view.py stiffener [--preset TAND5T_S40] [--out docs/families/tand5_takforstarkning.png]
    python tools/section_view.py ears [--out docs/families/pl_ears_past_roof.png]

`stiffener`: the tandskopa's roof stiffener (05) at the centre plane. Left, the whole profile; right, the box under the
roof front with the round 25 fit dimensioned: the legs to the bend line, the bend, the flange resting on the short leg
(the gap under the flange's inner corner), the long leg's angle to the roof and the weld wedge outside.
"""
import argparse
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def section_polys(solid, x0=0.0, defl=0.05):
    """The solid cut by the plane X = x0, as shapely polygons in (Y, Z)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    sec = BRepAlgoAPI_Section(solid, gp_Pln(gp_Pnt(x0, 0, 0), gp_Dir(1, 0, 0)), False)
    sec.Build()
    lines = []
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        c = BRepAdaptor_Curve(TopoDS.Edge(ex.Current()))
        d = GCPnts_QuasiUniformDeflection(c, defl)
        if d.IsDone() and d.NbPoints() > 1:
            lines.append(LineString([(round(d.Value(i).Y(), 3), round(d.Value(i).Z(), 3)) for i in range(1, d.NbPoints() + 1)]))
        ex.Next()
    return list(polygonize(unary_union(lines))) if lines else []


def stiffener(preset, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    from bucketgen import registry
    from bucketgen.families.va.geometry import VAGeometry
    fam, spec = registry.resolve(preset=preset)
    G = VAGeometry(spec)
    D = G.TAKF
    if not D:
        raise SystemExit('%s has no roof stiffener' % preset)
    solids = [('01 Svep', G.svep, '#b9c0c8'), ('02 Tak', G.tak, '#9fb4c8'), ('05 Takförstärkning', G.takf, '#d9822b'),
              ('07 Skär', G.skar, '#7d858e')]
    solids += [('13 Slitlist', r, '#7d858e') for r in (G.ribs or [])]
    cut = [(n, section_polys(s), c) for n, s, c in solids]
    ink, muted = '#1a1f25', '#5b6570'
    fig = plt.figure(figsize=(15, 7.2), dpi=110)
    axA = fig.add_axes([0.03, 0.08, 0.42, 0.84])
    axB = fig.add_axes([0.50, 0.08, 0.48, 0.84])
    for ax in (axA, axB):
        for n, polys, c in cut:
            for P in polys:
                ax.add_patch(MPoly(np.array(P.exterior.coords), closed=True, fc=c, ec=ink, lw=0.7))
        ax.set_aspect('equal')
        ax.axis('off')
    axA.autoscale_view()
    axA.set_title('%s: section at the centre plane (Y back, Z up)' % G.spec.get('tag', preset), loc='left', fontsize=11, color=ink)
    # the box under the roof front
    S, V, E, s1 = (np.asarray(D[k], float) for k in ('Q1', 'Q2', 'Q3', 's1'))
    P3 = np.asarray(G.P3, float)
    pts = np.array([S, V, E, P3])
    lo, hi = pts.min(0) - (70, 80), pts.max(0) + (50, 70)
    axB.set_xlim(lo[0], hi[0])
    axB.set_ylim(lo[1], hi[1])
    axA.add_patch(MPoly([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], closed=True, fill=False,
                        ec='#1d5f8a', lw=1.2, ls='--'))
    T = D['t']
    n1 = np.array([-s1[1], s1[0]])

    def label(p, txt, off, ha='left', va='center'):
        axB.annotate(txt, xy=p, xytext=off, textcoords='offset points', fontsize=9.5, color=ink, ha=ha, va=va,
                     arrowprops=dict(arrowstyle='-', lw=0.6, color=muted, shrinkA=2, shrinkB=2),
                     bbox=dict(boxstyle='square,pad=0.2', fc='white', ec='none', alpha=0.85))
    lf, lr = D['legs']
    label(P3, 'flänsen vilar på kortbenet,\n%.1f mm under flänsens innerhörn' % D['flange_gap'], (-10, -95), 'center', 'top')
    label((S + V) / 2 - (T / 2) * n1, 'kortben %g till bocklinjen' % lf, (-60, -40), 'center', 'top')
    label(V, 'bock %g° (Ri %g, K %g)' % (D['deg'], D['ri'], D['k']), (15, -55), 'left', 'top')
    label((V + E) / 2 + (T / 2) * np.array([-(E - V)[1], (E - V)[0]]) / np.linalg.norm(E - V), 'långben %g' % lr, (-30, 34), 'center', 'bottom')
    label(E, 'mot takets undersida %.1f°: innerhörnet\nligger an, kilspalt %.1f mm utvändigt\nför svetsen'
          % (D['roof_angle'], D['roof_wedge']), (-10, -70), 'right', 'top')
    axB.set_title('05 Takförstärkning t%g: passar som skuren (rakt plasmaskuret), inget efterarbete' % T,
                  loc='left', fontsize=11, color=ink, pad=14)
    fig.text(0.03, 0.02, 'Cut from the engine\'s solids (tools/section_view.py, preset %s). Flat: legs %g / %g to the bend '
             'line, as the shop\'s flat; width between the side plates\' inner faces.' % (preset, lf, lr),
             fontsize=8.5, color=muted)
    fig.savefig(out, dpi=110)
    print('wrote', out)


def ears(out):
    """PL1600 (V2 S60 bracket, and the shop's 's60 grind pl1600 bockat tak' plate) and PL1800 (S70) cut at the ear's
    plane: how far the ear plate reaches past the roof's back end (Filip round 26: never)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    from bucketgen import registry
    from bucketgen.families.pl.geometry import PLGeometry
    from bucketgen.geom.cad import reach
    cases = [('PL1600_S60', {}, 'PL1600 + V2 S60-fäste (som r2/V2 STEP)'),
             ('PL1600_S60', {'coupler.type': 'S_GRIND', 'coupler.size': 'S60', 'coupler.pin_cc': None, 'coupler.ear_inside': None,
                             'keps.enabled': False}, "PL1600 + verkstadens 's60 grind pl1600 bockat tak'"),
             ('PL1800_S70', {}, 'PL1800 + S70 (som r3)')]
    ink, muted, red = '#1a1f25', '#5b6570', '#b42318'
    fig, axs = plt.subplots(1, 3, figsize=(18, 6.6), dpi=110)
    for ax, (pre, ov, title) in zip(axs, cases):
        fam, spec = registry.resolve(preset=pre, overrides=ov)
        G = PLGeometry(spec)
        xe = float(G.X_EAR_MID)
        o, ub = np.array([0.0, *G.P0]), np.array([0.0, *G.ub])
        roof_end, ear_end = reach(G.tak, o, ub), reach(G.ears[1], o, ub)
        for name, sol, c in (('svep', G.svep, '#b9c0c8'), ('tak', G.tak, '#9fb4c8'), ('Det 5', G.takf, '#d9822b'),
                             ('keps', G.keps, '#7d858e'), ('öra', G.ears[1], '#c8a24a')):
            if sol is None:
                continue
            for P in section_polys(sol, x0=xe):
                ax.add_patch(MPoly(np.array(P.exterior.coords), closed=True, fc=c, ec=ink, lw=0.7,
                                   alpha=0.85 if name == 'öra' else 1.0, zorder=3 if name == 'öra' else 2))
        ax.set_aspect('equal'); ax.axis('off'); ax.autoscale_view()
        P0, u, n = np.asarray(G.P0), np.asarray(G.ub), np.asarray(G.nu)
        a, b = P0 + roof_end * u, P0 + ear_end * u
        for p_, txt, col in ((a, 'takets bakkant', ink), (b, 'örats bakkant', red)):
            q0, q1 = p_ - 180 * n, p_ + 260 * n
            ax.plot([q0[0], q1[0]], [q0[1], q1[1]], color=col, lw=1.0, ls='--', zorder=4)
        d0, d1 = a + 230 * n, b + 230 * n
        ax.annotate('', xy=d1, xytext=d0, arrowprops=dict(arrowstyle='<->', color=red, lw=1.3), zorder=5)
        over = ear_end - roof_end
        ax.text(*(d0 + d1) / 2 + 30 * n, ('%.0f mm förbi taket' % over) if over > 0.5 else ('%.1f mm före bakkanten' % -over),
                color=red if over > 0.5 else '#2d7a4e', fontsize=12, ha='center', va='bottom', weight='bold', zorder=5)
        ax.set_title(title, loc='left', fontsize=11, color=ink)
        ax.text(0.0, -0.02, 'Snitt i örats mittplan (x = %.0f). Tak %.0f mm bakom framhörnet, örat når %.0f.'
                % (xe, roof_end, ear_end), transform=ax.transAxes, fontsize=8.5, color=muted)
    fig.suptitle('Runda 27: öronen slutar 10 mm före bakkanten. PL1600: lastspridarens svans kapad; PL1800: 19,2 mm djupare '
                 '(tak 680)', x=0.01, ha='left', fontsize=12, color=ink)
    fig.savefig(out, dpi=110, bbox_inches='tight')
    print('wrote', out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['stiffener', 'ears'])
    ap.add_argument('--preset', default='TAND5T_S40')
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'families', 'tand5_takforstarkning.png'))
    a = ap.parse_args()
    if a.what == 'ears':
        ears(a.out if a.out != ap.get_default('out') else os.path.join(ROOT, 'docs', 'families', 'pl_ears_past_roof.png'))
    else:
        stiffener(a.preset, a.out)


if __name__ == '__main__':
    main()
