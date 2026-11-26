"""Export deliverables for the current PL_WCUT: assembly STEP, per-part flat DXFs (+ welded half-moon alternative),
Fusion package (JSON + bent-part STEPs), stycklista CSV, report JSON. Usage: plb_export.py <out_dir> <TAG>"""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))

import sys, os, json, math, csv, numpy as np
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from plb_bent import *                      # build4 geometry + bent side flat + as-fabricated bent side
from plb_flats import sweep_flat, sweep_halfwidth, simplify, planar_outline, L_SW
from cad import volume, centroid
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
import ezdxf
from shapely.geometry import Polygon
OUT = sys.argv[1]; TAG = sys.argv[2]; VER = _os.environ.get('PLB_REV', 'r1')
os.makedirs(OUT + '/flats/alternativ_svetsad_halvmane', exist_ok=True); os.makedirs(OUT + '/fusion', exist_ok=True)
TR = str.maketrans({'å': 'a', 'ä': 'a', 'ö': 'o', 'Å': 'A', 'Ä': 'A', 'Ö': 'O', ' ': '_', '+': '-'})
COL = {'01': '#8c9199', '02': '#c9a227', '03': '#4a78b5', '04': '#d9534f', '05': '#e8912d', '06': '#2e8b57', '07': '#4a4a4a',
       '08': '#b22222', '09': '#7d4fb5', '10': '#3fa7a0'}


def write_dxf(fname, loops, bends=(), circles=(), label=()):
    allp = np.vstack([np.asarray(l) for l in loops] + ([np.array([[c_[0] - c_[2], c_[1] - c_[2]], [c_[0] + c_[2], c_[1] + c_[2]]]) for c_ in circles] if circles else []))
    off = allp.min(0)
    doc = ezdxf.new('R2010', setup=True); doc.units = ezdxf.units.MM; doc.header['$INSUNITS'] = 4
    doc.layers.add('CUT', color=7); doc.layers.add('BEND', color=1, linetype='DASHED'); doc.layers.add('TEXT', color=3)
    msp = doc.modelspace()
    for l in loops:
        q = np.asarray(l) - off
        if np.linalg.norm(q[0] - q[-1]) < 1e-6: q = q[:-1]
        msp.add_lwpolyline([tuple(map(float, v)) for v in q], close=True, dxfattribs={'layer': 'CUT'})
    for c_ in circles: msp.add_circle((float(c_[0] - off[0]), float(c_[1] - off[1])), float(c_[2]), dxfattribs={'layer': 'CUT'})
    for (a_, b_, note) in bends:
        msp.add_line(tuple(map(float, np.asarray(a_) - off)), tuple(map(float, np.asarray(b_) - off)), dxfattribs={'layer': 'BEND'})
        if note:
            m_ = (np.asarray(a_) + np.asarray(b_)) / 2 - off
            msp.add_text(note, height=12, dxfattribs={'layer': 'BEND'}).set_placement((float(m_[0]), float(m_[1]) + 6))
    y = -30.0
    for s in label:
        msp.add_text(s, height=18, dxfattribs={'layer': 'TEXT'}).set_placement((0.0, y)); y -= 26
    doc.saveas(fname)
    ext = allp.max(0) - off
    return [round(float(ext[0]), 1), round(float(ext[1]), 1)]


def loops2d(o, ex, ey, loops):
    polys, circles = [], []
    for segs in loops:
        if len(segs) == 1 and segs[0][0] and np.linalg.norm(segs[0][1][0] - segs[0][1][-1]) < 1e-6:
            pts = np.array([[(q - o) @ ex, (q - o) @ ey] for q in segs[0][1]]); c_ = pts.mean(0); circles.append((c_[0], c_[1], segs[0][2])); continue
        pts = []
        for _, sp, _r in segs:
            for q in sp:
                v = np.array([(q - o) @ ex, (q - o) @ ey])
                if not pts or np.linalg.norm(v - pts[-1]) > 1e-6: pts.append(v)
        polys.append(np.array(pts))
    polys.sort(key=lambda P_: -Polygon(P_).area)
    return polys, circles


def inside(shape, pt):
    c_ = BRepClass3d_SolidClassifier(shape, gp_Pnt(*map(float, pt)), 1e-4); return c_.State() in (TopAbs_IN, TopAbs_ON)


def x_right(shape, Y, Z, hi=1300.0):
    if not inside(shape, (0.0, Y, Z)): return None
    lo_, hi_ = 0.0, hi
    for _ in range(36):
        m_ = (lo_ + hi_) / 2
        if inside(shape, (m_, Y, Z)): lo_ = m_
        else: hi_ = m_
    return lo_


fname = lambda nm, q_, sub='': f'{OUT}/flats/{sub}{TAG}_{nm.translate(TR)}_t{MAT[nm[:2]][1]}_{MAT[nm[:2]][0].replace(" ", "").replace(".", "")}_x{q_}.dxf'
REPORT = {}; ROWS = []
# ---------------- 01 Svep (analytic, mid-surface, K 0.5) — unchanged from v2
fl = sweep_flat(800); right = fl[fl[:, 0] > 0]
right = simplify(right[np.argsort(right[:, 1])], 0.05)
poly = np.vstack([right, (right * [-1, 1])[::-1]])
bends = []
for k, s_ in enumerate(SWEEP_BEND_S):
    hw = sweep_halfwidth(s_); bends.append(((-hw, s_), (hw, s_), SWEEP_BEND_NOTE if k == 0 else ''))
ext = write_dxf(fname('01 Svep', 1), [poly], bends, label=[f'{TAG} 01 Svep  t={MAT["01"][1]}  {MAT["01"][0]}  1 st'] + SWEEP_LABEL)
REPORT['01 Svep'] = dict(flat=ext, lip=round(2 * sweep_halfwidth(0), 1), top=round(2 * sweep_halfwidth(L_SW), 1), length=round(L_SW, 1))
ROWS.append(['01', 'Svep', 1, MAT['01'][0], MAT['01'][1], ext, volume(svep), SWEEP_ROW_NOTE])

# ---------------- 02 Tak (sampled, Ri 16 / K 0.33, 90°) — unchanged
OSSB90 = RI + T_TAK; BA90 = math.pi / 2 * (RI + KF * T_TAK); y_b0 = L_MAIN - OSSB90
def roof_mid(u): return RB_top + u * d - (T_TAK / 2) * nu
def fl_mid(v): return P0 - v * nu + (T_TAK / 2) * ub
pts = []
for u in np.linspace(0.3, y_b0, 260):                                   # roof, planar part
    q = roof_mid(u); xr = x_right(tak, *q)
    if xr is not None: pts.append((xr, u))
rn90 = RI + KF * T_TAK                                                       # neutral fibre of the modelled bend (centre CR)
for k_ in range(1, 30):
    ph = math.radians(90.0 * k_ / 30); q = CR + rn90 * (math.cos(ph) * nu + math.sin(ph) * d); xr = x_right(tak, *q)
    if xr is not None: pts.append((xr, y_b0 + BA90 * k_ / 30))
for v in np.linspace(OSSB90, L_FL - 0.3, 120):                           # flange, planar part
    q = fl_mid(v); xr = x_right(tak, *q)
    if xr is not None: pts.append((xr, y_b0 + BA90 + (v - OSSB90)))
R_ = simplify(np.array(pts), 0.1); poly = np.vstack([R_, (R_ * [-1, 1])[::-1]])
yb = y_b0 + BA90 / 2; hwb = np.interp(yb, R_[:, 1], R_[:, 0])
ext = write_dxf(fname('02 Tak', 1), [poly], [((-hwb, yb), (hwb, yb), '90° ned (Ri 16)')],
                label=[f'{TAG} 02 Tak  t={MAT["02"][1]}  {MAT["02"][0]}  1 st', f'Fläns 90° ned i framkant (R10-stans, V160; Ri {RI:.0f} / K {KF}). Hak för sidoslit i framhörnen.'])
REPORT['02 Tak'] = dict(flat=ext, back=round(2 * R_[0, 0], 1), bend=round(2 * hwb, 1), flange_edge=round(2 * R_[-1, 0], 1))
ROWS.append(['02', 'Tak', 1, MAT['02'][0], MAT['02'][1], ext, volume(tak), 'Fläns 90° ned, hak för sidoslit'])

# ---------------- 05 Takförstärkning — unchanged (GA orientation: short leg on the flange)
s1 = math.cos(th1) * ub + math.sin(th1) * nu
roof_bot_pt = RB_top - T_TAK * nu
t_end = nu @ (roof_bot_pt - Q2) / (nu @ s2)
SB42 = (RI + T_TAKF / 2) * math.tan(math.radians(DET5_DEG / 2)); BA42 = math.radians(DET5_DEG) * (RI + KF * T_TAKF)
pts = []
for t in np.linspace(0, L1 - SB42, 110):                                 # short leg, planar part
    q = Q1 + t * s1; xr = x_right(takf, *q)
    if xr is not None: pts.append((xr, t))
sg5 = 1.0 if s1[0] * s2[1] - s1[1] * s2[0] > 0 else -1.0
a0 = -sg5 * np.array([-s1[1], s1[0]]); rn42 = RI + KF * T_TAKF                # radial direction at the first tangent; neutral radius
for k_ in range(1, 15):
    ph = sg5 * math.radians(DET5_DEG * k_ / 15); rd = np.array([math.cos(ph) * a0[0] - math.sin(ph) * a0[1], math.sin(ph) * a0[0] + math.cos(ph) * a0[1]])
    q = C5 + rn42 * rd; xr = x_right(takf, *q)
    if xr is not None: pts.append((xr, (L1 - SB42) + BA42 * k_ / 15))
for t in np.linspace(SB42, t_end, 210):                                  # long leg, planar part
    q = Q2 + t * s2; xr = x_right(takf, *q)
    if xr is not None: pts.append((xr, (L1 - SB42) + BA42 + (t - SB42)))
R_ = simplify(np.array(pts), 0.1); y0_ = R_[0, 1]; R_[:, 1] -= y0_
poly = np.vstack([R_, (R_ * [-1, 1])[::-1]]); yb = (L1 - SB42) + BA42 / 2 - y0_; hwb = np.interp(yb, R_[:, 1], R_[:, 0])
ext = write_dxf(fname('05 Takförstärkning', 1), [poly], [((-hwb, yb), (hwb, yb), f'{DET5_DEG:.0f}° ({180 - DET5_DEG:.0f}° inv.)')],
                label=[f'{TAG} 05 Takförstärkning  t={MAT["05"][1]}  {MAT["05"][0]}  1 st', DET5_LABEL,
                       f'Bock {DET5_DEG:.0f}° med R10-stans, V160 (Ri {RI:.0f} / K {KF}).'])
REPORT['05 Takförstärkning'] = dict(flat=ext, edge_at_flange=round(2 * R_[0, 0], 1), bend=round(2 * hwb, 1), edge_at_roof=round(2 * R_[-1, 0], 1),
                                     legs=[round(yb, 1), round(R_[-1, 1] - yb, 1)])
ROWS.append(['05', 'Takförstärkning', 1, MAT['05'][0], MAT['05'][1], ext, volume(takf), f'Bock {DET5_DEG:.0f}° ({180 - DET5_DEG:.0f}° inv.), ' + DET5_ROW_NOTE])

# ---------------- 03 Sida med bockad halvmåne (bent flat from bent3)
P3 = simplify(np.vstack([FLAT, FLAT[:1]]), 0.02)
a_ok, b_ok = formable(87.0)
ext = write_dxf(fname('03 Sida med bockad halvmåne', 2), [P3], [(bend_a, bend_b, f'{BENT["theta_deg"]:.1f}° (Ri {RI_B:.0f}, K {KF_B})')],
                label=[f'{TAG} 03 Sida med bockad halvmåne  t={MAT["03"][1]}  {MAT["03"][0]}  2 st (spegelvänd 1 av 2)',
                       f'Bock {BENT["theta_deg"]:.1f}° längs {BENT["bend_len"]:.0f} mm. Halvmånen står på svepet med 10 mm avsats.',
                       'Utbredning på yttersidan, BA %.1f mm (R25-stans, V160: Ri %.0f / K %.2f provisoriskt).' % (BA_B, RI_B, KF_B),
                       'Ritad sedd från insidan (höger sida): flänsen bockas mot betraktaren. Vänster sida = spegelvänd.' if n_s @ n_out < 0 else
                       'Ritad sedd från utsidan (höger sida): flänsen bockas bort från betraktaren. Vänster sida = spegelvänd.'] + SIDE_LABEL_EXTRA)
REPORT['03 Sida med bockad halvmåne'] = dict(flat=ext, bend_deg=round(BENT['theta_deg'], 2), bend_len=round(BENT['bend_len'], 1), BA=round(BA_B, 2),
                                            flange_max_from_bend=round(BENT['flange_max_from_bend'], 1),
                                            formable_len_V160=round(b_ok - a_ok, 1), flange_len=round(l_fb - l_fa, 1),
                                            short_ends=[round(a_ok - l_fa, 1), round(l_fb - b_ok, 1)])
ROWS.append(['03', 'Sida med bockad halvmåne', 2, MAT['03'][0], MAT['03'][1], ext, volume(sidab_fab), f'Spegelvänt par; bock {BENT["theta_deg"]:.1f}° längs {BENT["bend_len"]:.0f} mm'])

# ---------------- planar parts
def planar_part(shape, fn, label, pt=None, nrm=None):
    o, ex_, ey_, n_, loops = planar_outline(shape, pt, nrm)
    polys, circles = loops2d(o, ex_, ey_, loops)
    polys = [simplify(np.vstack([P_, P_[:1]]), 0.02) for P_ in polys]
    return write_dxf(fn, polys, circles=circles, label=label), polys, circles, (o, ex_, ey_, n_)
specs = PLATE_SPECS()
for nm, sh, q_, note, (pt_, nn_), anm in specs:
    mat, t_ = MAT[nm[:2]]
    ext, polys, circles, frame = planar_part(sh, fname(nm, q_), [f'{TAG} {nm}  t={t_}  {mat}  {q_} st  ({note})'], pt_, nn_)
    REPORT[nm] = dict(flat=ext); ROWS.append([nm[:2], nm[3:], q_, mat, t_, ext, volume(sh), anm])
ROWS.append(['09', 'Keps (bockad, enl. din STEP)', 1, MAT['09'][0], MAT['09'][1], None, volume(keps), KEPS_NOTE])

# ---------------- alternative: welded half-moon under the same 10 mm rule (square-cut on the acute-side face)
alt = {}
ext, polys, _, _ = planar_part(sida_w, fname('03 Sida', 2, 'alternativ_svetsad_halvmane/'),
                               [f'{TAG} 03 Sida (ALT svetsad halvmåne)  t={MAT["03"][1]}  {MAT["03"][0]}  2 st', 'Kordakant står på halvmånens insida.'], Pout, n_out)
alt['03 Sida'] = ext
ext, polys, _, _ = planar_part(mone_w, fname('04 Halvmåne', 2, 'alternativ_svetsad_halvmane/'),
                               [f'{TAG} 04 Halvmåne (ALT)  t={MAT["04"][1]}  {MAT["04"][0]}  2 st', f'Står på svepet med {LEDGE:.0f} mm avsats; utsida mot avsatsen.'], M_out, FN)
alt['04 Halvmåne'] = ext; REPORT['alternativ_svetsad'] = alt

# ---------------- assembly STEP (final frame; bent sides as fabricated from the flat)
final3 = dict(final)
side_final = transform(sidab_fab, FINAL)
final3['03 Sida H'] = side_final; final3['03 Sida V'] = mirror_x(side_final)
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.Interface import Interface_Static
from OCP.TopLoc import TopLoc_Location
def write_step(fn, named):
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    asm = st.NewShape(); TDataStd_Name.Set_s(asm, TCollection_ExtendedString(os.path.basename(fn)[:-5]))
    for nm, sh in named.items():
        lab = st.AddShape(sh, False); TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm.translate(str.maketrans({'å': 'a', 'ä': 'a', 'ö': 'o'}))))
        h = COL[nm[:2]].lstrip('#'); r_, g_, b2 = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        ct.SetColor(lab, Quantity_Color(r_, g_, b2, Quantity_TypeOfColor.Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorGen)
        st.AddComponent(asm, lab, TopLoc_Location())
    st.UpdateAssemblies()
    Interface_Static.SetCVal_s("write.step.unit", "MM"); Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True); w.Transfer(doc, STEPControl_AsIs); w.Write(fn)
write_step(f'{OUT}/{TAG}_{VER}.step', final3)

# ---------------- Fusion package
pack = {'title': f'{TAG} {TITLE} ({VER})', 'units': 'mm', 'frame': 'X width, Y towards back, Z up; origin cutter front-bottom centre',
        'parameters': {k_: round(float(v_), 3) for k_, v_ in meta.items()}, 'parts': []}
plate_names = PLATE_NAMES
for f_ in os.listdir(OUT + '/fusion'):
    if f_.endswith('.step'): os.remove(OUT + '/fusion/' + f_)
for nm, sh in final3.items():
    k2 = nm[:2]; mat, t_ = MAT[k2]
    entry = {'name': nm, 'material': mat, 'thickness': t_, 'color': COL[k2]}
    if nm in plate_names or nm.startswith('10 '):
        o, ex_, ey_, n_, loops = planar_outline(sh)
        polys, circles = loops2d(o, ex_, ey_, loops)
        cen = centroid(sh); sgn = 1 if (cen - o) @ n_ > 0 else -1
        lps = [simplify(np.vstack([P_, P_[:1]]), 0.02) for P_ in polys]; cir = [list(c_) for c_ in circles]
        if sgn < 0:
            ey_ = -ey_; n_ = -n_; lps = [L * [1, -1] for L in lps]; cir = [[c_[0], -c_[1], c_[2]] for c_ in cir]
        entry.update(kind='plate', loops=[np.round(L, 3).tolist() for L in lps],
                     circles=[[round(c_[0], 3), round(c_[1], 3), round(c_[2], 3)] for c_ in cir],
                     origin=np.round(o, 4).tolist(), ex=np.round(ex_, 6).tolist(), ey=np.round(ey_, 6).tolist(), ez=np.round(n_, 6).tolist())
        entry['extrude'] = round(float(t_), 3)
        entry['_check_centroid'] = np.round(cen, 2).tolist(); entry['_check_volume'] = round(volume(sh), 1)
    else:
        fn = f'{TAG}_{nm.translate(TR)}.step'
        w = STEPControl_Writer(); Interface_Static.SetCVal_s("write.step.unit", "MM"); w.Transfer(sh, STEPControl_AsIs); w.Write(f'{OUT}/fusion/{fn}')
        entry.update(kind='step', file=fn)
        entry['_check_centroid'] = np.round(centroid(sh), 2).tolist(); entry['_check_volume'] = round(volume(sh), 1)
    entry['mass_kg'] = round(volume(sh) * 7.85e-6, 1)
    pack['parts'].append(entry)
json.dump(pack, open(f'{OUT}/fusion/{TAG}_parts.json', 'w'), indent=1, ensure_ascii=False)

# ---------------- stycklista
with open(f'{OUT}/flats/{TAG}_{VER}_stycklista.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh, delimiter=';')
    w.writerow(['Det', 'Benämning', 'Antal', 'Material', 't [mm]', 'Utbredning B x H [mm]', 'Vikt/st [kg]', 'Anm.'])
    for det, ben, q_, mat, t_, ext_, vol, anm in sorted(ROWS, key=lambda r: (r[0], r[1])):
        w.writerow([det, ben, q_, mat, t_, ('%.1f x %.1f' % tuple(ext_)) if ext_ else '—', '%.1f' % (vol * 7.85e-6), anm])
REPORT['meta'] = {k_: round(float(v_), 2) for k_, v_ in meta.items()}
REPORT['mass_total'] = round(sum(e['mass_kg'] for e in pack['parts']), 1)
json.dump(REPORT, open(f'{OUT}/{TAG}_report.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(REPORT, indent=1, ensure_ascii=False))
