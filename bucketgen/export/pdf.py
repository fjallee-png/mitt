"""Workshop PDFs (vector, A3 landscape): bend sheets for the press brake and the assembly/weld drawing.

Assembly views are true hidden-line projections (OCCT HLR) of the as-fabricated assembly. Weld sizes come only from the
family's joint table (library/welds.json, supplied by Filip); until a size is given the joint is listed without one.
"""
import datetime
import json
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.collections import LineCollection
from matplotlib.backends.backend_pdf import PdfPages               # noqa: E402
from matplotlib.patches import Circle                               # noqa: E402
import numpy as np                                                  # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape            # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector                           # noqa: E402
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir                           # noqa: E402
from OCP.TopExp import TopExp_Explorer                              # noqa: E402
from OCP.TopAbs import TopAbs_EDGE                                  # noqa: E402
from OCP.TopoDS import TopoDS, TopoDS_Compound                      # noqa: E402
from OCP.BRep import BRep_Builder                                   # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve                       # noqa: E402
from OCP.GCPnts import GCPnts_TangentialDeflection                  # noqa: E402

from ..geom.cad import centroid, bbox                               # noqa: E402
from ..geom.bend import ssab_punch_force_t                          # noqa: E402
from ..model import DENSITY                                    # noqa: E402
from .tables import rows as stycklista_rows                         # noqa: E402

A3 = (16.54, 11.69)
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'library')


def _lib(name):
    with open(os.path.join(LIB, name), encoding='utf-8') as fh:
        return json.load(fh)


def _title_block(fig, build, title, sheet):
    ax = fig.add_axes([0.70, 0.015, 0.29, 0.075])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1.0))
    ax.plot([0, 1], [0.5, 0.5], 'k-', lw=0.5)
    ax.text(0.02, 0.72, f'{build.tag}  {build.title}', fontsize=11, weight='bold', va='center')
    ax.text(0.02, 0.24, title, fontsize=9, va='center')
    ax.text(0.98, 0.72, f'rev {build.rev}', fontsize=9, ha='right', va='center')
    ax.text(0.98, 0.24, f'{datetime.date.today().isoformat()}  ·  BucketGen  ·  {sheet}', fontsize=7.5, ha='right', va='center')


# ------------------------------------------------------------------------------------------------ bend sheets
def bend_sheets(build, fn):
    tool = _lib('tooling.json')
    mats = _lib('materials.json')['grades']
    flats = [f for f in build.flats if not f.subdir and (f.bends or f.bend_data)]
    with PdfPages(fn) as pdf:
        for i, f in enumerate(flats, 1):
            fig = plt.figure(figsize=A3)
            ax = fig.add_axes([0.03, 0.12, 0.58, 0.80])
            ax.set_aspect('equal')
            ax.axis('off')
            P = np.asarray(f.loops[0])
            off = P.min(0)
            for L in f.loops:
                Q = np.asarray(L) - off
                ax.plot(*np.vstack([Q, Q[:1]]).T, 'k-', lw=0.9)
            for c in f.circles:
                ax.add_patch(Circle((c[0] - off[0], c[1] - off[1]), c[2], fill=False, lw=0.8))
            for k, (a, b, note) in enumerate(f.bends, 1):
                a, b = np.asarray(a) - off, np.asarray(b) - off
                ax.plot([a[0], b[0]], [a[1], b[1]], color='#c0392b', lw=0.9, ls=(0, (8, 4)))
                ax.annotate(str(k), xy=b, xytext=(b[0] + 25, b[1]), fontsize=8, color='#c0392b', va='center')
            ext = P.max(0) - off
            ax.set_xlim(-60, ext[0] + 120)
            ax.set_ylim(-60, ext[1] + 60)
            ax.text(0, ext[1] + 40, f'{f.det} {f.title}   t{f.thickness:g}  {f.material}   {f.qty} st', fontsize=13, weight='bold')
            ax.text(0, -45, 'Utbredning %.1f x %.1f mm (nettokontur, OmniWin lägger snittbredd)' % tuple(ext), fontsize=9)
            # table
            tx = fig.add_axes([0.63, 0.12, 0.35, 0.80])
            tx.axis('off')
            y = 0.98
            tx.text(0, y, 'Bockning', fontsize=12, weight='bold')
            y -= 0.04
            hdr = ['Nr', 'Vinkel', 'Ri / K', 'Verktyg', 'Längd', 'Läge*', 'Kraft']
            xs = [0, 0.07, 0.20, 0.38, 0.58, 0.72, 0.86]
            for x, h in zip(xs, hdr):
                tx.text(x, y, h, fontsize=8.5, weight='bold')
            y -= 0.025
            ymin = P[:, 1].min()
            rm = mats.get(f.material, {}).get('rm_mpa')
            for k, (a, b, note) in enumerate(f.bends, 1):
                bd = f.bend_data[k - 1] if k - 1 < len(f.bend_data) else (f.bend_data[0] if f.bend_data else {})
                ang = bd.get('angle')
                ri, kf = bd.get('ri'), bd.get('k')
                rolled = bd.get('kind') in ('rolled', 'bought')
                bought = bd.get('kind') == 'bought'
                die = '' if rolled else (bd.get('die') or build.spec.get('sweep', {}).get('die', ''))
                punch = '' if rolled else (bd.get('punch') or '')
                length = float(np.linalg.norm(np.asarray(b) - np.asarray(a)))
                pos = (np.asarray(a)[1] + np.asarray(b)[1]) / 2 - ymin
                force = ''
                if rm and die:
                    force = '%.0f t' % ssab_punch_force_t(length, f.thickness, rm, float(str(die).lstrip('Vv')))
                vals = [str(k), (note or '—') if rolled else (('%.2f°' % ang) if ang is not None else (note or '—')),
                        ('Ri %.1f (%s)' % (ri, 'köps' if bought else 'valsas')) if rolled else (('%g / %s' % (ri, kf)) if ri else ('— / %s' % kf if kf else '—')),
                        ('leverantör' if bought else 'valsning') if rolled else (' '.join(x for x in (punch, die) if x) or '—'),
                        '%.0f' % length, '%.1f' % pos, force]
                for x, v in zip(xs, vals):
                    tx.text(x, y, v, fontsize=8.5)
                y -= 0.022
                if y < 0.30:
                    break
            y -= 0.02
            notes = ['* Läge = bocklinjens avstånd från utbredningens nederkant (mm).',
                     'Kraft: uppskattning enligt SSAB (P = c b t² Rm / (W 9800)); press %d t / %d mm, verktyg max %d mm.'
                     % (tool['press']['tonnage_t'], tool['press']['length_mm'],
                        tool['press'].get('die_length_mm', tool['press']['length_mm']))]
            if 'Hardox' in f.material:
                if any(b.get('kind') == 'rolled' for b in f.bend_data):
                    notes.append('Hardox: valsaxeln tvärs plåtens valsriktning (SSAB).')
                else:
                    notes.append('Hardox: bocklinjen tvärs valsriktningen (SSAB). Ri följer stansen.')
            notes += [l for l in f.label[1:]]
            for r in (f.report or {}).items():
                pass
            for n in notes:
                for line in _wrap(n, 70):
                    tx.text(0, y, line, fontsize=8)
                    y -= 0.02
            _title_block(fig, build, 'Bockunderlag  ' + f'{f.det} {f.title}', f'blad {i}/{len(flats)}')
            pdf.savefig(fig)
            plt.close(fig)


def _wrap(s, n):
    words, out, cur = s.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        out.append(cur)
    return out


# ------------------------------------------------------------------------------------------------ assembly drawing
def _compound(shapes):
    c = TopoDS_Compound()
    bld = BRep_Builder()
    bld.MakeCompound(c)
    for s in shapes:
        bld.Add(c, s)
    return c


def _edges2d(shape, defl=0.3):
    out = []
    if shape is None or shape.IsNull():
        return out
    ex = TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        try:
            c = BRepAdaptor_Curve(e)
            d = GCPnts_TangentialDeflection(c, math.radians(5), defl)
            pts = [d.Value(i) for i in range(1, d.NbPoints() + 1)]
            out.append(np.array([[p.X(), p.Y()] for p in pts]))
        except Exception:
            pass
        ex.Next()
    return out


def _view(shape, eye, xdir):
    eye = np.asarray(eye, float)
    eye /= np.linalg.norm(eye)
    xdir = np.asarray(xdir, float)
    xdir /= np.linalg.norm(xdir)
    a = HLRBRep_Algo()
    a.Add(shape)
    a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*eye), gp_Dir(*xdir))))
    a.Update()
    a.Hide()
    h = HLRBRep_HLRToShape(a)
    vis = _edges2d(h.VCompound()) + _edges2d(h.OutLineVCompound()) + _edges2d(h.Rg1LineVCompound())
    hid = _edges2d(h.HCompound())
    ydir = np.cross(eye, xdir)
    return vis, hid, (xdir, ydir)


def main_dims(family, spec, m):
    """The assembly sheet's main dimensions (Huvudmått): the width as ordered first, with how it is measured, then the
    widths of the family (filler 4; round 51's S60 tandskopor are 1200 / 900 clear between the sidoslit tips, which the
    sheet did not show)."""
    over = 'sidoskären' if m.get('sidoskar', 1.0) else 'sidorna'
    defs = dict(cutting='skärbredd (skärets längd)', clear_tips='fritt mellan sidoslitarnas spetsar',
                clear_lip='fritt mellan sidorna vid läppen', over_sidoskar_front='över %s vid svepets framkant' % over,
                clear_sidoslit_tips='fritt mellan sidoslitarnas spetsar')
    wd = spec.get('width_def')
    nominal = ['Nominell bredd %g mm: %s' % (round(float(spec['width']), 1), defs[wd])] if wd in defs else []
    if family == 'va':
        dims = nominal + ['Bredd över %s vid svepets framkant %.1f mm' % (over, m.get('over_sidoskar_front', 0))]
        if 'clear_sidoslit_tips' in m:
            dims.append('Fritt mellan sidoslitarnas spetsar %.1f mm' % m['clear_sidoslit_tips'])
        dims += ['Över %s nosar %.1f mm' % ('sidoskärens' if m.get('sidoskar', 1.0) else 'sidornas', m.get('over_sidoskar_nose', 0)),
                 'Invändigt vid svepets framkant %.1f mm, uppe fram %.1f mm' % (m.get('inner_front', 0), m.get('inner_top_front', 0)),
                 'Sidornas lutning %.2f° (golv %.3f°, tak %.3f°)' % (m.get('tilt_deg', 0), spec['taper']['floor_deg'],
                                                                  spec['taper']['roof_deg'])]
    else:
        dims = nominal + ['Skärbredd (skärets längd) %.1f mm' % m.get('W_cut', 0),
                          'Fritt mellan sidoslitarnas spetsar %.1f mm' % m.get('clear_tips', 0),
                          'Fritt mellan sidorna vid läppen %.1f mm' % m.get('clear_lip', 0)]
    return dims


def assembly_drawing(build, fn):
    parts = {n: p.solid for n, p in build.parts.items() if not p.placeholder}
    comp = _compound(list(parts.values()))
    lo, hi = bbox(comp)
    size = hi - lo
    views = [('Framifrån', (0, -1, 0), (1, 0, 0)), ('Från sidan (höger)', (1, 0, 0), (0, 1, 0)),
             ('Ovanifrån', (0, 0, 1), (1, 0, 0)), ('Iso', (-1.0, -1.3, 0.9), None)]
    slots = [[0.03, 0.52, 0.36, 0.42], [0.40, 0.52, 0.30, 0.42], [0.03, 0.10, 0.36, 0.40], [0.40, 0.10, 0.30, 0.40]]
    groups = {}
    for n in parts:
        groups.setdefault(n[:2], []).append(n)
    with PdfPages(fn) as pdf:
        fig = plt.figure(figsize=A3)
        for (name, eye, xd), rect in zip(views, slots):
            if xd is None:
                e = np.asarray(eye, float) / np.linalg.norm(eye)
                xd = np.cross((0, 0, 1), e)
            vis, hid, (xv, yv) = _view(comp, eye, xd)
            ax = fig.add_axes(rect)
            ax.set_aspect('equal')
            ax.axis('off')
            # one collection per line style: the same drawing as one plot call per edge, about 10 times faster
            if hid:
                ax.add_collection(LineCollection([P[:, :2] for P in hid], colors='0.6', linewidths=0.35, linestyles=[(0, (3, 2))]))
            if vis:
                ax.add_collection(LineCollection([P[:, :2] for P in vis], colors='k', linewidths=0.6))
            ax.autoscale_view()
            allp = np.vstack(vis) if vis else np.zeros((1, 2))
            cx, cy = allp.mean(0)
            span = allp.max(0) - allp.min(0)
            ax.set_title(name, fontsize=10, loc='left')
            if name != 'Iso':
                for det, names in sorted(groups.items()):
                    c3 = centroid(parts[names[0]])
                    p2 = np.array([c3 @ xv, c3 @ yv])
                    d = p2 - [cx, cy]
                    d = d / (np.linalg.norm(d) + 1e-9)
                    q = p2 + d * 0.12 * max(span)
                    ax.annotate('', xy=p2, xytext=q, arrowprops=dict(arrowstyle='-', lw=0.4))
                    ax.add_patch(Circle(q, 0.022 * max(span), fill=True, fc='white', ec='k', lw=0.6, zorder=5))
                    ax.text(*q, det, fontsize=7, ha='center', va='center', zorder=6)
            mn, mx = allp.min(0), allp.max(0)
            pad = 0.18 * max(span)
            ax.set_xlim(mn[0] - pad, mx[0] + pad)
            ax.set_ylim(mn[1] - pad, mx[1] + pad)
        dims = main_dims(build.family, build.spec, build.meta)
        dims.append('Största mått B x D x H %.0f x %.0f x %.0f mm' % (size[0], size[1], size[2]))
        cap = getattr(build, 'report', {}).get('capacity') if hasattr(build, 'report') else None
        tx = fig.add_axes([0.72, 0.10, 0.27, 0.84])
        tx.axis('off')
        y = 0.99
        tx.text(0, y, 'Huvudmått', fontsize=11, weight='bold')
        y -= 0.03
        for d in dims:
            tx.text(0, y, d, fontsize=8.5)
            y -= 0.022
        if cap:
            tx.text(0, y, 'Volym ISO 7451: struken %.0f l, rågad (1:1) %.0f l' % (cap['struck_l'], cap['heaped_l']), fontsize=8.5)
            y -= 0.022
            if cap.get('heaped_2to1_l') is not None:           # filler 4: the basis SRF and the drafts quote
                tx.text(0, y, 'Rågad 2:1 (CECE, som leverantörerna anger) %.0f l' % cap['heaped_2to1_l'], fontsize=8.5)
                y -= 0.022
        y -= 0.02
        tx.text(0, y, 'Stycklista', fontsize=11, weight='bold')
        y -= 0.03
        cols = [0, 0.08, 0.50, 0.58, 0.80, 0.90]
        for x, h in zip(cols, ['Det', 'Benämning', 'St', 'Material', 't', 'kg/st']):
            tx.text(x, y, h, fontsize=8, weight='bold')
        y -= 0.02
        for det, ben, q_, mat, t_, ext_, vol, anm in stycklista_rows(build):
            for x, v in zip(cols, [det, ben[:34], str(q_), mat, '%g' % t_, '%.1f' % (vol * DENSITY)]):
                tx.text(x, y, v, fontsize=7.5)
            y -= 0.018
        total = sum(p['mass_kg'] for p in []) if False else sum(r[2] * r[6] * DENSITY for r in stycklista_rows(build))
        tx.text(0, y - 0.005, 'Summa (stycklista) %.1f kg' % total, fontsize=8, weight='bold')
        _title_block(fig, build, 'Sammanställning', 'blad 1/2')
        pdf.savefig(fig)
        plt.close(fig)
        # ---- sheet 2: weld schedule
        fig = plt.figure(figsize=A3)
        tx = fig.add_axes([0.04, 0.12, 0.92, 0.82])
        tx.axis('off')
        y = 0.98
        tx.text(0, y, 'Svetsförteckning (ISO 2553)', fontsize=13, weight='bold')
        y -= 0.04
        from .welds import weld_rows, NOTES, mode
        rows = weld_rows(build)
        md = mode(build)
        if any(r['status'] != 'bekräftad' for r in rows):
            for line in _wrap(NOTES.get(md, ''), 150):
                tx.text(0, y, line, fontsize=9, color='#c0392b' if md == 'strict' else '0.25')
                y -= 0.022
            y -= 0.012
        from .welds import PREHEAT_NOTE
        if any(r.get('preheat', '—') != '—' for r in rows):
            for line in _wrap(PREHEAT_NOTE, 150):
                tx.text(0, y, line, fontsize=9, color='0.25')
                y -= 0.022
            y -= 0.012
        cols = [0, 0.03, 0.19, 0.55, 0.68, 0.77, 0.85, 0.94]
        for x, h in zip(cols, ['Nr', 'Fog', 'Typ / förberedelse (regel)', 'Mått', 'Sidor', 'Utförande', 'Förvärmning', 'Status']):
            tx.text(x, y, h, fontsize=9, weight='bold')
        y -= 0.028
        for k, r in enumerate(rows, 1):
            lines = _wrap(r['type'], 70)
            vals = [str(k), r['joint'], lines[0], r['size'], r['sides'], r['run'], r.get('preheat', '—'), r['status']]
            for x, v in zip(cols, vals):
                tx.text(x, y, str(v), fontsize=8.3, color='#c0392b' if (v == 'UTKAST') else 'k')
            for extra in lines[1:]:
                y -= 0.02
                tx.text(cols[2], y, extra, fontsize=8.3)
            y -= 0.026
        _title_block(fig, build, 'Svetsförteckning', 'blad 2/2')
        pdf.savefig(fig)
        plt.close(fig)
