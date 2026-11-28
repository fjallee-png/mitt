"""Cut-file hygiene check (bucketgen/checks/cutfiles.py): each CAM-breaking defect is caught; a clean file passes."""
import os
import sys

import ezdxf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bucketgen.checks.cutfiles import cutfiles   # noqa: E402

SQUARE = [(0, 0), (200, 0), (200, 100), (0, 100)]


def _write(d, name, build):
    doc = ezdxf.new('R2010')
    doc.header['$INSUNITS'] = 4
    for lay in ('CUT', 'BEND', 'TEXT'):
        doc.layers.add(lay)
    build(doc.modelspace(), doc)
    os.makedirs(d, exist_ok=True)
    doc.saveas(os.path.join(d, name + '.dxf'))


def _issues(tmp_path, build):
    d = str(tmp_path / 'flats')
    _write(d, 'part', build)
    r = cutfiles(d)
    return r['status'], r['files'][0]['issues'], r['files'][0]


def _outline(m, pts=SQUARE, closed=True):
    m.add_lwpolyline(pts, close=closed, dxfattribs={'layer': 'CUT'})


def test_clean_part_passes(tmp_path):
    def b(m, doc):
        _outline(m)
        m.add_circle((50, 50), 10, dxfattribs={'layer': 'CUT'})
        _outline(m, [(120, 30), (160, 30), (160, 70), (120, 70)])
        m.add_line((0, 50), (200, 50), dxfattribs={'layer': 'BEND'})
        m.add_text('label', dxfattribs={'layer': 'TEXT'})
    st, iss, info = _issues(tmp_path, b)
    assert st == 'OK' and iss == [] and info['contours'] == 2 and info['holes'] == 1
    assert info['min_web_mm'] == 30.0 and abs(info['cut_length_mm'] - (600 + 160 + 2 * 3.14159 * 10)) < 1


def test_each_defect_is_caught(tmp_path):
    cases = {
        'open polyline': lambda m, doc: _outline(m, closed=False),
        'segment(s) shorter': lambda m, doc: _outline(m, [(0, 0), (200, 0), (200, 0.001), (200, 100), (0, 100)]),
        'self-intersecting': lambda m, doc: _outline(m, [(0, 0), (200, 100), (200, 0), (0, 100)]),
        'not inside the outer': lambda m, doc: (_outline(m), m.add_circle((195, 50), 10, dxfattribs={'layer': 'CUT'})),
        'drawn twice': lambda m, doc: (_outline(m), m.add_circle((50, 50), 10, dxfattribs={'layer': 'CUT'}),
                                       m.add_circle((50, 50), 10, dxfattribs={'layer': 'CUT'})),
        'touching or overlapping': lambda m, doc: (_outline(m), m.add_circle((50, 50), 10, dxfattribs={'layer': 'CUT'}),
                                                   m.add_circle((70.2, 50), 10, dxfattribs={'layer': 'CUT'})),
        'text on the CUT layer': lambda m, doc: (_outline(m), m.add_text('x', dxfattribs={'layer': 'CUT'})),
        'LINE on the CUT layer': lambda m, doc: (_outline(m), m.add_line((10, 10), (20, 20), dxfattribs={'layer': 'CUT'})),
        'negative coordinates': lambda m, doc: _outline(m, [(-5, 0), (200, 0), (200, 100), (-5, 100)]),
        '$INSUNITS': lambda m, doc: (_outline(m), doc.header.__setitem__('$INSUNITS', 1)),
    }
    for i, (want, b) in enumerate(cases.items()):
        st, iss, _ = _issues(tmp_path / str(i), b)
        assert st == 'FAIL' and any(want in x for x in iss), (want, iss)
