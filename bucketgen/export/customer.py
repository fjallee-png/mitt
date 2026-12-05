"""Customer dimension sheet (måttskiss; filler 10, round 53, UTKAST): one A4 page per build like the suppliers' sheets
(SRF's, the S60 drafts' Måttritning): the side and front views with the main dimensions, and the figures a customer asks
for - the width as ordered and how it is measured, the volume on both bases, the mass, the coupler and the teeth. For
quoting and for the customer's yes to the dimensions; the workshop files of the same build are the manufacturing basis.

    from bucketgen.export.customer import customer_sheet
    dims = customer_sheet(build, 'TAG_r1_mattskiss.pdf', mass)   # returns the dimensions it drew (mm), for tests
"""
import numpy as np

from matplotlib.collections import LineCollection

import datetime

from .pdf import _compound, _view, main_dims, plt, PdfPages
from ..geom.cad import bbox

A4 = (11.69, 8.27)


def _title_block(fig, build):
    """The A4 sheet's title block (the A3 sheets' block overflows at this size)."""
    ax = fig.add_axes([0.56, 0.015, 0.43, 0.075])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1.0))
    ax.plot([0, 1], [0.5, 0.5], 'k-', lw=0.5)
    ax.text(0.02, 0.72, '%s  %s' % (build.tag, build.title), fontsize=9.5, weight='bold', va='center')
    ax.text(0.98, 0.72, 'rev %s' % build.rev, fontsize=8, ha='right', va='center')
    ax.text(0.02, 0.24, 'Måttskiss', fontsize=8.5, va='center')
    ax.text(0.98, 0.24, '%s  ·  BucketGen  ·  blad 1/1' % datetime.date.today().isoformat(), fontsize=7, ha='right', va='center')


def pin_centres(ear):
    """The ear plate's pin hole centres in the side view (Y, Z), front pin first: the axes along X whose cylindrical
    faces close a full turn (a hole; the outline's rounds are part turns), the two largest."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    axes = []                                                        # [y, z, r, angle turned]
    ex = TopExp_Explorer(ear, TopAbs_FACE)
    while ex.More():
        s = BRepAdaptor_Surface(TopoDS.Face(ex.Current()))
        if s.GetType() == GeomAbs_Cylinder:
            c = s.Cylinder()
            if abs(c.Axis().Direction().X()) > 0.95:                 # through the plate (the plate stands in YZ)
                p, r, turn = c.Location(), c.Radius(), s.LastUParameter() - s.FirstUParameter()
                for a in axes:
                    if abs(a[0] - p.Y()) < 0.5 and abs(a[1] - p.Z()) < 0.5 and abs(a[2] - r) < 0.05:
                        a[3] += turn
                        break
                else:
                    axes.append([p.Y(), p.Z(), r, turn])
        ex.Next()
    holes = [a for a in axes if a[3] > 2 * np.pi - 0.05]
    holes = sorted(holes, key=lambda a: -a[2])[:2]
    return sorted((round(a[0], 2), round(a[1], 2)) for a in holes)


def _dim(ax, p0, p1, off, text, fs=8.5):
    """A dimension between 2D points p0 and p1, its line `off` mm to the side (perpendicular, + to the left of p0->p1),
    with extension lines and the text centred above the line."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    u = p1 - p0
    L = np.linalg.norm(u)
    if L < 1e-6:
        return
    u /= L
    n = np.array([-u[1], u[0]])
    a, b = p0 + off * n, p1 + off * n
    gap = 4.0 * np.sign(off) if off else 0.0
    for p, q in ((p0, a), (p1, b)):
        ax.plot([p[0] + gap * n[0], q[0] + 3 * np.sign(off) * n[0]], [p[1] + gap * n[1], q[1] + 3 * np.sign(off) * n[1]],
                color='0.35', lw=0.4)
    ax.annotate('', xy=a, xytext=b, arrowprops=dict(arrowstyle='<|-|>', lw=0.6, color='k', shrinkA=0, shrinkB=0,
                                                    mutation_scale=7))
    m = (a + b) / 2 + 9.0 * np.sign(off or 1) * n
    ang = np.degrees(np.arctan2(u[1], u[0]))
    if ang > 90:
        ang -= 180
    elif ang < -90:
        ang += 180
    ax.text(m[0], m[1], text, fontsize=fs, ha='center', va='center', rotation=ang, rotation_mode='anchor',
            bbox=dict(fc='white', ec='none', pad=0.6))


def customer_sheet(build, fn, mass=None):
    parts = {n: p.solid for n, p in build.parts.items() if not p.placeholder}
    comp = _compound(list(parts.values()))
    lo, hi = bbox(comp)
    size = hi - lo
    ears = [s for n, s in parts.items() if n.startswith('08')]
    pins = pin_centres(ears[0]) if ears else []
    vis, _, _ = _view(comp, (1, 0, 0), (0, 1, 0))                      # side view: x = Y (back), y = Z (up)
    pts = np.vstack(vis)
    tip = pts[np.argmin(pts[:, 0])]                                    # the frontmost point (tooth or cutter tip)
    dims = dict(B=float(size[0]), D=float(size[1]), H=float(size[2]))
    if len(pins) >= 2:
        f, r = np.array(pins[0]), np.array(pins[-1])
        dims['pin_cc'] = float(np.linalg.norm(r - f))
        dims['tip_front_pin'] = float(np.linalg.norm(f - tip))
    cap = (getattr(build, 'report', None) or {}).get('capacity') or {}
    spec, m = build.spec, build.meta
    with PdfPages(fn) as pdf:
        fig = plt.figure(figsize=A4)
        # ---- side view with depth, height, pin c/c and the tip to the front pin
        ax = fig.add_axes([0.04, 0.30, 0.50, 0.60])
        ax.set_aspect('equal')
        ax.axis('off')
        ax.add_collection(LineCollection([P[:, :2] for P in vis], colors='k', linewidths=0.55))
        ax.set_title('Från sidan', fontsize=10, loc='left')
        y0, y1, z0, z1 = pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()
        _dim(ax, (y0, z0), (y1, z0), -45, 'D %.0f' % dims['D'])
        _dim(ax, (y1, z0), (y1, z1), -45, 'H %.0f' % dims['H'])
        if 'pin_cc' in dims:
            _dim(ax, f, r, 40, 'c/c %.2f' % dims['pin_cc'], fs=8)
            _dim(ax, tip, f, -30, 'Spets - främre axel %.0f' % dims['tip_front_pin'], fs=8)
            for p in (f, r):
                ax.plot(*p, marker='+', color='k', ms=7, mew=0.6)
        ax.set_xlim(y0 - 120, y1 + 160)
        ax.set_ylim(z0 - 140, z1 + 120)
        # ---- front view with the overall width and the width as ordered
        fv, _, _ = _view(comp, (0, -1, 0), (1, 0, 0))                  # front view: x = X, y = Z
        bx = fig.add_axes([0.56, 0.30, 0.42, 0.60])
        bx.set_aspect('equal')
        bx.axis('off')
        bx.add_collection(LineCollection([P[:, :2] for P in fv], colors='k', linewidths=0.55))
        bx.set_title('Framifrån', fontsize=10, loc='left')
        fp = np.vstack(fv)
        x0, x1, h0, h1 = fp[:, 0].min(), fp[:, 0].max(), fp[:, 1].min(), fp[:, 1].max()
        W = float(spec['width'])
        _dim(bx, (x0, h1), (x1, h1), 40, 'B %.0f' % dims['B'])
        _dim(bx, (-W / 2, h0), (W / 2, h0), -45, '%g' % round(W, 1))
        bx.set_xlim(x0 - 120, x1 + 120)
        bx.set_ylim(h0 - 150, h1 + 130)
        # ---- figures
        tx = fig.add_axes([0.04, 0.03, 0.62, 0.24])
        tx.axis('off')
        defs = main_dims(build.family, spec, m)
        rows = [('Typ', build.title),
                ('Bredd', defs[0].replace('Nominell bredd ', '') if defs and defs[0].startswith('Nominell') else '%g mm' % W),
                ('Största mått B x D x H', '%.0f x %.0f x %.0f mm' % (dims['B'], dims['D'], dims['H']))]
        if cap:
            rows.append(('Volym ISO 7451', 'struken %.0f l, rågad (1:1) %.0f l' % (cap['struck_l'], cap['heaped_l'])))
            if cap.get('heaped_2to1_l') is not None:
                rows.append(('Rågad 2:1 (CECE)', '%.0f l (som leverantörerna anger)' % cap['heaped_2to1_l']))
        mass = mass if mass is not None else (getattr(build, 'report', None) or {}).get('mass_total')
        if mass:
            rows.append(('Vikt', 'ca %.0f kg' % mass))
        cp = spec.get('coupler') or {}
        if cp.get('type') == 'PIN_ON':
            rows.append(('Infästning', 'direkt axel Ø%g, c/c %g, invändigt %g mm' % (cp.get('pin_d'), cp.get('pin_cc'),
                                                                                 cp.get('ear_inside'))))
        else:
            import re
            size = cp.get('size') or (re.match(r'S\d+', cp.get('type') or '') or [None])[0]    # PL1600's 'S60_V2' -> S60
            rows.append(('Snabbfäste', ('S-fäste %s' % size) if size else (cp.get('type') or '')))
        tp = spec.get('teeth') or {}
        if tp.get('enabled'):
            n = sum(1 for k in parts if k.startswith('11 Tand '))       # the tips ('11 Tandhållare' are the adapters)
            rows.append(('Tänder', ('%s, %d st' % (tp['system'], n)) if tp.get('system') else '%d st' % n))
        y = 0.95
        for k, v in rows:
            tx.text(0.0, y, k, fontsize=9, weight='bold', va='top')
            tx.text(0.30, y, v, fontsize=9, va='top')
            y -= 0.125
        nt = fig.add_axes([0.68, 0.11, 0.30, 0.16])
        nt.axis('off')
        nt.text(0.0, 0.95, 'UTKAST', fontsize=11, weight='bold', va='top', color='#b03a2e')
        nt.text(0.0, 0.72, 'Måttskiss för offert och godkännande av\nmåtten. Tillverkningsunderlaget (plåtar,\n'
                           'bockning, svets) hör till samma bygge.\nMått i mm.', fontsize=8, va='top')
        _title_block(fig, build)
        pdf.savefig(fig)
        plt.close(fig)
    return dims
