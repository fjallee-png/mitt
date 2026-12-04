"""Family-independent build description consumed by the exporters and checks."""
from dataclasses import dataclass, field
from typing import Any, Optional

# Fixed Det. numbers across all families (Filip 2026-11-26). Colours as in toolkit r2 for 01-10.
DET = {
    '01': ('Svep', '#8c9199'),
    '02': ('Tak', '#c9a227'),
    '03': ('Sida', '#4a78b5'),
    '04': ('Halvmåne', '#d9534f'),
    '05': ('Takförstärkning', '#e8912d'),
    '06': ('Sidoslit', '#2e8b57'),
    '07': ('Skär', '#4a4a4a'),
    '08': ('Öra', '#b22222'),
    '09': ('Keps', '#7d4fb5'),
    '10': ('Stag', '#3fa7a0'),
    '11': ('Tandadapter', '#6b4f2a'),
    '12': ('Sidoskär', '#5f6b7a'),
    '13': ('Slitlist', '#8a7f6e'),
    '14': ('Slitplåt', '#9aa36b'),
    '15': ('Hörnskydd', '#a05a7a'),
}
DENSITY = 7.85e-6                 # kg/mm3, steel


@dataclass
class AsmPart:
    """One body in the assembly (final frame: X width, Y back, Z up; origin at the cutter's front-bottom centre)."""
    name: str                     # e.g. '03 Sida H'
    solid: Any                    # TopoDS_Shape
    material: str
    thickness: float
    kind: str = 'step'            # 'plate': planar part rebuilt in Fusion as sketch + extrude; 'step': imported body
    placeholder: bool = False     # bought-part envelope etc.: never written as cut data

    @property
    def det(self):
        return self.name[:2]


@dataclass
class FlatDef:
    """One cut-ready flat (one DXF, one stycklista row). Mirrored pairs are drawn once with qty 2."""
    det: str
    title: str                    # Benämning (stycklista) and file name
    qty: int
    material: str
    thickness: float
    loops: list                   # closed 2D polygons, largest first (outer contour)
    circles: list = field(default_factory=list)   # (cx, cy, r)
    bends: list = field(default_factory=list)     # ((x0, y0), (x1, y1), note)
    label: list = field(default_factory=list)     # text lines under the part
    note: str = ''                # stycklista Anm.
    volume: float = 0.0           # mm3 per piece (as fabricated)
    subdir: str = ''              # e.g. 'alternativ_svetsad_halvmane/'
    report: dict = field(default_factory=dict)
    bend_data: list = field(default_factory=list) # [{'angle':..,'ri':..,'k':..,'punch':..,'die':..,'length':..,'min_flange':..}]
    in_stycklista: bool = True
    ext: Optional[list] = None    # filled by the DXF writer: [B, H]
    ref_area: float = 0.0         # a flat read off a planar face of its part: that face's area, mm2 (checks.flat3d)
    volume_allowance: float = 0.0  # mm3 the part's volume differs from t x flat area by design (a rib curved round the svep)


@dataclass
class Build:
    family: str
    model: str
    tag: str
    rev: str
    title: str
    spec: dict
    parts: dict = field(default_factory=dict)       # name -> AsmPart (as fabricated)
    flats: list = field(default_factory=list)       # FlatDef
    meta: dict = field(default_factory=dict)        # derived dimensions (report, Fusion user parameters)
    notes: list = field(default_factory=list)       # decisions / provenance lines for the build record
    warnings: list = field(default_factory=list)    # must be read before cutting
    extra_rows: list = field(default_factory=list)  # stycklista rows without a flat (e.g. keps from STEP)
    capacity_model: Any = None                      # callable(build) -> dict, family specific cavity description
    bend_checks: list = field(default_factory=list) # per bend: dict for the bend checks
