# PL bucket toolkit (r2, 2026-11-25)

Builds Filip's PL "utan rör" grading buckets:

- **PL1600** – MALL profile (`PL1600 utan rör MALL`) + Engcon S60 + keps. Unchanged from r1 (regression: identical report and stycklista at 1600).
- **PL1800** – `HR delar/pl 1800 s70 ny` profile + S70 (`P1800 30mm S70 Grindar` ears) + keps. New in r2.

One command gives:

- assembly STEP;
- ready-to-cut flat DXFs and a stycklista;
- a Fusion 360 package;
- a report.

It then checks the result for clashes and runs the Fusion script against an API mock.

## Requirements

Python 3.10+, with:

```
pip install cadquery-ocp numpy scipy shapely ezdxf --break-system-packages
```

Tested with cadquery-ocp 8.0.1, numpy 2.5, scipy 1.18, shapely 2.2 and ezdxf 1.4.

## Run

```
python3 run.py --width 1600                                     # PL1600 + S60, cutter 1600 -> ./PL1600_r1/
python3 run.py --model PL1800 --clear-tips 1800 --rev r1        # PL1800 + S70, 1800 between the sidoslit tips -> ./PL1800_S70_r1/
python3 tools/deviation_pl1800.py PL1800_S70_r1/PL1800_S70_r1_deviation.json [overlay.png]
```

| Option | Default | Meaning |
|---|---|---|
| `--model` | PL1600 | PL1600 or PL1800 |
| `--width` | – | Cutter length = width over the sidoslit outer planes at the cutter front edge, mm |
| `--clear-tips` | – | Clear width between the sidoslit inner faces at their bottom tips, mm (give `--width` or `--clear-tips`) |
| `--ledge` | 10 | Sweep edge outside the side plates and the half-moon flanges, mm |
| `--ri-roof`, `--k-roof` | 16, 0.33 | Roof flange 90° and Det. 5: R10 punch, V160 die (Filip's verified pair, 15 mm S355) |
| `--ri-hm`, `--k-hm` | 25, DIN 6935 | Half-moon bend: R25 punch (Ri = punch for Hardox); K = 0.325 + 0.25·lg(Ri/t) (PL1600 keeps 0.45) |
| `--det5-deg` | 30 | PL1800 Det. 5 bend angle |
| `--rev` | r1 | Revision tag in file names |
| `--skip-checks` | off | Skip the clash check and the Fusion mock test |

Environment overrides (PL1800): `PL_PLAN` 10.4, `PL_LEAN` 2.1, `PL_T_SIDE` 10, `PL_T_TAK` 12, `PL_T_SKAR` 30, `PL_W_SKAR` 300, `PL_EAR_INSIDE` 455.

## Output (in the output folder)

- `<TAG>_<rev>.step`: the assembly, 15 named and coloured components.
- `<TAG>_<rev>_flats.zip`: one DXF per part (R2010, mm, net shape, layers CUT/BEND/TEXT, quantity in the name, mirrored pairs drawn once), the stycklista, and a welded half-moon fallback in `alternativ_svetsad_halvmane/`.
- `<TAG>_<rev>_fusion.zip`: builder script, parts JSON, STEP bodies for the bent parts. Plates are placed with Move features; a placement check runs at the end.
- `<TAG>_report.json`, `<TAG>_clash.json`, `<TAG>_summary.json`.

Expected checks:

- PL1600: clash slivers ≤ 0.21 cm³ (sweep/sidoslit tip, side/sidoslit arc chords, keps/sidoslit top).
- PL1800: clash slivers ≤ 0.05 cm³ (side/sidoslit arc chords).
- Mock: `MOCK_RESULT: 0 of 15 parts off`.

## PL1800 model (fitted 2026-11-25; Filip's answers the same day)

Templates (extracted by `tools/extract_pl1800.py` into `data/pl1800/templates.json`):

- `pl 1800 s70 ny`: svep (flat 1804.4 × 1492.4, 14 bend lines), sida (Det. 3, welded-half-moon cut), tak (650 + 150, 1493 / 1731.8 / 1722.9), takförstärkning fram (156 + 140).
- `pl1800 nerskalad 6%`: nedre + övre slit utan rör (sidoslit front contour; övre on the shared R207.9 arc, nedre on the övre split line), halvmona (check only).
- `PL1800 MALL 2011-12-08 org`, 'Valsas' view: sweep mid-surface floor 584.587 at 12°, Rm 477.225 over 78° (drawn t 9.45).
- `Nest Plans Databas/P1800 30mm S70 Grindar`: S70 ear, c/c 600.0, Ø70.3, seat 120 from the pin line.

Fitted / decided:

- Walls 10.4° plan taper, 2.1° lean (least squares on the sweep floor edge, Det. 3 angle and roof widths; residuals ≤ 0.6 mm).
- Half-moon facet plane fitted to the sweep trim curve (RMS 1.15 mm); bent from the side plate on R25.
- Sweep back trimmed to the roof underside (template 20.1 mm taller; top width by the ledge rule) – Filip.
- Det. 5: 156 leg edge-to-edge on the flange, 140 leg to the roof underside, 30° bend (sister drawings "bockas 30grader") – Filip. Trimmed between the side plates' inner faces.
- Sidoslit: one piece (nedre + övre), back edge on the s70 ny side, foot on the cutter; tip 30.8 mm behind the 300 cutter's front edge – Filip.
- Roof and Det. 5 S355 t12, sides and sweep Hardox 450 t10, sidoslit Hardox 400 t20, cutter Hardox 500 30 × 300, ears S355 t30 (grade assumed), keps/stag t10 from the S60 V2 STEP.
- S70: ears 455 inside (S60 practice: coupler + 5), seat on the roof top, hook against the flange front face (front pin 120 above the roof, on the face line). Ear-plane gussets moved to ±242.5 and cut to the ear front; outer gussets midway between the ear and side mid-planes.
- Roof and Det. 5 template lengths are treated as t10 flat lengths and kept as outer-mould-line dimensions at t12.

## Layout

- `run.py`: the entry point.
- `lib/`:
  - `model.py`: selects the model (`PLB_MODEL`).
  - PL1600: `sweep.py`, `side.py`, `design.py`, `design2.py`, `plb_build.py`.
  - PL1800: `pl1800_design.py` (template data, profile, wall fit), `pl1800_build.py` (solids).
  - shared: `cad.py`, `occ_util.py`, `plb_bent.py` (bent side flat and as-cut solid), `plb_flats.py`, `plb_export.py` (all outputs), `plb_clash.py`.
- `data/`: `outlines.json` + `keps_v2.step` (PL1600 / keps), `pl1800/templates.json`.
- `tools/`: `extract_pl1800.py`, `deviation.py`, `deviation_pl1800.py`.
- `fusion/`: the Fusion builder script and README template.
- `test/`: the strict Fusion-API mock and `runmock.py`.
