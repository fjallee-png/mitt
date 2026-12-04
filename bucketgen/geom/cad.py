"""Thin OCP helpers."""
import math, numpy as np
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax2, gp_Ax3, gp_Trsf
from OCP.GC import GC_MakeArcOfCircle
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace,
                                BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
def P(p): return gp_Pnt(float(p[0]),float(p[1]),float(p[2]))
def wire(segs, snap=0.5):
    """segs: list of ('L',p0,p1) or ('A',p0,pm,p1) with 3D points; consecutive. Endpoints snapped to previous end / first start."""
    segs=[list(s) for s in segs]
    for i in range(1,len(segs)):
        if np.linalg.norm(np.subtract(segs[i][1],segs[i-1][-1]))<snap: segs[i][1]=segs[i-1][-1]
    if np.linalg.norm(np.subtract(segs[-1][-1],segs[0][1]))<snap: segs[-1][-1]=segs[0][1]
    w=BRepBuilderAPI_MakeWire()
    for s in segs:
        if s[0]=='L':
            if np.linalg.norm(np.subtract(s[1],s[2]))<1e-6: continue
            e=BRepBuilderAPI_MakeEdge(P(s[1]),P(s[2])).Edge()
        else:
            e=BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(P(s[1]),P(s[2]),P(s[3])).Value()).Edge()
        w.Add(e)
    return w.Wire()
def poly_segs(pts, closed=True):
    pts=[np.asarray(p,float) for p in pts]; segs=[]
    n=len(pts)
    for i in range(n if closed else n-1):
        a,b=pts[i],pts[(i+1)%n]
        if np.linalg.norm(a-b)>1e-6: segs.append(('L',a,b))
    return segs
def face(segs): return BRepBuilderAPI_MakeFace(wire(segs)).Face()
def prism(f, vec): return BRepPrimAPI_MakePrism(f, gp_Vec(*map(float,vec))).Shape()
def common(a,b):
    op=BRepAlgoAPI_Common(a,b); op.Build(); return op.Shape()
def cut(a,b):
    op=BRepAlgoAPI_Cut(a,b); op.Build(); return op.Shape()
def fuse(a,b):
    op=BRepAlgoAPI_Fuse(a,b); op.Build(); return op.Shape()
def halfspace(pt, keep_dir, S=6000.0):
    """big box with one face on plane through pt, extending along keep_dir"""
    n=np.asarray(keep_dir,float); n/=np.linalg.norm(n)
    a=np.array([1.0,0,0]) if abs(n[0])<0.9 else np.array([0,1.0,0])
    ax=gp_Ax2(P(pt),gp_Dir(*n),gp_Dir(*np.cross(n,a)/np.linalg.norm(np.cross(n,a))))
    box=BRepPrimAPI_MakeBox(gp_Ax2(ax.Location().Translated(gp_Vec(ax.XDirection())*(-S)+gp_Vec(ax.YDirection())*(-S)),ax.Direction(),ax.XDirection()),2*S,2*S,S).Shape()
    return box
def slab(pt, n, t0, t1, S=6000.0):
    """region between planes pt+t0*n and pt+t1*n"""
    n=np.asarray(n,float); n/=np.linalg.norm(n); pt=np.asarray(pt,float)
    return common(halfspace(pt+t0*n,n,S),halfspace(pt+t1*n,-n,S))
def volume(s):
    g=GProp_GProps(); BRepGProp.VolumeProperties_s(s,g); return g.Mass()


def area(s):
    g=GProp_GProps(); BRepGProp.SurfaceProperties_s(s,g); return g.Mass()


def min_distance(a, b):
    """Smallest distance between two shapes' boundaries (0 where they touch or cross)."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    return float(d.Value()) if d.IsDone() else float('nan')
def centroid(s):
    g=GProp_GProps(); BRepGProp.VolumeProperties_s(s,g); c=g.CentreOfMass(); return np.array([c.X(),c.Y(),c.Z()])
def bbox(s):
    b=Bnd_Box(); BRepBndLib.Add_s(s,b); a=b.CornerMin(); c=b.CornerMax(); return np.array([a.X(),a.Y(),a.Z()]),np.array([c.X(),c.Y(),c.Z()])
def reach(s, origin, direction):
    """How far the shape reaches along `direction` from `origin` (exact on curved edges: a tight box in a frame whose
    x axis is the direction)."""
    d = np.asarray(direction, float); d = d / np.linalg.norm(d)
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    n = np.cross(d, a); n = n / np.linalg.norm(n)
    t = gp_Trsf(); t.SetTransformation(gp_Ax3(P(origin), gp_Dir(*n), gp_Dir(*d)))
    b = Bnd_Box(); BRepBndLib.AddOptimal_s(BRepBuilderAPI_Transform(s, t, True).Shape(), b, False, False)
    return float(b.CornerMax().X())


def transform(s, trsf):
    return BRepBuilderAPI_Transform(s,trsf,True).Shape()
def mirror_x(s):
    t=gp_Trsf(); t.SetMirror(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(1,0,0))); return transform(s,t)
def arc_pts(c,R,a0,a1,n=None):
    """2D arc points from angle a0 to a1 (deg, ccw)"""
    if a1<a0: a1+=360
    n=n or max(3,int((a1-a0)/2)+1)
    return [np.array([c[0]+R*math.cos(math.radians(a0+(a1-a0)*i/(n-1))),c[1]+R*math.sin(math.radians(a0+(a1-a0)*i/(n-1)))]) for i in range(n)]


def square_cut(plate, cutter, P_in, n, t):
    """`plate` (between the planes P_in and P_in + t n) minus `cutter`, cut square to the plate's faces: every piece of the
    cutter inside the plate's slab is replaced by the prism of its outline projected on the plate (a convex hull per piece,
    over the whole thickness), as a flat-cut plate meets a part that crosses it at an angle. Returns (solid, extra mm3
    removed beyond the plain cut)."""
    import numpy as np
    from shapely.geometry import MultiPoint
    from .occ_util import tris, solids
    P_in, n = np.asarray(P_in, float), np.asarray(n, float)
    n = n / np.linalg.norm(n)
    u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    inside = common(cutter, slab(P_in, n, 0.0, t))
    out = plate
    for sh in solids(inside):
        if volume(sh) < 1e-3:
            continue
        Q = tris(sh, 0.05).reshape(-1, 3) - P_in
        hull = MultiPoint(list(zip(Q @ u, Q @ v))).convex_hull
        if hull.geom_type != 'Polygon':
            continue
        pts = [P_in + a * u + b * v - 1.0 * n for a, b in list(hull.exterior.coords)[:-1]]
        out = cut(out, prism(face(poly_segs(pts)), tuple((t + 2.0) * n)))
    plain = cut(plate, cutter)
    return out, volume(plain) - volume(out)


def square_cut_swept(plate, cutter, P_in, n, t, steps=8, min_overlap=500.0):
    """`plate` minus `cutter` where the cutter's surface is curved (a svep under a leaning sidoslit): the cutter is swept
    through the plate's thickness along its normal (translated copies, `steps` each way), and the plate is rebuilt as a
    straight prism of its mid-plane outline, so its edges are square as cut. Returned unchanged when the overlap is below
    `min_overlap` mm3 (a contact sliver, as the presets have). Returns (solid, overlap mm3)."""
    import numpy as np
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt, gp_Trsf, gp_Vec
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    P_in, n = np.asarray(P_in, float), np.asarray(n, float)
    n = n / np.linalg.norm(n)
    overlap = volume(common(plate, cutter))
    if overlap < min_overlap:
        return plate, overlap
    out = plate
    for k in range(-steps, steps + 1):
        tr = gp_Trsf()
        tr.SetTranslation(gp_Vec(*(n * (t + 1.0) * k / steps)))
        out = cut(out, transform(cutter, tr))
    mid = P_in + n * t / 2
    u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    sec = BRepAlgoAPI_Section(out, gp_Pln(gp_Pnt(*mid), gp_Dir(*n)), False)
    sec.Build()
    lines = []
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        c = BRepAdaptor_Curve(TopoDS.Edge(ex.Current()))
        d = GCPnts_QuasiUniformDeflection(c, 0.05)
        if d.IsDone() and d.NbPoints() > 1:
            pts = [np.array([d.Value(i).X(), d.Value(i).Y(), d.Value(i).Z()]) - mid for i in range(1, d.NbPoints() + 1)]
            lines.append(LineString([(round(float(q @ u), 3), round(float(q @ v), 3)) for q in pts]))
        ex.Next()
    polys = sorted(polygonize(unary_union(lines)), key=lambda p: p.area, reverse=True)
    if not polys:
        return plate, overlap
    res = None
    for P in polys:
        if P.area < 1.0:
            continue
        ring = list(P.exterior.coords)[:-1]
        pts = [P_in + a * u + b * v for a, b in ring]
        sol = prism(face(poly_segs(pts)), tuple(t * n))
        res = sol if res is None else fuse(res, sol)
    return res, overlap
