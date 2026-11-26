"""v2 design intent: sides stand on sweep, outer face LEDGE mm inboard of sweep edge; roof sits on top of walls,
edges flush with side-plate outer faces. Same GA frame as design.py."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))

import sys, math, numpy as np
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from design import (A,B,Cc,D,Ept,Vf,flat_ang,T,HW,flat2s,prof,lip_mid,uf,a12,ARC_C,Rm,Lf,La,Lb,
                    T_SWEEP,T_SIDE,T_SLIT,T_TAK,T_MONE,nf,lip_in,lip_out,Yb_mid,Yb_in,Yb_out,V_in,Z_TOP,FC,FN,FA,GA_,
                    side_planes,Xface,side_frame,det3_to3d,roof_line)
from scipy.optimize import least_squares
LEDGE=10.0
def resid2(p):
    b,c,X0=p; n,_=side_planes(p); r=[]
    for t,hw in [(0,853.37),(359.11,791.59),(1096.16,740.91),(1252.5,749.11)]:
        P,_=prof(flat2s(t)); r.append(Xface(p,P[0],P[1])+LEDGE/n[0]-hw)
    V,f,g,k,nn=side_frame(p); r.append((math.degrees(math.acos(f@k))-flat_ang)*10)
    Dp,d=roof_line(p)                      # roof BOTTOM line through D
    back=Dp[1:]+d*((Yb_out-Dp[1])/d[0]); P0b=back+d*567.15
    r.append(2*Xface(p,*back)-1474.92); r.append(2*Xface(p,*P0b)-1687.19)
    return np.array(r)
FIT2=least_squares(resid2,[-0.18,0.05,710])
P_SIDE2=FIT2.x
if __name__=='__main__':
    b,c,X0=P_SIDE2
    print('v2 fit: plan %.2f deg lean %.2f deg X0 %.1f'%(math.degrees(math.atan(-b)),math.degrees(math.atan(c)),X0))
    print('residuals [lip,t359,t1096,top | angle*10 | roof back, roof bend (vs outer faces)]',np.round(FIT2.fun,1),'rms %.1f'%np.sqrt((FIT2.fun**2).mean()))
    for nm,Q in (('B',B),('C',Cc)):
        P=det3_to3d(Q,P_SIDE2); print('  template chord end %s to facet plane %+.1f'%(nm,(P-FC)@FN))
