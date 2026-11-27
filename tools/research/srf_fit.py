"""Round 13: fit one common plate factor per SRF bucket (our PL profile scaled to its width and volume). Research script, not part of the engine."""
import sys, json, math, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))))
from bucketgen import registry
from bucketgen.families.pl import quick
import os; R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); plates = json.load(open(R + '/bucketgen/library/plates_by_class.json'))['classes']
SRF = [  # class, width, volume l, mass kg, machine t, skär (t, w) or None, keps
    ('S30', 800, 55, 50, '0.5-1', None, False), ('S30/180', 1000, 90, 78, '1-2', None, False),
    ('S40', 1000, 90, 77, '2', None, False), ('S40', 1000, 110, 88, '2.5', None, False), ('S40', 1100, 130, 93, '2.5-3.5', None, False),
    ('S40', 1100, 175, 115, '3.5', None, False), ('S40', 1200, 200, 130, '3.5-4', None, False), ('S40', 1200, 240, 155, '4-5', None, False),
    ('S40', 1300, 300, 180, '5.5-6', None, False),
    ('S45', 1300, 300, 190, '5.5-6', None, False), ('S45', 1300, 350, 215, '7-8', None, False), ('S45', 1400, 400, 240, '8-10', None, False),
    ('S60', 1500, 600, 450, '12-14', (25, 250), True)]

def spec_for(cls, W, s, k, skar):
    base = cls.split('/')[0]
    p = plates[base]
    if base == 'S60':
        ov = {}
    else:
        ov = {'coupler.type': 'S_GRIND', 'coupler.size': cls, 'coupler.pin_cc': None, 'coupler.ear_inside': None, 'keps.enabled': False}
    sk = skar or (p['skar'], p['skar_w'])
    ov.update({'width': W, 'profile.scale': s, 'thickness.svep': round(p['svep'] * k, 3), 'thickness.sida': round(p['sida'] * k, 3),
               'thickness.tak': round(p['tak'] * k, 3), 'thickness.takf': round(p['takf'] * k, 3), 'thickness.slit': round(p['slit'] * k, 3),
               'thickness.skar': round(sk[0] * (1 if skar else k), 3), 'skar_w': sk[1]})
    fam, sp = registry.resolve(preset='PL1600_S60', overrides=ov); sp.pop('preset')
    return sp

out = []
for cls, W, V, m, mach, skar, keps in SRF:
    s = 1.0
    for _ in range(3):                                   # scale the profile to SRF's volume (as struck)
        q = quick(spec_for(cls, W, s, 1.0, skar))
        s *= math.sqrt(V / q['capacity']['struck_l'])
    q1 = quick(spec_for(cls, W, s, 1.0, skar)); q2 = quick(spec_for(cls, W, s, 0.75, skar))
    dm = (q1['mass_kg'] - q2['mass_kg']) / 0.25
    k = 1.0 + (m - q1['mass_kg']) / dm
    base = cls.split('/')[0]
    row = dict(cls=cls, W=W, V=V, m_srf=m, machine=mach, scale=round(s, 3), struck=q1['capacity']['struck_l'], m_draft=q1['mass_kg'],
               k=round(k, 3), **{key: round(plates[base][key] * k, 1) for key in ('svep', 'sida', 'tak', 'slit', 'skar')})
    out.append(row); print(row, flush=True)
json.dump(out, open(sys.argv[1], 'w'), indent=1)
