# VA / smal family: inventory and assembly (draft, 2026-11-27)

Status: reference chosen (VA900 stor) and a 3D mock-up made from its part files. The family builder starts once Filip has answered the round-5 questions at the end. Figures were measured from the DXFs with `tools/dxf_inventory.py`. "Inference" marks conclusions drawn from geometry rather than read from a drawing.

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

## Open questions for Filip (round 5)

1. **Sidoskär:** in the side's plane, flush inside, 15 mm proud outside, with the side's own front-edge curve?
2. **Sidoslit:** on the side's outside, 20 mm under the svep all along?
3. **Roof over the sidoskär top:** notched there, or narrowed to fit between the sidoskärs?
4. **Skär:** is there a cutting-edge plate in front of the svep or under the sidoskär noses (357 mm)? Size and grade?
5. **S70 ears:** thickness, grade (S355J2+N?) and inside spacing (452 as on PL1800?).
6. **VA width definition:** over the sidoskär at the svep front edge (905.6 on stor ≈ "900")?
7. **Roof bend:** Hardox 10 on R10/V80 gives Ri ≈ 13.5.
   - That is R/t 1.35 against SSAB's 3.5 for Hardox 450 t10.
   - Force is about 230 t at Rm 1400 over 860 mm, 95 % of 242 t. At Rm 1600 it is about 263 t, over the press.
   - Which Hardox is it, and is the bend accepted like the PL half-moon?

Round 4 (the 2011 MALL questions) is answered in `docs/DECISIONS.md`.
