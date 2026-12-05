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

## Profile from inputs (Filip 2026-11-27)

Customers ask for their own geometry ("very long sweep with a low roof", "custom angles everywhere"), so the profile is typed in, not taken from a template. Code: `families/pl/profile.py`. The numbers in the list are those on the sketch `pl_profile_parameters.png` (this folder).

**GA side view.** The svep back is vertical. The floor rises towards the back and the roof rises towards the front.
- **Svep (`profile`):**
  - `floor_len` (1): floor straight from the lip to the radius.
  - `floor_deg` (2): the arc is 90 − this, so 78° in every archive model.
  - `radius` (3): inside radius.
  - `roof_h` (4): roof underside above the back end of the radius.
  - `roof_deg` (5).
  - `back_rule`: the svep back ends at the roof underside, or `back_gap` below it (PL1600 r2: 0.66).

**Side plate's true shape.** u runs along the floor towards the lip, v up, angles from the floor.
- **Front edge (`front`, 8):** first corner `start` from the svep's inner lip, then straights at absolute angles. Each `len` runs to the next virtual corner, with fillet `r` there. The last straight runs to the roof.
- **Sidoslit (`sidoslit`, 9):**
  - a band `width` across the front edge's first straight and its fillet (145.2 in both models)
  - the bottom on the floor line to the tip (`tip_len`, R`tip_r`)
  - upper straights: a corner `below_top` the top edge, so the nose follows the roof
  - a top edge parallel to the roof, `top_above_roof` (7) over the roof's top surface
  - a compound rounding `back_r` onto the front edge
- **Half-moon (`halfmoon`):** the bend line through offsets from the svep arc's chord at the floor and back ends, and the bend angle.
- **Roof (`roof`, 6):** the front-top corner `front_behind_slit` (35) behind the sidoslit's top front. The bracket and keps hang on that corner.

**Presets are input sets.** `python tools/fit_pl_profile.py` derives a preset's inputs from its archive template and reports the rebuild:
- front edge: 0.1 mm (PL1600), 0.3 mm (PL1800)
- sidoslit: 0.5 / 0.3 mm
- half-moon plane and roof: exact

The regression still builds from the templates. `test_pl_profile_inputs_reproduce_the_templates` ties the two together, with every part within 0.2 %.

**Floor length (Filip round 12):** a longer floor moves the cutter forward; the sides, sidoslit and svep stretch; the svep back, the roof (`roof.length` from the back) and the coupler stay. The front edge is drawn for `front.floor_ref`; a different floor re-aims its first straight to its upper corner.

**Overrides:**
- CLI: `--set profile.floor_len=695 --set profile.roof_h=120 --set front.segs.1.deg=95` (list items by index).
- Fusion dialog: the Profile tab.

## Couplers by S class (Filip 2026-11-27)

- **`coupler.type: S_GRIND`, `coupler.size`** (S30, S30/180, S40, S40/240, S45, S50, S60 or S70): the shop's own ear plates (HR › grindar, `library/ears`).
- **Class data** (pin c/c, inside width, pin Ø, max plate) is in `library/couplers.json`: Open-S Rev A for S45–S90, and the S-specification for S30/S40. The rules are recorded in DECISIONS round 11.
- **Placement:**
  - The seat stands on the roof's top face.
  - The front pin is centred on the roof flange (Filip round 12). The S60 hook ear keeps its leg against the flange as drawn, pending Filip's word.
  - The pins are level at the class c/c.
  - The ears sit L1 + 0.5 apart, with holes of pin + 0.5.
  - Thickness: the class default or `coupler.ear_t`.
- **Keps (Filip round 14):** offered from S40 up, optional. On plain ears it has no slots: V2's section turned so leg 1 lies level in the roof's top plane against the flange front, and the ears' overhanging seats rest on it. No stag; the taper corner sits midway between the ear mid-plane and the keps end. t10 on R10/V160; on S40 buckets t6 S355 on R10/V80 (Filip round 25; Ri 13 from the Amada chart, K 0.41 by DIN 6935, provisional), which keeps leg 1's upper face (the ears' seat) and free edges, 15 kg against 23. `keps.t` overrides the class value. Not built below S40 (warning). Section: `pl_keps_plain_ears.png`.
- **Existing types:** `S60_V2` and `S70_P1800` stay for the PL1600/PL1800 presets.
- **`profile.scale`** multiplies every profile length (the shop's "uppskalad 15 %").

## PL1600 rules (Filip, Nov 2026)

**Sweep (01)**
- Hardox 450, t 10.
- Rolled Ri 482.5 / 78° (usual, Filip 2026-11-26), or section-bent 12 × 6.5° on R10 / V160.
- **Rolls:** 16 mm 1.4404 over the full 2 m; top roll about Ø300. The check: plate ≤ 2000 wide; Ri ≥ about 180; bending moment within the known job (Hardox 450 t10 rolled over 1800 mm, Filip).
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
- The last 54 / 61 mm of the flange tips miss the V160 shoulders. Leave them as they are (accepted on V160: `accepted.short_ends`).

**Sidoslit (06)**
- Hardox 450, t 20 (was 400; Filip round 6: every wear part except skär and ribs is Hardox 450).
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
- From V2. Pin centres: V2's 480.53, corrected to 480.00 in r2, now 480.25, the Open-S nominal (Filip, round 8). No keps end plates. Keps length = side outer planes − 8.
- The bracket is 345 inside against Open-S L1 341.5 (+1.0/−0.5): the coupler check flags it (Filip: yes, since it is wider than the standard).
- **Ears S355J2+N** (Filip, 2026-11-26).
- **Stag (Filip round 25):** inner pair in the ear planes; outer pair midway between the ear and side mid-planes at every width, the S70 rule: ±468.4 at 1600 (V2 ±467.5), ±418.4 at 1400, ±568.4 at 2000. The keps taper corner follows the outer stag.

## PL1800 + S70 rules (Filip, 25 Nov 2026)

**Plates**
- Sweep and sides: Hardox 450 t10.
- Sidoslit: Hardox 450 t20, one piece (round 6; was 400).
- Roof and Det. 5: S355 t12.
- Cutter: Hardox 500, 30 × 300. The sidoslit tip lands 30.8 mm behind the cutter's front edge.
- Ears: S355J2+N t30.

**Geometry**
- Walls: 10.4° plan taper, 2.1° lean.
- Half-moon on R25 (Ri/t 2.5 < SSAB 3.5; Filip's call). 46.8° bend, K 0.42 (DIN 6935). The flats carry the rolling-direction and grind note.
- Sweep back trimmed to the roof underside.
- 14 × 5.57° section bends, or rolled Ri 472.2.
- Det. 5: the 156 leg edge-to-edge on the flange, the 140 leg to the roof underside, 30° bend.
- **Det 5, round 26 (every PL):** the square-cut plate is placed by contact so it fits without the hand trimming done today (`geom.bend.contact_strip`): the flange rests on the short leg (on the flange's inner corner where the leg rises, as on PL1800), the long leg's end corner on the roof underside with a weld wedge outside. The flat (the template's legs) is unchanged; the part moves 7–10 mm.
- Roof: the template's 650 + 150 kept as OML at t12.

**S70**
- Ears 452 inside (±241 mid-planes, c/c 482). Seat on the roof top, hook against the flange face, front pin 120 above the roof.
- Pin centres 600.25, the Open-S nominal (Filip, round 8; the template has 600.00). The rear hole moves along the ear; its boss stays.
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
- **Flat:** S355J2+N t10, bent 55° on R10/V160 with the verified pair Ri 16, K 0.33 (Filip round 8: one die setup for the whole bucket). V2's outer dimensions are kept: the bend centre moves along the bisector.
  - Before round 8: R10/V80, Ri 13.5, K 0.385 (Filip: 0.36–0.41). That pair stays in the library for small buckets with thinner plate.
  - Developed from the same rule regions as the solid. Sidoslit notches are projected over both faces.
  - Force 75 t (PL1600) and 84 t (PL1800): 50 t/m against the 100 t/m marking. On V80 it was 160–200 t, at 99–121 t/m.
  - **Open:** the tapered ends are shorter than V160 needs (90 mm at 55°) over the last 120 mm (PL1600) or 136 mm (PL1800) of each end. At the tips leg 2 is 40 / 34 mm from the bend line, inside the 80 mm half-opening over the last 92 / 108 mm. Filip accepted 3 / 12 mm on V80 (round 3), so the build warns until he accepts V160.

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
| Bends | SSAB Rp/t and W/t for Hardox (Table 2); die flange ≈ (V/2)/cos(α/2), short ends accepted per part and die; force ≤ 242 t and ≤ the tools' 100 t/m; length ≤ 4420 |
| Holes | Each hole a single CIRCLE at the right centre distance (S60 480.25, S70 600.25); centres from a circle fit (exact) |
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

## Round 35 (2026-12-03): ears that do not fit on the roof

- S plates and pin-on ears (`s_ears.fit_ears`): centred on the flange; if the plate does not end 10 inside the roof's back
  end, the tail is trimmed, down to a symmetrical standard ear at most, then the coupler moves ahead of the front by the
  rest (at most 2 × the pin; the legless ears' seats rest on the keps' level leg where there is one). PL1200_S45: tail 50,
  24 ahead; it no longer warns. The templates' ears (S60 V2, S70 P1800) keep the round 27 tail cut.

## Round 31 (2026-12-03): ribs from S40, profilskopa S45

- **Wear ribs on by default from class S40** (Filip). `wear_ribs.enabled` empty = the class rule: S-plates by their
  size, pin-on by the pin Ø, OQ/Lehnhoff by the number in the type. The r2/r3 regression builds without ribs.
- **Wall angles from the floor** (`wall_ref: floor`). The templates' walls are fitted in the GA frame (back vertical, floor
  rising 12°). The bucket stands on its floor in the output, so a profile bucket's "45°" means 45° from the floor.
  - With `wall_ref: floor`, `lean_deg` is the lean in the section square to the floor and `plan_deg` the plan seen square
    to the floor. They are converted to GA by `wall_angles_ga`: b = bf cos φ − cf sin φ, c = bf sin φ + cf cos φ.
  - Plan 0 puts the floor direction in the side plane, so every point of the front edge cuts the same slope.
  - The default stays GA, so every template and preset is unchanged.
- **PROFIL_S45** (UTKAST): 45° from the floor, plan 0, 300 cutting width, 1699 over the sidoslits at the top
  (profile × 0.945), svep and sides t8 Hardox 450, ribs t12. 253.1 kg, 314 / 389 l (round 44; 236.0 kg, 349 / 423 l while its roof stopped short of the walls). Reference Steelwrist VB8-S45:
  1700 / 300, 400 l, 290 kg.

## Away work 2026-11-29: new options (UTKAST until Filip confirms them on a PL)

- **Conical sides / profile buckets.** `lean_deg` leans the walls (template 3°, up to 50° since round 31). Beyond 5°, the skär and the
  svep cut the sidoslit square through the plate (`geom/cad.square_cut`, `square_cut_swept`): a plain cut would leave a
  bevel a flat plasma cut cannot make (Fusion mock 1.3 mm off at 15°; a 2.2 mm svep overlap at 25°). Width down to 150 for
  these; a straight-sided PL under 600 warns. Presets PROFIL_S30 and PROFIL_S45 (round 45: SRF's S30/180 900/200 and 1600/300; PROFIL_S30 replaces PROFIL600_S30, which was S40-S45 size). `sidoslit.kind: cutter` (SRF's separate straight cutter): in the side plane on a straight front edge, standing on the skär, inner face flush with the side, its top cut level across the thickness at the drawing's height (round 49: the cut file is the outer face's square outline, its note says how much to bevel the top from the inside); t13 on the S45 and t15 on the S30 (rounds 46, 49). Width by `clear_tips` = between the cutters' inner faces at the skär's top, as SRF dimensions it; the skär runs under the cutters to their outer faces. The shop's
  'profilskopa traktorgrävare' has an hourglass svep flat (685 / 183 / 688), a different construction: a question for Filip.
- **Profilskopa roof** (rounds 47-49, SRF's drawings): the roof stops where SRF's tube is, so the cutters stand past the roof edge (preset `roof.length`: 585 / 374 developed); its box (the flange and Det 5's legs) is scaled by `roof.box` (0.47 / 0.45 of the PL1600's), which sets the closed pocket and so the volume to SRF's (262 / 89 l struck); two drain slots each side of the centre (`roof.slots.*`: from the back, length, widths back and front, corner R, centre from the centre line), cut square through the roof and in its flat.
- **Teeth** (`teeth.*`): CAT J two-strap adapters on the skär, as on the tandskopor. The outermost adapter sits 5 mm inside
  the side plates over its whole footprint, because the sidoslit reaches onto the skär and the sides converge. The system
  is the class's unless its lip range cannot take the skär (PL1600 t25: J250, not J300).
- **Wear ribs / double bottom** (`wear_ribs.*`): the VA rule. t = skär − svep, the first 100 behind the lip, 60 apart, to
  the end of the radius, between the side plates' outer planes. `kind: plate` makes one wear plate over the span, rolled
  with the svep and roll-checked.
- **Pin-on ears** (`coupler.type: PIN_ON`): drafted from the machine's pin by the shop S plates' proportions (boss R the
  larger of the pin and pin/2 + 25, pin line 1.75 × pin above the roof, t 0.45 × pin), no keps; the coupler check
  verifies the spacing, c/c and ligament.
