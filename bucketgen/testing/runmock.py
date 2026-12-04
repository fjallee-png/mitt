"""Run the Fusion builder against the strict Fusion-API mock and check every part's placement.
Usage: python3 runmock.py <TAG>_parts.json <PL_bucket_builder.py>"""
import sys, os, importlib.util, math, json, collections
pkg, builder = sys.argv[1], sys.argv[2]
sys.argv = ['x', pkg]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock_adsk'))
import adsk.core  # noqa: F401  (the mock package on sys.path before the builder imports it)
spec = importlib.util.spec_from_file_location('B', builder); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
B.run(None)
from adsk.core import CALLS
print(dict(collections.Counter(c[0] for c in CALLS)))
data = json.load(open(pkg, encoding='utf-8')); occs = [c[1] for c in CALLS if c[0] == 'occ']
bad = 0
for part, occ in zip(data['parts'], occs):
    ref = part.get('_check_centroid')
    if not ref: continue
    c = occ.getPhysicalProperties(0).centerOfMass; d = math.dist((c.x * 10, c.y * 10, c.z * 10), ref)
    if d > 1.0: bad += 1; print('  OFF %-22s %.1f mm' % (part['name'], d))
print('MOCK_RESULT: %d of %d parts off' % (bad, len(occs)))
sys.exit(1 if bad else 0)
