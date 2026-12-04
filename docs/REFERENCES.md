# Reference drawings (Drive › Extra documentation)

Dimensioned drawings of bought-in or market buckets that Filip put in Drive for use as references (added 2026-12-04).
They are other makers' designs: use their **dimensions and proportions** to set or check presets, not their part
outlines. Everything in mm. "Drawn" = a dimension printed on the drawing; "read" = measured off the pixels.

| File | Kind | Printed dimensions | Our nearest preset | Use |
|---|---|---|---|---|
| `profilskopa-s45-300liter_grande.jpg` (SRF) | Profilskopa S45 1600/300, 300 l | 94° between the cutters, 300 at the bottom, 1602 over the sides, 1872 over the cutter tips; side view: 936 long, 395 / 200 / 50 (cutter foot, skär 200, lip 50), skär t20, heights 574 / 625 / 735, roof 21°, top view 46° | PROFIL_S45 (built from it, round 45) | In use |
| `profilskopa-s60-520liter_grande.jpg` (SRF) | Profilskopa S60, 520 l | **90°** between the cutters, 300 at the bottom, 1752 over the sides, 2097 over the cutter tips; side view: 1171 long, 440 / 250 / 50 (cutter foot, skär 250, lip 50), skär t25, heights 655 / 700 / 901, roof 19°, top view 38° | none (PROFIL1700_S45 is the nearest size) | A PROFIL_S60 preset in the round 45 construction straight from printed dimensions (no pixel reading); a second fit of the cutter construction (below) |
| `SRF 150mm gallerskopa S45.png` (SRF shop page) + `galler-s45-s50_grande.jpg` (its drawing) | Gallerskopa S45 1500, 550 l, 392 kg, 10-12 t | Round bars Ø40 at c/c 105 (gap 65), 925 deep, 680 high (ear top), 481 (roof front), back 27.5° from vertical, skär 16 x 150 500 HB, 50 lip | GALLER_S45 (kamprofil 50 x 27 through slots, Filip round 31) | Mass and volume check of the round-bar option (`screen.bar: round`, `bar_d: 40`, `pitch: 105`) at 1500 wide; SRF's bars sit **outside** a banana-shaped rib, ours pass through slots |
| `1600mm Planeringsskopa S60.jpeg` | Planeringsskopa S60 1600 | 1600 over the skär, 1516 between the sides, 1188 long, 699 to the roof, 789 to the pins, back 30°, skär 200 x 25, wear strips 60 TYP at 130, ears c/c 480.5 Ø60 inside 342, 1009 / 1072 pin to skär tip | PL1600_S60 (r2/r3, the shop's own) | Proportion check only: the shop's PL1600 is the master. Ears agree with the S-standard (E 480.5, I 342; ours L3 480.25 inside its ±0.5) |
| `1200mm Tandskopa S60.png` | Tandskopa S60 1200, 5 teeth | 1200 over the side cutters, 1108 / 1064 inside, teeth c/c 272, 1401 long, 1056 high, back 25°, skär t30 300 deep, 113.9 tooth reach, wear strips 80 TYP, side lean 2° TYP, ears 480.5 / Ø60 / 342, 1159 / 1227 / 1350 pin to tips | TAND5T_S40 (S40), TAND750, TAND2000_S90 | An S60 tandskopa preset (we have none between S40 and S90); tooth pitch and 2° side lean as a check of the tooth layout rule |
| `va gravs s60ritning_grande lång botten.jpg` (SRF) | VA grävskopa S60, long bottom | Only 1400 long and 129 (skär past the side) printed; the rest by scale | VA500_S45, VA900_stor | Weak: one printed length. Shows SRF's long-bottom VA proportion (side front edge a straight rake, bolt-on edge) |
| `450mm Kabelskopa S60.jpeg` | Kabelskopa S60 450 | 450 over, 374 inside, 1327 long, 813 + 350 (floor + skär), 555 to the roof front, 999 high, back 24°, skär t25, ears 480.5 / Ø60 / 342, 1199 / 1357 pin to tip | VA500_S45 (smal) | A narrow S60 bucket (kabelskopa) preset or a VA500-on-S60 check: 450 wide is below our VA range (VA500) |

Already in the folder before 2026-12-04 (in use): the S-standard 2011 (coupler table, `library/couplers.json`
`s_standard`), Open-S Rev A (`couplers.json` sizes), SSAB *Bending Hardox* and *Hardox Welding* (bend and weld tables).

## Cross-check of the round 45 cutter construction, and what round 46 settled

The S45 and S60 drawings print the same set of dimensions, and the S60's are all printed (90°, 300, 901, 2097, skär
t25). Width over the cutter tips, by how the 300 is read:

| Reading of "300 at the bottom" | S45 at 735 (drawn 1872) | S60 at 901 (drawn 2097) |
|---|---|---|
| Inside faces at the skär's top, tips over the inside faces (round 45's model: outer faces 300 apart, about 1800) | 1834 | 2052 |
| Inside faces at the ground | 1876 | 2102 |
| Inside faces at the skär's top, tips over the outside faces, cutter t | 1834 + 2t / cos 47° = 1872 → t ≈ 12.75 | 2052 + 2t / cos 45° = 2097 → t ≈ 16 |

**Round 46 (Filip: "for S45 the drawing decides the cutter thickness and tip width").** Read off the drawing itself:
its 300 extension lines drop from the cutters' inner bottom corners (on the skär's top), its 1872 lines from their outer
top corners, and the end face at each tip is about 18 mm wide and level (t = 18 cos 47° ≈ 12.4). So the third reading:
t 12.75 by the dimensions, t12 built (stock; 1870 over the tips, 2 mm short; t13 would give 1873). The S30 drawing read
the same way gives t 14.9 from its 1121 over the tips: the t15 assumed in round 45, a check of the reading. The S60's
2097 gives t ≈ 16 the same way.

## Our S60 buckets against the S60 drafts (2026-12-04; before round 50)

Round 50 built `TAND1200_S60`, `TAND900_S60` and `KABEL450_S60` from the drafts (their folders in Extra hold the
assembly sheets with mass and capacity): see DECISIONS round 50. The comparison below is from before, against the
re-classed S40 / S45 presets.

Printed dimensions against our builds, measured the same way (exact on our side; the drafts' printed figures). BucketGen
has one S60 bucket, PL1600_S60; the tandskopa and kabelskopa rows are our nearest presets re-classed to S60 at the
drafts' widths (TAND5T_S40 at 1200, VA500_S45 at 450). Dimensions whose end points the drafts leave unclear (1009, 1159,
1199, 1227, 555, the back angles) are not compared.

**1600 planeringsskopa vs PL1600_S60** (the shop's own archive model)

| | Draft | Ours | Difference |
|---|---|---|---|
| Over the skär | 1600 | 1600 | 0 |
| Inside between the sides | 1516 | 1511 (svep), 1474 at the lip, 1538 between the sidoslit tips | -5 |
| Back to the skär tip | 1188 | 1169 | -19 (-1.6 %) |
| Front pin centre to the skär tip | 1072 | 1015 | -57 (-5.3 %) |
| Roof top (front view) | 699 | 732 | +33 |
| Top (front view; ours: front pin top) | 789 | 873 | +84 |
| Pin c/c, inside the ears | 480.5, 342 | 480.25, 341.5 | within the S-standard |
| Skär | 200 x 25 | 250 x 25 | +50 deep |
| Wear strips | 60 wide | 80 wide (Filip round 7), 7 | +20 |

**1200 tandskopa vs TAND5T_S40 re-classed to S60, 1200 wide** (a 5 t bucket; the build warns its S60 ears pass the roof)

| | Draft | Ours | Difference |
|---|---|---|---|
| Over the side cutters | 1200 | 1200 | set |
| Inside (body) | 1064 | 1180 (svep) | +116 |
| Back to the tooth tip | 1401 | 1186 | -215 (-15 %) |
| Front pin centre to the tooth tip | 1350 | 1069 | -281 (-21 %) |
| Top (front view; ours: front pin top) | 1056 | 822 | -234 |
| Teeth | 5 at 272 | 7 at 200 | |
| Skär | 300 x 30 | 151 x 20 | -149 deep, -10 thick |
| Wear strips | 80 | 80 | 0 |

**450 kabelskopa vs VA500_S45 re-classed to S60, 450 wide** (a V-sided bucket; the draft's sides are straight)

| | Draft | Ours | Difference |
|---|---|---|---|
| Over the front | 450 | 450 | set |
| Over the top / inside | 450 / 374 | 949 / 742 (V sides) | a different shape |
| Back to the skär tip | 1327 | 1349 | +22 (+1.7 %) |
| Front pin centre to the skär tip | 1357 | 1326 | -31 (-2.3 %) |
| Top (front view; ours: front pin top) | 999 | 1172 | +173 |
| Skär | 350 x 25 | 280 x 25 | -70 deep |
