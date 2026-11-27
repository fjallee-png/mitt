"""Weld sizes per joint: Filip's confirmed table (library/welds.json) wins; otherwise a stated rule.

welds.mode: 'guide' (default: guideline sizes, welded to shop practice - Filip 2026-11-26: buckets are not welded to a strict
procedure), 'strict' (sizes marked UTKAST until confirmed, e.g. mine-pit buckets), 'none' (joint list without sizes).
Rule - a starting point, not a strength calculation:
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
RULE = ('a ≈ 0.5 × tunnaste plåt (avrundat till hela mm, minst a3), kontinuerlig; stumfogar genomsvetsade (s = tunnaste plåt). '
        'Inte en hållfasthetsberäkning.')
NOTES = {   # welds.mode (Filip 2026-11-26: buckets are not welded to a strict procedure; maybe the largest mine-pit buckets)
    'guide': 'Riktvärden enligt regel: ' + RULE + ' Svetsas enligt verkstadens praxis.',
    'strict': 'UTKAST: ' + RULE + ' Måtten ska bekräftas före svetsning (strikt svetsförfarande).',
    'none': 'Fogarna listas utan svetsmått; svetsas enligt verkstadens praxis.',
}
STATUS = {'guide': 'riktvärde', 'strict': 'UTKAST', 'none': ''}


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


def mode(build):
    return (build.spec.get('welds') or {}).get('mode', 'guide')


def _grade_preheat(grade, t):
    """Minimum preheat/interpass (deg C) for one plate, SSAB 'Welding of Hardox' Table 4a (library/materials.json);
    None = room temperature. Grades without bands (S355) need none at bucket thicknesses (not covered here)."""
    with open(os.path.join(LIB, 'materials.json'), encoding='utf-8') as fh:
        g = json.load(fh)['grades'].get(grade, {})
    for band in g.get('preheat', []):
        if t <= band['t_max'] + 1e-9:
            return band['c']
    return g['preheat'][-1]['c'] if g.get('preheat') else None


def preheat(build, j):
    """Joint preheat: the most demanding plate decides (SSAB). Plates are the two Det numbers in the joint name, with
    the joint's thicknesses in the same order."""
    import re
    dets = re.findall(r'\b(\d\d) ', j['joint'] + ' ')
    mats = build.spec.get('materials', {})
    temps = []
    for det, t in zip(dets, j.get('t', ())):
        m = mats.get(det)
        if m:
            c = _grade_preheat(m, float(t))
            if c:
                temps.append(c)
    return max(temps) if temps else None


def weld_rows(build):
    conf = confirmed(build.family)
    md = mode(build)
    rows = []
    for j in getattr(build, 'joints', []):
        c = conf.get(j['joint'])
        ph = preheat(build, j)
        ph_txt = '%d °C' % ph if ph else '—'
        if c:
            rows.append(dict(joint=j['joint'], type=j['type'], size=c.get('size', '—'), sides=c.get('sides', j.get('sides', '—')),
                             run=c.get('run', 'kontinuerlig'), status='bekräftad', plates=list(j.get('t', ())), preheat=ph_txt))
        else:
            size = '—' if md == 'none' else (draft(j) if 't' in j else '—')
            rows.append(dict(joint=j['joint'], type=j['type'], size=size, sides=j.get('sides', '—'),
                             run='' if md == 'none' else 'kontinuerlig', status=STATUS.get(md, ''), plates=list(j.get('t', ())),
                             preheat=ph_txt))
    return rows


PREHEAT_NOTE = ('Förvärmning/mellansträngstemperatur min. enligt SSAB Welding of Hardox (103-EN-V5-2024, tabell 4a): tjockaste '
                'plåten och det krävande stålet avgör; under +5 °C omgivning +25 °C; max mellansträng 225 °C (Hardox 450/500). '
                '"—" = rumstemperatur.')
