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
        assert 'PL1900_S70 r1:' in msg and 'Placement check: all 15 parts within 1.0 mm' in msg, msg
        out = tmp_path / 'builds' / 'PL1900_S70_r1'
        for f in ('PL1900_S70_r1.step', 'PL1900_S70_r1_flats.zip', 'PL1900_S70_r1_fusion.zip', 'PL1900_S70_r1_bockunderlag.pdf',
                  'PL1900_S70_r1_sammanstallning.pdf', 'PL1900_S70_r1_job.json'):
            assert (out / f).exists(), f
        # ---- Edit bucket: parameters come back from the design
        cmd2 = addin_mock.Command()
        ui.commandDefinitions['BucketGen_Edit'].commandCreated.fire(addin_mock._Input('a', 'a', command=cmd2))
        assert cmd2.commandInputs.itemById('bg_width').value == 1900.0
        assert cmd2.commandInputs.itemById('bg_tag').value == 'PL1900_S70'
        BG.stop(None)
    finally:
        os.remove(os.path.join(ADDIN, 'settings.json'))
