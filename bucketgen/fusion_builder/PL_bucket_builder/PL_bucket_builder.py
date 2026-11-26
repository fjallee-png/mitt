"""PL bucket builder for Fusion 360 (package v4).

Builds a bucket assembly from a <TAG>_parts.json package made by the DXF-to-3D skill:
  * plate parts  -> one component each: an editable sketch of the flat (= cut contour), extruded to thickness, then put in
                    place with a Move feature in the timeline (the component itself stays at the origin)
  * bent parts   -> one component each, body imported from the per-part STEP in the same folder (assembly coordinates)
  * package parameters -> User Parameters (documentation of the design rules used)
After building, every part's centre of mass is compared with the package and the result is shown in the final message.

v4 fix: v3 placed plates by moving their occurrences. In a parametric design that move is only kept once a position snapshot
is captured, and building the next part dropped it, so the plates stayed at the origin lying in their flat frames.
Plates are now placed by a Move feature in each component's timeline instead, which recomputes with the part.

Run: Utilities > Scripts and Add-Ins > + (link this folder) > Run, then pick the *_parts.json file.
All package data is in mm; the Fusion API works in cm, so everything is scaled by 0.1 here.
"""
import adsk.core, adsk.fusion, traceback, json, os, re, math

CM = 0.1
TOL_MM = 1.0          # placement check tolerance
_app = None
_ui = None


def _pt(x, y, z=0.0):
    return adsk.core.Point3D.create(x * CM, y * CM, z * CM)


def _vec(v):
    return adsk.core.Vector3D.create(float(v[0]), float(v[1]), float(v[2]))


def _clean_loop(loop, min_seg=0.05):
    pts = [tuple(p) for p in loop]
    if len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or ((p[0] - out[-1][0]) ** 2 + (p[1] - out[-1][1]) ** 2) ** 0.5 >= min_seg:
            out.append(p)
    if len(out) > 2 and ((out[0][0] - out[-1][0]) ** 2 + (out[0][1] - out[-1][1]) ** 2) ** 0.5 < min_seg:
        out.pop()
    return out


def _appearance(design, key, hexcol):
    """Colour per Det. number; silently skipped if the appearance library is not found."""
    name = 'PL ' + key
    try:
        existing = design.appearances.itemByName(name)
        if existing:
            return existing
        base = None
        for libname in ('Fusion Appearance Library', 'Fusion 360 Appearance Library'):
            lib = _app.materialLibraries.itemByName(libname)
            if lib:
                for cand in ('Paint - Enamel Glossy (Grey)', 'Paint - Enamel Glossy (Gray)', 'Steel - Satin'):
                    base = lib.appearances.itemByName(cand)
                    if base:
                        break
            if base:
                break
        if not base:
            return None
        app_ = design.appearances.addByCopy(base, name)
        h = hexcol.lstrip('#')
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        for i in range(app_.appearanceProperties.count):
            prop = app_.appearanceProperties.item(i)
            cp = adsk.core.ColorProperty.cast(prop)
            if cp and prop.name.lower() in ('color', 'colour', 'diffuse color'):
                cp.value = adsk.core.Color.create(r, g, b, 255)
                break
        return app_
    except Exception:
        return None


def _steel(design):
    try:
        for libname in ('Fusion Material Library', 'Fusion 360 Material Library'):
            lib = _app.materialLibraries.itemByName(libname)
            if lib:
                m = lib.materials.itemByName('Steel')
                if m:
                    return m
    except Exception:
        pass
    return None


def _frame(part):
    """Exact right-handed orthonormal frame from the package (its axes are rounded to 6 decimals)."""
    o = [float(v) for v in part['origin']]
    ex, ey, ez = ([float(c) for c in part[k]] for k in ('ex', 'ey', 'ez'))
    n = math.sqrt(sum(c * c for c in ez)); ez = [c / n for c in ez]
    d = sum(a * b for a, b in zip(ex, ez)); ex = [a - d * b for a, b in zip(ex, ez)]
    n = math.sqrt(sum(c * c for c in ex)); ex = [c / n for c in ex]
    ey2 = [ez[1] * ex[2] - ez[2] * ex[1], ez[2] * ex[0] - ez[0] * ex[2], ez[0] * ex[1] - ez[1] * ex[0]]
    if sum(a * b for a, b in zip(ey2, ey)) < 0.99:
        raise ValueError('package frame is not right-handed')
    return o, ex, ey2, ez


def _matrix(part):
    o, ex, ey, ez = _frame(part)
    m = adsk.core.Matrix3D.create()
    if not m.setWithCoordinateSystem(_pt(*o), _vec(ex), _vec(ey), _vec(ez)):
        m.setWithArray([ex[0], ey[0], ez[0], o[0] * CM,
                        ex[1], ey[1], ez[1], o[1] * CM,
                        ex[2], ey[2], ez[2], o[2] * CM,
                        0.0, 0.0, 0.0, 1.0])
    return m


def _move_body(comp, body, m):
    coll = adsk.core.ObjectCollection.create()
    coll.add(body)
    mfs = comp.features.moveFeatures
    try:
        mi = mfs.createInput2(coll)
        mi.defineAsFreeMove(m)
    except AttributeError:          # older API
        mi = mfs.createInput(coll, m)
    return mfs.add(mi)


def build_plate(design, root, part, log):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())   # occurrence stays at the origin
    comp = occ.component
    comp.name = part['name']
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = 'Flat ' + part['name']
    sk.isComputeDeferred = True
    lines = sk.sketchCurves.sketchLines
    for loop in part['loops']:
        pts = _clean_loop(loop)
        if len(pts) < 3:
            continue
        first = prev = None
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            start = prev.endSketchPoint if prev else _pt(a[0], a[1])
            end = first.startSketchPoint if i == n - 1 else _pt(b[0], b[1])
            ln = lines.addByTwoPoints(start, end)
            if i == 0:
                first = ln
            prev = ln
    for cx, cy, r in part.get('circles', []):
        sk.sketchCurves.sketchCircles.addByCenterRadius(_pt(cx, cy), r * CM)
    sk.isComputeDeferred = False
    if sk.profiles.count == 0:
        log.append('%s: no closed profile in sketch, skipped extrude' % part['name'])
        return occ
    profs = [sk.profiles.item(i) for i in range(sk.profiles.count)]
    prof = max(profs, key=lambda p: p.areaProperties(adsk.fusion.CalculationAccuracy.LowCalculationAccuracy).area)
    dist = adsk.core.ValueInput.createByReal(float(part['extrude']) * CM)
    ext = comp.features.extrudeFeatures.addSimple(prof, dist, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    body = ext.bodies.item(0)
    body.name = part['name']
    st = _steel(design)
    if st:
        body.material = st
    ap = _appearance(design, part['name'][:2], part.get('color', '#888888'))
    if ap:
        body.appearance = ap
    _move_body(comp, body, _matrix(part))
    try:
        sk.isVisible = False        # the flat stays at the origin; show it to edit, the part follows
    except Exception:
        pass
    return occ


def import_step(design, root, part, folder, log):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = part['name']
    path = os.path.join(folder, part['file'])
    if not os.path.exists(path):
        log.append('%s: STEP file missing (%s)' % (part['name'], part['file']))
        return occ
    opts = _app.importManager.createSTEPImportOptions(path)
    _app.importManager.importToTarget(opts, comp)
    ap = _appearance(design, part['name'][:2], part.get('color', '#888888'))
    st = _steel(design)
    for occ2 in comp.allOccurrences:
        for b in occ2.component.bRepBodies:
            if ap:
                b.appearance = ap
            if st:
                b.material = st
    for b in comp.bRepBodies:
        if ap:
            b.appearance = ap
        if st:
            b.material = st
    return occ


def _centroid_mm(occ):
    try:
        pp = occ.getPhysicalProperties(adsk.fusion.CalculationAccuracy.LowCalculationAccuracy)
    except AttributeError:
        pp = occ.physicalProperties
    c = pp.centerOfMass
    return (c.x / CM, c.y / CM, c.z / CM)


def check_placement(built):
    """built: list of (part, occurrence). Returns message lines."""
    bad, n = [], 0
    for part, occ in built:
        ref = part.get('_check_centroid')
        if not ref or occ is None:
            continue
        try:
            c = _centroid_mm(occ)
            d = math.sqrt(sum((a - b) ** 2 for a, b in zip(c, ref)))
        except Exception as e:
            bad.append('%s: could not check (%s)' % (part['name'], e))
            continue
        n += 1
        if d > TOL_MM:
            bad.append('%s: %.1f mm from its package position' % (part['name'], d))
    if bad:
        return ['Placement check FAILED for %d of %d parts:' % (len(bad), n)] + bad
    return ['Placement check: all %d parts within %.1f mm of the package positions.' % (n, TOL_MM)]


def add_parameters(design, params, log):
    for k, v in params.items():
        if not isinstance(v, (int, float)):
            continue
        name = re.sub(r'[^A-Za-z0-9_]', '_', 'pkg_' + k)
        try:
            if design.userParameters.itemByName(name):
                continue
            unit = 'deg' if (k in ('plan', 'lean', 'det5_th1', 'bend_deg') or k.endswith('_deg')) else 'mm'
            expr = '%s %s' % (v, unit)
            design.userParameters.add(name, adsk.core.ValueInput.createByString(expr), unit,
                                      'From DXF-to-3D package (documentation only; rebuild package to change)')
        except Exception as e:
            log.append('parameter %s: %s' % (k, e))


def run(context):
    global _app, _ui
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        dlg = _ui.createFileDialog()
        dlg.title = 'Select *_parts.json'
        dlg.filter = 'Parts package (*.json)'
        if dlg.showOpen() != adsk.core.DialogResults.DialogOK:
            return
        path = dlg.filename
        folder = os.path.dirname(path)
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        _app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(_app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent
        log, built = [], []
        add_parameters(design, data.get('parameters', {}), log)
        prog = _ui.createProgressDialog()
        prog.show('Building ' + data.get('title', 'bucket'), '%v / %m parts', 0, len(data['parts']), 0)
        for i, part in enumerate(data['parts']):
            occ = None
            try:
                if part['kind'] == 'plate':
                    occ = build_plate(design, root, part, log)
                else:
                    occ = import_step(design, root, part, folder, log)
            except Exception:
                log.append('%s: %s' % (part['name'], traceback.format_exc().splitlines()[-1]))
            built.append((part, occ))
            prog.progressValue = i + 1
            adsk.doEvents()
        prog.hide()
        try:
            if design.snapshots.hasPendingSnapshot:
                design.snapshots.add()
        except Exception:
            pass
        _app.activeViewport.fit()
        msg = ['Built %d parts from %s.' % (len(data['parts']), os.path.basename(path))]
        msg += check_placement(built)
        if log:
            msg += ['', 'Notes:'] + log
        _ui.messageBox('\n'.join(msg))
    except Exception:
        if _ui:
            _ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
