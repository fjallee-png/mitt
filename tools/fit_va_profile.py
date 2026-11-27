"""Fit the VA profile inputs (families/va/profile.py) to a stored VA template and report how closely they rebuild it.

    python tools/fit_va_profile.py [VA900_stor]

Lines by least squares, arcs by circle fits on point windows of the template outlines (VA900 stor: the shop's Part
Databas files of 2026-11-12). Prints the inputs as YAML-ready dicts and the largest outline deviation per part.
"""
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bucketgen.families.va.profile import make_template  # noqa: E402
from bucketgen.families.pl.profile import _hit, _dir  # noqa: E402


LIMIT = 1.0


def circ(P):
    P = np.asarray(P, float)
    A = np.c_[2 * P, np.ones(len(P))]
    x = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    c = x[:2]
    return c, math.sqrt(x[2] + c @ c)


def line(P):
    P = np.asarray(P, float)
    m = P.mean(0)
    u = np.linalg.svd(P - m)[2][0]
    return m, u


def sel(P, f):
    return np.array([p for p in P if f(p)])


def deg(u, up=True):
    a = math.degrees(math.atan2(u[1], u[0]))
    if up and u[1] < 0:
        a = math.degrees(math.atan2(-u[1], -u[0]))
    return a


def fit_stor(t):
    S, K, L = (np.array(t[k]) for k in ('side', 'sidoskar', 'sidoslit'))
    pr = t['profile']
    Ri = pr['Ri']
    C = np.array(pr['C'])
    Y_back = C[0] + Ri
    rb, rf = np.array(pr['roof_back']), np.array(pr['roof_front'])
    roof_deg = math.degrees(math.atan2(rf[1] - rb[1], rb[0] - rf[0]))
    z_back = rb[1] + (Y_back - rb[0]) * (rf[1] - rb[1]) / (rf[0] - rb[0])
    prof = dict(Ri=round(Ri, 4), floor_len=round(C[0], 4), floor_rise=round(C[1] - Ri, 4), back_len=round(z_back - C[1], 4),
                roof_deg=round(roof_deg, 4))
    # side front
    ct, rt = circ(sel(S, lambda p: p[0] < 24 and -0.5 < p[1] < 34 and not (p[0] > 5 and p[1] < 1)))
    rv = -ct                                                           # centre -> tip (0, 0)
    d0 = np.array([rv[1], -rv[0]])                                     # clockwise tangent
    m1, u1 = line(sel(S, lambda p: 23 < p[0] < 699 and 0.3 < p[1] < 262 and p[1] > 0.3381 * p[0] + 20))
    c2, r2 = circ(sel(S, lambda p: 698 < p[0] < 894 and 261 < p[1] < 619))
    m3, u3 = line(np.array([[892.47, 618.57], rf]))
    K1 = _hit(np.zeros(2), d0, m1, u1)
    K2 = _hit(m1, u1, m3, u3)
    front = dict(segs=[dict(deg=round(deg(d0), 4), len=round(float(np.linalg.norm(K1)), 4),
                            r=dict(ends='lf', r=round(rt, 4), c=[round(float(ct[0] - K1[0]), 4), round(float(ct[1] - K1[1]), 4)])),
                       dict(deg=round(deg(u1), 4), len=round(float(np.linalg.norm(K2 - K1)), 4),
                            r=dict(ends='ll', r=round(r2, 4), c=[round(float(c2[0] - K2[0]), 4), round(float(c2[1] - K2[1]), 4)])),
                       dict(deg=round(deg(u3), 4))])
    # sidoskär
    nose = sel(K, lambda p: p[0] < -345 and p[1] > 1.3)
    y_n = float(np.median(nose[nose[:, 1] < 13][:, 0]))
    z_b = float(nose[:, 1].min())
    mf, uf = line(sel(K, lambda p: -346 < p[0] < 630 and p[1] < 380 and p[1] > 0.3577 * p[0] + 130))
    Kn = _hit(np.array([y_n, z_b]), np.array([0.0, 1.0]), mf, uf)
    cn, rn = circ(nose[nose[:, 1] > 13.5])
    cfa, rfa = circ(sel(K, lambda p: 629 < p[0] < 756 and 379 < p[1] < 610))
    m103, u103 = line(np.array([[755.70, 609.18], [671.87, 948.51]]))
    Kf = _hit(mf, uf, m103, u103)
    m66, u66 = line(np.array([[672.91, 964.27], [738.17, 1112.84]]))
    mt, ut = line(np.array([[763.13, 1122.56], [879.97, 1071.16]]))
    d_fw = _dir(180.0 - roof_deg)
    n_up = np.array([-(-d_fw)[1], (-d_fw)[0]])
    n_up = n_up if n_up[1] > 0 else -n_up
    face_ahead = float((_hit(rf, d_fw, m66, u66) - rf) @ d_fw)
    top_above = float((mt - rf) @ n_up)
    _, ra = circ(sel(K, lambda p: 671 < p[0] < 673.5 and 948 < p[1] < 965))
    _, rb_ = circ(sel(K, lambda p: 738 < p[0] < 763.2 and 1112 < p[1]))
    _, rc = circ(sel(K, lambda p: 879.9 < p[0] < 890.6 and 1053 < p[1] < 1072))
    sk = dict(nose_len=round(-y_n, 4), bottom_z=round(z_b, 4), nose_h=round(Kn[1] - z_b, 4), nose_r=round(rn, 4),
              segs=[dict(deg=round(deg(uf), 4), len=round(float(np.linalg.norm(Kf - Kn)), 4),
                         r=dict(ends='ll', r=round(rfa, 3), c=[round(float(cfa[0] - Kf[0]), 3), round(float(cfa[1] - Kf[1]), 3)])),
                    dict(deg=round(deg(u103), 4), r=round(ra, 3))],
              face_ahead=round(face_ahead, 4), face_r=round(rb_, 3), top_above=round(top_above, 4), top_r=round(rc, 3))
    # sidoslit
    fy = float(np.median(sel(L, lambda p: p[0] < 183 and p[1] < -8)[:, 0]))
    mtg, utg = line(sel(L, lambda p: 193 < p[0] < 580 and p[1] > 12 and p[1] > 0.342 * p[0] - 60))
    Fk = _hit(np.array([fy, 0.0]), np.array([0.0, 1.0]), mtg, utg)
    _, rfr = circ(sel(L, lambda p: 182 < p[0] < 194 and -8 < p[1] < 13))
    _, rtt = circ(sel(L, lambda p: 579 < p[0] < 620 and p[1] > 140))
    ci, rin = circ(sel(L, lambda p: 619 < p[0] < 1425 and np.linalg.norm(p - C) < 560 and p[1] < 557))
    ce, rend = circ(sel(L, lambda p: p[0] > 1424 and p[1] > 552))
    sl = dict(proud=round(t['sidoslit_proud'], 3), front_y=round(fy, 4), front_z=round(Fk[1], 4), front_r=round(rfr, 3),
              tongue_deg=round(deg(utg), 4), top_r=round(rtt, 3), inner_r=round(rin, 3),
              inner_c=[round(float(ci[0] - C[0]), 3), round(float(ci[1] - C[1]), 3)], end_r=round(rend, 3),
              end_deg=round(math.degrees(math.atan2(ce[1] - C[1], ce[0] - C[0])), 4))
    return dict(profile=prof, front=front, sidoskar=sk, sidoslit=sl)


def compare(t, t2):
    from shapely.geometry import Polygon
    out = {}
    for k in ('side', 'sidoskar', 'sidoslit'):
        # morphological opening: drafting jogs narrower than 3 mm in the shop files (sidoskär at the tip and at the
        # roof corner) are not geometry
        A, B = (Polygon(t_[k]).buffer(0).buffer(-1.5, join_style=2).buffer(1.5, join_style=2) for t_ in (t, t2))
        out[k] = dict(hausdorff=round(A.hausdorff_distance(B), 3), area_diff_pct=round(100 * (B.area - A.area) / A.area, 3),
                      sym_diff_mm2=round(A.symmetric_difference(B).area, 1))
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'VA900_stor'
    with open(os.path.join(ROOT, 'bucketgen', 'families', 'va', 'data', name + '.json'), encoding='utf-8') as fh:
        t = json.load(fh)
    inp = fit_stor(t)
    for k, v in inp.items():
        print('%s: %s' % (k, json.dumps(v)))
    spec = dict(inp, thickness=dict(svep=t['profile']['svep_t'], sida=t['profile']['side_t']))
    t2 = make_template(spec, base=t)
    res = compare(t, t2)
    for k, v in res.items():
        print('%-9s %s' % (k, v))
    worst = max(v['hausdorff'] for v in res.values())
    # 1.0 mm: the shop's sidoskär front arc is not a true circle (best circle 0.42 mm off), the rest is within 0.6
    print('VA_PROFILE_FIT: %s (largest deviation %.3f mm, limit %.1f)' % ('OK' if worst < LIMIT else 'FAIL', worst, LIMIT))
    return 0 if worst < LIMIT else 1


if __name__ == '__main__':
    sys.exit(main())
