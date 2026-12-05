"""ISO 7451 (hoe-type buckets) capacity of a PL bucket, from the real cavity.

Struck: volume enclosed by the bucket's inner surfaces and the strike plane through the cutting edge and the lower front
edge of the roof flange (the rear edge of the opening). Built as (sweep interior ∩ between the side plates' inner faces ∩
below the roof underside ∩ below the strike plane) minus every part; the largest connected void is the cavity, so the
closed pockets behind the half-moons and Det 5 are excluded.
Heaped: struck + a 1:1 heap over the opening (ISO 7451 / SAE J296 hoe buckets): above the strike plane and inside the
planes through each opening edge that rise at 45 deg towards the opening. Cross-check: rectangular opening a x b gives
a^2 b / 4 - a^3 / 12.
"""
import numpy as np

from ...geom.cad import common, cut, halfspace, volume
from ...geom.occ_util import solids


def _plane_side(P, n, Q):
    return (np.asarray(Q) - P) @ n


def capacity(G, parts_ga):
    """G: PLGeometry; parts_ga: name -> solid in the GA frame (as fabricated). Returns litres and the opening."""
    yz = lambda y, z, x=0.0: np.array([x, y, z], float)
    A = yz(*G.front_top)                                           # cutting edge (front-top of the cutter)
    Bp = yz(*(G.P0 - G.L_FL * G.nu))                               # roof flange lower front edge (outer face)
    ex = np.array([1.0, 0, 0])
    n = np.cross(ex, Bp - A)
    n /= np.linalg.norm(n)
    inside_pt = yz(*(G.lip_in + 300 * G.uf + 150 * G.nf))
    if _plane_side(A, n, inside_pt) > 0:
        n = -n                                                     # n points out of the bucket (into the heap)
    region = G.IN_inner
    for h in (G.inside_in_R, G.inside_in_L, G.below_Dline, halfspace(A, -n)):
        region = common(region, h)
    void = region
    for sh in parts_ga.values():
        void = cut(void, sh)
    pieces = sorted(solids(void), key=volume, reverse=True)
    struck = volume(pieces[0]) if pieces else 0.0
    G._cavity_void = pieces[0] if pieces else None                # the struck cavity (tools/prototype_page.py cuts its section)
    # opening quadrilateral in the strike plane: cutter line and flange line between the side inner faces
    def x_in(Q):
        return G.Xface(G.p, Q[1], Q[2], G.T_SIDE)
    corners = [np.array([x_in(A), A[1], A[2]]), np.array([x_in(Bp), Bp[1], Bp[2]]),
               np.array([-x_in(Bp), Bp[1], Bp[2]]), np.array([-x_in(A), A[1], A[2]])]
    c0 = np.mean(corners, 0)
    heap = halfspace(A, n)                                         # above the strike plane
    for i in range(4):
        E0, E1 = corners[i], corners[(i + 1) % 4]
        e = (E1 - E0) / np.linalg.norm(E1 - E0)
        m = np.cross(n, e)                                         # in-plane normal of the edge
        if (c0 - E0) @ m < 0:
            m = -m                                                 # towards the opening
        heap = common(heap, halfspace(E0, m - n))                  # 1:1: height above the plane <= distance inward
    hv = volume(heap)
    a = float(np.linalg.norm(Bp - A))
    b = float(np.mean([np.linalg.norm(corners[0] - corners[3]), np.linalg.norm(corners[1] - corners[2])]))
    return dict(standard='ISO 7451 (1:1 heap)', struck_l=round(struck / 1e6, 1), heaped_l=round((struck + hv) / 1e6, 1),
                # the 2:1 heap (CECE; SRF's and the drafts' basis): the same heap at half the height, so half its
                # volume (every height scales with the slope)
                heaped_2to1_l=round((struck + hv / 2) / 1e6, 1),
                heap_l=round(hv / 1e6, 1), opening_a=round(a, 1), opening_b_mean=round(b, 1),
                heap_formula_l=round((a * a * b / 4 - a ** 3 / 12) / 1e6, 1), pockets_excluded_l=round(sum(volume(p) for p in pieces[1:]) / 1e6, 2))
