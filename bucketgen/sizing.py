"""Size to volume: solve one numeric parameter so the bucket holds a target ISO 7451 volume.

    from bucketgen.sizing import size_to_volume
    res = size_to_volume(spec, target_l=700, basis='heaped', vary='width')
    res['spec']        # the spec with the solved value (validated)

    python -m bucketgen size --preset PL1600_S60 --target 700 [--basis heaped|struck] [--vary width] [--set ...]
    python -m bucketgen build --preset PL1600_S60 --set sizing.target_l=700 ...     (the same, then the build)

Any float parameter of the family's registry can be varied (width, profile.scale, profile.floor_len, profile.Ri, ...);
its registry min/max bound the search. Each step is one quick build (geometry + cavity, about 3 s), secant iteration
from a proportional first guess (volume ~ width, ~ scale squared, ~ length). Stops within `tol` (default 0.3 %) or
after `max_iter` steps, and says so: a target outside the bounds returns the nearest bound with a warning.

The volume is the engine's own cavity measure (struck: strike plane through the cutting edge and the roof's front
edge; heaped: plus the 1:1 heap), so it is what the assembly sheet prints for the solved bucket.
"""
import copy

from . import registry

EXPONENT = {'width': 1.0, 'profile.scale': 2.0}          # first-guess law v ~ x^n; other keys ~ x^1
BASES = ('struck', 'heaped', 'heaped_2to1')             # round 54: the 2:1 heap (CECE) that SRF and the drafts quote


def _pdef(family, key):
    for p in registry.params(family)['params']:
        if p['key'] == key:
            return p
    raise registry.SpecError(f'Size to volume: {key!r} is not a parameter of the {family} buckets (the list: '
                             f'python -m bucketgen schema)')


def _current(family, spec, key):
    v = registry.get(spec, key)
    if v is None and key == 'profile.scale':
        return 1.0
    if v is None:
        raise registry.SpecError(f'{key!r} has no value in this preset (it builds from a shop template): '
                                 f'give the profile inputs, or vary width')
    return float(v)


def size_to_volume(spec, target_l, basis='heaped', vary='width', tol=0.003, max_iter=8, log=None):
    """Returns dict(spec, value, volume_l, basis, vary, iterations=[(x, struck, heaped)], converged, warnings)."""
    from .pipeline import family_module
    family = spec['family']
    if basis not in BASES:
        raise registry.SpecError("sizing.basis: 'struck', 'heaped' (ISO 7451, 1:1) or 'heaped_2to1' (the 2:1 heap the suppliers "
                                 "quote)")
    target = float(target_l)
    if target <= 0:
        raise registry.SpecError('Size to volume [sizing.target_l]: give the volume in litres, above 0')
    pd = _pdef(family, vary)
    if pd['type'] not in ('float', 'int'):
        raise registry.SpecError(f'Size to volume can solve a length, an angle or the scale, not {vary!r} (choose Solve '
                                 f'for = Width, or another number)')
    lo, hi = float(pd.get('min', -1e9)), float(pd.get('max', 1e9))
    nd = 2 if pd.get('unit') else 4                         # mm to 0.01, a scale factor to 0.0001
    fam = family_module(family)
    base = copy.deepcopy(spec)
    base.pop('sizing', None)
    its, warnings = [], []
    cache = {}

    def vol(x):
        x = round(min(max(x, lo), hi), nd)
        if x in cache:
            return x, cache[x]
        sp = copy.deepcopy(base)
        registry.put(sp, vary, x)
        problems = registry.validate(family, sp)
        if problems:
            raise registry.SpecError('\n'.join(problems))
        cap = fam.quick(sp)['capacity']
        its.append((x, cap['struck_l'], cap['heaped_l']))
        if log:
            log(f'  {vary} = {x:.2f}: struck {cap["struck_l"]:.1f} l, heaped {cap["heaped_l"]:.1f} l')
        cache[x] = float(cap[basis + '_l'])
        return x, cache[x]

    x0, v0 = vol(_current(family, base, vary))
    n = EXPONENT.get(vary, 1.0)
    x1, v1 = vol(x0 * (target / v0) ** (1.0 / n) if v0 > 0 else x0 * 1.1)
    converged = abs(v1 - target) <= tol * target or abs(v0 - target) <= tol * target
    if abs(v0 - target) < abs(v1 - target):
        x0, v0, x1, v1 = x1, v1, x0, v0
    k = 2
    while not converged and k < max_iter:
        if abs(v1 - v0) < 1e-9:
            break
        x2 = x1 + (target - v1) * (x1 - x0) / (v1 - v0)
        x2c = min(max(x2, lo), hi)
        x0, v0 = x1, v1
        x1, v1 = vol(x2c)
        k += 1
        converged = abs(v1 - target) <= tol * target
        if not converged and x1 in (round(lo, nd), round(hi, nd)) and (x2 < lo or x2 > hi):
            warnings.append(f'{target:.0f} l {basis} is outside what {vary} {lo:g}..{hi:g} reaches: '
                            f'nearest {v1:.1f} l at {vary} = {x1:g}')
            break
    if not converged and not warnings:
        warnings.append(f'Sizing stopped after {k} steps at {v1:.1f} l ({100 * (v1 - target) / target:+.1f} %)')
    out = copy.deepcopy(base)
    registry.put(out, vary, x1)
    registry.validate(family, out)
    out['sizing_result'] = dict(target_l=target, basis=basis, vary=vary, value=x1, volume_l=round(v1, 1),
                                converged=converged, steps=len(its))
    return dict(spec=out, value=x1, volume_l=round(v1, 1), basis=basis, vary=vary, iterations=its,
                converged=converged, warnings=warnings)
