"""Masses of a rounded per-class plate table at SRF's width/volume points."""
import sys, json, math
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))))
from bucketgen import registry
from bucketgen.families.pl import quick
T = {  # svep sida tak takf slit skar skar_w
 'S30': (4, 4, 5, 5, 10, 12, 150), 'S40': (6, 5, 6, 6, 12, 15, 150), 'S45': (6, 6, 6, 6, 15, 20, 200),
 'S60': (10, 8, 10, 10, 20, 25, 250), 'S70': (10, 10, 12, 12, 20, 30, 270)}
SRF = [('S30', 800, 55, 50), ('S30/180', 1000, 90, 78), ('S40', 1000, 90, 77), ('S40', 1100, 130, 93), ('S40', 1200, 200, 130),
       ('S40', 1200, 240, 155), ('S40', 1300, 300, 180), ('S45', 1300, 300, 190), ('S45', 1300, 350, 215), ('S45', 1400, 400, 240),
       ('S60', 1500, 600, 450), ('S60', 1600, 750, 539), ('S60', 1700, 800, 570), ('S70', 2000, 1300, 950)]
def spec(cls, W, s):
    b = cls.split('/')[0]; t = T[b]
    pre = 'PL1800_S70' if b == 'S70' else 'PL1600_S60'
    ov = {} if b in ('S60', 'S70') else {'coupler.type': 'S_GRIND', 'coupler.size': cls, 'coupler.pin_cc': None, 'coupler.ear_inside': None}
    ov.update({'keps.enabled': False, 'width': W, 'profile.scale': s, 'thickness.svep': t[0], 'thickness.sida': t[1], 'thickness.tak': t[2],
               'thickness.takf': t[3], 'thickness.slit': t[4], 'thickness.skar': t[5], 'skar_w': t[6]})
    fam, sp = registry.resolve(preset=pre, overrides=ov); sp.pop('preset'); return sp
for cls, W, V, m in SRF:
    s = 1.0
    for _ in range(3):
        q = quick(spec(cls, W, s)); s *= math.sqrt(V / q['capacity']['struck_l'])
    q = quick(spec(cls, W, s))
    print('%-8s %5d %5d  SRF %4d  ours %6.1f  %+5.0f %%  scale %.3f' % (cls, W, V, m, q['mass_kg'], 100 * (q['mass_kg'] / m - 1), s), flush=True)
