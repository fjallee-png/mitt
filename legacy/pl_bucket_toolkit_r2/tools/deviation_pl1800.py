"""PL1800 deviation report: build at the template set's own width (DX = 0), export the flats to a temp folder and compare
them with the templates (data/pl1800/templates.json). Usage: python3 tools/deviation_pl1800.py <out.json> [overlay.png]"""
import os, sys, json, subprocess, tempfile
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from deviation import compare, dxf_outline
from shapely.geometry import Polygon, LineString
OUT = sys.argv[1]
T = json.load(open(os.path.join(ROOT, 'data', 'pl1800', 'templates.json')))
tmp = tempfile.mkdtemp(prefix='pl1800_tpl_')
env = dict(os.environ, PLB_MODEL='PL1800', PLB_DATA=os.path.join(ROOT, 'data'), PLB_REV='tpl')
for k_ in ('PL_WCUT', 'PL_CLEAR_TIPS'): env.pop(k_, None)
subprocess.run([sys.executable, os.path.join(ROOT, 'lib', 'plb_export.py'), tmp, 'TPL'], env=env, check=True, stdout=subprocess.DEVNULL)
rep = json.load(open(os.path.join(tmp, 'TPL_report.json')))
F = os.path.join(tmp, 'flats')
R = dict(note='Built at the template set\'s own width (clear between the sidoslit tips %.1f, cutter %.1f); mm.'
         % (rep['meta']['clear_tips'], rep['meta']['W_cut']))
def outline_dev(lab, fn, tpl):
    r = compare(dxf_outline(fn), np.asarray(tpl))
    R[lab] = dict(mean=round(r['mean'], 2), p95=round(r['p95'], 2), max=round(r['max'], 2), area_rel=round(r['area_gen'] / r['area_tpl'] - 1, 4))
    return r
res = [outline_dev('03 Sida (svetsad variant) vs s70 ny sida', os.path.join(F, 'alternativ_svetsad_halvmane', 'TPL_03_Sida_t10_Hardox450_x2.dxf'), T['sida_outline']),
       outline_dev('04 Halvmåne (svetsad variant) vs nerskalad 6% halvmona', os.path.join(F, 'alternativ_svetsad_halvmane', 'TPL_04_Halvmane_t10_Hardox450_x2.dxf'), T['halvmona']),
       outline_dev('08 S70 öra vs P1800 30mm S70 Grindar', os.path.join(F, 'TPL_08_S70_ora_t30_S355J2+N_x2.dxf'), T['s70_ear']['outline'])]
# sweep: half-width by station (lip-centred), zones of the template edge
G = dxf_outline(os.path.join(F, 'TPL_01_Svep_t10_Hardox450_x1.dxf')); G = G - [(G[:, 0].min() + G[:, 0].max()) / 2, G[:, 1].min()]
pg = Polygon(G); st = np.array(T['svep_stations']); hw_t = (np.array(T['svep_xr']) - np.array(T['svep_xl'])) / 2
def hw(t):
    g = pg.intersection(LineString([(-3000, t), (3000, t)]))
    if g.is_empty: return np.nan
    xs = [c[0] for c in (g.coords if g.geom_type == 'LineString' else [p for gg in g.geoms for p in gg.coords])]
    return (max(xs) - min(xs)) / 2
L = G[:, 1].max()
for lab, (a, b_) in {'01 Svep halvbredd, golv (0-489)': (0.5, 489), '01 Svep halvbredd, halvmånespår (489-1382)': (489, 1382),
                     '01 Svep halvbredd, toppen (1382-)': (1382, L - 0.5)}.items():
    m = (st >= a) & (st <= b_); d = np.array([hw(t) for t in st[m]]) - hw_t[m]
    R[lab] = dict(mean=round(float(np.nanmean(d)), 2), min=round(float(np.nanmin(d)), 2), max=round(float(np.nanmax(d)), 2))
R['01 Svep längd'] = dict(generated=round(float(L), 1), template=round(T['svep_length'], 1))
R['02 Tak bredd (bak / bocklinje / flänskant)'] = dict(generated=[rep['02 Tak']['back'], rep['02 Tak']['bend'], rep['02 Tak']['flange_edge']],
                                                       template=[round(T['tak']['back'], 1), round(T['tak']['bend'], 1), round(T['tak']['flange_edge'], 1)],
                                                       note='bend line and flange edge measured in the sidoslit notch')
R['05 Takförstärkning bredd (fläns / bock / tak)'] = dict(generated=[rep['05 Takförstärkning']['edge_at_flange'], rep['05 Takförstärkning']['bend'],
                                                                     rep['05 Takförstärkning']['edge_at_roof']],
                                                          template=[T['takf']['edge_hi'], round(T['takf']['bend'], 1), T['takf']['edge_lo']],
                                                          note='generated = between the side plates\' inner faces')
json.dump(R, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(R, indent=1, ensure_ascii=False))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(18, 5.5))
    for ax, r, lab in zip(axs, res, list(R.keys())[1:4]):
        ax.plot(*r['tpl'].T, 'k.', ms=1); sc = ax.scatter(*r['aligned'].T, c=r['d_gen'], s=2, cmap='jet', vmin=0, vmax=5)
        ax.set_title('%s\nmean %.1f / max %.1f mm' % (lab, r['mean'], r['max']), fontsize=9); ax.set_aspect('equal'); plt.colorbar(sc, ax=ax, shrink=0.6)
    fig.tight_layout(); fig.savefig(sys.argv[2], dpi=80)
