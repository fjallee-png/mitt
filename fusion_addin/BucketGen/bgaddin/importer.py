"""Import a BucketGen package (<TAG>_parts.json + STEP bodies) into the active Fusion design.

Same logic as the proven PL_bucket_builder script (package v4):
  * plates -> one component each: editable sketch of the flat (= cut contour), extruded to thickness, placed with a Move
    feature in the component's timeline (the occurrence stays at the origin; v3's occurrence moves were lost)
  * bent parts -> one component each, body imported from the per-part STEP (assembly coordinates). Edit bucket (a
    rebuild in the design the command runs in) cannot import there: Fusion refuses importToTarget into the running
    command's own document ('InternalValidationError : results'; Filip's Fusion test, round 40, where the command's
    other changes were then lost too). So the STEP files are imported into a scratch document, as New bucket does, and
    their bodies copied into the design as base features (TemporaryBRepManager); the scratch document is closed unsaved
  * package parameters -> User Parameters (documentation; regenerate to change)
  * at the end every part's centre of mass is compared with the package (placement check)
All package data is in mm; the Fusion API works in cm.
"""
import json
import math
import os
import re
import traceback

import adsk.core
import adsk.fusion

CM = 0.1
TOL_MM = 1.0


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


class Importer:
    def __init__(self, app, ui):
        self.app, self.ui = app, ui

    def _appearance(self, design, key, hexcol):
        name = 'BG ' + key
        try:
            existing = design.appearances.itemByName(name)
            if existing:
                return existing
            base = None
            for libname in ('Fusion Appearance Library', 'Fusion 360 Appearance Library'):
                lib = self.app.materialLibraries.itemByName(libname)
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

    def _steel(self):
        try:
            for libname in ('Fusion Material Library', 'Fusion 360 Material Library'):
                lib = self.app.materialLibraries.itemByName(libname)
                if lib:
                    m = lib.materials.itemByName('Steel')
                    if m:
                        return m
        except Exception:
            pass
        return None

    @staticmethod
    def _frame(part):
        o = [float(v) for v in part['origin']]
        ex, ey, ez = ([float(c) for c in part[k]] for k in ('ex', 'ey', 'ez'))
        n = math.sqrt(sum(c * c for c in ez))
        ez = [c / n for c in ez]
        d = sum(a * b for a, b in zip(ex, ez))
        ex = [a - d * b for a, b in zip(ex, ez)]
        n = math.sqrt(sum(c * c for c in ex))
        ex = [c / n for c in ex]
        ey2 = [ez[1] * ex[2] - ez[2] * ex[1], ez[2] * ex[0] - ez[0] * ex[2], ez[0] * ex[1] - ez[1] * ex[0]]
        if sum(a * b for a, b in zip(ey2, ey)) < 0.99:
            raise ValueError('package frame is not right-handed')
        return o, ex, ey2, ez

    def _matrix(self, part):
        o, ex, ey, ez = self._frame(part)
        m = adsk.core.Matrix3D.create()
        if not m.setWithCoordinateSystem(_pt(*o), _vec(ex), _vec(ey), _vec(ez)):
            m.setWithArray([ex[0], ey[0], ez[0], o[0] * CM, ex[1], ey[1], ez[1], o[1] * CM,
                            ex[2], ey[2], ez[2], o[2] * CM, 0.0, 0.0, 0.0, 1.0])
        return m

    @staticmethod
    def _move_body(comp, body, m):
        coll = adsk.core.ObjectCollection.create()
        coll.add(body)
        mfs = comp.features.moveFeatures
        try:
            mi = mfs.createInput2(coll)
            mi.defineAsFreeMove(m)
        except AttributeError:
            mi = mfs.createInput(coll, m)
        return mfs.add(mi)

    @staticmethod
    def _new_occ(root, part):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = part['name']
        try:
            occ.attributes.add('BucketGen', 'part', part['name'])     # so Edit bucket knows what to replace
        except Exception:
            pass
        return occ

    def build_plate(self, design, root, part, log):
        occ = self._new_occ(root, part)
        comp = occ.component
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
        st = self._steel()
        if st:
            body.material = st
        ap = self._appearance(design, part['name'][:2], part.get('color', '#888888'))
        if ap:
            body.appearance = ap
        self._move_body(comp, body, self._matrix(part))
        try:
            sk.isVisible = False
        except Exception:
            pass
        return occ

    def import_step(self, design, root, part, folder, log):
        occ = self._new_occ(root, part)
        comp = occ.component
        path = os.path.join(folder, part['file'])
        if not os.path.exists(path):
            log.append('%s: STEP file missing (%s)' % (part['name'], part['file']))
            return occ
        opts = self.app.importManager.createSTEPImportOptions(path)
        self.app.importManager.importToTarget(opts, comp)
        ap = self._appearance(design, part['name'][:2], part.get('color', '#888888'))
        st = self._steel()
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

    def scratch_bodies(self, parts, folder, log):
        """Edit bucket: imports the bent parts' STEP files into a scratch document (the import New bucket uses) and copies
        their bodies as temporary B-reps. Returns {part name: [bodies]}, or None if any part could not be read: then
        nothing in the edited design is changed."""
        steps = [p for p in parts if p['kind'] != 'plate']
        if not steps:
            return {}
        tbm = adsk.fusion.TemporaryBRepManager.get()
        out, failed = {}, []
        doc = self.app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        try:
            sd = adsk.fusion.Design.cast(self.app.activeProduct)
            sd.designType = adsk.fusion.DesignTypes.ParametricDesignType
            root = sd.rootComponent
            for part in steps:
                path = os.path.join(folder, part['file'])
                if not os.path.exists(path):
                    failed.append('%s: STEP file missing (%s)' % (part['name'], part['file']))
                    continue
                try:
                    comp = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()).component
                    self.app.importManager.importToTarget(self.app.importManager.createSTEPImportOptions(path), comp)
                    bodies = [tbm.copy(b) for b in comp.bRepBodies]
                    for o in comp.allOccurrences:              # a STEP read as a sub-assembly: bodies in comp's space
                        for b in o.component.bRepBodies:
                            tb = tbm.copy(b)
                            tbm.transform(tb, o.transform2)
                            bodies.append(tb)
                    if bodies:
                        out[part['name']] = bodies
                    else:
                        failed.append('%s: no body in %s' % (part['name'], part['file']))
                except Exception:
                    failed.append('%s: %s' % (part['name'], traceback.format_exc().splitlines()[-1]))
                adsk.doEvents()
        finally:
            try:
                doc.close(False)
            except Exception as e:
                log.append('the scratch document could not be closed (close it without saving): %s' % e)
        if failed:
            log.extend(failed)
            return None
        return out

    def add_bodies(self, design, root, part, bodies):
        """A bent part in the edited design: its copied bodies in a base feature (how B-rep goes into a parametric
        design), in assembly coordinates like the STEP import."""
        occ = self._new_occ(root, part)
        comp = occ.component
        bf = None
        if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
            bf = comp.features.baseFeatures.add()
            bf.startEdit()
        try:
            for tb in bodies:
                if bf is not None:
                    comp.bRepBodies.add(tb, bf)
                else:
                    comp.bRepBodies.add(tb)
        finally:
            if bf is not None:
                bf.finishEdit()
        if bf is not None:
            try:
                bf.name = part['name']
            except Exception:
                pass
        ap = self._appearance(design, part['name'][:2], part.get('color', '#888888'))
        st = self._steel()
        for i, b in enumerate(comp.bRepBodies):
            if i == 0:
                try:
                    b.name = part['name']
                except Exception:
                    pass
            if ap:
                b.appearance = ap
            if st:
                b.material = st
        return occ

    @staticmethod
    def _centroid_mm(occ):
        try:
            pp = occ.getPhysicalProperties(adsk.fusion.CalculationAccuracy.LowCalculationAccuracy)
        except AttributeError:
            pp = occ.physicalProperties
        c = pp.centerOfMass
        return (c.x / CM, c.y / CM, c.z / CM)

    def check_placement(self, built):
        bad, n, total = [], 0, 0
        for part, occ in built:
            ref = part.get('_check_centroid')
            if not ref or occ is None:
                continue
            total += 1
            try:
                c = self._centroid_mm(occ)
                d = math.sqrt(sum((a - b) ** 2 for a, b in zip(c, ref)))
            except Exception as e:
                bad.append('%s: could not check (%s)' % (part['name'], e))
                continue
            n += 1
            if d > TOL_MM:
                bad.append('%s: %.1f mm from its package position' % (part['name'], d))
        if bad:
            return ['Placement check FAILED for %d of %d parts:' % (len(bad), total)] + bad
        return ['Placement check: all %d parts within %.1f mm of the package positions.' % (n, TOL_MM)]

    @staticmethod
    def add_parameters(design, params, log):
        """Adds the package values as pkg_* user parameters; on a regenerate, existing ones get the new value."""
        for k, v in params.items():
            if not isinstance(v, (int, float)):
                continue
            name = re.sub(r'[^A-Za-z0-9_]', '_', 'pkg_' + k)
            unit = 'deg' if (k in ('plan', 'lean', 'det5_th1', 'bend_deg') or k.endswith('_deg')) else 'mm'
            expr = '%s %s' % (v, unit)
            try:
                p = design.userParameters.itemByName(name)
                if p:
                    if p.expression != expr:
                        p.expression = expr
                    continue
                design.userParameters.add(name, adsk.core.ValueInput.createByString(expr), unit,
                                          'BucketGen package value (documentation only; regenerate to change)')
            except Exception as e:
                log.append('parameter %s: %s' % (k, e))

    @staticmethod
    def _package_names(path):
        try:
            with open(path, encoding='utf-8') as f:
                return {p['name'] for p in json.load(f).get('parts', [])}
        except Exception:
            return set()

    def clear_design(self, design, new_names, log):
        """Removes the parts an earlier BucketGen build put in `design`, before it is rebuilt in place (Edit bucket).
        A part is recognised by its BucketGen tag, or, in a design built before the tag existed, by its name being a
        part of the old or the new package. Components the user added under other names stay."""
        names = set(new_names)
        at = design.attributes.itemByName('BucketGen', 'package')
        if at:
            names |= self._package_names(at.value)
        occs = design.rootComponent.occurrences
        old = []
        for i in range(occs.count):
            o = occs.item(i)
            tagged = False
            try:
                tagged = o.attributes.itemByName('BucketGen', 'part') is not None
            except Exception:
                pass
            if tagged or o.component.name in names:
                old.append(o)
        n = 0
        for o in old:
            try:
                o.deleteMe()
                n += 1
            except Exception as e:
                log.append('could not remove the old %s: %s' % (o.component.name, e))
        return n

    def import_package(self, path, job=None, new_document=True, progress=None, design=None):
        """Builds the package at `path` into a new design, or, given `design` (Edit bucket), replaces the BucketGen
        parts of that design in place. Returns (message lines, design)."""
        folder = os.path.dirname(path)
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        removed = copied = None
        log0 = []
        if design is not None:
            copied = self.scratch_bodies(data['parts'], folder, log0)    # before anything in the design is touched
            try:
                design.parentDocument.activate()
            except Exception:
                pass
            if copied is None:
                return (['Nothing was changed in the design: the bent parts could not be read.', '', 'Notes:'] + log0,
                        design)
            removed = self.clear_design(design, [p['name'] for p in data['parts']], log0)
        elif new_document:
            doc = self.app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
            try:
                doc.name = data.get('title', 'bucket')
            except Exception:
                pass
        if design is None:
            design = adsk.fusion.Design.cast(self.app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent
        log, built = log0, []
        self.add_parameters(design, data.get('parameters', {}), log)
        if job is not None:
            try:
                for n_, v_ in (('job', json.dumps(job, ensure_ascii=False)), ('package', path)):
                    old_ = design.attributes.itemByName('BucketGen', n_)
                    if old_:
                        old_.value = v_
                    else:
                        design.attributes.add('BucketGen', n_, v_)
            except Exception as e:
                log.append('could not store the job in the design: %s' % e)
        parts = data['parts']
        n_failed = 0
        for i, part in enumerate(parts):
            occ = None
            try:
                if part.get('placeholder'):
                    log.append('%s: placeholder (bought part envelope) imported for reference only' % part['name'])
                if part['kind'] == 'plate':
                    occ = self.build_plate(design, root, part, log)
                elif copied is not None:
                    occ = self.add_bodies(design, root, part, copied[part['name']])
                else:
                    occ = self.import_step(design, root, part, folder, log)
            except Exception:
                n_failed += 1
                log.append('%s: %s' % (part['name'], traceback.format_exc().splitlines()[-1]))
            built.append((part, occ))
            if progress:
                progress(i + 1, len(parts), part['name'])
            adsk.doEvents()
        try:
            if design.snapshots.hasPendingSnapshot:
                design.snapshots.add()
        except Exception:
            pass
        try:
            self.app.activeViewport.fit()
        except Exception:
            pass
        msg = ['Built %d parts from %s.' % (len(parts), os.path.basename(path))]
        if removed is not None:
            msg[0] = 'Regenerated in the open design: %d old parts replaced by %d from %s.' % (removed, len(parts) - n_failed,
                                                                                         os.path.basename(path))
            if n_failed:
                msg.append('%d parts FAILED (see Notes): the design is incomplete. Undo (Ctrl+Z) steps back, or Build '
                           'again.' % n_failed)
        msg += self.check_placement(built)
        if log:
            msg += ['', 'Notes:'] + log
        return msg, design
