"""Profile inputs (families/va/profile.py) for HR 'tandskopa 5tonni' (2019-2022), from its entity values.

    python tools/fit_tand5.py

Measured entities (DXF, layer 0, mm), copied from the dumps of the shop files:
  sammanställning.dxf (2022-01-25): the side as drawn (a true shape: its svep curve is an ellipse with ratio 0.9995, the
    1.8 deg tilt of the VA sides) and the front wear plate (framreslit), drawn displaced by (-8.64, +7.74);
  framreslit.dxf (2022-01-31, newer): the framreslit's own outline (face 63.65, face/top round R10);
  sidoslit nedre / övre (2019-09-26); svep (2019-09-25): floor 493.38 at 1.547 deg per side; tak / takbockat: 1.511 deg.
The side's outlines are projected onto the side view: the drawn ellipses' minor axes are the side-view radii.
"""
import json
import math

import numpy as np


def u(a):
    a = math.radians(a)
    return np.array([math.cos(a), math.sin(a)])


def hit(P, d, Q, e):
    M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
    return P + np.linalg.solve(M, Q - P)[0] * d


def ang(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


R = 0.99950                                        # ellipse ratio on the drawn side (cos 1.81 deg)
# ---- side (sammanställning.dxf): tip = start of the floor; frame Y along the floor, Z up
tip = np.array([2821.57, 1213.62])
floor_end = np.array([3213.78, 1213.45])
a_floor = ang(tip, floor_end)                      # -0.025 deg: rotate it level


def F(p):
    p = np.asarray(p, float) - tip
    c, s = math.cos(math.radians(-a_floor)), math.sin(math.radians(-a_floor))
    return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])


C = F([3213.78, 1573.49]); Ri = 360.18 * R         # svep: ellipse centre, side-view radius (the minor axis)
back_top = F([3573.91, 1709.02]); roof_front0 = F([3222.16, 1840.18])
roof_deg = math.degrees(math.atan2(roof_front0[1] - back_top[1], back_top[0] - roof_front0[0]))
Y_back = C[0] + Ri
z_back = back_top[1] + (Y_back - back_top[0]) * math.tan(math.radians(-roof_deg))
prof = dict(Ri=round(Ri, 3), floor_len=round(C[0], 3), floor_rise=round(C[1] - Ri, 3), back_len=round(z_back - C[1], 3),
            roof_deg=round(roof_deg, 4))
# front edge: tip round (ellipse 28.81 -> 28.80), 294.8 at 29.0 deg, R230.5 (ellipse -> 230.40), 240.8 at 88.4 deg
c_tip = F([2850.04, 1209.15]); r_tip = 28.81 * R
rv = -c_tip; d0 = np.array([rv[1], -rv[0]]) / np.linalg.norm(rv)
l1a, l1b = F([2836.07, 1234.35]), F([3093.99, 1377.17]); a1 = ang(l1a, l1b)
l2a, l2b = F([3215.49, 1599.50]), F([3222.16, 1840.18]); a2 = ang(l2a, l2b)
K1 = hit(np.zeros(2), d0, l1a, u(a1)); K2 = hit(l1a, u(a1), l2a, u(a2))
c_f = F([2985.78, 1580.67]); r_f = 230.52 * R
dist = lambda c, a, d: abs(float((c - a) @ np.array([-d[1], d[0]])))
front = dict(segs=[dict(deg=round(math.degrees(math.atan2(d0[1], d0[0])), 4), len=round(float(np.linalg.norm(K1)), 4),
                        r=dict(r=round(r_tip, 3), c=[round(float(c_tip[0] - K1[0]), 4), round(float(c_tip[1] - K1[1]), 4)], ends='lf')),
                   dict(deg=round(a1, 4), len=round(float(np.linalg.norm(K2 - K1)), 4),
                        r=dict(r=round(r_f, 3), c=[round(float(c_f[0] - K2[0]), 4), round(float(c_f[1] - K2[1]), 4)], ends='ll')),
                   dict(deg=round(a2, 4))])
tangency = dict(R230_to_lower=round(dist(c_f, l1a, u(a1)) - r_f, 3), R230_to_upper=round(dist(c_f, l2a, u(a2)) - r_f, 3))
# ---- framreslit (framreslit.dxf) in the side frame: framreslit.dxf + (-49.82, -101.08) puts its rear edge on the side
sh = np.array([-49.82, -101.08])
G_ = lambda p: F(np.asarray(p, float) + sh)
rear_chk = float(np.linalg.norm(G_([3143.82, 1478.26]) - F([3093.99, 1377.17])))
nose_bot = G_([2619.53, 1314.72]); fa, fb = G_([2626.73, 1351.65]), G_([3097.49, 1551.50]); af = ang(fa, fb)
Kn = hit(nose_bot, np.array([0.0, 1.0]), fa, u(af))
ua, ub_ = G_([3179.16, 1694.09]), G_([3149.06, 1878.36]); au = ang(ua, ub_)
Kf = hit(fa, u(af), ua, u(au))
c144 = G_([3035.71, 1681.57])
fc_a, fc_b = G_([3151.95, 1908.16]), G_([3174.11, 1967.83])            # face, upwards
top_a = G_([3272.67, 1941.77])                                          # top edge, back end
d_fw = u(180.0 - roof_deg); n_up = np.array([-d_fw[1], d_fw[0]]) * -1
n_up = n_up if n_up[1] > 0 else -n_up
roof_front = hit(np.zeros(2) + l2a, u(a2), back_top, d_fw)
face_ahead = float((hit(roof_front, d_fw, fc_a, u(ang(fc_a, fc_b))) - roof_front) @ d_fw)
sk = dict(nose_len=round(-float(nose_bot[0]), 3), bottom_z=0.0, nose_h=round(float(Kn[1] - nose_bot[1]), 3), nose_r=14.4,
          segs=[dict(deg=round(af, 4), len=round(float(np.linalg.norm(Kf - Kn)), 4),
                     r=dict(r=144.0, c=[round(float(c144[0] - Kf[0]), 3), round(float(c144[1] - Kf[1]), 3)], ends='ll')),
                dict(deg=round(au, 4), r=58.5)],
          face_ahead=round(face_ahead, 3), face_r=10.0, top_above=round(float((top_a - roof_front) @ n_up), 3), top_r=0.0)
# ---- sidoslit (nedre): outer arc R378.72 concentric with the svep; its frame -> side frame by the svep centre
cs = np.array([2734.24, 1571.27])
S_ = lambda p: C + (np.asarray(p, float) - cs)
front_y = float(S_([2356.08, 1192.71])[0])
ta, tb = S_([2363.51, 1219.57]), S_([2531.49, 1312.59]); at = ang(ta, tb)
Fk = hit(np.array([front_y, 0.0]), np.array([0.0, 1.0]), ta, u(at))
end_c = np.array([3449.50, 1566.36]) - np.array([3092.71, 1581.72])   # övre: end cap centre from the outer-arc centre
sl = dict(front_y=round(front_y, 3), front_z=round(float(Fk[1]), 3), front_r=14.4, tongue_deg=round(at, 4), top_r=14.4,
          inner_r=331.07, inner_c=[round(2738.15 - 2734.24, 3), round(1581.92 - 1571.27, 3)], end_r=21.6,
          end_deg=round(math.degrees(math.atan2(end_c[1], end_c[0])), 4))
svep_ahead = 493.38 * math.cos(math.radians(1.547)) - C[0]
out = dict(profile=dict(prof, svep_ahead=round(svep_ahead, 2)), front=front, sidoskar=sk, sidoslit=sl,
           check=dict(rear_edge_mm=round(rear_chk, 3), tangency=tangency, sidoslit_R_out=378.72,
                      svep_plus_proud=round(378.72 - Ri, 2)))
print(json.dumps(out, indent=1))
