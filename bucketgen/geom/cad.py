"""Thin OCP helpers."""
import math, numpy as np
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax2, gp_Ax3, gp_Trsf, gp_Ax1
from OCP.GC import GC_MakeArcOfCircle, GC_MakeSegment
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace,
                                BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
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
