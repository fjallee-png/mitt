from .core import _E, _Coll, CALLS, Matrix3D, Point3D
class FeatureOperations: NewBodyFeatureOperation = 0
class DesignTypes: ParametricDesignType = 1; DirectDesignType = 0
class CalculationAccuracy: LowCalculationAccuracy = 0
class _SP:
    def __init__(s, p): s.p = p
class _Line:
    def __init__(s, a, b, sk):
        pa = a.p if isinstance(a, _SP) else a; pb = b.p if isinstance(b, _SP) else b
        s.startSketchPoint = a if isinstance(a, _SP) else _SP(a); s.endSketchPoint = b if isinstance(b, _SP) else _SP(b)
        if ((pa.x - pb.x) ** 2 + (pa.y - pb.y) ** 2) ** 0.5 < 1e-6: raise RuntimeError('zero-length line')
        if not isinstance(a, _SP): sk.loops.append([])          # fresh start point -> new loop
        sk.loops[-1].append((pa.x, pa.y))
class _Lines:
    def __init__(s, sk): s.sk = sk
    def addByTwoPoints(s, a, b): return _Line(a, b, s.sk)
class _Circles:
    def __init__(s, sk): s.sk = sk
    def addByCenterRadius(s, c, r): s.sk.circles.append((c.x, c.y, r))
class _Prof:
    def __init__(s, a): s.a = a
    def areaProperties(s, acc=0): return _E(area=s.a)
def _area_c(P):
    a = cx = cy = 0.0
    for i in range(len(P)):
        x0, y0 = P[i]; x1, y1 = P[(i + 1) % len(P)]; cr = x0 * y1 - x1 * y0; a += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr
    a /= 2; return abs(a), (cx / (6 * a), cy / (6 * a))
class _Sketch:
    def __init__(s): s.loops = []; s.circles = []; s.name = ''; s.isComputeDeferred = False; s.isVisible = True
    @property
    def sketchCurves(s): return _E(sketchLines=_Lines(s), sketchCircles=_Circles(s))
    @property
    def profiles(s): return _Coll([_Prof(1.0), _Prof(0.1)]) if s.loops else _Coll()
class _Body:
    def __init__(s, comp, t): s.comp = comp; s.t = t; s.name = ''; s.material = None; s.appearance = None; s.M = Matrix3D()
class _Ext:
    def __init__(s, comp): s.comp = comp
    def addSimple(s, prof, dist, op):
        assert dist.real > 0, 'non-positive extrude'
        b = _Body(s.comp, dist.real); s.comp._bodies.append(b); CALLS.append(('extrude', dist.real))
        return _E(bodies=_Coll([b]))
class _MoveIn:
    def __init__(s, coll): s.coll = coll; s.m = None
    def defineAsFreeMove(s, m): s.m = m; return True
class _Moves:
    def createInput2(s, coll): return _MoveIn(coll)
    def add(s, mi):
        assert mi.m is not None, 'move without transform'
        for b in mi.coll: b.M = mi.m
        CALLS.append(('move',)); return _E()
class _StepBody:
    """A B-rep body known by its centre of mass (cm, design coordinates): a STEP import's body or a body added from a
    temporary copy."""
    def __init__(s, c): s._c = list(c); s.name = ''; s.material = None; s.appearance = None
class _BaseFeature:
    def __init__(s): s._editing = False; s.name = ''
    def startEdit(s): s._editing = True; return True
    def finishEdit(s): s._editing = False; return True
class _BaseFeatures:
    def add(s): CALLS.append(('base_feature',)); return _BaseFeature()
class _Bodies(_Coll):
    def __init__(s, comp): super().__init__(); s.comp = comp
    def add(s, tb, bf=None):
        d = s.comp._design
        if d is not None and d.designType != DesignTypes.DirectDesignType:
            assert bf is not None and bf._editing, 'parametric design: a B-rep body goes in through a base feature being edited'
        b = _StepBody(tb._c); s.append(b); s.comp._step_centroid = list(tb._c); CALLS.append(('body_add',)); return b
class _TBM:
    def copy(s, b): return _StepBody(b._c)
    def transform(s, tb, m): tb._c = list(m.apply(tb._c)); return True
class TemporaryBRepManager:
    _inst = _TBM()
    @staticmethod
    def get(): return TemporaryBRepManager._inst
class _Comp:
    def __init__(s, design=None):
        s.name = ''; s._bodies = []; s._sk = []; s.xYConstructionPlane = None; s._step_centroid = None; s._design = design
        def add_sk(pl): k = _Sketch(); s._sk.append(k); return k
        s.sketches = _E(add=add_sk)
        s.features = _E(extrudeFeatures=_Ext(s), moveFeatures=_Moves(), baseFeatures=_BaseFeatures())
        s.allOccurrences = _Coll(); s.bRepBodies = _Bodies(s)
class _Attrs0(dict):
    def add(s, g, n, v): s[(g, n)] = _E(name=n, value=v); return s[(g, n)]
    def itemByName(s, g, n): return s.get((g, n))
class _Occ:
    def __init__(s, m, parent=None):
        s.component = _Comp(parent._design if parent is not None else None); s._M = m; s._parent = parent; s.attributes = _Attrs0()
    def deleteMe(s):
        s._parent.remove(s); CALLS.append(('occ_delete', s.component.name)); return True
    @property
    def transform2(s): return s._M
    @transform2.setter
    def transform2(s, m): CALLS.append(('occ_move_dropped',))   # uncaptured parametric move: lost on the next compute
    def getPhysicalProperties(s, acc):
        c = s.component
        if c._step_centroid is not None: return _E(centerOfMass=Point3D(*c._step_centroid))
        sk = c._sk[0]; b = c._bodies[0]
        polys = [(_area_c(L)) for L in sk.loops]
        outer = max(range(len(polys)), key=lambda i: polys[i][0])
        A = polys[outer][0]; mx = A * polys[outer][1][0]; my = A * polys[outer][1][1]
        for i, (a, cc) in enumerate(polys):
            if i != outer: A -= a; mx -= a * cc[0]; my -= a * cc[1]
        for x, y, r in sk.circles:
            a = math.pi * r * r; A -= a; mx -= a * x; my -= a * y
        loc = (mx / A, my / A, b.t / 2)
        w = s._M.apply(b.M.apply(loc))
        return _E(centerOfMass=Point3D(*w))
import math
class _Occs(_Coll):
    def __init__(s, design=None): super().__init__(); s._design = design
    def addNewComponent(s, m): o = _Occ(m, s); s.append(o); CALLS.append(('occ', o)); return o
class _Param:
    def __init__(s, coll, n, expr, u): s._coll = coll; s.name = n; s.expression = expr; s.unit = u
    def deleteMe(s): s._coll.remove(s); return True
class _Params(_Coll):
    def add(s, n, v, u, c): CALLS.append(('param', n, v.string, u)); p = _Param(s, n, v.string, u); s.append(p); return p
    def itemByName(s, n): return next((p for p in s if p.name == n), None)
class _Design:
    def __init__(s):
        s.rootComponent = _E(occurrences=_Occs(s), name=''); s.userParameters = _Params(); s.appearances = _Coll(); s.designType = None
        s.snapshots = _E(add=lambda: None, hasPendingSnapshot=False)
    @staticmethod
    def cast(o): return o
Design = _Design
