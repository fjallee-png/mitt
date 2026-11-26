import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.environ.get('PLB_DATA', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'data'))
import sys, itertools, json; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from plb_bent import *
final = dict(final); _sf = transform(sidab_fab, FINAL); final["03 Sida H"] = _sf; final["03 Sida V"] = mirror_x(_sf)
from cad import volume, bbox
names=list(final.keys()); out=[]
bb={k:bbox(v) for k,v in final.items()}
for a,b_ in itertools.combinations(names,2):
    (a0,a1),(b0,b1)=bb[a],bb[b_]
    if (a1<b0-1).any() or (b1<a0-1).any(): continue
    v=volume(common(final[a],final[b_]))
    if v>50: out.append((a,b_,round(v/1000,2)))
out.sort(key=lambda r:-r[2])
for r in out: print('%-22s %-22s %7.2f cm3'%r)
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else 'clash.json','w'),ensure_ascii=False)
