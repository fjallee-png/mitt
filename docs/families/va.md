# VA / smal family: rule book (v1, 2026-11-27)

Status: **built (v2)**. Presets `VA900_stor` and `VA500_S45` (UTKAST). Any width and side taper; the profile (floor, Ri,
back, roof line), the side front edge, the sidoskär and the sidoslit come from inputs (Profile tab) or from a stored
template; couplers S70 (VA bent-roof ears) or the plain S30–S70 shop ears. Below: the inventory that led
here, the rules, the check against the shop files and the open points. Figures were measured from the DXFs with `tools/dxf_inventory.py`. "Inference" marks conclusions drawn from geometry rather than read from a drawing.

## Sources on Drive

| Where | Files | Notes |
|---|---|---|
| HR/VA900 | `VA900 MALL 2011-12-08.dxf` | Filip's DXF export of the 2011 DWG: one part sheet with BOM, plus unused blocks |
| HR/VA900 | `VA900 sidor` (2021), `VA900 slitplåt` (2016), `va900 främre slit` (2019), `va900 tak` (2019), `VA900 svep bocklinjer` (2019), `VA främre slit bockat tak` (2021), `takförst va750`, `tak VA750 bockat`, `VA750 svep bocklinjer` | Production cut files, 2016–2021 |
| Part Databas (2026-11-12) | `va 900 stor sida`, `va 900 stor svep ny`, `va 900 tak bockat`, `va 900 sidoslit`, `va 900 sidoskär`, `valsmall va900 ny` | Newest VA900 set ("stor") |
| Part Databas, Nest Plans Databas | `s60 VA900`, `s70 VA stor`, `s70 VA smalskopa konisk`, `s70 VA-planer stor bockat tak`, `s70 va 780plant dia 70.3` / `dia 71.5mm för 20mm plasmaskär`, `VA 900 Hardox 15mm`, `VA900 hardox främreslit 25`, `VA 900 Tak + Svep`, `VA 900 Sidor` | Couplers and nests |
| Elsewhere | va 700 stor, va 800 (bockat tak), VA 500-vinklad (DWG only) | Other sizes |

## VA900 MALL (2011)

**BOM.** The "Ant." column is empty. Quantities follow from the total weights.

| Det | Part (inferred) | t | Material (BOM) | kg each | Qty |
|---|---|---|---|---|---|
| 1 | Svep | 10 | S355J2G3 | 113.9 | 1 |
| 2 | Sida | 10 | S355J2G3 | 34.3 | 2 |
| 3 | Tak | 10 | S355J2G3 | 38.8 | 1 |
| 4 | Slitlist (outside the side, along the floor and back) | 10 | Hardox | 9.0 | 2 |
| 5 | Front piece with Ø144 eye | 20 | Hardox | 28.1 | 2 |
| | **Total** | | | | **295.5 kg** |

**Det 1, svep.**
- Rolled ("Valsas") Ri 500 through 90°. Straights: floor 685.1, back 188.4.
- Developed length 1667. That equals the straights + π/2 · 505, so neutral fibre at mid-thickness (K 0.5).
- Flat widths:
  - 908 at the cutting-edge end
  - 871 at the roll start (floor edges at 1.547° per side)
  - 855 at about 60° into the roll
  - 865 at the roll end and over the back straight

  The roll zone is drawn as two arcs (R 17 563 and R 7 003).

**Det 3, tak.** Trapezoid 865.05 → 900.50 over 560, 1.813° per side.

**Det 2, sida.**
- The svep curve is an ellipse (axis ratio 0.9995 = cos 1.81°, major axis at −29.9°). So Det 2 is the true shape of a side plate tilted 1.81°.
- Its lower edge is the svep's inner surface: the R500 curve and the 188.46 straight.
- The top edge (25°) carries the tak. That line is tangent to a Ø139.7 circle centred in the eye.

**Det 5, front piece.**
- Shares the side's front edge: a 409.4 line at 29°, R320, a 147.4 line, R100, and R110 round the eye.
- Inner band R200, concentric with R320. Ø144 eye.
- A 140 × 26 step under the front 140.6 mm of the svep, and a 140 mm nose in front of the svep.

**Det 4, slitlist.**
- Outer edge R526 with a 525 straight, 16 mm proud of the svep's outer face, like Det 5's step.
- Its front end is parallel to the Det 2/Det 5 joint and 20 mm behind it.

**Unused content.**
- Blocks:
  - S1800 MALLV2: a 7-part 1800 bucket, R500 through 102°, Ø147 eyes.
  - SKOPAcombviews1: a bucket with a Ø139.7×10 × 1780 tube, 506.6 kg.
  - Modell3views1, MI 2740-*, Ro-5: unrelated ship drawings.
- Two more svep flats in model space:
  - 758 → 715 with roll notches (VA750)
  - 700 → 644.5 with a floor 231 mm longer

## VA900 "stor" (Part Databas, 2026-11-12)

**Sida** (1465.5 × 1044.6).
- Svep curve R 574.83. It is the same 1.0005 ellipse with the axis at 60.1°, so the same 1.81° tilt.
- Floor 890.29, back straight 216.73.
- Tak edge 628.16 at 23.76°.
- Front edge: vertical 426.2, then concave R≈345, then 713.3 at 18.65° to a filleted tip.

**Svep ny.**
- Width 875.60 at the cutting edge, 827.8 at the roll start (floor 884.74 at 1.547° per side).
- Roll zone 919.11 long, with 4 × 6 mm notches every 50.6 mm on both edges.
- Narrowest 809.25 at about 60°; 820.75 over the back straight (213.20).
- Developed 2017.05 = 890.3 + 216.7 + π/2 · ≈580, so Ri ≈ 575 at t 10 and K 0.5, within 1 mm. The roll notches start 5.5 mm before the floor tangent and end 3.5 mm past the back tangent.

**Tak bockat.**
- 820.81 → 863.86 over 680.34 (1.813° per side), then narrowing to 851.22 over 230.10.
- Bend line on layer 4, 770 from the svep end. The edge kink is 90 mm before the bend line.

**Sidoslit.** Outer R604.9, inner R528.8, 708.3 straight, R50/R23 ends.

**Sidoskär.**
- An L-shaped strip along the side's front edge: 1035.6 at 19.45°, inner R230, outer R≈366–368.
- 348.4 rising edge, chamfered top, 363.9 tip.

**Valsmall** (roll gauge). Band R1254.97 / R1085.93. It has the side's 216.73 back line and is 1465.5 wide.

## Geometry model (inference, high confidence)

**Flat sides.** Each side wall is one flat plate tilted about 1.83° to the centre plane. The bucket narrows towards the back-bottom and widens towards the front-top. Check, with the side's half-width as a plane in the side view:
- The floor taper gives b = −0.0270; the 1.813° tak taper (tak at 23.8–25°) then needs c = +0.0172.
- With these, the svep's narrowest point in the roll zone should be:

  | Model | Predicted | Flat |
  |---|---|---|
  | stor | 57.5°, half-width 405.2 | 404.6 |
  | MALL | 57.9°, half-width 428.0 | 427.5 |

- The tilt direction matches the ellipse axis on both side flats within 3°.

**Back straights.** They are drawn parallel. Flat sides would widen them by 3–4 mm per side. This is a drafting simplification, or trimmed at fit-up.

**Joints (MALL only).** In the 2011 MALL the side's edge lies on the svep's inner surface and Det 5 reaches below the svep, which pointed to an open corner. For "stor" Filip says the sides sit on top of the svep; that is the rule (round 4).

## VA900 stor: plates and assembly (2026-11-27)

**Plates**, from the OmniWin nest reports in HR (`(MATERIAL=…)(THICKNESS=…)` headers):

| Nest | Material, t | Parts in it |
|---|---|---|
| VA 900 Sidor | Hardox 10 | 2 × sida, "HR" logo plate |
| VA 900 Tak + Svep | Hardox 10 | svep, tak bockat (bend line on layer 4) |
| VA 900 Hardox 15mm | Hardox 15 | 2 × sidoslit |
| VA900 hardox främreslit 25 | Hardox 25 | 2 × sidoskär |

**Couplers on Drive:**
- `s70 VA-planer stor bockat tak`: S70, holes Ø70.3, c/c 600, a 140 mm front leg for the bent roof
- `s70 VA stor`: the flat-roof version, Ø71.0
- `s60 VA900`: Ø60, c/c 480.5

**Mock-up** (`tools/va_stor_mockup.py`, from the six stor DXFs). Findings, with how sure:

- **Sidoskär in the side's plane** (high).
  - Its outer edge matches the side's front edge within 0.2–1.0 mm on both straights. The corner angles are 108.34° and 108.42°.
  - Only 0.6 % of its area overlaps the side, and its t 25 = 10 (sida) + 15 (sidoslit).
  - Placed flush inside, it stands 15 mm proud outside, flush with the sidoslit.
  - The corner radii differ: R≈367 on the sidoskär, R≈345 on the side. That overlaps 1576 mm², up to about 5 mm, so the engine gives the sidoskär the side's own edge curve.
  - Its noses reach 357 mm ahead of the side tip, with the bottom at the svep's inner floor level.
- **Sidoslit** (high). It lies on the side's outer face, concentric with the svep curve. Outer R604.9 = the svep's outside R584.8 + 20.1. Its straight edge sits 20 mm under the svep's outside, and its front end is 182 mm behind the side tip.
- **Svep** (high).
  - Ri 574.8 (circle fit residual 0.016 mm), floor 890.3, back 216.7.
  - Developed 2017.05 = straights + π/2·(Ri + 4.7).
  - Width 875.6 at the front, at the sides' outer faces (the sides sit on the svep).
  - The top is trimmed to the roof underside (PL rule).
- **Tak bockat** (medium).
  - It lies on the sides' top edges (628.2) from the svep's outside, then on the sidoskär's top edge, bent 90° down at 770 mm.
  - The 140 mm flange runs down the sidoskär's front-top edge. The S70 ear's 140 mm front leg lies against it, which fixes the ear position along the roof.
  - Conflict: the sidoskär's top edge is 20.2 mm above the side's top edge, so a 10 mm roof on the sides runs 8 mm per side into it (11–12 cm³).
- **Widths** (plane model b −0.0270, c +0.0172, outer 875.6 at the svep front):

  | Where | Inside | Over the sidoskär |
  |---|---|---|
  | Svep front edge | 855.6 | 905.6 |
  | Sidoskär nose tips | 874.9 | 924.9 |
  | Side's top-front corner | 843.4 | 893.4 |

- **Mass without a skär:** 485.5 kg. Assumed: 2 × S70 ears, t30, 452 inside.

## Rules (v1, `bucketgen/families/va/`)

- **Frame.** GA: X width, Y back, Z up, origin at the side plates' front tip on the svep's inner floor. Exports: origin at the cutting edge's front-bottom centre.
- **Sides.** Flat plates; outer face X = X0 + bY + cZ.
  - b = −tan(floor taper), c from the roof taper along the roof line. VA900 stor: 1.5467° / 1.8126° → tilt 1.834°.
  - Width = over the sidoskär at the svep's front edge (Filip): X0 = W/2 − (t_sidoskär − t_sida)·√(1+b²+c²).
  - Or `width_def: clear_sidoslit_tips` (Filip rounds 51-52, the S60 tandskopor): the clear distance between the
    sidoslits' inner faces at their front tips, inner face to inner face. The VA sidoslit lies on the side's outside, so
    that is over the side plates there. Refused on a kamprofil bottom, which has no sidoslit.
  - A floor taper with a level roof taper leans the sides in with height (c < 0: 5° on the kabel gives 11°). Where the
    sides would cross below the roof, the build stops and says what to change (filler 3).
  - Template outlines are stored projected onto the side view. Projecting the shop's true-shape side by this tilt makes its svep curve a circle (R 575.018, residual 0.002 mm against 0.016 mm unprojected), which confirms the model.
- **Svep.** Rolled Ri 575.02 through 90°. The sides sit on it, flush outside; its top is trimmed to the roof underside.
  - Flat developed on the mid-surface (K 0.5), with roll notches every 5° (19 × 50.6 mm, as the shop's) and a valsmall.
- **Sidoskär.** In the side's plane, flush inside, with the side's own front-edge curve. Its noses reach 357 mm ahead of the side tip.
- **Sidoslit.** On the side's outside, proud of the svep by the wear-rib thickness (template 20.0).
- **Skär.** Hardox 500, t = svep + wear rib (30). Under the sidoskär noses, top flush with the floor, flush with the sidoskär outsides, 357 deep.
  - A skär that is not svep + rib is a warning, or a note where the preset records Filip's acceptance
    (`accepted: {skar_not_flush: true}`: the S60 drafts' t12 / t6 ribs on t30 / t25 skär, round 51).
- **Wear ribs (13 Slitlist).** Cross ribs, Hardox 500, t20 × 80. The width follows the shop rule: t10/15/20 → 80, t30 → 100. The sidoslit and the skär's underside are flush with them.
  - The first is 100 mm behind the skär, then a 60 mm gap (spacer jig), measured on the svep's outside and developed, until the radius ends: 12 ribs on VA900 stor.
  - Each rib's ends sit on the sides' outer planes, so every rib has its own length and flat.
- **Roof (02 Tak).** S355 t10 on the sides' top edges, flush outside. Bent 90° down on R10/V160, the verified pair Ri 16, K 0.33 (Filip round 8: one die setup): 770 developed from the back end to the bend line, 910 in all. Notched round the sidoskär tops.
- **Ears (08).** S70 "VA-planer stor bockat tak": holes Ø70.3, front leg against the roof flange, inside 452 (S-standard ± 1), t30 S355 (every standard S70).
  - Pin centres 600.25, the Open-S nominal (Filip round 8). The shop file has 600.00: the rear hole moves 0.25 mm along the ear, the outline stays.
- **Grades.** Ribs and skär Hardox 500; every other wear part Hardox 450; roof and ears S355.

## Check against the shop files (`tools/compare_va.py`)

| Flat | Largest deviation | Area | |
|---|---|---|---|
| 03 Sida | 0.015 mm | 0.000 % | identical |
| 06 Sidoslit | 0.053 mm | +0.006 % | identical |
| 08 S70 öra | 0.000 mm | 0.000 % | outline identical; holes: front 0.000, rear 0.250 mm (c/c 600.25 against 600.00) |
| VM Valsmall | 0.43 mm | −0.05 % | rule reproduces the shop's arcs |
| 12 Sidoskär | 4.0 mm | −0.60 % | the side's own edge curve in the corner (the shop file overlaps the side up to 5 mm) |
| 01 Svep | 5.5 mm | −0.09 % | exact development. The shop flat has a parallel back straight (820.75; the planes give 823.4) and a two-arc roll zone, and its notches start 5.5 mm before the tangent |
| 02 Tak | 8.9 mm | −0.20 % | flush with the side planes and notched round the sidoskär; the shop flat has its own taper and kink |

VA900_S70 r4 (12 ribs × 80, roof on V160, pins 600.25):
- Mass 686.2 kg.
- ISO 7451: 972 L struck, 1186 L heaped (the heap equals the 1:1 formula).
- Checks: all OK. Roof bend 42.8 t, 50 t/m against the 100 t/m marking; flange 140 against the 113 V160 needs.
- Coupler (Open-S S70): 452 inside, pins 600.25 (L3 nominal).
- Preheat 175 °C at the skär and rib joints (Hardox 500).
- Clashes are contact slivers of 0.06 cm³ or less.

## Profile from inputs (v2, `families/va/profile.py`)

Side view, Y back, Z up, origin at the side tip on the svep's inner floor. `tools/fit_va_profile.py` fits the inputs to a
stored template and reports the deviation: VA900 stor rebuilds within 0.2 mm (side), 0.6 (sidoslit) and 0.87 (sidoskär:
the shop file's front arc is not a true circle, best circle 0.42 mm off). Built from the inputs, every part's volume
matches the template build within 0.2 %.

| Input | What | VA900 stor | VA500 |
|---|---|---|---|
| `profile.Ri`, `floor_len`, `back_len` | svep inside radius; tip to the radius; radius to the roof underside | 575.0 / 889.9 / 216.7 | 500 / 544.5 / 201.8 |
| `profile.roof_deg` | roof underside, rising to the front | 23.73 | 25.99 |
| `front.segs` | side front edge from the tip: straights at absolute angles, len to the next virtual corner, r a tangent fillet or `{r, c, ends}` (a drawn arc that is not tangent); the last runs to the roof | 81.1 / 18.68 / 90.31, R46 / R368 | 81.1 / 28.86 / 94.86, R40 / R320 |
| `sidoskar` | nose (`nose_len`, `nose_h`, `nose_r`), front straights (`segs`), the face perpendicular to the roof (`face_ahead` or `face_depth`), top edge `top_above` the roof underside, rounds | nose 357, 19.68 / 103.88, face 166.5 ahead | Det 5: nose 280, 25.28 / 94.86 (R200 band), face 120 deep |
| `sidoslit` | front end (`front_y`, `front_z`, `front_r`), tongue (`tongue_deg`), inner arc (`inner_r`, `inner_c`), end round (`end_r`, `end_deg`); outer edge = svep outside + proud (the rib t) | 182 / 18.89 / R528.9 / R35.7 | Det 4: 19.5 / 29.0 / R459.8 / R30 |
| `roof.flat_to_bend` | empty: the flange inside `flange_behind_face` behind the sidoskär face | 770 (= rule with 34.5) | rule, 0 → 672.2 |

Two tools of the round:
- **Explicit arcs**: a shop drawing's radius that is not tangent (VA900 stor's R368 is 4.9 mm off tangent to the lower
  straight) is given as `{r, c: [dY, dZ] from the virtual corner, ends: first/last crossing}`.
- **Square-edged plates on leaning sides**: the outlines are side views, so the plates come out cut along X, bevelled by
  the side tilt. When that bevel exceeds 0.5 mm over the side's t (VA500: 2.6), the side, sidoskär and sidoslit become the
  largest square-edged plates inside their mating geometry (`geom/flats.square_edged`): no edge overlaps a neighbour,
  the wedge gaps (VA500 up to 5.3 mm at the t20 sidoskär) are welded. VA900's 0.3 mm stays as drawn.

## VA500 vinklad (HR, 2018) → preset `VA500_S45` (UTKAST)

Source: `VA 500-vinklad-V2 2018-03-01.dxf` (HR, same folder as the DWG; Filip round 13).
- **What it is:** the 2011 MALL construction (5 parts: svep, sides, flat roof, slitlist, a t20 front piece with a Ø150 tube
  eye) on R500, floor 685.1, back 183.4, with the sides leaning out about 15°: the svep flat goes from 458 at the cutting
  edge to 760 at the top (floor edges 1.547°, back straight 15.0° per side), the roof flat 762 → 918 (7.94° per side).
- **The drawing's side is stale:** Det 2's svep curve is the MALL ellipse (ratio 0.9995 = 1.8° tilt), so it was not
  redrawn for the 15° sides. Used as the side view; the engine develops the true shape.
- **Built in today's construction** (Filip round 4: the tube eye is replaced by the bent box roof): Det 5 below the roof
  → sidoskär (nose 280, the R200 band 120 wide), its top by the VA900 rule (face perpendicular to the roof, 120 deep,
  top 20 above the roof underside); Det 4 → sidoslit; skär, cross ribs, bent roof; S45 ears with a leg down the roof
  flange, the flange minus 15, tapering to a 15 mm tip (Filip rounds 16-17).
- **Confirmed by Filip (round 18):** S45 class; ribs t15 (sidoslit proud 15; the drawing's slitlist stands 16 proud); skär t25;
  roof flange 120 on the sidoskär face; the svep's back straight runs to the roof underside (201.8; the 2018 svep has
  183.4).
- **Result:** all checks OK (clash, plate fit, holes, bends, coupler, Fusion placement). 349.5 kg; ISO 7451 509 l struck,
  610 l heaped (350.8 kg with the ear legs); side tilt 14.8°; 488.9 over the sidoskär at the svep front (svep 465.6, the drawing's 458 at the cutting
  edge 140 mm further forward); 9 ribs 15 × 80.
- **Sheet:** `va500_sammanstallning-1.png` (assembly drawing, page 1).

## Open points

1. VA500: class, ribs, roof flange and back straight confirmed (round 18). The drawing's front-piece eye is not built (replaced by the box roof).

Round 8 answered the roof tooling (R10/V160) and the pin centres (600.25).

Round 4 (the 2011 MALL questions) is answered in `docs/DECISIONS.md`.

## Round 31 (2026-12-03): gallerskopa, Det 5 on every VA

- **Gallerskopa** (`sweep.kind: bars`, `screen.bar: kamprofil`, the default bar; presets SALL_S40, GALLER_S45; UTKAST).
  Filip: kamprofil 50 × 27 500 HBW, SB Gallerskopa S45 as the reference (1200, 350 l, 195 kg, gap 60). Profile 92 is
  Borox's drawing: H 50, W 27 at the shoulder, foot W1 7 with 45° chamfers, W2 21 under the rounded top (R10; the
  tangent arc gives 10.55). 1054 mm², 8.28 kg/m (Entrack's stock list: 8.0).
  - Placement (`screen.bar_dome`, Filip round 33): the chamfered foot on the svep line, the rounded top outwards, so the
    narrowest gap (between the shoulders, 10 out) opens outwards and stones do not jam; pitch = gap + 27.
  - Slots: each bar through a closed slot (1.0 clearance) in both sides, welded from outside. The sides carry a band
    below the bar line (bar + 20), rising from the skär's underside at the tip.
  - 17 Mittplåt (banana plate): on the centre line along the bar line, 15 inside it to 20 outside the bars, t = sides,
    from an inner width of 900. The bars run through it.
  - Cut list: the bars by length (area × length), Hardox 500.
  - Bar ends (round 34): cut square, 10 out of the sides' outer faces at the shortest point, welded round. No 06
    sidoslit on a kamprofil bottom.
  - Round 35: no 12 sidoskär on a sållskopa (`sidoskar.enabled: false`): the Hardox 450 side takes its outline, the cutter
    flush with the sides' outsides. Seated flush with the cutter (`screen.bar_seat`): the sides' lower edge on the cutter's
    underside, the bars inside with 20 of side below their slots, spaced shoulder to shoulder (the 60 gap holds on the
    radius); the volume to the bars' inner faces.
  - Round 36: the side closes the end of the box under the roof front; nothing above the roof's underside; the roof's
    back end flush with the side band's outer line (no svep), the band at full depth up to the roof.
  - Results: SALL_S40 171.2 kg, 207 / 271 l, 10 bars. GALLER_S45 266.9 kg, 344 / 470 l, 10 bars and the banana plate.
  - Ears that do not fit on the roof (rounds 34-35, `s_ears.fit_ears`, VA and PL): the tail trimmed first, down to a
    symmetrical standard ear, then the coupler ahead of the front by the rest (at most 2 × the pin), the leg kept as a
    gusset. GALLER_S45's S45 plate: tail 50, then 24 ahead.
- **Det 5 on every VA** (Filip: "Yes", also under the bent box roof). Legs not given by a shop flat come from the draft
  rule short = flange + 10, long = 2 × flange (VA500 130 / 240, VA900 stor 150 / 280), S355; confirmed (round 37).

## Away work 2026-11-29: sållskopa, double bottom, pin-on (UTKAST)

- **Sållskopa** (`sweep.kind: bars`; preset SALL_S40). The shop's 's40 sållskopa VAmodell': round bars Ø30 across, 90 mm
  pitch along the svep line (floor and radius), each in an R15.5 half-round notch in the sides' svep edge with its centre
  on the edge, ends flush with the sides' outer faces. The first bar is 75 behind the side tip (shop 76); the skär runs to
  the tip; no svep plate, valsmall, ribs or 06 sidoslit (`sidoslit.enabled: false`; the shop's 'sidoslit' file is the
  front band, the engine's 12). The bars are a cut list by length in the stycklista. The fitted side flat measures
  669.1 × 568.0 against the shop's 668.7 × 557.1; the band was fitted to their band file (nose 277.3, 20.54° / R128 /
  99.28° / R52, the face square to the roof). Not built: the 450 l set's flat bars on edge (R328–R404.8, 76.8 high)
  spaced across the width.
- **Double bottom** (`wear_ribs.kind: plate`): one wear plate (14) over the ribs' span, rolled with the svep, roll-checked
  (t15 Hardox 500 is beyond the rolls' rating plate: WARN, so buy it pre-bent).
- **Pin-on ears** (`coupler.type: PIN_ON`), as on the PL (`families/s_ears.py`); the VA leg down the flange is kept.
