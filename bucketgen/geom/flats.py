"""Flat-pattern helpers shared by all families (ported from toolkit r2: plb_flats.py, plb_export.py, plb_bent.py)."""
import math
import numpy as np
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE, TopAbs_REVERSED, TopAbs_IN, TopAbs_ON
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Line, GeomAbs_Circle
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from shapely.geometry import Polygon

ARC_STEP_DEG = 3.0          # arcs are written as polylines with this angular step (shop convention)


def simplify(P, tol=0.05):
    """Douglas-Peucker on an open polyline."""
    P = np.asarray(P)
    if len(P) < 3:
        return P
    a, b_ = P[0], P[-1]
    ab = b_ - a
    L = np.linalg.norm(ab)
    d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / L if L > 0 else np.linalg.norm(P - a, axis=1)
    i = int(np.argmax(d))
    if d[i] > tol:
        return np.vstack([simplify(P[:i + 1], tol)[:-1], simplify(P[i:], tol)])
    return np.array([a, b_])


def planar_face(shape, pt, nrm, tol=0.1):
    """The largest planar face of `shape` on the plane through pt with normal +-nrm."""
    best = None
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Plane:
            pl = s.Plane()
            dd = pl.Axis().Direction()
            n_ = np.array([dd.X(), dd.Y(), dd.Z()])
            o = pl.Location()
            o = np.array([o.X(), o.Y(), o.Z()])
            if abs(abs(n_ @ nrm) - 1) < 1e-4 and abs((o - pt) @ nrm) < tol:
                g = GProp_GProps()
                BRepGProp.SurfaceProperties_s(f, g)
                if best is None or g.Mass() > best[0]:
                    best = (g.Mass(), f)
        ex.Next()
    return None if best is None else best[1]


def square_edged(shape, pt_a, pt_b, nrm, reach=2000.0):
    """The largest square-edged plate inside a plate whose edges are bevelled (cut along another direction): the faces
    on the planes through pt_a and pt_b (normal nrm) are swept along the normal and intersected - every edge of the
    result is perpendicular to the plate and lies inside both faces' outlines."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.gp import gp_Vec, gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from .cad import common
    n = np.asarray(nrm, float) / np.linalg.norm(nrm)
    out = None
    for pt in (pt_a, pt_b):
        f = planar_face(shape, np.asarray(pt, float), n)
        if f is None:
            return shape
        tr = gp_Trsf()
        tr.SetTranslation(gp_Vec(*(-reach * n)))
        f0 = BRepBuilderAPI_Transform(f, tr, True).Shape()
        pr = BRepPrimAPI_MakePrism(f0, gp_Vec(*(2 * reach * n))).Shape()
        out = pr if out is None else common(out, pr)
    return common(out, shape) if out is not None else shape


def plane_face_area(shape, pt=None, nrm=None, tol=0.1):
    """Area of the planar face planar_outline() reads (the largest, optionally the one on a given plane)."""
    return _plane_face(shape, pt, nrm, tol)[0]


def _plane_face(shape, pt, nrm, tol):
    best = None
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Plane:
            pl = s.Plane()
            dd = pl.Axis().Direction()
            n_ = np.array([dd.X(), dd.Y(), dd.Z()])
            o = pl.Location()
            o = np.array([o.X(), o.Y(), o.Z()])
            ok = True
            if nrm is not None:
                ok = abs(abs(n_ @ nrm) - 1) < 1e-4 and abs((o - pt) @ nrm) < tol
            if ok:
                g = GProp_GProps()
                BRepGProp.SurfaceProperties_s(f, g)
                if best is None or g.Mass() > best[0]:
                    best = (g.Mass(), f, n_, o)
        ex.Next()
    return best


def planar_outline(shape, pt=None, nrm=None, tol=0.1):
    """Outline loops of the largest planar face (optionally the one on a given plane).

    Returns (origin, ex, ey, n, loops) where loops = [[(is_arc, pts3d, radius), ...], ...]."""
    _, f, n_, o = _plane_face(shape, pt, nrm, tol)
    a = np.array([1.0, 0, 0]) if abs(n_[0]) < 0.9 else np.array([0, 0, 1.0])
    exv = np.cross(n_, a)
    exv /= np.linalg.norm(exv)
    eyv = np.cross(n_, exv)
    loops = []
    wx = TopExp_Explorer(f, TopAbs_WIRE)
    while wx.More():
        w = TopoDS.Wire(wx.Current())
        segs = []
        we = BRepTools_WireExplorer(w, f)
        while we.More():
            e = we.Current()
            cv = BRepAdaptor_Curve(e)
            t0, t1 = cv.FirstParameter(), cv.LastParameter()
            rev = we.Orientation() == TopAbs_REVERSED
            typ = cv.GetType()
            if typ == GeomAbs_Line:
                ts = [t0, t1]
            elif typ == GeomAbs_Circle:
                ts = list(np.linspace(t0, t1, max(3, int(abs(t1 - t0) / math.radians(ARC_STEP_DEG)) + 1)))
            else:
                ts = list(np.linspace(t0, t1, 60))
            pts = [cv.Value(t) for t in ts]
            pts = [np.array([q.X(), q.Y(), q.Z()]) for q in pts]
            if rev:
                pts = pts[::-1]
            segs.append((typ == GeomAbs_Circle, pts, (cv.Circle().Radius() if typ == GeomAbs_Circle else None)))
            we.Next()
        loops.append(segs)
        wx.Next()
    return o, exv, eyv, n_, loops


def circle_centre(pts):
    """Centre of points on a circle: least-squares (Kasa) fit, exact for points on the circle however they are spaced.
    (The mean of the sample points is not: a closed sampling repeats its seam point and pulls the mean r/(N+1) towards
    it, 0.29 mm on a 3-degree sampled S70 pin hole; r2 and BucketGen before 2026-11-27 wrote holes that way.)"""
    P = np.asarray(pts, float)
    if len(P) > 1 and np.linalg.norm(P[0] - P[-1]) < 1e-6:
        P = P[:-1]
    m = P.mean(0)
    Q = P - m
    sol, *_ = np.linalg.lstsq(np.c_[2 * Q, np.ones(len(Q))], (Q ** 2).sum(1), rcond=None)
    return m + sol[:2]


def loops2d(o, ex, ey, loops):
    """3D loops on a plane -> 2D polygons (largest first) and full circles (cx, cy, r)."""
    polys, circles = [], []
    for segs in loops:
        if len(segs) == 1 and segs[0][0] and np.linalg.norm(segs[0][1][0] - segs[0][1][-1]) < 1e-6:
            pts = np.array([[(q - o) @ ex, (q - o) @ ey] for q in segs[0][1]])
            c_ = circle_centre(pts)
            circles.append((c_[0], c_[1], segs[0][2]))
            continue
        pts = []
        for _, sp, _r in segs:
            for q in sp:
                v = np.array([(q - o) @ ex, (q - o) @ ey])
                if not pts or np.linalg.norm(v - pts[-1]) > 1e-6:
                    pts.append(v)
        polys.append(np.array(pts))
    polys.sort(key=lambda P_: -Polygon(P_).area)
    return polys, circles


_CACHE = {}                                   # id(shape) -> (shape, classifier, intersector); the shape kept alive


def _tools(shape):
    """A loaded point classifier and line intersector per shape, reused: building them is most of a test's cost
    (filler 8: the VA roof flat made 45,000 classifier builds, 33 of a VA500 build's 38 s)."""
    hit = _CACHE.get(id(shape))
    if hit is not None and hit[0] is shape:
        return hit[1], hit[2]
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    cls = BRepClass3d_SolidClassifier(shape)
    its = IntCurvesFace_ShapeIntersector()
    its.Load(shape, 1e-7)
    if len(_CACHE) > 64:
        _CACHE.clear()
    _CACHE[id(shape)] = (shape, cls, its)
    return cls, its


def inside(shape, pt):
    cls, _ = _tools(shape)
    cls.Perform(gp_Pnt(*map(float, pt)), 1e-4)
    return cls.State() in (TopAbs_IN, TopAbs_ON)


def x_right(shape, Y, Z, hi=1300.0):
    """Largest X >= 0 at (Y, Z) still inside a solid symmetric about X = 0, or None if (0, Y, Z) is outside.
    One line intersection gives the face crossings along +X; the outermost crossing with the solid on its inner side
    and none beyond is the answer (an internal hole or a touching face is passed over). Matches the earlier 36-step
    bisection on every flat (snapshots and regression), about 100 times faster."""
    if not inside(shape, (0.0, Y, Z)):
        return None
    _, its = _tools(shape)
    from OCP.gp import gp_Lin, gp_Dir
    its.Perform(gp_Lin(gp_Pnt(0.0, float(Y), float(Z)), gp_Dir(1.0, 0.0, 0.0)), 0.0, float(hi))
    ws = sorted({round(its.WParameter(i), 9) for i in range(1, its.NbPnt() + 1)})
    for w in reversed(ws):
        if w > 1e-9 and inside(shape, (w - 1e-3, Y, Z)) and not inside(shape, (w + 1e-3, Y, Z)):
            return float(w)
    return float(hi) if inside(shape, (hi, Y, Z)) else _x_right_bisect(shape, Y, Z, hi)


def _x_right_bisect(shape, Y, Z, hi):
    lo_, hi_ = 0.0, hi
    for _ in range(36):
        m_ = (lo_ + hi_) / 2
        if inside(shape, (m_, Y, Z)):
            lo_ = m_
        else:
            hi_ = m_
    return lo_


def largest(g_):
    return g_ if g_.geom_type == 'Polygon' else max(g_.geoms, key=lambda x: x.area)


def clean2d(g_, tol=0.02, dmin=0.05):
    P_ = np.array(g_.simplify(tol, preserve_topology=True).exterior.coords)
    out = [P_[0]]
    for q in P_[1:]:
        if np.linalg.norm(q - out[-1]) >= dmin:
            out.append(q)
    if np.linalg.norm(out[0] - out[-1]) < dmin:
        out[-1] = out[0]
    else:
        out.append(out[0])
    return np.array(out)
