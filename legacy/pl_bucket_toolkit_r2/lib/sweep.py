import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))
import json, math, numpy as np
O=json.load(open(_os.path.join(DATA, 'outlines.json')))
# ---- sweep mid-surface profile in GA side-view coords (Y=GA x, Z=GA y)
lip_mid=np.array([9227.475,2777.09]); a12=math.radians(12); uf=np.array([math.cos(a12),math.sin(a12)])
Lf=395.09; C=np.array([9512.58,3336.08]); Rm=(482.68+492.33)/2; th0=math.radians(282); dth=math.radians(78)
La=Rm*dth; Lb=192.6
def prof(s):
    """profile point and unit tangent at mid-surface arclength s"""
    if s<=Lf: return lip_mid+uf*s, uf
    if s<=Lf+La:
        th=th0+(s-Lf)/Rm; return C+Rm*np.array([math.cos(th),math.sin(th)]), np.array([-math.sin(th),math.cos(th)])
    p0=np.array([C[0]+Rm,C[1]]); return p0+np.array([0,1.0])*(s-Lf-La), np.array([0,1.0])
# flat segment map
F=[(0,395.8,0,Lf),(395.8,1059.48,Lf,Lf+La),(1059.48,1252.55,Lf+La,Lf+La+Lb)]
def flat2s(t):
    for a,b,c,d in F:
        if t<=b+1e-9: return c+(t-a)/(b-a)*(d-c)
    return Lf+La+Lb
svep=np.array(O['det1_svep']); xc=(svep[:,0].min()+svep[:,0].max())/2; y0=svep[:,1].min()
left=svep[svep[:,0]<xc]
# half-width as function of flat station (use left edge, excluding lip/top edges)
def edge_pts(pts):
    pts=pts[(pts[:,1]>y0+0.5)&(pts[:,1]<y0+1252.0)]
    t=pts[:,1]-y0; hw=xc-pts[:,0]; o=np.argsort(t); return t[o],hw[o]
T,HW=edge_pts(left)
def E3(t,hw):
    s=flat2s(t); P,_=prof(s); return np.array([hw,P[0],P[1]])
