"""Stricter Fusion API mock: real matrices, strict setWithCoordinateSystem, occurrence moves dropped like an
uncaptured parametric move, Move features applied, centres of mass computed from sketch + extrude + move."""
import math, json, sys
CALLS = []
# The design whose command is executing (set by addin_mock while a command's execute handler runs). Fusion refuses
# importToTarget into that design: the import runs a command of its own (Filip's Fusion test, round 40; Autodesk forum
# 'RuntimeError: 2 : InternalValidationError : results').
CMD = {'design': None}
class _E:
    def __init__(self, **k): self.__dict__.update(k)
class Point3D:
    def __init__(s, x, y, z): s.x, s.y, s.z = x, y, z
    @staticmethod
    def create(x, y, z): return Point3D(x, y, z)
class Vector3D:
    @staticmethod
    def create(x, y, z): v = Vector3D(); v.x, v.y, v.z = x, y, z; return v
class Matrix3D:
    def __init__(s): s.c = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
    @staticmethod
    def create(): return Matrix3D()
    def setWithCoordinateSystem(s, o, x, y, z):
        ax = [(x.x, x.y, x.z), (y.x, y.y, y.z), (z.x, z.y, z.z)]
        for a in ax:
            if abs(math.sqrt(sum(c * c for c in a)) - 1) > 1e-9: CALLS.append(('setWCS_fail', 'not unit')); return False
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(sum(p * q for p, q in zip(ax[i], ax[j]))) > 1e-9: CALLS.append(('setWCS_fail', 'not orthogonal')); return False
        s.c = [x.x, y.x, z.x, o.x, x.y, y.y, z.y, o.y, x.z, y.z, z.z, o.z, 0, 0, 0, 1.0]; return True
    def setWithArray(s, a): s.c = [float(v) for v in a]; CALLS.append(('setWithArray',)); return True
    def apply(s, p):
        c = s.c; return (c[0] * p[0] + c[1] * p[1] + c[2] * p[2] + c[3], c[4] * p[0] + c[5] * p[1] + c[6] * p[2] + c[7],
                         c[8] * p[0] + c[9] * p[1] + c[10] * p[2] + c[11])
class ObjectCollection(list):
    @staticmethod
    def create(): return ObjectCollection()
    def add(s, o): s.append(o); return True
class ValueInput:
    @staticmethod
    def createByReal(v): return _E(real=v)
    @staticmethod
    def createByString(v): return _E(string=v)
class Color:
    @staticmethod
    def create(r, g, b, a): return (r, g, b, a)
class ColorProperty:
    @staticmethod
    def cast(o): return None
class DialogResults: DialogOK = 1
class DocumentTypes: FusionDesignDocumentType = 0
class _Dlg:
    title = ''; filter = ''; filename = sys.argv[1]
    def showOpen(s): return 1
class _Prog:
    progressValue = 0
    def show(s, *a): pass
    def hide(s): pass
MSG = []
class _UI:
    def createFileDialog(s): return _Dlg()
    def createProgressDialog(s): return _Prog()
    def messageBox(s, m): MSG.append(m); print('MESSAGEBOX:\n' + m)
class _Coll(list):
    @property
    def count(s): return len(s)
    def item(s, i): return s[i]
    def itemByName(s, n): return None
class _Libs:
    def itemByName(s, n): return None
class _Imp:
    def createSTEPImportOptions(s, p): CALLS.append(('step', p)); return _E(path=p)
    def importToTarget(s, o, t):
        import os
        if CMD['design'] is not None and getattr(t, '_design', None) is CMD['design']:
            CALLS.append(('import_refused', o.path))
            raise RuntimeError('2 : InternalValidationError : results')
        root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
        if root not in sys.path:
            sys.path.insert(0, root)                       # repo root: the engine's own STEP reader
        from bucketgen.geom.occ_util import read_step
        from bucketgen.geom.cad import centroid
        t._step_centroid = [v * 0.1 for v in centroid(read_step(o.path))]     # mm -> cm, absolute coordinates
        from . import fusion
        t.bRepBodies.append(fusion._StepBody(t._step_centroid))
        return True
class Application:
    _inst = None
    @staticmethod
    def get():
        if Application._inst is None: Application._inst = Application()
        return Application._inst
    def __init__(s):
        s.userInterface = _UI(); s.materialLibraries = _Libs(); s.importManager = _Imp()
        from . import fusion
        s.activeProduct = fusion._Design(); s.documents = _E(add=lambda t: None); s.activeViewport = _E(fit=lambda: None)
