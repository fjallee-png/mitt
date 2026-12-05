"""Parameter registry: params/<family>.yaml (definitions) + presets/<family>/*.yaml (values).

resolve(family, preset, overrides) -> validated spec (the dict a family's build() takes).
schema() -> everything the Fusion dialog needs (families, presets with their values, parameter definitions, libraries).
"""
import copy
import glob
import json
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = os.path.join(HERE, 'params')
PRESETS = os.path.join(HERE, 'presets')
LIB = os.path.join(HERE, 'library')


class SpecError(ValueError):
    pass


def _lib(name):
    with open(os.path.join(LIB, name), encoding='utf-8') as fh:
        return json.load(fh)


def families():
    return sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(PARAMS, '*.yaml')))


def params(family):
    with open(os.path.join(PARAMS, f'{family}.yaml'), encoding='utf-8') as fh:
        return yaml.safe_load(fh)


def _deep_merge(base, child):
    out = copy.deepcopy(base)
    for k, v in child.items():
        out[k] = _deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def presets(family=None):
    """Presets by name. A preset with `base: OTHER` is OTHER deep-merged with its own keys (dicts merge, lists and
    values replace), so a variant states only what differs."""
    out = {}
    for fam in ([family] if family else families()):
        raw = {}
        for f in sorted(glob.glob(os.path.join(PRESETS, fam, '*.yaml'))):
            with open(f, encoding='utf-8') as fh:
                raw[os.path.splitext(os.path.basename(f))[0]] = yaml.safe_load(fh)

        def full(name, seen=()):
            p = raw[name]
            b = p.get('base')
            if not b:
                return p
            if b not in raw or b in seen:
                raise SpecError(f'preset {name!r}: base {b!r} is unknown or circular')
            merged = _deep_merge(full(b, seen + (name,)), {k: v for k, v in p.items() if k != 'base'})
            return merged
        for name in raw:
            out[name] = full(name)
    return out


def find_preset(name):
    for fam in families():
        p = presets(fam)
        if name in p:
            return fam, copy.deepcopy(p[name])
    raise SpecError(f'unknown preset {name!r}; known: {", ".join(presets())}')


def get(d, key, default=None):
    cur = d
    for k in key.split('.'):
        if isinstance(cur, list) and k.isdigit():          # list items: 'front.segs.0.deg'
            if int(k) >= len(cur):
                return default
            cur = cur[int(k)]
            continue
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def put(d, key, value):
    cur = d
    ks = key.split('.')
    for k in ks[:-1]:
        if isinstance(cur, list) and k.isdigit():
            if int(k) >= len(cur):
                return                                      # no such list item: nothing to set
            cur = cur[int(k)]
            continue
        cur = cur.setdefault(k, {})
    if isinstance(cur, list) and ks[-1].isdigit():
        if int(ks[-1]) < len(cur):
            cur[int(ks[-1])] = value
        return
    cur[ks[-1]] = value


def _choices(pdef):
    t = pdef['type']
    if t == 'choice':
        return [c['value'] for c in pdef['choices']]
    if t == 'grade':
        return list(_lib('materials.json')['grades'])
    if t == 'punch':
        return list(_lib('tooling.json')['punches'])
    if t == 'die':
        return list(_lib('tooling.json')['dies'])
    return None


def _coerce(pdef, v):
    t = pdef['type']
    if v is None or v == '':
        if pdef.get('nullable'):
            return None
        raise SpecError(f'{pdef.get("label") or pdef["key"]} [{pdef["key"]}] needs a value: type one')
    if t in ('float',):
        v = float(v)
    elif t == 'int':
        v = int(round(float(v)))
    elif t == 'bool':
        v = v if isinstance(v, bool) else str(v).lower() in ('1', 'true', 'yes', 'ja', 'on')
    else:
        v = str(v)
    return v


def _active(pdef, spec):
    w = pdef.get('when')
    return not w or all((get(spec, k) in val) if isinstance(val, list) else (get(spec, k) == val) for k, val in w.items())


def validate(family, spec):
    """Type-coerce and range-check every registry parameter in place; returns a list of problems (empty = valid)."""
    reg = params(family)
    problems = []
    for p in reg['params']:
        if not _active(p, spec):
            continue
        v = get(spec, p['key'])
        absent = v is None
        if v is None and 'default' in p:
            v = p['default']
        if absent and v is None and p.get('nullable'):
            continue                                        # optional and not given: leave the spec as it is
        # filler 12: in the dialog's words (its label), what to do, and the key in brackets for the command line
        lab = p.get('label') or p['key']
        try:
            v = _coerce(p, v)
        except SpecError as e:
            problems.append(str(e))
            continue
        except (ValueError, TypeError):
            problems.append(f'{lab} [{p["key"]}]: {v!r} is not a {"number" if p["type"] in ("float", "int") else "value it takes"}')
            continue
        ch = _choices(p)
        if ch is not None and v is not None and v not in ch:
            opts = [c.get('label') or c['value'] for c in p['choices']] if p['type'] == 'choice' else ch
            problems.append(f'{lab} [{p["key"]}]: {v!r} is not an option; choose one of: {"; ".join(map(str, opts))}')
        if v is not None and p['type'] in ('float', 'int'):
            if 'min' in p and v < p['min'] or 'max' in p and v > p['max']:
                u = (' ' + p['unit']) if p.get('unit') else ''
                lo, hi = p.get('min'), p.get('max')
                rng = (f'{lo:g}-{hi:g}' if lo is not None and hi is not None else
                       f'from {lo:g}' if lo is not None else f'up to {hi:g}')
                problems.append(f'{lab} [{p["key"]}]: {v:g}{u} is outside the range the generator builds, {rng}{u}: '
                                f'type a value in it')
        put(spec, p['key'], v)
    return problems


def resolve(preset=None, overrides=None, spec=None):
    """Preset values, then overrides (dotted keys), then validation. Returns (family, spec)."""
    if spec is None:
        if preset is None:
            raise SpecError('give a preset or a full spec')
        family, spec = find_preset(preset)
        spec['preset'] = preset
    else:
        spec = copy.deepcopy(spec)
        family = spec.get('family')
        if spec.get('preset'):
            _, base = find_preset(spec['preset'])
            base.update({k: v for k, v in spec.items()})
            spec = base
    for k, v in (overrides or {}).items():
        put(spec, k, v)
    spec['family'] = family
    problems = validate(family, spec)
    if problems:
        raise SpecError('\n'.join(problems))   # one problem a line (filler 12)
    return family, spec


def schema():
    """Dialog schema: families with their parameter definitions (choices expanded) and presets with full values."""
    out = dict(version=1, families={}, libraries=dict(materials=_lib('materials.json'), tooling=_lib('tooling.json'),
                                                       limits=_lib('limits.json')))
    for fam in families():
        reg = params(fam)
        ps = []
        for p in reg['params']:
            q = dict(p)
            ch = _choices(p)
            if ch is not None and p['type'] != 'choice':
                q['choices'] = [dict(value=c, label=c) for c in ch]
                q['type'] = 'choice'
            ps.append(q)
        out['families'][fam] = dict(title=reg.get('title', fam), groups=reg.get('groups', []), params=ps, presets=presets(fam))
    return out
