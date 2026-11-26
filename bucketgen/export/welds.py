"""Weld sizes per joint: Filip's confirmed table (library/welds.json) wins; otherwise a stated draft rule, marked UTKAST.

Draft rule (Filip 2026-11-26: 'you draft, I correct') - a starting point, not a strength calculation:
  * fillet:    a = 0.5 x the thinner plate, rounded half-up to whole mm, at least a3; continuous
  * butt:      full penetration, s = the thinner plate
  * butt_step: (skär - svep) full penetration s = the thinner plate from above, fillet a = 0.5 x that plate underneath
  * corner:    fillet a = 0.5 x the thinner plate inside + corner weld outside
Confirmed entries in library/welds.json: {"<family>": {"<joint>": {"size": "a5", "sides": "2-sidig", "run": "kontinuerlig"}}}.
"""
import json
import math
import os

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'library')
DRAFT_NOTE = ('UTKAST: a ≈ 0.5 × tunnaste plåt (avrundat till hela mm, minst a3), kontinuerlig; stumfogar genomsvetsade '
              '(s = tunnaste plåt). Ett utgångsläge, inte en hållfasthetsberäkning – bekräftas av Filip.')


def _a(t):
    return max(3, int(math.floor(0.5 * t + 0.5)))


def _g(t):
    return ('%g' % t)


def draft(j):
    tmin = min(j['t'])
    k = j['kind']
    if k == 'fillet':
        return 'a%d' % _a(tmin)
    if k == 'butt':
        return 's%s genomsvetsad' % _g(tmin)
    if k == 'butt_step':
        return 's%s + a%d under' % (_g(tmin), _a(tmin))
    if k == 'corner':
        return 'a%d insida + hörnsvets' % _a(tmin)
    return '—'


def confirmed(family):
    try:
        with open(os.path.join(LIB, 'welds.json'), encoding='utf-8') as fh:
            d = json.load(fh).get(family, {})
    except FileNotFoundError:
        return {}
    return d if isinstance(d, dict) else {e['joint']: e for e in d}


def weld_rows(build):
    conf = confirmed(build.family)
    rows = []
    for j in getattr(build, 'joints', []):
        c = conf.get(j['joint'])
        if c:
            rows.append(dict(joint=j['joint'], type=j['type'], size=c.get('size', '—'), sides=c.get('sides', j.get('sides', '—')),
                             run=c.get('run', 'kontinuerlig'), status='bekräftad', plates=list(j.get('t', ()))))
        else:
            rows.append(dict(joint=j['joint'], type=j['type'], size=draft(j) if 't' in j else '—', sides=j.get('sides', '—'),
                             run='kontinuerlig', status='UTKAST', plates=list(j.get('t', ()))))
    return rows
