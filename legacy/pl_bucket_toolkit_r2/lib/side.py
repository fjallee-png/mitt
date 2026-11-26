import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))
import sys, math, numpy as np
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from sweep import *
# Det 3 key points (GA flat coords)
A=np.array([9214.8,6612.34]); B=np.array([9558.79,6613.58]); Cc=np.array([10083.95,7042.76]); D=np.array([10112.59,7189.06]); Ept=np.array([9657.02,7294.39])
def isect(p1,d1,p2,d2):
    M=np.array([d1,-d2]).T; t=np.linalg.solve(M,p2-p1); return p1+t[0]*d1
Vf=isect(A,B-A,D,Cc-D)
# inner surfaces
lip_in=np.array([9226.47,2781.81]); Yb=9995.25
Vc=np.array([Yb, lip_in[1]+(Yb-lip_in[0])*math.tan(a12)])
facet_pts=np.array([E3(t,h) for t,h in zip(T,HW) if 359.0<=t<=1096.2])
fc=facet_pts.mean(0); _,_,vt=np.linalg.svd(facet_pts-fc); fn=vt[2]
def side_frame(b,c,X0):
    V=np.array([X0,Vc[0],Vc[1]])
    dY,dZ=-math.cos(a12),-math.sin(a12); f=np.array([b*dY+c*dZ,dY,dZ]); f/=np.linalg.norm(f)
    k=np.array([c,0,1.0]); k/=np.linalg.norm(k)
    n=np.cross(f,k); n/=np.linalg.norm(n); g=np.cross(n,f)  # in-plane perpendicular to f, towards k
    if g@k<0: g=-g
    return V,f,g,k
def flat_to_3d(Q,b,c,X0):
    V,f,g,k=side_frame(b,c,X0)
    fa=(A-Vf)/np.linalg.norm(A-Vf); ga=np.array([-fa[1],fa[0]])
    if ga@(D-Vf)<0: ga=-ga
    q=Q-Vf; return V+(q@fa)*f+(q@ga)*g
def angle3(b,c):
    V,f,g,k=side_frame(b,c,0); return math.degrees(math.acos(f@k))
flat_ang=math.degrees(math.acos(((A-Vf)@(D-Vf))/np.linalg.norm(A-Vf)/np.linalg.norm(D-Vf)))
