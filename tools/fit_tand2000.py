"""Profile inputs (families/va/profile.py) for HR 'tandskopa 2000liter' (2018-2022) in today's construction.

    python tools/fit_tand2000.py

The 2000 l set is the old tube-eye construction (a front skär with a Ø180 eye, a flat t20 roof, the sides inside a
Hardox 15 svep). Its side, front skär and sidoslit give the profile; built like VA500 in today's construction (bent box
roof, sidoskär, sidoslit proud by the rib, cutter plate, ribs). Measured entities (DXF, layer 0, mm):
  tand 2000 sida.dxf (2021-03-23): floor 700.54 from the tip, svep R792 (84.31 deg, meeting the vertical back 323.86
    with a 5.7 deg kink), roof line 705.6 at 24.38 deg; front edge from the tip: 442.11 at 33.45 deg, R887.81 (tangent),
    then short arcs into the eye boss (R732.65, R955.71, R345.6, R149.76);
  främre skär.dxf (2021-03-31): rear edge = the side's front edge (0.6 mm), nose 422 ahead, front 571.04 at 17.70 deg,
    R300 + R688.30 (a 200 band round the side's R888), an upper straight at 90.45 deg to the eye;
  sidoslit.dxf (2022-05-03): band 115.2 (outer R794.88, inner R679.68 concentric with the svep), front end 99.7 behind
    the tip, tongue at 33.45 deg (R34.56 top), inner arc R512.83, end cap R57.6.
"""
import json
import math

import numpy as np


def hit(P, d, Q, e):
    M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
    return P + np.linalg.solve(M, Q - P)[0] * d


def u(a):
    a = math.radians(a)
    return np.array([math.cos(a), math.sin(a)])


tip = np.array([4990.17, 911.06])
F = lambda p: np.asarray(p, float) - tip
C = F([5690.71, 1703.06]); Ri = 792.0
roof_b, roof_f = F([6478.80, 1948.37]), F([5836.10, 2239.59])
roof_deg = math.degrees(math.atan2(roof_f[1] - roof_b[1], roof_b[0] - roof_f[0]))
Y_back = C[0] + Ri
z_back = roof_b[1] + (Y_back - roof_b[0]) * math.tan(math.radians(-roof_deg))
# front edge: the 33.45 straight from the tip, the tangent R887.81 sweep, then the sweep's end tangent up to the roof line
a1 = math.degrees(math.atan2(*(F([5359.04, 1154.78]))[::-1]))
c888 = F([4860.64, 1889.50]); end888 = F([5747.54, 1849.10])
rv = end888 - c888
a2 = math.degrees(math.atan2(rv[1], rv[0])) + 90.0
K1 = hit(np.zeros(2), u(a1), end888, u(a2))
front = dict(segs=[dict(deg=round(a1, 4), len=round(float(np.linalg.norm(K1)), 4), r=887.81), dict(deg=round(a2, 4))])
tang = float(abs((c888) @ np.array([-u(a1)[1], u(a1)[0]])) - 887.81)
# sidoskär (främre skär): shift onto the side, nose and front line, the band corner (R300 + R688.3 -> one tangent R600),
# the upper straight; the top by the VA900 stor rule (face 140 deep for the S70 leg, 20 above the roof)
sh = np.array([4990.17 - 5085.04, 911.06 - 1237.85])
Gs = lambda p: F(np.asarray(p, float) + sh)
nose_y = float(Gs([4662.93, 1287.35])[0])
fa, fb = Gs([4697.73, 1418.46]), Gs([5241.73, 1592.08])
af = math.degrees(math.atan2(*(fb - fa)[::-1]))
Kn = hit(np.array([nose_y, 0.0]), np.array([0.0, 1.0]), fa, u(af))
ua, ub_ = Gs([5646.23, 2216.73]), Gs([5643.71, 2534.97])
au = math.degrees(math.atan2(*(ub_ - ua)[::-1]))
Kf = hit(fa, u(af), ua, u(au))
sk = dict(nose_len=round(-nose_y, 3), bottom_z=0.0, nose_h=round(float(Kn[1]), 3), nose_r=50.0,
          segs=[dict(deg=round(af, 4), len=round(float(np.linalg.norm(Kf - Kn)), 4), r=600.0), dict(deg=round(au, 4), r=30.0)],
          face_depth=140.0, face_r=20.0, top_above=20.16, top_r=20.0)
# sidoslit: its own frame -> the side frame by the svep centre; band width kept round the larger outer radius
cs = np.array([3597.05, 2181.58])
S_ = lambda p: C + (np.asarray(p, float) - cs)
fy = float(S_([2996.20, 1388.70])[0])
ta, tb = S_([2996.20, 1446.30]), S_([3364.93, 1689.92])
at = math.degrees(math.atan2(*(tb - ta)[::-1]))
end_c = np.array([4334.31, 2175.25]) - cs
sl = dict(front_y=round(fy, 3), front_z=round(float(ta[1]), 3), front_r=0.0, tongue_deg=round(at, 4), top_r=34.56,
          inner_r_drawn=512.83, inner_c=[round(3753.23 - 3597.05, 3), round(2065.19 - 2181.58, 3)], end_r=57.6,
          end_deg=round(math.degrees(math.atan2(end_c[1], end_c[0])), 4), R_out_drawn=794.88)
out = dict(profile=dict(Ri=Ri, floor_len=round(float(C[0]), 3), floor_rise=round(float(C[1] - Ri), 3),
                        back_len=round(float(z_back - C[1]), 3), roof_deg=round(roof_deg, 4), svep_ahead=130.0),
           front=front, sidoskar=sk, sidoslit=sl,
           check=dict(R888_tangent_to_the_straight=round(tang, 3), band_R888_minus_R688=round(888.46 - 688.30, 2),
                      svep_flat='1584 at the cutting edge -> 1512 at the top over 2184.8 (0.944 deg per side)',
                      roof='flat t20, 1512 -> 1517 over 800'))
print(json.dumps(out, indent=1))
