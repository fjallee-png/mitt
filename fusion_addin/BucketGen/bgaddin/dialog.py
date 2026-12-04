"""Builds the BucketGen command dialog from the engine's parameter registry (python -m bucketgen schema).

Nothing about the bucket is hard-coded here: every field, unit, range, choice, tab and group comes from
bucketgen/params/<family>.yaml, so a new family or parameter appears in the dialog without touching the add-in.
Numeric fields are unitless spinners labelled with their unit (mm, deg ...) to avoid Fusion's internal-unit conversions.
"""
import copy

import adsk.core

PFX = 'bg_'


def _get(d, key):
    cur = d
    for k in key.split('.'):
        if isinstance(cur, list) and k.isdigit():          # list items: 'front.segs.0.deg'
            if int(k) >= len(cur):
                return None
            cur = cur[int(k)]
            continue
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def _has(d, key):
    """True if the dotted key is present in d (even with the value None)."""
    cur = d
    for k in key.split('.'):
        if isinstance(cur, list) and k.isdigit():
            if int(k) >= len(cur):
                return False
            cur = cur[int(k)]
        elif isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return False
    return True


def _put(d, key, value):
    cur = d
    ks = key.split('.')
    for k in ks[:-1]:
        if isinstance(cur, list) and k.isdigit():
            if int(k) >= len(cur):
                return                                      # no such list item in this preset: nothing to set
            cur = cur[int(k)]
            continue
        cur = cur.setdefault(k, {})
    if isinstance(cur, list) and ks[-1].isdigit():
        if int(ks[-1]) < len(cur):
            cur[int(ks[-1])] = value
        return
    cur[ks[-1]] = value


def iid(key, family=None):
    """A field's id. With a family it is that family's field: both families' fields live in one dialog (Fusion ids are
    unique), only the chosen family's are shown."""
    return PFX + ('%s__' % family if family else '') + key.replace('.', '__')


class Dialog:
    def __init__(self, schema, family=None, preset=None, job=None, lock_family=False):
        self.schema = schema
        fams = list(schema['families'])
        self.family = family if family in fams else fams[0]
        self.fam = schema['families'][self.family]
        presets = list(self.fam['presets'])
        self.preset = preset if preset in presets else presets[0]
        self.base = copy.deepcopy(job) if job else copy.deepcopy(self.fam['presets'][self.preset])
        self.lock_family = lock_family          # Edit bucket rebuilds a design in place: its family stays
        self.fields = {}                        # family -> {key: (input, param)}
        self.groups = {}                        # family -> its group inputs (shown only while it is chosen)
        self.family_dd = self.preset_dd = None

    @property
    def inputs(self):
        """The chosen family's fields: {key: (input, param)}."""
        return self.fields.get(self.family, {})

    # ---------------------------------------------------------------- create
    def create(self, cmd):
        cmd.okButtonText = 'Build'
        try:
            cmd.setDialogInitialSize(560, 760)
        except Exception:
            pass
        top = cmd.commandInputs
        dd = top.addDropDownCommandInput(PFX + 'family', 'Family', adsk.core.DropDownStyles.TextListDropDownStyle)
        for f in self.schema['families']:
            dd.listItems.add(f, f == self.family, '')
        if self.lock_family:
            dd.isEnabled = False
        self.family_dd = dd
        self.preset_dd = top.addDropDownCommandInput(PFX + 'preset', 'Preset', adsk.core.DropDownStyles.TextListDropDownStyle)
        self._fill_presets()
        every = [p for F in self.schema['families'].values() for p in F['params']]
        tabs = {'main': top.addTabCommandInput(PFX + 'tab_main', 'Main')}
        if any(p.get('tab') == 'profile' for p in every):
            tabs['profile'] = top.addTabCommandInput(PFX + 'tab_prof', 'Profile')
        tabs['advanced'] = top.addTabCommandInput(PFX + 'tab_adv', 'Advanced')
        # Every family's fields are made now, each in groups of its own, and only the chosen family's groups are shown:
        # changing the family then only swaps what is shown (Filip 2026-12-04: picking 'va' changed nothing but the box).
        for fam, F in self.schema['families'].items():
            values = self.base if fam == self.family else F['presets'][next(iter(F['presets']))]
            self.fields[fam], self.groups[fam], groups = {}, [], {}
            for p in F['params']:
                tab = tabs.get(p.get('tab', 'main'), tabs['main'])
                gname = p.get('group', 'General')
                gkey = (p.get('tab', 'main'), gname)
                if gkey not in groups:
                    g = tab.children.addGroupCommandInput(PFX + '%s__grp_%s_%s' % ((fam,) + gkey), gname)
                    g.isExpanded = True
                    groups[gkey] = g
                    self.groups[fam].append(g)
                self._add(fam, groups[gkey].children, p, values)
        tabs['main'].children.addTextBoxCommandInput(PFX + 'status', 'Check', 'Press Check for widths, mass and capacity.', 6, True)
        tabs['main'].children.addBoolValueInput(PFX + 'check', 'Check', False, '', False)
        self._show_family()
        self.apply(self.base)
        self.update_visibility()

    def _fill_presets(self):
        items = self.preset_dd.listItems
        items.clear()
        for p in self.fam['presets']:
            items.add(p, p == self.preset, '')

    def _show_family(self):
        for fam, gs in self.groups.items():
            for g in gs:
                g.isVisible = (fam == self.family)

    def _add(self, fam, coll, p, values):
        key, t = p['key'], p['type']
        unit = p.get('unit')
        label = p['label'] + (' [%s]' % unit if unit else '')
        v = _get(values, key)
        fid = iid(key, fam)
        if t == 'float' and not p.get('nullable'):
            mn, mx = p.get('min', -1e6), p.get('max', 1e6)
            step = 1.0 if (mx - mn) > 50 else 0.1
            inp = coll.addFloatSpinnerCommandInput(fid, label, '', float(mn), float(mx), step, float(v if v is not None else mn))
        elif t == 'int' and not p.get('nullable'):
            inp = coll.addIntegerSpinnerCommandInput(fid, label, int(p.get('min', 0)), int(p.get('max', 1000)), 1, int(v or p.get('min', 0)))
        elif t == 'choice':
            inp = coll.addDropDownCommandInput(fid, label, adsk.core.DropDownStyles.TextListDropDownStyle)
            for c in p['choices']:
                inp.listItems.add(c['label'], c['value'] == v, '')
        elif t == 'bool':
            inp = coll.addBoolValueInput(fid, label, True, '', bool(v))
        else:                                                    # str, nullable floats and nullable ints (blank = rule)
            inp = coll.addStringValueInput(fid, label, '' if v is None else str(v))
        if p.get('help'):
            try:
                inp.tooltip = p['help']
            except Exception:
                pass
        self.fields[fam][key] = (inp, p)

    # ---------------------------------------------------------------- values
    def apply(self, values):
        for key, (inp, p) in self.inputs.items():
            v = _get(values, key)
            t = p['type']
            if v is None and p.get('nullable'):
                if t == 'choice':                              # nothing selected = the rule's value
                    for i in range(inp.listItems.count):
                        inp.listItems.item(i).isSelected = False
                elif t == 'bool':
                    inp.value = False
                else:
                    inp.value = ''
                continue
            if v is None:
                continue
            if t == 'choice':
                for i in range(inp.listItems.count):
                    it = inp.listItems.item(i)
                    it.isSelected = (p['choices'][i]['value'] == v)
            elif t == 'bool':
                inp.value = bool(v)
            elif t == 'int' and not p.get('nullable'):
                inp.value = int(v)
            elif t == 'float' and not p.get('nullable'):
                inp.value = float(v)
            else:
                inp.value = str(v)

    def read(self):
        """Current dialog values on top of the preset (so preset-only keys like hole_cc survive)."""
        job = copy.deepcopy(self.base)
        job['family'] = self.family
        job['preset'] = self.preset
        for key, (inp, p) in self.inputs.items():
            t = p['type']
            if t == 'choice':
                sel = inp.selectedItem
                if sel is None:
                    continue
                idx = [c['label'] for c in p['choices']].index(sel.name)
                v = p['choices'][idx]['value']
            elif t == 'bool':
                v = bool(inp.value)
                if not v and p.get('nullable') and _get(self.base, key) is None:
                    continue                                   # an empty optional switch stays empty (the rule's default)
            elif t == 'int' and not p.get('nullable'):
                v = int(inp.value)
            elif t == 'float' and not p.get('nullable'):
                v = float(inp.value)
            elif p.get('nullable'):
                s = str(inp.value).strip()
                v = None
                if s:
                    v = float(s.replace(',', '.'))
                    if t == 'int':
                        v = int(round(v))
                elif not _has(self.base, key):
                    continue    # blank and not in the preset: left out, as the preset leaves it (2026-12-04: an explicit
                    #             None sent VA900_stor down the parametric-profile path and leg_tip None into the ears)
            else:
                v = str(inp.value)
            _put(job, key, v)
        return job

    def update_visibility(self):
        cur = self.read()
        for key, (inp, p) in self.inputs.items():
            w = p.get('when')
            if w:
                inp.isVisible = all((_get(cur, k) in val) if isinstance(val, list) else (_get(cur, k) == val)
                                    for k, val in w.items())

    def on_preset(self, name):
        if name not in self.fam['presets']:
            return                              # a list being refilled after a family change
        self.preset = name
        self.base = copy.deepcopy(self.fam['presets'][name])
        self.apply(self.base)
        self.update_visibility()

    def on_family(self, name):
        """The family was changed: its presets in the list, its fields shown, its first preset loaded."""
        if self.lock_family or name == self.family or name not in self.schema['families']:
            return
        self.family = name
        self.fam = self.schema['families'][name]
        self.preset = next(iter(self.fam['presets']))
        self.base = copy.deepcopy(self.fam['presets'][self.preset])
        self._fill_presets()
        self._show_family()
        self.apply(self.base)
        self.update_visibility()
