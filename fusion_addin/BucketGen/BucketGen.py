"""BucketGen Fusion 360 add-in: type the bucket's parameters, the engine builds it, the bucket lands in a new design.

Commands (Utilities > Add-ins, promoted):
  * BucketGen: New bucket   - dialog generated from the engine's parameter registry, starting from a preset
  * BucketGen: Edit bucket  - reopens the parameters stored in the active BucketGen design; Build regenerates
                              that design in place (its BucketGen parts replaced, other components kept)
The engine runs in its own Python (settings.json: python, engine_root, out_root); see install\\install_windows.ps1.
Every build also writes STEP, cut-ready DXF flats, stycklista, quote basis and the workshop PDFs to out_root.
"""
import json
import os
import sys
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 'round 53 (2026-12-04)'
# Fusion runs every add-in in one Python: a 'bgaddin' already imported by another BucketGen folder (a second entry in
# Scripts and Add-Ins, or this one before an update) would be reused as it is. Always load this folder's own code.
for _m in [m for m in sys.modules if m == 'bgaddin' or m.startswith('bgaddin.')]:
    del sys.modules[_m]
if HERE in sys.path:
    sys.path.remove(HERE)
sys.path.insert(0, HERE)
from bgaddin import engine, dialog as dlg, importer   # noqa: E402

CMD_NEW, CMD_EDIT = 'BucketGen_New', 'BucketGen_Edit'
PANEL = 'SolidScriptsAddinsPanel'
_app = None
_ui = None
_handlers = []
_state = {}


def _msg(text, title='BucketGen'):
    if _ui:
        _ui.messageBox(text, title)


def _schema():
    if 'schema' not in _state:
        _state['settings'] = engine.settings()
        _state['schema'] = engine.schema(_state['settings'])
    return _state['schema']


class _Created(adsk.core.CommandCreatedEventHandler):
    def __init__(self, edit):
        super().__init__()
        self.edit = edit

    def notify(self, args):
        try:
            cmd = adsk.core.CommandCreatedEventArgs.cast(args).command
            schema = _schema()
            job = None
            _state['edit_design'] = None
            if self.edit:
                design = adsk.fusion.Design.cast(_app.activeProduct)
                at = design.attributes.itemByName('BucketGen', 'job') if design else None
                if not at:
                    _msg('The active design was not made by BucketGen (no stored parameters). Use "New bucket".')
                    return
                job = json.loads(at.value)
                _state['edit_design'] = design          # Build regenerates this design in place
            d = dlg.Dialog(schema, family=(job or {}).get('family'), preset=(job or {}).get('preset'), job=job,
                           lock_family=self.edit)
            d.create(cmd)
            _state['dialog'] = d
            for ev, h in ((cmd.inputChanged, _Changed()), (cmd.execute, _Execute()), (cmd.destroy, _Destroy())):
                ev.add(h)
                _handlers.append(h)
        except engine.EngineError as e:
            _msg(str(e), 'BucketGen setup')
        except Exception:
            _msg('Failed:\n' + traceback.format_exc())


class _Changed(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            a = adsk.core.InputChangedEventArgs.cast(args)
            d = _state.get('dialog')
            if not d:
                return
            inp = a.input
            if inp.id == dlg.PFX + 'family':
                if inp.selectedItem is not None:
                    d.on_family(inp.selectedItem.name)
            elif inp.id == dlg.PFX + 'preset':
                if inp.selectedItem is not None:
                    d.on_preset(inp.selectedItem.name)
            elif inp.id == dlg.PFX + 'check':
                status = a.inputs.itemById(dlg.PFX + 'status')
                status.text = 'Checking ...'
                adsk.doEvents()
                status.text = _check_text(d.read())
            else:
                d.update_visibility()
        except Exception:
            _msg('Failed:\n' + traceback.format_exc())


# how each width definition reads in a status line (the registry's width_def choices, short)
WIDTH_DEF = {'cutting': 'cutting width', 'clear_tips': 'clear between the sidoslit tips', 'clear_lip': 'inside at the lip',
             'over_sidoskar_front': 'over the sidosk\u00e4r at the svep front', 'clear_sidoslit_tips': 'clear between the sidoslit tips'}


def _volume_line(cap, approx=False):
    """ISO 7451 (1:1 heap) and the 2:1 heap that SRF and the drafts quote (filler 4); an older engine gives no 2:1."""
    s = 'Volume%s: struck %.0f l, heaped %.0f l (ISO 7451, 1:1)' % (' approx.' if approx else '', cap['struck_l'], cap['heaped_l'])
    if cap.get('heaped_2to1_l') is not None:
        s += ' / %.0f l (2:1, as the suppliers quote)' % cap['heaped_2to1_l']
    return s


def _width_line(m):
    """The widths a Check shows: a PL's three; on the VA engine (VA, tand, kabel, galler, sall) over the sidoskar (or the
    sides), between the sidoslit tips where it has them and inside at the svep front (filler 4: it showed the PL's three
    as 0.0)."""
    if 'W_cut' in m:
        return 'Cutting width %.1f | clear tips %.1f | clear at lip %.1f mm' % (m['W_cut'], m.get('clear_tips', 0), m.get('clear_lip', 0))
    parts = []
    if 'over_sidoskar_front' in m:
        parts.append('Over the %s at the front %.1f' % ('sidosk\u00e4r' if m.get('sidoskar', 1.0) else 'sides', m['over_sidoskar_front']))
    if 'clear_sidoslit_tips' in m:
        parts.append('clear between the sidoslit tips %.1f' % m['clear_sidoslit_tips'])
    if 'inner_front' in m:
        parts.append('inside at the front %.1f' % m['inner_front'])
    return ' | '.join(parts) + ' mm' if parts else 'Width %.1f mm' % m.get('width', 0)


def _check_lines(r):
    cap = r.get('capacity') or {}
    lines = [_width_line(r['meta']), 'Mass approx. %.0f kg' % r['mass_kg']]
    if cap:
        lines.append(_volume_line(cap, approx=True))
    return lines + ['! ' + w for w in r.get('warnings', [])]


def _result_head(summary):
    """The first lines of the build message: status, mass, the width as ordered and how it is measured, the volumes."""
    w, wd = summary.get('width_nominal'), summary.get('width_def')
    if w is not None:
        width = 'width %g mm (%s)' % (round(float(w), 1), WIDTH_DEF.get(wd, wd or ''))
    else:                                                            # an engine older than filler 4
        width = 'cutting width %.1f mm' % (summary.get('width') or 0)
    head = ['%s %s: %s' % (summary['tag'], summary['rev'], summary['status']), 'Mass %.1f kg, %s' % (summary['mass_kg'], width)]
    cap = summary.get('capacity') or {}
    if cap:
        head.append(_volume_line(cap))
    return head


def _check_text(job):
    s = _state['settings']
    tmp = os.path.join(s['out_root'], '_check')
    try:
        r = engine.check(s, engine.write_job(job, tmp))
    except engine.EngineError as e:
        return 'Not valid:\n' + str(e)
    return '\n'.join(_check_lines(r))


class _Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        d = _state.get('dialog')
        if not d:
            return
        prog = None
        try:
            s = _state['settings']
            job = d.read()
            out_dir = os.path.join(s['out_root'], '%s_%s' % (job['tag'], job['rev']))
            job_path = engine.write_job(job, out_dir)
            prog = _ui.createProgressDialog()
            prog.isCancelButtonShown = True
            prog.show('BucketGen', 'Building %s ...' % job['tag'], 0, 100, 0)
            steps = {'n': 0}

            def on_progress(msg):
                steps['n'] += 1
                prog.message = str(msg)[:120]
                prog.progressValue = min(60, 10 * steps['n'])
            summary = engine.build(s, job_path, out_dir, on_progress, adsk.doEvents, lambda: prog.wasCancelled)
            prog.message = 'Importing into Fusion ...'
            pkg = os.path.join(summary['out'], 'fusion', '%s_parts.json' % summary.get('file_tag', summary['tag']))

            def on_part(i, n, name):
                prog.progressValue = 60 + int(40 * i / n)
                prog.message = 'Importing %s' % name
            imp = importer.Importer(_app, _ui)
            msg, _design = imp.import_package(pkg, job=job, progress=on_part, design=_state.get('edit_design'))
            prog.hide()
            prog = None
            head = _result_head(summary)
            head.append('Checks: ' + ', '.join('%s %s' % kv for kv in summary['checks'].items()))
            for w in summary.get('warnings', []):
                head.append('! ' + w)
            head.append('Files: ' + summary['out'])
            head.append('Add-in: %s, %s' % (VERSION, os.path.realpath(HERE)))
            eng = os.path.realpath(os.path.join(s['engine_root'], 'fusion_addin', 'BucketGen'))
            if os.path.normcase(eng) != os.path.normcase(os.path.realpath(HERE)):
                head.append('! settings.json points to an engine in another folder (%s): run install\\install_windows.ps1 '
                            'from the BucketGen folder you want' % s['engine_root'])
            _msg('\n'.join(head + [''] + msg))
            if s.get('open_folder_after_build') and sys.platform == 'win32':
                os.startfile(summary['out'])
        except engine.EngineError as e:
            if prog:
                prog.hide()
            _msg('Build failed:\n' + str(e))
        except Exception:
            if prog:
                prog.hide()
            _msg('Failed:\n' + traceback.format_exc())


class _Destroy(adsk.core.CommandEventHandler):
    def notify(self, args):
        _state.pop('dialog', None)
        _state.pop('edit_design', None)


def _add_command(cmd_id, name, tip, edit):
    cd = _ui.commandDefinitions.itemById(cmd_id)
    if cd:
        cd.deleteMe()
    cd = _ui.commandDefinitions.addButtonDefinition(cmd_id, name, tip, '')
    h = _Created(edit)
    cd.commandCreated.add(h)
    _handlers.append(h)
    panel = _ui.allToolbarPanels.itemById(PANEL)
    if panel:
        old = panel.controls.itemById(cmd_id)
        if old:
            old.deleteMe()
        ctrl = panel.controls.addCommand(cd)
        try:
            ctrl.isPromoted = not edit
        except Exception:
            pass
    return cd


def _running():
    """BucketGen folders running in this Fusion (shared by every add-in, as they share one Python)."""
    if not hasattr(sys, '_bucketgen_running'):
        sys._bucketgen_running = {}
    return sys._bucketgen_running


def run(context):
    global _app, _ui
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        me = os.path.realpath(HERE)
        others = [p for p in _running() if os.path.normcase(p) != os.path.normcase(me)]
        _running()[me] = VERSION
        if others:
            _msg('Two BucketGen add-ins are running:\n  %s (%s, this one: it now owns the commands)\n%s\n\nRemove the other '
                 'one from Utilities > Add-Ins > Scripts and Add-Ins, keep the one in ...\\API\\AddIns\\BucketGen that '
                 'install_windows.ps1 links, and restart Fusion.'
                 % (me, VERSION, '\n'.join('  %s (%s)' % (p, _running()[p]) for p in others)))
        _add_command(CMD_NEW, 'BucketGen: New bucket', 'Type the parameters; the engine builds the bucket into a new design.', False)
        _add_command(CMD_EDIT, 'BucketGen: Edit bucket', 'Reopen the parameters of the active BucketGen design and regenerate.', True)
    except Exception:
        if _ui:
            _ui.messageBox('BucketGen failed to start:\n' + traceback.format_exc())


def stop(context):
    try:
        panel = _ui.allToolbarPanels.itemById(PANEL) if _ui else None
        for cmd_id in (CMD_NEW, CMD_EDIT):
            if panel:
                c = panel.controls.itemById(cmd_id)
                if c:
                    c.deleteMe()
            cd = _ui.commandDefinitions.itemById(cmd_id) if _ui else None
            if cd:
                cd.deleteMe()
        _handlers.clear()
        _state.clear()
        _running().pop(os.path.realpath(HERE), None)
    except Exception:
        pass
