"""Flat patterns for v2 parts (call after importing build2 with the wanted PL_WCUT)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))

import sys, math, numpy as np
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from model import *
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_WIRE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Line, GeomAbs_Circle
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepTools import BRepTools
L_SW = L_SWEEP                                 # developed mid-surface length (model)
def sweep_halfwidth(s):
    P_,tng=prof(s); xl=Xface(p,*P_)+LEDGE/n_out[0]; xf=facet_X(*P_); return min(xl,xf)
def sweep_flat(n=600):
    S=np.linspace(0,L_SW,n); hw=np.array([sweep_halfwidth(s) for s in S])
    right=np.stack([hw,S],1); left=np.stack([-hw,S],1)[::-1]
    return np.vstack([right,left])         # closed polygon (x lateral, y developed from lip)
def simplify(P, tol=0.05):
    """Douglas–Peucker on open polyline"""
    P=np.asarray(P); 
    if len(P)<3: return P
    a,b_=P[0],P[-1]; ab=b_-a; L=np.linalg.norm(ab)
    d=np.abs(ab[0]*(P[:,1]-a[1])-ab[1]*(P[:,0]-a[0]))/L if L>0 else np.linalg.norm(P-a,axis=1)
    i=int(np.argmax(d))
    if d[i]>tol: return np.vstack([simplify(P[:i+1],tol)[:-1],simplify(P[i:],tol)])
    return np.array([a,b_])
def planar_outline(shape, pt=None, nrm=None, tol=0.1):
    """outline loops of largest planar face (optionally on given plane). Returns (origin, ex, ey, n, loops[list of (kind,pts2d)])"""
    best=None; ex=TopExp_Explorer(shape,TopAbs_FACE)
    while ex.More():
        f=TopoDS.Face(ex.Current()); s=BRepAdaptor_Surface(f)
        if s.GetType()==GeomAbs_Plane:
            pl=s.Plane(); dd=pl.Axis().Direction(); n_=np.array([dd.X(),dd.Y(),dd.Z()]); o=pl.Location(); o=np.array([o.X(),o.Y(),o.Z()])
            ok=True
            if nrm is not None: ok=abs(abs(n_@nrm)-1)<1e-4 and abs((o-pt)@nrm)<tol
            if ok:
                g=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,g)
                if best is None or g.Mass()>best[0]: best=(g.Mass(),f,n_,o)
        ex.Next()
    _,f,n_,o=best
    a=np.array([1.0,0,0]) if abs(n_[0])<0.9 else np.array([0,0,1.0]); exv=np.cross(n_,a); exv/=np.linalg.norm(exv); eyv=np.cross(n_,exv)
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.TopAbs import TopAbs_REVERSED
    loops=[]; wx=TopExp_Explorer(f,TopAbs_WIRE)
    while wx.More():
        w=TopoDS.Wire(wx.Current()); segs=[]; we=BRepTools_WireExplorer(w,f)
        while we.More():
            e=we.Current(); cv=BRepAdaptor_Curve(e); t0,t1=cv.FirstParameter(),cv.LastParameter()
            rev=we.Orientation()==TopAbs_REVERSED
            typ=cv.GetType()
            if typ==GeomAbs_Line: ts=[t0,t1]
            elif typ==GeomAbs_Circle: ts=list(np.linspace(t0,t1,max(3,int(abs(t1-t0)/math.radians(3))+1)))
            else: ts=list(np.linspace(t0,t1,60))
            pts=[cv.Value(t) for t in ts]; pts=[np.array([q.X(),q.Y(),q.Z()]) for q in pts]
            if rev: pts=pts[::-1]
            segs.append((typ==GeomAbs_Circle, pts, (cv.Circle().Radius() if typ==GeomAbs_Circle else None)))
            we.Next()
        # sanity: consecutive continuity
        loops.append(segs); wx.Next()
    return o,exv,eyv,n_,loops
