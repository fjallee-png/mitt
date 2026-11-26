# VA / smal family: inventory (draft, 2026-11-26)

Status: inventory only. Nothing is built until Filip answers the questions at the end. Figures were measured from the DXFs with `tools/dxf_inventory.py`. "Inference" marks conclusions drawn from geometry rather than read from a drawing.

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

**Joints.**
- The side's edge lies on the svep's inner surface.
- Det 5 reaches 16 mm below the svep's outer face over the svep's front 140 mm.
- Both point to the svep (and tak) sitting between the sides as an open corner, so the svep width is the inner width. The sides standing on the svep would collide with Det 5.

## Open questions for Filip

1. **Reference.** Which VA900 is the reference preset: the 2011 MALL (flat tak, front pieces with eyes) or the current "stor" set (bent tak, sidoskär, sidoslit, valsmall)?
2. **Eye.** What is the MALL's Ø144 eye for: a Ø139.7 tube across the mouth? The tube is not in the BOM.
3. **Joints.** Do the svep and tak sit between the sides (open corner)?
4. **Taper.** Is the 1.8° side tilt a fixed rule for all VA? Or is it defined as widths at the cutting edge and at the back?
5. **Width.** What is "900" measured over? The svep is 908 (MALL) or 875.6 (stor) at the cutting edge.
6. **Plates.** Thicknesses and grades for the stor set: svep, sida, tak, sidoskär, sidoslit, skär. The cutting edge (skär) is in no file found so far.
7. **Rolling aids.** Should the engine add the roll notches (4 × 6 every 50.6) and a valsmall for every rolled svep?
8. **Tak bend.** Ri/K and tooling for the bent tak, and the rule for its bend position.
9. **Couplers.** Which sources to use for S60/S70 on VA (`s60 VA900`, `s70 VA stor`)? And the plasma hole rule: `dia 71.5mm för 20mm plasmaskär` against a Ø70.3 hole. Does a pin hole get a compensation for plasma? PL ears are written net today.
