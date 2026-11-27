"""Shortened, rounder variant of TAND5T_S45 (Filip round 21): floor 150 shorter, svep R450 (the sides' lower edge and the
sidoslit follow it), side front edge 150 shorter with R350 at its bend, the framreslit band following (86.4 wide),
roof angle kept, the roof line lowered so the roof front keeps its height, the roof bend by the same rule as the original's 455.

    python tools/tand5_kort.py        # prints the YAML blocks for presets/va/TAND5T_S45_kort.yaml
"""
import copy
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bucketgen import registry  # noqa: E402
from bucketgen.families.va.geometry import VAGeometry  # noqa: E402
from bucketgen.families.pl.profile import _dir, _hit  # noqa: E402

D_FLOOR, D_FRONT, R_SVEP, R_FRONT, BAND = 150.0, 150.0, 450.0, 350.0, 86.4


def main():
    fam, s = registry.resolve(preset='TAND5T_S45')
    s.pop('preset')
    G = VAGeometry(s)
    # the original's roof bend as a rule: flange inside `back` behind the sidoskär face
    fc = G.tpl['face']
    fp, fd = np.array(fc['point']), np.array(fc['dir'])
    M = np.array([[G.d[0], -fd[0]], [G.d[1], -fd[1]]])
    s_face = float(np.linalg.solve(M, fp - G.P_back)[0])
    back = s_face - G.RI + G.BA / 2 - s['roof']['flat_to_bend']
    pr, fr, sk, sl = (copy.deepcopy(s[k]) for k in ('profile', 'front', 'sidoskar', 'sidoslit'))
    z_roof_back = pr['Ri'] + pr['floor_rise'] + pr['back_len']
    pr['floor_len'] = round(pr['floor_len'] - D_FLOOR, 3)
    pr['Ri'] = R_SVEP
    pr['back_len'] = round(z_roof_back - R_SVEP - pr['floor_rise'], 3)
    # side front edge: the lower straight shorter, a tangent R350 at the bend
    a1 = fr['segs'][1]['deg']
    v = -D_FRONT * _dir(a1)
    fr['segs'][1]['len'] = round(fr['segs'][1]['len'] - D_FRONT, 4)
    fr['segs'][1]['r'] = R_FRONT
    # framreslit: its upper line moves with the side's corner; its band corner a tangent R(350 - 86.4)
    K0 = np.array([-sk['nose_len'], sk['bottom_z']])
    Kn = K0 + np.array([0.0, sk['nose_h']])
    df = _dir(sk['segs'][0]['deg'])
    Kf0 = Kn + df * sk['segs'][0]['len']
    du = _dir(sk['segs'][1]['deg'])
    Kf = _hit(Kn, df, Kf0 + v, du)
    sk['segs'][0]['len'] = round(float(np.linalg.norm(Kf - Kn)), 4)
    sk['segs'][0]['r'] = R_FRONT - BAND
    # sidoslit: the band keeps its width round the larger svep
    sl['inner_r'] = round(sl['inner_r'] + (R_SVEP - 360.0), 3)
    # the roof line lowered until the roof front keeps the original's height (teeth to coupler shorter, not higher)
    from bucketgen.families.va.profile import make_template
    z_target = G.tpl['profile']['roof_front'][1]
    for _ in range(4):
        t = make_template(dict(s, profile=pr, front=fr, sidoskar=sk, sidoslit=sl))
        pr['back_len'] = round(pr['back_len'] - (t['profile']['roof_front'][1] - z_target), 3)
    roof = dict(s['roof'], flat_to_bend=None, length=None, flange=80.0, flange_behind_face=round(back, 3))
    out = dict(profile=pr, front=fr, sidoskar=sk, sidoslit=sl, roof=roof)
    print(json.dumps(out, indent=1))
    return out


if __name__ == '__main__':
    main()
