# PL grading buckets (utan rör): rule book

Template sets:
- **PL1600:** `PL1600 utan rör MALL` + Engcon S60 from `Overfill protection and Coupler V2.step`.
- **PL1800:** `HR delar/pl 1800 s70 ny` + S70 from the `P1800 30mm S70 Grindar` ears.

Code: `bucketgen/families/pl/`. Parameters: `bucketgen/params/pl.yaml`. Presets: `PL1600_S60`, `PL1800_S70`.
These rules are Filip's, from the bucket skill (Nov 2026). They're migrated here unchanged unless marked **(BucketGen)**.

## Width definitions

- **Cutting width:** the cutter's length, measured over the sidoslit outer planes at the cutter's front edge. PL1600 = 1600.
- **Clear between the sidoslit tips:** the inner faces at their bottom tips. Filip's choice for the PL1800: 1800 clear gives a 1851.3 cutter.
- **Clear at the lip (BucketGen):** between the side plates' inner faces at the lip.

All three are linear in the wall position, so any one sets the build and all are reported.

## PL1600 rules (Filip, Nov 2026)

**Sweep (01)**
- Hardox 450, t 10.
- Rolled Ri 482.5 / 78° (usual, Filip 2026-11-26), or section-bent 12 × 6.5° on R10 / V160.
- **Rolls:** 16 mm 1.4404 over the full 2 m; top roll about Ø300. The check: plate ≤ 2000 wide; Ri ≥ about 180; bending moment within the known job (PL1800 svep: Hardox 450 t10 over a 1346.5 mm rolled zone).
- Flat developed on the mid-surface (K 0.5), with the bend lines marked.

**Sides (03)**
- Hardox 450, t 8.
- They stand on the sweep's inner surface, outer face 10 mm in from the sweep edge (corner weld).
- Walls: 10.5° plan taper and 3.0° outward lean, fitted to the MALL GA.

**Half-moons (part of 03)**
- Bent from the side plate as one piece: about 45.4° along about 664 mm.
- The flange stands on the sweep curve with the same 10 mm ledge.
- Tooling: R25 punch in V160, Ri 25 (Hardox follows the punch), K 0.45 (PL1600) or K per DIN 6935 = 0.325 + 0.25·lg(Ri/t). Provisional, not shop-verified.
- The flange edge is cut on its outer-face contact line (the acute side). The outside groove is 34–53°; the inside gets a 5–7 mm bevel gap.
- The last 54 / 61 mm of the flange tips miss the V160 shoulders. Leave them as they are.

**Sidoslit (06)**
- Hardox 400, t 20.
- In the side plane: inner face flush with the side, 12 mm proud outside, standing on the cutter.
- Butt-welded to the side's front edge from the inside.

**Roof (02)**
- S355, t 10.
- Sits on the side plates' top edges, flush with their outer faces, notched around the sidoslit tops.
- 90° flange bent down on an R10 punch in V160: Ri 16 / K 0.33 (Filip's verified pair from 15 mm S355).

**Takförstärkning (05)**
- S355, t 10.
- Short leg (120.67) edge-to-edge with the roof flange; long leg (254.61) up to the roof's underside.
- 42° bend, R10 / V160, Ri 16. Sits between the side plates' inner faces.

**Cutter (07)**
- Hardox 500 flat bar, 25 × 250, cut to the cutting width.
- Butt-welded to the sweep lip, top flush with the floor's inner surface, 250 mm forward.

**S60 and keps (08–10)**
- From V2. Pin centres corrected 480.53 → 480.00. No keps end plates. Keps length = side outer planes − 8.
- **Ears S355J2+N** (Filip, 2026-11-26).
- **Open:** the stag positions at widths other than 1600.

## PL1800 + S70 rules (Filip, 25 Nov 2026)

**Plates**
- Sweep and sides: Hardox 450 t10.
- Sidoslit: Hardox 400 t20, one piece.
- Roof and Det. 5: S355 t12.
- Cutter: Hardox 500, 30 × 300. The sidoslit tip lands 30.8 mm behind the cutter's front edge.
- Ears: S355J2+N t30.

**Geometry**
- Walls: 10.4° plan taper, 2.1° lean.
- Half-moon on R25 (Ri/t 2.5 < SSAB 3.5; Filip's call). 46.8° bend, K 0.42 (DIN 6935). The flats carry the rolling-direction and grind note.
- Sweep back trimmed to the roof underside.
- 14 × 5.57° section bends, or rolled Ri 472.2.
- Det. 5: the 156 leg edge-to-edge on the flange, the 140 leg to the roof underside, 30° bend.
- Roof: the template's 650 + 150 kept as OML at t12.

**S70**
- Ears 452 inside (±241 mid-planes, c/c 482). Seat on the roof top, hook against the flange face, front pin 120 above the roof.
- Inner stag in the ear mid-planes; outer stag midway between the ear and side mid-planes (±543.5 at 1800 clear).

**Sidoslit**
- The r3 outline (confirmed by Filip 2026-11-26).

## Keps rule (r3; reconstructed exactly in BucketGen, `families/pl/keps.py`)

- **Section and length:** V2's section, extruded to length, never scaled.
- **End taper:** V2's end taper (100 over 275, "20°"), with its virtual corner on the outer stag mid-plane. R15 rounds where V2 has them.
- **Slots:** one slot per ear, on the ear plane, open at leg 1's free edge.
  - Width: ear + 2 mm each side.
  - Depth: 2 mm past the ear's deepest point (over the leg thickness), or V2's 72.4133, whichever is deeper.
  - R15 mouth rounds.
- **Notch (BucketGen):** the keps is notched around the sidoslit tops (r3 PL1800 behaviour, now applied to all models).
- **Check:** `tools/check_keps.py` must print `KEPS_RULE_CHECK: OK`. It rebuilds V2 to 0.0000 mm³.
- **Flat (Filip 2026-11-26):** S355J2+N t10, bent 55° with R10 + V80, Ri 13.5, K 0.385 (Filip: 0.36–0.41). V2's outer dimensions are kept: the bend centre moves along the bisector.
  - Developed from the same rule regions as the solid. Sidoslit notches are projected over both faces.
  - The tapered ends shorter than V80 needs (3 / 12 mm) are left as they are.

## Weld sizes

- The weld sheet lists the PL joints with their rule (type), the plates that meet and the reachable sides.
- Not mission critical (Filip): buckets are welded to shop practice, not a strict procedure.
- `welds.mode`: `guide` (default) prints guideline sizes ("riktvärde"); `strict` (mine-pit buckets) marks them UTKAST to confirm; `none` lists the joints only.
- Sizes are Filip's confirmed entries in `library/welds.json` when given, otherwise the rule (`export/welds.py`):
  - fillet: a = 0.5 × the thinner plate (whole mm, at least a3), continuous
  - butt: full penetration, s = the thinner plate
  - skär–svep: s + a underneath
  - tak–sida: a inside + corner weld
- One-sided where the Det. 5 box is closed.

## Validation, every build

| Check | Accepted |
|---|---|
| Clash | Contact slivers only. PL1600 ≤ 0.21 cm³ (svep/sidoslit tip, side/sidoslit arc chords). PL1800 ≤ 0.10 cm³ (side/sidoslit arc chords) |
| Fusion mock | 0 parts off; then Filip's placement-check line from the real run |
| Bends | SSAB R/t for Hardox (155 en v4 2024: Hardox 450 8–15 mm ≥ 3.5 across, 4.5 along, 90° basis); die flange ≈ (V/2)/cos(α/2); force ≤ 242 t; length ≤ 4420 |
| Holes | Each hole a single CIRCLE at the right centre distance (S60 480.0, S70 600.0) |
| Plate fit | Every flat inside 1980 × 3980 |
| Flats vs templates | Deviation report wherever a template exists |

## Lessons (Filip's skill, kept)

- **Templates:**
  - Fit the joint rules to the templates by least squares, report deviations, propose tweaks, and ask before applying them.
  - Check a template edge against the actual joint rule before calling it wrong.
- **Square-cut parts on curved or bevelled contacts:** cut to the overlap of both face outlines; a flange standing on a curve is cut on its acute-side contact line.
- **Radiused bends:** sample flat widths on the neutral fibre of the modelled bend, not on the sharp mid-line corner.
- **Archive families:**
  - One model name can cover several template sets. Compare radii, widths and bend lines, then ask which set to build.
  - "Nerskalad" sets scale every dimension, thickness included: restore the real thickness and keep the outer dimensions.
- **OmniWin nest and part DXFs:** the contour is an LWPOLYLINE with bulges on layer "I". Layer 19 is the kerf-offset tool path; layer 18 is the plate.
- **Placing loose template parts:** use shared features (a common arc centre, a split line), not estimated offsets.
- **Stretch, don't scale:** extrude the constant section and re-cut features at their own datums.
- **Fusion:** never place parts by moving occurrences in a parametric design; use Move features (v4).
