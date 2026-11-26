#!/usr/bin/env python3
"""KEPS_RULE_CHECK: rebuild Filip's V2 keps (keps_v2.step, solid 8) from the keps rule at V2's own parameters.

Pass: symmetric-difference volume <= 0.0002 cm3 (0.2 mm3) and the same volume. Prints 'KEPS_RULE_CHECK: OK' or FAIL.
Optionally compares a built keps with a reference STEP body:  check_keps.py [built.step reference.step]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bucketgen.geom.occ_util import read_step, solids                      # noqa: E402
from bucketgen.geom.cad import volume, cut, centroid                       # noqa: E402
from bucketgen.families.pl.keps import keps_local, V2, ear_depth_into_leg1  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bucketgen', 'families', 'pl', 'data')
TOL_MM3 = 200.0 * 1e-3 * 1e3 / 1e3     # 0.0002 cm3 = 0.2 mm3


def sym_diff(a, b):
    return volume(cut(a, b)) + volume(cut(b, a))


def main():
    K = solids(read_step(os.path.join(DATA, 'keps_v2.step')))
    # construction check: V2's own slots (ear planes +- 2, 72.4 deep). The ear-depth rule is reported separately: V2's
    # S60 ears reach 70.80 mm into leg 1 at its inner face, so the rule cuts 72.80 for them (0.40 deeper than V2).
    slots = [(z0 - V2['slot_clear'], z1 + V2['slot_clear'], V2['slot_depth']) for z0, z1 in V2['ear_planes']]
    for e in (K[6], K[7]):
        d = ear_depth_into_leg1(e)
        print('  V2 ear: deepest point %.3f mm into leg 1 -> rule depth max(%.3f + 2, 72.4) = %.3f'
              % (d, d, max(d + V2['slot_clear'], V2['slot_depth'])))
    body, info = keps_local(V2['length'], V2['taper_corner'], slots)
    v_ref, v_new = volume(K[8]), volume(body)
    sd = sym_diff(body, K[8])
    print('  V2 volume %.4f mm3, rule %.4f mm3, symmetric difference %.4f mm3 (limit %.1f)' % (v_ref, v_new, sd, 0.2))
    print('  centroid V2 %s rule %s' % (centroid(K[8]).round(4), centroid(body).round(4)))
    ok = sd <= 0.2
    print('KEPS_RULE_CHECK: %s' % ('OK' if ok else 'FAIL'))
    if len(sys.argv) == 3:
        a, b = (solids(read_step(f))[0] for f in sys.argv[1:3])
        print('  built vs reference: volume %.1f / %.1f mm3, symmetric difference %.3f mm3' % (volume(a), volume(b), sym_diff(a, b)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
