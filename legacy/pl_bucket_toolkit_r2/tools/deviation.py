"""Flat-vs-template deviation: rigid 2D best fit (ICP, mirror allowed) of a generated flat DXF (layer CUT) onto a template
outline, then outline distances. Usage as a module: compare(gen_dxf, template_points, label) -> dict."""
import math, numpy as np, ezdxf
from ezdxf import path as ezpath
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, LineString


def dxf_outline(fn, layer='CUT'):
    doc = ezdxf.readfile(fn); best = None
    for e in doc.modelspace():
        if e.dxf.layer != layer or e.dxftype() not in ('LWPOLYLINE', 'POLYLINE'): continue
        pts = np.array([(v.x, v.y) for v in ezpath.make_path(e).flattening(0.05)])
        a = Polygon(pts).area
        if best is None or a > best[0]: best = (a, pts)
    return best[1]


def resample(P, step=2.0):
    P = np.asarray(P, float)
    if np.linalg.norm(P[0] - P[-1]) > 1e-6: P = np.vstack([P, P[:1]])
    ls = LineString(P); n = max(50, int(ls.length / step))
    return np.array([ls.interpolate(i / n, normalized=True).coords[0] for i in range(n)])


def icp(src, dst, R0, t0, it=80):
    tree = cKDTree(dst); R, t = R0, t0
    for _ in range(it):
        S = src @ R.T + t; d, j = tree.query(S); D = dst[j]
        ms, md = S.mean(0), D.mean(0); H = (S - ms).T @ (D - md); U, _, Vt = np.linalg.svd(H)
        Ri = Vt.T @ U.T
        if np.linalg.det(Ri) < 0: Vt[1] *= -1; Ri = Vt.T @ U.T
        R = Ri @ R; t = Ri @ (t - ms) + md
    S = src @ R.T + t; d, _ = tree.query(S)
    return R, t, d


def compare(gen, tpl, allow_mirror=True):
    G = resample(gen); T = resample(tpl)
    best = None
    for mir in ([1, -1] if allow_mirror else [1]):
        Gm = G * [mir, 1]
        for ang in np.radians(np.arange(0, 360, 15)):
            R0 = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
            t0 = T.mean(0) - (Gm @ R0.T).mean(0)
            R, t, d = icp(Gm, T, R0, t0)
            dd = cKDTree(Gm @ R.T + t).query(T)[0]
            score = max(d.mean(), dd.mean())
            if best is None or score < best[0]: best = (score, mir, R, t, d, dd)
    _, mir, R, t, d, dd = best
    Ga = (G * [mir, 1]) @ R.T + t
    return dict(mean=float((d.mean() + dd.mean()) / 2), p95=float(np.percentile(np.r_[d, dd], 95)), max=float(max(d.max(), dd.max())),
                area_gen=Polygon(gen).area, area_tpl=Polygon(tpl).area, aligned=Ga, tpl=T, d_gen=d, mirror=mir)
