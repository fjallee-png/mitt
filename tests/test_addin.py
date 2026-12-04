"""Drives the BucketGen Fusion add-in against the extended API mock, like a user would:
open 'New bucket', pick a preset, change the width, press Check, press Build (real engine run), then 'Edit bucket'.
Run:  python -m pytest tests/test_addin.py -q        (~40 s: one full build)"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDIN = os.path.join(ROOT, 'fusion_addin', 'BucketGen')


def test_addin_new_check_build_edit(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, 'bucketgen', 'testing'))
    import addin_mock
    ui = addin_mock.install()
    import adsk.core as core
    settings = dict(python=sys.executable, engine_root=ROOT, out_root=str(tmp_path / 'builds'), open_folder_after_build=False)
    with open(os.path.join(ADDIN, 'settings.json'), 'w', encoding='utf-8') as fh:
        json.dump(settings, fh)
    try:
        spec = importlib.util.spec_from_file_location('BucketGen', os.path.join(ADDIN, 'BucketGen.py'))
        BG = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(BG)
        BG.run(None)
        assert set(ui.commandDefinitions) == {'BucketGen_New', 'BucketGen_Edit'}
        assert ui.allToolbarPanels.itemById(BG.PANEL).controls.itemById('BucketGen_New').isPromoted
        # ---- open the dialog
        cmd = addin_mock.Command()
        ui.commandDefinitions['BucketGen_New'].commandCreated.fire(addin_mock._Input('a', 'a', command=cmd))
        ins = cmd.commandInputs
        assert cmd.okButtonText == 'Build'
        preset = ins.itemById('bg_preset')
        preset.select('PL1600_S60')
        cmd.inputChanged.fire(addin_mock._Input('e', 'e', input=preset, inputs=ins))
        ear = ins.itemById('bg_coupler__ear_inside')
        pin = ins.itemById('bg_coupler__pin_cc')
        assert ear.isVisible is False and pin.isVisible and float(pin.value) == 480.25    # 'when' rule: S70 ear spacing hidden on S60
        # (pin centres are optional since round 11: a text field, blank = the S class's value)
        preset.select('PL1800_S70')
        cmd.inputChanged.fire(addin_mock._Input('e', 'e', input=preset, inputs=ins))
        width = ins.itemById('bg_width')
        assert width.value == 1800.0                                     # preset value applied
        assert ear.isVisible and pin.isVisible and float(pin.value) == 600.25   # pin centres on both couplers (Filip, round 8)
        width.value = 1900.0
        ins.itemById('bg_tag').value = 'PL1900_S70'
        cmd.inputChanged.fire(addin_mock._Input('e', 'e', input=width, inputs=ins))
        # ---- Check
        chk = ins.itemById('bg_check')
        cmd.inputChanged.fire(addin_mock._Input('e', 'e', input=chk, inputs=ins))
        status = ins.itemById('bg_status').text
        assert 'clear tips 1900.0' in status and 'Mass approx.' in status, status
        # ---- Build
        cmd.execute.fire(addin_mock._Input('e', 'e', command=cmd))
        msg = core.MSG[-1]
        assert 'PL1900_S70 r1:' in msg and 'Placement check: all 23 parts within 1.0 mm' in msg, msg   # 15 + 8 wear ribs (Filip round 31)
        assert 'Add-in: %s, %s' % (BG.VERSION, os.path.realpath(ADDIN)) in msg and 'another folder' not in msg, msg
        out = tmp_path / 'builds' / 'PL1900_S70_r1'
        for f in ('PL1900_S70_r1.step', 'PL1900_S70_r1_flats.zip', 'PL1900_S70_r1_fusion.zip', 'PL1900_S70_r1_bockunderlag.pdf',
                  'PL1900_S70_r1_sammanstallning.pdf', 'PL1900_S70_r1_job.json'):
            assert (out / f).exists(), f
        # ---- Edit bucket: parameters come back from the design
        cmd2 = addin_mock.Command()
        ui.commandDefinitions['BucketGen_Edit'].commandCreated.fire(addin_mock._Input('a', 'a', command=cmd2))
        assert cmd2.commandInputs.itemById('bg_width').value == 1900.0
        assert cmd2.commandInputs.itemById('bg_tag').value == 'PL1900_S70'
        # ---- Edit -> Build regenerates the open design in place (Filip's Fusion test, step 2): no new document, the
        # old parts replaced, a component the user added kept, the stored job and the pkg_ parameters updated
        app = core.Application.get()
        design = app.activeProduct
        n_docs = len(app.documents_added)
        root = design.rootComponent.occurrences
        assert root.count == 23
        w_cut0 = design.userParameters.itemByName('pkg_W_cut').expression
        mine = root.addNewComponent(core.Matrix3D.create())
        mine.component.name = 'Filip: lifting eye'
        app.activeProduct = core._E()                        # another document active meanwhile: Build must still use the edited one
        w2 = cmd2.commandInputs.itemById('bg_width')
        w2.value = 1850.0
        cmd2.inputChanged.fire(addin_mock._Input('e', 'e', input=w2, inputs=cmd2.commandInputs))
        core.CALLS.clear()
        cmd2.execute.fire(addin_mock._Input('e', 'e', command=cmd2))
        msg = core.MSG[-1]
        assert 'Regenerated in the open design: 23 old parts replaced by 23' in msg and 'Placement check: all 23 parts' in msg, msg
        assert 'FAILED' not in msg and 'Notes:' not in msg, msg
        # Fusion refuses importToTarget into the running command's own design (round 40): the STEP parts go through one
        # scratch document, closed unsaved, and come in as base-feature bodies
        assert not [c for c in core.CALLS if c[0] == 'import_refused']
        scratch = app.documents_added[n_docs:]
        assert len(scratch) == 1 and scratch[0].parentDocument._closed, scratch
        assert app.activeProduct is design
        with open(out / 'fusion' / 'PL1900_S70_parts.json', encoding='utf-8') as fh:
            n_bent = sum(1 for p_ in json.load(fh)['parts'] if p_['kind'] != 'plate')       # svep, tak, sidor, 05, keps, ribs
        assert n_bent == 14
        assert sum(1 for c in core.CALLS if c[0] == 'step') == n_bent
        assert sum(1 for c in core.CALLS if c[0] == 'base_feature') == n_bent
        assert root.count == 24 and mine in list(root)
        assert json.loads(design.attributes.itemByName('BucketGen', 'job').value)['width'] == 1850.0
        w_cut1 = design.userParameters.itemByName('pkg_W_cut').expression
        assert abs(float(w_cut0.split()[0]) - float(w_cut1.split()[0]) - 50.0) < 0.5, (w_cut0, w_cut1)
        BG.stop(None)
    finally:
        os.remove(os.path.join(ADDIN, 'settings.json'))


def test_dialog_round_trips_every_preset():
    """Every preset of every family opens in the dialog and reads back unchanged for each dialog key (blank optional
    fields stay blank: e.g. the tandskopa's automatic tooth count must not become a number)."""
    import subprocess
    sys.path.insert(0, os.path.join(ROOT, 'bucketgen', 'testing'))
    import addin_mock
    addin_mock.install()
    sys.path.insert(0, ADDIN)
    from bgaddin import dialog as dlg
    schema = json.loads(subprocess.run([sys.executable, '-m', 'bucketgen', 'schema'], cwd=ROOT, capture_output=True, text=True,
                                       check=True).stdout)
    for fam, F in schema['families'].items():
        for pre, base in F['presets'].items():
            d = dlg.Dialog(schema, family=fam, preset=pre)
            d.create(addin_mock.Command())
            job = d.read()
            for p in F['params']:
                a, b = dlg._get(base, p['key']), dlg._get(job, p['key'])
                if isinstance(a, float) or isinstance(b, float):
                    assert a is not None and b is not None and abs(float(a) - float(b)) < 1e-9, (fam, pre, p['key'], a, b)
                else:
                    assert a == b, (fam, pre, p['key'], a, b)


def test_edit_changes_nothing_when_a_bent_part_cannot_be_read(tmp_path):
    """Round 40: Edit bucket reads the bent parts first, in a scratch document; if one cannot be read, the edited design
    is left exactly as it was (parts, stored job, parameters) and the scratch document is closed."""
    sys.path.insert(0, os.path.join(ROOT, 'bucketgen', 'testing'))
    import addin_mock
    addin_mock.install()
    import adsk.core as core
    sys.path.insert(0, ADDIN)
    from bgaddin import importer
    app = core.Application.get()
    app.documents.add(0)
    design = app.activeProduct
    old = design.rootComponent.occurrences.addNewComponent(core.Matrix3D.create())
    old.component.name = '01 Svep'
    old.attributes.add('BucketGen', 'part', '01 Svep')
    design.attributes.add('BucketGen', 'job', '{"width": 1600}')
    pkg = tmp_path / 'Ö_parts.json'
    pkg.write_text(json.dumps({'parts': [{'name': '01 Svep', 'kind': 'step', 'file': 'saknas_ö.step'}],
                               'parameters': {'W_cut': 1851.3}}), encoding='utf-8')
    core.CMD['design'] = design                 # as inside the Edit command's execute
    try:
        msg, d = importer.Importer(app, app.userInterface).import_package(str(pkg), job={'width': 1800}, design=design)
    finally:
        core.CMD['design'] = None
    assert d is design and msg[0].startswith('Nothing was changed') and any('STEP file missing' in m for m in msg), msg
    assert list(design.rootComponent.occurrences) == [old]
    assert design.attributes.itemByName('BucketGen', 'job').value == '{"width": 1600}'
    assert design.userParameters.itemByName('pkg_W_cut') is None
    assert app.activeProduct is design and app.documents_added[-1] is not design
    assert app.documents_added[-1].parentDocument._closed


def test_addin_loads_its_own_code_and_warns_of_a_second_copy(tmp_path):
    """Filip (2026-12-04): Fusion listed two BucketGen add-ins. They share one Python, so a 'bgaddin' imported by the other
    folder must not be reused, and a second running copy is reported with both folders."""
    import types
    sys.path.insert(0, os.path.join(ROOT, 'bucketgen', 'testing'))
    import addin_mock
    addin_mock.install()
    import adsk.core as core
    stale = types.ModuleType('bgaddin')
    stale.__path__ = [str(tmp_path)]
    sys.modules['bgaddin'] = stale                      # as left by another BucketGen folder
    sys.modules['bgaddin.importer'] = types.ModuleType('bgaddin.importer')
    spec = importlib.util.spec_from_file_location('BucketGen_t', os.path.join(ADDIN, 'BucketGen.py'))
    BG = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(BG)
    assert os.path.realpath(BG.importer.__file__).startswith(os.path.realpath(ADDIN))
    assert hasattr(BG.importer.Importer, 'scratch_bodies')            # the round 40 Edit fix
    other = os.path.join(str(tmp_path), 'API', 'BucketGen')
    BG._running()[other] = 'round 30'
    n = len(core.MSG)
    try:
        BG.run(None)
        assert len(core.MSG) == n + 1 and 'Two BucketGen add-ins are running' in core.MSG[-1], core.MSG[n:]
        assert other in core.MSG[-1] and os.path.realpath(ADDIN) in core.MSG[-1]
        BG.stop(None)
        assert os.path.realpath(ADDIN) not in BG._running()
    finally:
        BG._running().pop(other, None)
