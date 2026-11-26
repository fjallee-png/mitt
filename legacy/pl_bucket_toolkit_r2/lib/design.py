"""Design-intent geometry for PL1600 'utan rör', fitted to the MALL GA. All coords GA side-view frame:
   Y = GA x (towards back), Z = GA y (up), X = lateral half-width (+ right side)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))

import sys, math, numpy as np, json
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from side import A,B,Cc,D,Ept,Vf,flat_ang
from sweep import T,HW,flat2s,prof,lip_mid,uf,a12,Lf,La,Lb,C as ARC_C,Rm
from scipy.optimize import least_squares
T_SWEEP=10.0; T_SIDE=8.0; T_SLIT=20.0; T_TAK=10.0; T_MONE=8.0
# sweep surfaces (mid-surface kept as drawn, t=10)
nf=np.array([-math.sin(a12),math.cos(a12)])          # floor interior normal (YZ)
lip_in=lip_mid+nf*T_SWEEP/2; lip_out=lip_mid-nf*T_SWEEP/2
Yb_mid=ARC_C[0]+Rm; Yb_in=Yb_mid-T_SWEEP/2; Yb_out=Yb_mid+T_SWEEP/2
def corner_pt(lip,Yb): return np.array([Yb, lip[1]+(Yb-lip[0])*math.tan(a12)])
V_in=corner_pt(lip_in,Yb_in)
Z_TOP=ARC_C[1]+Lb   # top end of back straight
# facet (half-moon inner face) plane fitted to template sweep trim curve (mid-surface)
from sweep import E3
FP=np.array([E3(t,h) for t,h in zip(T,HW) if 359.0<=t<=1096.2]); FC=FP.mean(0); FN=np.linalg.svd(FP-FC)[2][2]
if FN[0]>0: FN=-FN      # normal points towards bucket interior (-X side for right wall)
REF=np.array([0.0,V_in[0],V_in[1]])
def side_planes(p):
    b,c,X0=p
    n=np.array([1.0,-b,-c]); n/=np.linalg.norm(n)       # outward normal (right wall)
    Pout=np.array([X0,V_in[0],V_in[1]])                 # point on outer face
    return n,Pout
def Xface(p,Y,Z,offset_in=0.0):
    """X of outer face (offset_in>0 moves inward along normal) at (Y,Z)"""
    b,c,X0=p; n,_=side_planes(p); return X0+b*(Y-V_in[0])+c*(Z-V_in[1]) - offset_in/n[0]
def side_frame(p):
    """frame in side plate INNER face, origin at virtual corner on sweep inner surfaces (plate stands on sweep)"""
    b,c,X0=p; n,_=side_planes(p)
    V=np.array([Xface(p,*V_in,T_SIDE),V_in[0],V_in[1]])
    dY,dZ=-math.cos(a12),-math.sin(a12); f=np.array([b*dY+c*dZ,dY,dZ]); f/=np.linalg.norm(f)
    k=np.array([c,0,1.0]); k/=np.linalg.norm(k)
    g=np.cross(n,f); g/=np.linalg.norm(g)
    if g@k<0: g=-g
    return V,f,g,k,n
FA=(A-Vf)/np.linalg.norm(A-Vf); GA_=np.array([-FA[1],FA[0]])
if GA_@(D-Vf)<0: GA_=-GA_
def det3_to3d(Q,p):
    V,f,g,k,n=side_frame(p); q=np.asarray(Q)-Vf; return V+(q@FA)*f+(q@GA_)*g
def roof_line(p):
    Dp=det3_to3d(D,p); Ep=det3_to3d(Ept,p); d=(Ep-Dp)[1:]; d/=np.linalg.norm(d)
    return Dp,d
GAP=1.5
def resid(p):
    b,c,X0=p; r=[]
    for t,hw in [(0,853.37),(359.11,791.59),(1096.16,740.91),(1252.5,749.11)]:
        P,_=prof(flat2s(t)); r.append(Xface(p,P[0],P[1])-hw)
    V,f,g,k,n=side_frame(p); r.append((math.degrees(math.acos(f@k))-flat_ang)*10)
    Dp,d=roof_line(p); back=Dp[1:]+d*((Yb_in-Dp[1])/d[0]); P0=back+d*567.15
    r.append(2*Xface(p,*back,T_SIDE)-(1474.92+2*GAP)); r.append(2*Xface(p,*P0,T_SIDE)-(1687.19+2*GAP))
    return np.array(r)
FIT=least_squares(resid,[-0.18,0.05,740])
P_SIDE=FIT.x
