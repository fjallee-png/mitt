# Decisions and findings

## Current rules (read this first; as of 2026-12-03, round 31)

This summary states what holds today. The rounds below it are the history, oldest first, and say why. Where they
disagree, this summary and the latest round win. "Pending" means answered by Filip but not yet built.

**Scope and workflow**

| Topic | Rule | Round |
|---|---|---|
| Families | PL, VA/smal, tandskopor (on the VA engine); gallerskopa / sållskopa (kamprofil 50 × 27 through slots, banana plate; VA engine) and profilskopa (sides measured from the floor; SRF's construction with straight separate cutters; PL engine) as UTKAST presets | 1, 19, away, 31, 45 |
| Front end | Fusion add-in dialog; the CLI and the Claude skill run the same engine. Changes = regenerate from parameters | 1 |
| Purpose | Custom buckets for a customer with an idea but not the exact dimensions: easy to use and to understand is a standing goal. Possibly later a "design and order your own bucket" option on the website (Finland and Sweden): the engine stays headless, customer text translatable | 53 |
| Det numbers | 01 Svep, 02 Tak, 03 Sida, 04 Halvmåne, 05 Takförstärkning, 06 Sidoslit, 07 Skär, 08 Öra, 09 Keps, 10 Stag, 11 Tandadapter (bought), 12 Sidoskär, 13 Slitlist, 14 Slitplåt, 15 Hörnskydd, 16 Sållstång, 17 Mittplåt | 1, 31 |
| Custom geometry | Every profile length and angle is an input; presets are input sets (`base:` inherits). A longer floor grows forward; roof and coupler stay | 9, 10, 12 |
| Cutting | Net shape, holes true size on the plasma. DXF layers CUT / BEND / TEXT import into OmniWin as wanted (tested by Filip, round 28). Plasma or oxy-fuel; never waterjet for buckets. Routing is Filip's in OmniWin; the engine assigns none | 1, 4, 26, 28 |
| Swedish characters | Paths, tags and names may hold å ä ö (Å Ä Ö) on Swedish Windows: written file names are ASCII (å ä → a, ö → o; labels and documents keep å ä ö), OpenCascade gets only ASCII paths, every text file is UTF-8 (settings and jobs also read with a BOM), the installer is ASCII-only and runs the console and Python in UTF-8. `bucketgen/textsafe.py`, `tests/test_swedish_paths.py` | 2026-12-03 |
| Quote basis | Geometry figures only; cutting time from OmniWin plan reports | 1 |
| Welds | `welds.mode: guide` (riktvärde) by default; buckets are not welded to a strict procedure | 3 |
| Regression | ±0.5 mm / ±0.5 % against r2/r3 (`tools/regression.py`) and against stored snapshots (`tools/snapshot.py`); both run on every push (GitHub Actions) | 1, filler |

**Plates and grades**

| Topic | Rule | Round |
|---|---|---|
| Grades | Skär and wear ribs Hardox 500; every other Hardox part Hardox 450; roof S355; ears, keps, stag S355J2+N | 2, 5, 6 |
| Plates per class | S30–S50 from the SRF fit (table in round 13), confirmed (round 25); S60/S70 are the PL1600/PL1800 presets | 13, 25 |
| VA skär | Thickness = svep + wear rib, flush with the floor and the ribs | 5 |
| Wear ribs | Cross ribs: first 100 behind the skär, then 60 gaps (spacer jig). Width t10–t20 → 80, t30 → 100. t = skär − svep (flush with the skär). On a PL by default from class S40; on a VA as the preset sets them | 6, 7, 30, 31 |
| Plate size | 2000 × 4000, 10 margin | 1 |

**Forming**

| Topic | Rule | Round |
|---|---|---|
| Svep | Rolled by default, with roll notches and a valsmall. Section bends R10/V160 when chosen (on Hardox t10 this fails SSAB's Rp/t: rolling is the method) | 2, 4, sweep |
| Rolls | T28 rating plate; practical limit Hardox 450 t10 × 1800. PL1800 rolled ≤ about 2050 wide | 7, 3, 25 |
| Press-brake bends | No bend longer than 3000 mm, the Amada's longest die setup (the press is 4420); every press-brake bend is checked | 25 |
| Bought forming | Svep thicker than the rolls take (2000 l Hardox 15) is bought pre-bent (`sweep.forming: bought`): no roll notches, no roll check; the flat is the order drawing, the valsmall the check gauge | 25 |
| Large buckets | One V160 setup for the whole bucket: roof, Det 5, half-moon, keps, VA roof on R10/V160 (Ri 16, K 0.33) | 8 |
| Small buckets | R10/V80 (Ri 13.5, K 0.385) | 3, 8 |
| Tool ratings | 100 t/m on R10, R25, V10–V160; press 242 t × 4420 | 7, 13 |
| Accepted | Keps short ends on V160; PL1800 half-moon at 112 t/m; wide keps near the press limit (notes, not warnings) | 3, 12 |

**Couplers, ears, keps**

| Topic | Rule | Round |
|---|---|---|
| Source | S-standard 2011 (Maskinleverantörerna) and Open-S Rev A; the earlier "specification" PDF is wrong | 12 |
| Classes | Machine weight from the S-standard load table: S30 2, S40 6, S40/240 7, S45/S50 11, S60 18, S70 30, S80 40, S90 70 t | 12 |
| Pins | c/c = Open-S nominal (S60 480.25, S70 600.25); S30/S40 by the 10 n + 0.25 rule; holes pin + 0.5 | 8, 11 |
| Ear spacing | L1 + 0.5 (S60 342, S70 452) | 11, 12 |
| Ear plates | Shop grindar plates. t: S30 12, S40 15, S45/S50 20, S60 25, S70 30. Slope runs down/back. S30/180 = S30 plate stretched (OK). S80/S90 (never made in the shop): from the S-standard, drawn by the S70 plate's rules, t35/t45; non-critical contours may be changed | 11, 12, 15, 25, 26 |
| Ear position | Front pin centred on the roof flange (legless ears); S60/S70 hook ears as drawn. An S plate (or pin-on) must end 10 mm inside the roof's back end. If it does not: first its tail is trimmed, never past a symmetrical standard ear (its rear end the mirror of its front end); only then the coupler moves ahead of the front by the rest, at most 2 × the pin, the VA leg down the flange kept; hook ears are trimmed but never moved; beyond that the build warns (the bucket is too small for that class). VA and PL. The PL templates' ears (S60 V2, S70 P1800) keep the round 27 tail cut | 12, 14, 26, 27, 34, 35 |
| VA ears | Leg down the roof flange, flange − 15, tapering to a 15 tip with R5 corners | 16, 17 |
| Keps | Optional, from S40 up. No slots on legless-ear buckets. S40 buckets: t6 S355 on R10/V80 (Ri 13, K 0.41, provisional), keeping leg 1's upper face; others t10. S60/S70: slotted V2 keps with stag | 14, 25 |
| Stag | Inner pair in the ear planes; outer pair midway between ear and side mid-planes at every width, S60 and S70 (S60 at 1600: ±468.4, V2 ±467.5); the keps taper follows | 25 |

**Tandskopor**

| Topic | Rule | Round |
|---|---|---|
| Teeth | Large buckets (always made to order): the system per order. Otherwise CAT J by class (S30/S40 J200 … S70 J350), two-strap adapters on a Hardox 500 cutter plate; outer teeth centred on the sidoslit, even spacing; cutter extended under the outer adapters | 19, 21, 25 |
| 5 t | `TAND5T_S40`: S40, J200, cutter t20, wear ribs t10, plates as drafted (confirmed), long HR profile with the sweeping side | 20–23, 25 |
| Roof stiffener (Det 5, every VA) and PL Det 5 | The square-cut plate placed by contact so it fits as cut, no hand trimming: the flange rests on the short leg (on its front corner, or on the flange's inner corner where the leg rises), front flush with the flange; the long leg's end corner on the roof, weld wedge outside. The legs (the flat) are the shop's; where no shop flat exists, short = flange + 10, long = 2 × flange (UTKAST). Between the side planes. Every VA closes the box with it, bent box roof included | 24, 25, 26, 31 |
| Strength | To the standards and industry norms; no design-load calculation (geometry checked against the S-standard) | 26 |
| 2000 l | `TAND2000_S90`: one-off for a 60 t machine, so S90 by the load table (S80 ≤ 40 t, S90 ≤ 70 t) on a drafted plate; svep bought pre-bent. "2000 l" is a name; the computed volume stands | 25 |


## Filip's answers, 2026-11-26

| Topic | Decision |
|---|---|
| Front end | Fusion add-in dialog (Windows, commercial licence). The engine also runs from the Claude skill and the CLI |
| Changes after a build | Regenerate from parameters; no live-parametric Fusion timeline |
| Families | PL (all variants), tandskopor, VA-/smalskopor (incl. koniska, bockat tak), såll-/profilskopor |
| Flats | Developed by the engine with the shop's Ri/K pairs, not by Fusion sheet metal |
| UI | English UI with Swedish part names; only Filip uses it |
| Det. numbering | Fixed across families: 01 Svep, 02 Tak, 03 Sida, 04 Halvmåne, 05 Takförstärkning, 06 Sidoslit, 07 Skär, 08 Öra, 09 Keps, 10 Stag. New types get new numbers, confirmed per family: 11 Tandadapter, 12 Sidoskär, 13 Slitlist, 14 Slitplåt, 15 Hörnskydd, 16+ såll |
| Inputs | Main tab plus an advanced tab where every rule is filled from the preset and can be overridden |
| Width | Definition chosen per build: cutting width / clear between sidoslit tips / clear at the lip. All three are reported |
| Svep | Rolled or section-bent, chosen per build |
| Sides | Bent half-moon, welded half-moon, plain, koniska |
| Couplers | S30–S80, OilQuick, Lehnhoff, direct pin-on, tilt/other brackets. Each needs a verified source |
| Edge/teeth | Welded flat bar; bought bolt-on edges and side cutters with the supplier's hole pattern; weld-on adapters (Combi, others TBD); side cutters and corner teeth |
| Extras | Wear strips under the svep, side and corner wear plates, keps for every coupler |
| Capacity | ISO 7451 struck and heaped (1:1) always reported. Size-to-target volume (tandskopor) |
| Tooling | Press 242 t × 4420 mm. Punches R1, R2, R3, R10, R25. V-dies 10, 15, 25, 30, 35, 50, 80, 160. Plate rolls to be added |
| Joints | Net shape; root gap per joint type exists, default 0 |
| Weld sizes | Filip supplies a joint table per family (`library/welds.json`) |
| Ear grade | S355J2+N |
| Plate check | 2000 × 4000 with a 10 mm margin |
| Cutting process | Routed by Filip in OmniWin; the engine assigns none |
| Quote basis | Geometry figures only; cutting time comes from OmniWin plan reports |
| Storage | Code in GitHub `fjallee-png/mitt`; release zips and builds on Drive › Arbete/Skopor |
| Presets | One validated reference per family: PL1600_S60 + PL1800_S70, VA900 MALL, tandskopa 5tonni, sållskopa 450l s45 |
| Regression | Within ±0.5 mm / ±0.5 % of r2/r3; larger differences listed and explained |
| Order | PL port → Fusion dialog → VA/smal → tandskopor → såll/profil |

## Filip's answers, 2026-11-26 (round 2)

| Topic | Decision |
|---|---|
| Sidoslit | r3's outline is the correct one (finding 2 closed) |
| Keps flat | Yes, cut it. Bent with R10 + V80 (Ri 13 as V2 models it; K 0.35 per DIN 6935, provisional until measured) |
| Keps and stag grade | S355J2+N |
| Svep | Mostly rolled (preset default `forming: rolled`). Section bends, when chosen, use R10 / V160 |
| Weld sizes | "You draft, I correct": sizes from the draft rule in `export/welds.py`, marked UTKAST until Filip confirms them in `library/welds.json` |

## Filip's answers, 2026-11-26 (round 3)

| Topic | Decision |
|---|---|
| Weld sizes | Not mission critical: buckets are not welded to a strict procedure (maybe the largest mine-pit buckets). `welds.mode: guide` (default) prints guideline sizes ("riktvärde"); `strict` marks them UTKAST to confirm; `none` lists joints only |
| Keps bend | Ri 13.5 mm on R10/V80; K best between 0.36 and 0.41. BucketGen uses 0.385, the middle, which keeps the flat within ±0.24 mm of either end of the range. V2's outer dimensions are kept; the bend centre moves 0.56 mm, the straights shorten 0.26 mm each |
| Plate rolls | 16 mm 1.4404 over the full width, about 2 m; top roll at least Ø300 (Filip's estimate) |
| Widest Hardox svep rolled | Hardox 450, 10 mm, 1800 mm: the roll check's known job (taken as the width under the rolls) |
| Wide keps | Acceptable: a keps bend near the press limit (PL2000 S70: about 225 t of 242) and tapered ends shorter than V80 needs. Accepted conditions stay as notes and no longer raise a build to WARN; over 242 t still fails |

## Filip's answers, 2026-11-27 (round 4, VA)

| Topic | Decision |
|---|---|
| VA reference | VA900 "stor": the Part Databas set of 2026-11-12. The 2011 MALL is history |
| VA joints | The sides sit on top of the svep. The roof sits "where it fits best": no fixed rule, fitted per design |
| VA taper | Set by dimensioning. The engine takes widths at named stations; the side tilt follows from them |
| VA width | "900" is roughly the opening at its widest |
| VA plates | From the OmniWin nest reports in HR (MATERIAL/THICKNESS headers): svep, sidor and tak Hardox 10; sidoslit Hardox 15; sidoskär ("främre slit") Hardox 25 |
| Rolling aids | Roll notches and a valsmall for every rolled svep, PL included |
| 10 mm bends | "Same as always": R10 punch, V80 die (the keps pair: Ri 13.5, K 0.385, provisional for Hardox) |
| MALL Ø144 eye | A tube-stiffener variant, replaced by the bent box roof used today |
| Plasma holes | No oversize on the Messer plasma: holes stay true size (as the engine already writes them) |

## Filip's answers, 2026-11-27 (round 5, VA900 stor assembly)

| Topic | Decision |
|---|---|
| Sidoskär | In the side's plane, flush inside (15 mm proud outside); the engine gives it the side's own front-edge curve |
| Sidoslit | Proud of the svep's outside by the wear-rib thickness, flush with the 20 mm wear ribs under the svep |
| Roof at the sidoskär | "Unsure, probably notched": the roof is notched around the sidoskär tops |
| Skär | Hardox 500; thickness = wear rib + svep, so it is flush with the floor on top and with the ribs underneath |
| Ears | S355; the spacing is the S-standard (S70 inside 452 ± 1, Filip earlier). The Open-S document could not be read from this session |
| VA width | Over the sidoskär at the svep's front edge (905.6 on VA900 stor); or clear between the sidoslit tips (round 51, the S60 tandskopor) |
| Roof grade | S355, not Hardox: the roof is not a wear area and Hardox roofs crack around the coupler ears. Bent on R10/V80 (Ri 13.5, K 0.385) |
| Not yet given | Wear ribs and ear thickness: answered in round 6 |

## Filip's answers, 2026-11-27 (round 6)

| Topic | Decision |
|---|---|
| Wear ribs (VA) | Cross ribs, Hardox 500: the first 100 mm behind the skär, then 60 mm between ribs, along the floor and round the svep radius until it ends ("ish"). Rib bar width not given: 40 assumed |
| S70 ears | As every standard S70: t30, S355 |
| Grades | Ribs and skär always Hardox 500, in every bucket. Every other Hardox part goes to Hardox 450 ("we used to work with 400 mostly but 450 is the better alternative overall"): PL Det 06 and VA sidoslit changed from 400 to 450 |
| Roof notch (VA) | Confirmed: the roof is notched round the sidoskär tops, no clearance |

## Filip's answers and shop data, 2026-11-27 (round 7)

| Topic | Decision / data |
|---|---|
| Wear ribs | Width by thickness: t10, t15, t20 → 80 mm; t30 → 100 mm (`library/wear_parts.json`). The 60 mm is the gap: tack-welded with a 60 mm spacer jig. VA900 stor: 12 ribs, 80 × 20 |
| Documents | Saved in Drive Skopor: Open-S "Dimensions and data for mechanical work tool manufacturers" Rev A 2021-05-17; SSAB "Bending of Hardox wear plate" 105-En-V3-2024; SSAB "Welding of Hardox" 103-EN-V5-2024 |
| Press brake | Amada Promecam. Air-bending chart (V 6–500, min flange b, natural inside radius r, kN/m per t and V for mild steel) in `library/tooling.json` |
| Tool ratings | Markings: R10 punch 017010, V80 die 013560 (85°), V160 die 014011 (80°): each MAX 1000 kN/m (100 t/m). Segments 415 (dies), 835 (R10) mm |
| Plate rolls | T28 Plåtvals, E.T.-Maskiner (E.T. Karlsson & Co AB, Stockholm); no spec plate. Rating plate for SS 2333/43/53: t1–6 D ≥ 400 × 2 m; t8 D ≥ 500 × 2 m; t10 D ≥ 500 × 1.5 m or D ≥ 1000 × 2 m; t12 D ≥ 500 × 1.0 m or D ≥ 1000 × 1.5 m |

**What the data changed** (engine):
- **Bend checks** now compare force per metre with the lowest tool rating, and SSAB's punch radius Rp/t and die opening W/t (Table 2).
- **Roll check:** the smallest diameter comes from the rating plate.
- **New `coupler` check** against Open-S.
- **Weld list** prints preheat from SSAB Table 4a.
- **Hardox 500 Rm** is now 1650, from the SSAB 2024 table.

**Findings to decide:**
1. **Tool ratings exceeded on paper.** The force formula matches the Amada chart within 1 % at Rm 450.
   - Keps (S355 t10, R10/V80): 99 t/m at typical Rm 520, 121 t/m at Rm 630.
   - VA roof, same tooling: the same figures.
   - PL1800 half-moon (Hardox 450 t10, R25/V160): 112 t/m.
   - All three are over the 100 t/m marking. The VA roof could go to R10/V160 (the verified pair, Ri 16 / K 0.33): 50 t/m, and its 140 flange clears V160's 113.
2. **Open-S, S70:** ears 452 inside are within 451.5 +1/−0.5, but pins at c/c 600.0 sit on the lower limit of 600.25 ± 0.25. Drawing 600.25 would centre the band.
3. **Open-S, S60:** the PL1600 bracket from the V2 STEP is 345 inside against 341.5 +1/−0.5, and its c/c 480.0 is on the lower limit of 480.25 ± 0.25.
4. **Plate rolls:** the rating plate stops at 12 mm (1.5 m) for stainless. Filip's earlier "16 mm 1.4404 over 2 m" is not on it, so it was dropped as a reference. The known Hardox 450 t10 × 1800 job stays the practical limit.
5. **Two SSAB force formulas:** the 2024 formula b·t²·Rm/((W − Rd − Rp)·9800) gives about 20 % less than c = 1 + 4t/W. The engine keeps the latter because it matches the press maker's chart.

## Filip's answers, 2026-11-27 (round 8)

| Topic | Decision |
|---|---|
| VA roof | R10/V160, the verified S355 pair (Ri 16, K 0.33): "the less die setups needed the better". 50 t/m against the 100 t/m marking; the 140 mm flange clears the 113 mm V160 needs at 90° |
| One die setup | Large buckets: V160 goes in once and stays for the whole bucket: svep section bends, roof, Det. 5, half-moon, keps, VA roof. "Smaller buckets have thinner plating so V80 is widely used there": the R10/V80 pair (Ri 13.5, K 0.385) stays in the library for them |
| Keps (PL1600, PL1800) | R10/V160, Ri 16, K 0.33. 50 t/m (was 99–121 on V80); force 75 t (PL1600) and 84 t (PL1800), was 160–200 t. The 3D keps keeps V2's outer mould line; only the inside radius follows the tooling |
| Pin centres | The Open-S nominal: S60 480.25, S70 600.25 (L3 ± 0.25). The rear hole moves along the ear; the front hole, the outline and the boss stay |
| S60 bracket | 345 inside against Open-S L1 341.5 (+1.0/−0.5): the coupler check keeps flagging it. Filip: "Since it's wider than the standard yes of course. It might not be the best way of going about it though." |

**Engine changes:**
- **Short flange ends** are accepted per part *and* die (`accepted.short_ends`): the half-moon on V160 (r2: "leave as they are") and the keps on V80 (round 3). The keps on V160 is not covered, so it warns.
- **DXF hole centres** were off; fixed. Each centre was the mean of the hole's 3° sample points, and a closed sampling counts its seam point twice. So every hole sat r/121 towards its seam: 0.25 mm on Ø60.5 and 0.29 mm on Ø70.3. A least-squares circle fit now gives the exact centre.
  - The r2 toolkit has the same code, so the r2/r3 DXFs and Fusion sketches carry the same offset.
  - Pin c/c was not affected, because both holes of an ear are offset the same way.
  - The STEP holes were always right.
- **`tools/compare_va.py`** matches holes as well as outlines. The S70 ear's rear hole is the one explained difference: 600.25 against the shop file's 600.00.

**Findings to decide:**
1. **Keps on V160.** Leg 2 tapers to 40 mm (PL1600) or 34 mm (PL1800) from the bend line at the tips; V160 needs 90 mm at 55°.
   - The last 120 / 136 mm of each end are short of that.
   - Over the last 92 / 108 mm, leg 2's edge is inside the 80 mm half-opening, with no shoulder under it at all.
   - On V80 the short zone was 3 / 12 mm.
2. **PL1800 half-moon.** Hardox 450 t10 on R25/V160 is 112 t/m at Rm 1400 against the 100 t/m marking. Unchanged since r2, and V160 is the widest die in the shop.
3. **S60 bracket.** Pull the ears in to 342.0 (nominal 341.5 + 0.5, the same margin as S70's 452 against 451.5), with the keps slots following, or keep V2's 345?

## Filip's answers, 2026-11-27 (round 9, sizes)

| Topic | Decision |
|---|---|
| Size range | S30–S70 are all common; S80 and up are rare |
| Custom geometry | The generator must take a customer's own instructions directly, "from very long sweep with a low roof to custom angles everywhere". Scaling and stretching are per order, not fixed variants. This is why Filip wanted an easy generator in the first place |
| Shop envelope | No svep wider than 2 m and no Hardox thicker than t10 made so far (as far as Filip knows) |
| Order | Size handling (parametric profiles, coupler classes) for PL and VA comes before tandskopor: "arguably the most important part" |

**Archive survey** (HR folder titles, all three pages, plus the PL-RT 1400 and PL 900 GA drawings):
- **Sizes in HR:**
  - PL: 900, 1000, 1200, 1250, 1300, 1400 (RT S45), 1500 (8 t), 1550, 1600, 1800.
  - VA: 300/400 to 900. Tooth buckets: 90 l to 2000 l. Smalskopor: S30–S60. Tjälkrok: S30–S70.
  - Nothing at S80/S90.
- **Same svep at every size:** a floor straight, one radius and a back straight.

  | Model | Floor | Radius | Arc | Back |
  |---|---|---|---|---|
  | PL 900 (GA) | | R299 | 78° | |
  | PL-RT 1400 (GA) | 460 | R400 | 78° | 92 |
  | PL1600 (engine, mid-surface) | 395 | Ri 482.5 | 78° | 193 |
  | PL1800 (engine, mid-surface) | 585 | Ri 472 | 78° | 239 |

- The GA drawings' "102°" is the angle between the floor and back lines, so their arc is 78°, as on PL1600/1800 (corrected on the same day).
- **The small PLs in HR are the older construction:** an eye on the sidoslit for a tube (Ø118 on PL-RT 1400, Ø71 on PL 900), an S355 svep, t10 plate throughout, and a Hardox t20 sidoslit.

## Filip's answers, 2026-11-27 (round 10, profile inputs)

| Topic | Decision |
|---|---|
| Construction | All buckets are box roofed, small ones too |
| References | The drawings are in HR under smalskopa, tandskopa or plXXXX. Online images may serve as rough references |
| Ears | HR › grindar |

**What the engine does now (PL):**
- **Profile from inputs.** The spec's `profile`, `front`, `sidoslit`, `halfmoon` and `roof` sections build the svep, the side plate's front edge, the sidoslit, the half-moon plane and the roof length (`families/pl/profile.py`). The rest of the PL construction is unchanged. The registry declares the main inputs, which appear on the dialog's new Profile tab.
- **Presets are input sets.** `tools/fit_pl_profile.py` derived PL1600_S60 and PL1800_S70 from their archive templates and rebuilds them:

  | Feature | PL1600 | PL1800 |
  |---|---|---|
  | Front edge | 0.1 mm | 0.3 mm (the as-drawn arc is not quite tangent) |
  | Sidoslit | 0.5 mm | 0.3 mm |
  | Half-moon plane, roof line, roof length | exact | exact |
  | Every part (symmetric difference) | within 0.17 % | within 0.17 % |

  Mass, capacity, clash pairs and checks are unchanged. The regression still builds from the templates.
- **Rules found in both models:**
  - Sidoslit band 145.2 mm across the lower front straight and its fillet.
  - Sidoslit radii: tip R19.3, top R24.1, back compound R36.2/R90.2.
  - Sidoslit top 7 mm above the roof's top surface.
  - Roof front-top corner 35 mm behind the sidoslit's top front.
  - The half-moon bend line differs: PL1600 on the svep arc's chord, PL1800 about 60 mm above it. It is a preset value.
- **Rules made to follow a custom profile:**
  - The svep back stays 0.66 mm under the roof underside on PL1600 (r2), so a lower roof takes the back down with it.
  - The sidoslit nose's corner is placed below the top edge, so the nose follows the roof height.
- **Clash check:** an overlap now counts as a contact sliver when its mean thickness (2V/A) is under 0.3 mm. The sidoslit tip on the svep lip (r2: 0.21 cm³, a 0.8 mm wedge) has its own allowance per Det pair (`checks.contacts: {'01|06': 0.5}`).
- **Test builds:**

  | Build | Inputs | Mass | ISO 7451 struck / heaped | Status |
  |---|---|---|---|---|
  | "Long sweep, low roof" | PL1600 S60, floor +300, roof −73 | 528 kg | 796 / 1004 L | WARN (only the known keps and S60 bracket notes) |
  | "Custom angles" | floor 16°, R420, front 145°/95° | 445 kg | 511 / 702 L | WARN (only the known keps and S60 bracket notes) |

**To confirm:** with a longer floor the bucket grows backwards. The bracket stays on the roof's front flange, where it hooks, at the same place relative to the lip.

## Filip's answers, 2026-11-27 (round 11, coupler classes)

| Topic | Decision |
|---|---|
| S couplers | "Teknisk Specifikation S-fästen (S30-S90)" saved in Drive › Extra documentation |
| Keps | An occasional customer option, design not fixed: "free to model it whichever way is easiest" |

**The specification against Open-S Rev A** (both cover S45–S90; the library keeps Open-S there):

| | Open-S Rev A | Specification | Used |
|---|---|---|---|
| Inside width | L1 +1.0/−0.5 (S60 341.5) | I ±1 (S60 342) = L1 + 0.5 on every size | the same: L1 + 0.5 (Filip's S70 452) |
| Pin c/c | L3 ±0.25 (S60 480.25) | A ±0.2 (S60 479.8), 0.45 lower on every size, below the Open-S band | Open-S (Filip round 8: 10 n + 0.25) |
| Pin tolerance | f8 (shaft) | "H9", a hole tolerance (up to +0.074 on Ø60) | f8 |
| Max plate at the pins | L5 (S60 45) | G (S60 60) | L5 |

- **S30 and S40** (not in Open-S): taken from the specification, with L1 = I − 0.5 and L3 by the 10 n + 0.25 rule. That gives S30 200.25 / 152, S30/180 230.25 / 182, S40 300.25 / 202 and S40/240 300.25 / 242.
- **Ear thickness** defaults to the upper end of the specification's typical range: S30 12, S40 15, S45/S50 20. Today's S60 (20) and S70 (30) stay.

**What the engine does now:**
- **New coupler `S_GRIND`** (choose `coupler.size`): the shop's ear plates from HR › grindar, one per class. `tools/make_ear_library.py` reads them into `library/ears`.
  - For S60 it uses the box-roof ear "s60 grind pl1600 bockat tak", which has a hook leg 150 deep. "s60 grind" is a 300 mm tall plate for other tools.
  - The ear stands on the roof's top face. Its seat's front end (or the hook leg's back face) is at the roof's front-top corner.
  - The pins are level at the class c/c. The rear hole moves; its boss stays. The S30 drawing's pins are 1.2 mm out of level, and that is corrected.
  - Holes are pin + 0.5. The ears sit L1 + 0.5 apart. No stag: they belong to the keps option.
  - Pins above the roof: S30 57.7, S40 75, S45/S50 90, S60 99.4, S70 120.
- **`profile.scale`** reproduces the shop's "uppskalad 15 %" variants. Every profile length is scaled; angles, plates, coupler and width stay.
- **Checks:** a pin c/c more than 1 mm off the chosen class (e.g. carried over from an S60 preset) is replaced by the class value, with a warning. An ear flat without two full pin holes now fails the holes and coupler checks; before, it passed silently.
- **Test build PL1200 S45** (PL1600 profile × 0.8, t8 plates as placeholders, roof on R10/V80): OK on every check. 221 kg, ISO 7451 273 / 365 L.

**Open:**
- **Ear position along the roof.** On the scaled S45 and S70 test buckets, the rear boss overhangs the bucket's back by about 30–40 mm.
- **Keps with `S_GRIND`:** not modelled yet. The build warns and leaves it out.

## Filip's answers, 2026-11-27 (round 12)

| Topic | Decision |
|---|---|
| Ear position | "Front pin centred on the roof flange, for every ear": legless ears (S30–S50) and ears with a leg down the flange alike |
| Ear thickness | S60 25; the rest as proposed: S30 12, S40 15, S45/S50 20, S70 30 |
| S-coupler sources | The earlier specification PDF was generated by Gemini and is wrong. Its tolerances were reversed: "the coupler grips the pins from between them and presses outwards, hence the extra space". Replaced by the real document, the S-standard 2011 (Maskinleverantörerna) |
| Plates per class | Derive or extrapolate from the old tube variants in HR and from other manufacturers' published specs |
| Small VA | Filip will look for current small VA files |
| Accepted | The keps' short ends on V160; the PL1800 half-moon at 112 t/m |
| S60 bracket | 342 inside (V2 STEP: 345) |
| Longer floor | The cutter moves forward and the sides, sidoslit and svep stretch. The roof and coupler stay where they are unless specified (the earlier rule grew the bucket backwards) |

**S-standard 2011 (Maskinleverantörerna), section 7, read from the figure:**
- **Bracket (our ears):**
  - E: pin c/c ± 0.5 (S60 480.5)
  - I: inside width ± 1 (S60 342)
  - J: pin, f8
  - F: pin line above the base, min (S60 85)
  - G: radius round the pins, max (S60 60)
  - K: plate length, max (S60 600)
  - H, L, M, N: other maxima
- **Coupler:** A is the jaw spacing ± 0.2 (S60 479.8), B the seat H9, D the outside width.
- **Load table:** maximum machine weight per class: S30 2, S40 6, S40/240 7, S45/S50 11, S60 18, S70 30, S80 40, S90 70 t.
- **Check against Open-S Rev A:** every Open-S band for S45–S90 lies inside the S-standard's (S60: c/c 480.0–480.5 inside 480.0–481.0; inside width 341.0–342.5 inside 341–343).
- **S30/S40** come from the standard:
  - inside width I: 152 / 182 / 202 / 242
  - pin c/c by Filip's 10 n + 0.25 rule, inside E ± 0.5: 200.25 / 230.25 / 300.25 / 300.25
  - pin J: 30 / 40
- **Shop ears against the standard:**
  - S40, S45 and S50 are longer than K (416 / 566 / 566 against 380 / 520 / 520).
  - Every pin is at least F above the base.
  - These are kept as notes, not checks.

**What the engine does now:**
- `library/couplers.json` holds the S-standard table (S30–S120). The S30/S40 entries are rebuilt from it. S60 ears default to t25.
- **`S_GRIND` legless ears:** the front pin sits on the roof flange's mid-plane. The S60 hook ear keeps its leg against the flange as drawn, and the build notes it (see Open).
- **S60 V2 bracket:** 342 inside. Ears and ear gussets move 1.5 mm in each; the keps slots follow.
- **Floor length:** the svep back (inner face) and the arc's back tangent are the anchor, and the floor grows forward.
  - The front edge is drawn for `front.floor_ref`. A different floor re-aims its first straight from the moved front corner to its upper corner, and the sidoslit band follows.
  - The roof keeps its outer-mould length from the svep back (`roof.length`), so the roof and coupler stay.
  - PL1600 keeps its template's 0.009 mm lip rounding, so both presets still rebuild their templates.
- **Guards:** an ear spacing or pin c/c carried over from another class (e.g. the S60 preset's 342 on an S45) is replaced by the class value, with a warning.
- **Builds:**

  | Build | Status | Mass | ISO 7451 struck / heaped |
  |---|---|---|---|
  | PL1600_S60 | OK | 462.8 kg | 608 / 817 L |
  | PL1800_S70 | OK | 670.3 kg | 899 / 1213 L |
  | PL1600 with floor +300 and roof −73 | OK | 476.8 kg | 600 / 882 L |

**Plates per class: draft** (`library/plates_by_class.json`, UTKAST, for Filip to correct). Hardox 450 svep, sides and sidoslit; Hardox 500 skär; S355 roof.

| Class (machine) | Svep | Sida | Roof / Det 5 | Sidoslit | Skär | Roof die | Half-moon die |
|---|---|---|---|---|---|---|---|
| S30 (≤ 2 t) | 6 | 6 | 6 | 15 | 15 × 150 | V80 | V80 |
| S40 (≤ 6–7 t) | 8 | 6 | 8 | 15 | 20 × 150 | V80 | V80 |
| S45 / S50 (≤ 11 t) | 8 | 8 | 8 | 20 | 20 × 200 | V80 | V160 |
| S60 (≤ 18 t) | 10 | 8 | 10 | 20 | 25 × 250 | V160 | V160 |
| S70 (≤ 30 t) | 10 | 10 | 12 | 20 | 30 × 300 | V160 | V160 |

- **Basis:**
  - The old tube buckets in HR are t10 S355 throughout, with Hardox 20 sidoslit and Hardox 25 skär (PL1300/1500).
  - SSAB: Hardox 450 replaces thicker mild steel at about 25 % less weight, so t10 S355 ≈ t8 Hardox.
  - Machine classes are from the S-standard's load table.
- **Published data** (search snippets; the pages themselves are outside this environment's network):
  - bracket side plates S40 15, S45/S50 20, S60 25, S70 30
  - skär: S45 20, S60 25
  - EMA S45, 1400 mm, 400 l: 256 kg, skär 20 × 150
  - Todd/Carrus S60, 1600 mm, 650 l: 485 kg
- **Draft preset `PL1200_S45`:** PL1600's profile × 0.8, S45 ears, these plates. OK on every check: 227 kg, ISO 7451 270 / 362 l.

**Open:**
- **Ears with a hook leg.** As drawn, the front pin is ahead of the flange's front face: PL1800 S70 0.5 mm, V2 S60 30, grindar S60 bent roof 49.9, VA S70 57.5. Centring the pin on a 10–12 mm flange would put those legs 6–53 mm into the flange.
- **Keps with `S_GRIND`.**
- **Plate table:** Filip to correct. Superseded by round 13 (SRF fit).

## Filip's answers, 2026-11-27 (round 13, plates from SRF)

| Item | Answer | Done |
|---|---|---|
| Plates per class | Extrapolate from Svenska Redskapsfabriken's published data (web pages); manufacturer sites may be allowed | Environment allows redskapsfabriken.se, arkmix.se, emasweden.com, nevomaskin.com, mekosvets.se, seequipment.se, toddtimber.se, steelwrist.com. Table refitted below |
| BOM from a recent small box-roofed bucket | None | — |
| Small VA files | DXF in the same folder as the DWG | Next: VA parametric profile and a small VA check (task 24) |
| V10–V50 dies, R25 punch | Rated 1000 kN/m (100 t/m), as R10, V80, V160 | `library/tooling.json` |
| S30–S50 ears without a bent-roof variant | Use the plain ones | Already the behaviour: `library/ears/S30–S50.json` are the plain grindar plates, pin centred on the roof flange |

**Plates per class from SRF** (`library/plates_by_class.json`, still UTKAST). Method:
1. Our PL profile, scaled (`profile.scale`) to each SRF bucket's width and published volume, taken as struck. Keps off.
2. One common factor on every plate (svep, sida, roof, Det 5, sidoslit, skär) solved so the mass equals SRF's. Varying only svep and sides could not fit: at small scale the fixed parts (sidoslit, skär, ears) dominate, giving factors from 0 to 1.75.
3. Rounded to stock thicknesses and rebuilt at every SRF point.

| Class (machine, SRF) | Svep | Sida | Roof / Det 5 | Sidoslit | Skär | Fit vs SRF mass |
|---|---|---|---|---|---|---|
| S30 (0.5–1 t) | 4 | 4 | 4 | 10 | 10 × 150 | +4 % |
| S30/180 (1–2 t) | 4 | 4 | 5 | 10 | 12 × 150 | −4 % |
| S40-light (2–3.5 t, ≤ 175 l) | 5 | 4 | 5 | 10 | 12 × 150 | +9 / +5 / −7 % |
| S40 (3.5–6 t) | 6 | 5 | 6 | 12 | 15 × 150 | +8 / −4 / −7 % |
| S45 / S50 (5.5–10 t) | 6 | 6 | 6 | 15 | 20 × 200 | +5 / −2 / −5 % |
| S60 (12–18 t) | 10 | 8 | 10 | 20 | 25 × 250 | PL1600 preset; −7 % (SRF with keps) to −13 % |
| S70 (18–30 t) | 10 | 10 | 12 | 20 | 30 × 300 | PL1800 preset; −20 % at 2000 / 1300 l |

- **SRF points** (width mm / litre / kg):
  - S30 800/55/50
  - S30/180 1000/90/78
  - S40 1000/90/77 … 1300/300/180
  - S45 1300/300/190, 1300/350/215, 1400/400/240; skär 20 × 200
  - S60 1500/600/450 with keps; skär 25 × 250
  - S70 2000/1300/950; skär 30 × 270
- **Confidence:**
  - Medium-low, about ±1 mm per plate. The fit gives the mass-weighted mean thickness. How SRF splits it between svep and sides is inferred: svep ≥ sides, as in the shop's presets.
  - The volume convention is assumed (struck); if SRF quotes heaped, our buckets come out smaller and the plates about 10 % thicker.
- **S60 and S70 stay the shop's own designs.** SRF is 13–20 % heavier at the larger sizes. Likely causes: keps, ribs, wear strips, thicker svep (inferred, not published).
- **Tooling:**
  - Hardox t4–t6 on V80: W/t 13–20, so SSAB's ≥ 12 holds.
  - Half-moon on R25 (Rp/t ≥ 3 for t < 8).
  - `PL1200_S45` moves its half-moon from V160 to V80. Its tapered end, last 22–24 mm, is accepted short on V80, as it was on V160 (UTKAST).
- **Draft preset `PL1200_S45`** with the S45 row: OK on every check. 185.4 kg, ISO 7451 270 / 362 l. SRF S45 1300 mm / 300 l weighs 190 kg.

**Open:** plate table for Filip to correct. (Hook-leg ears and keps with `S_GRIND`: answered in round 14.)

## Filip's answers, 2026-11-27 (round 14)

| Item | Answer | Consequence |
|---|---|---|
| Hook-leg ears | Not used on smaller buckets: use the plain standard ears | S30–S50 keep the plain grindar plates with the front pin centred on the roof flange (already the behaviour). Hook ears stay on S60/S70 as drawn, leg face at the flange front (assumption: the round 12 centring rule applies to legless ears only) |
| Keps | An added feature some customers want, mostly on bigger machines to protect quick-coupler (Oilquick) parts. Not needed below S40 | Keps is offered from S40 up and stays optional (default off on S_GRIND presets). S30 / S30-180: no keps option. S40–S50 keps for `S_GRIND`: to be built (free design, round 10) |

**Follow-up (Filip, round 14): no slots in a keps on buckets with plain (legless) ears.** Built (UTKAST):
- **Position:** V2's section (t10, 55° bend, R15 rounds, V2 tapers) turned so leg 1 lies level, its upper face in the roof's top plane and its free edge in the roof flange's front plane.
  - The plain ears' seats overhang the roof front (about 35 mm on S40, 40 mm on S45/S50; round 15 turned the ears) and rest on leg 1. Ear/keps gap is 0 with no overlap.
  - Between the leg end and the roof's outer bend radius (Ri + t) there is a 2.2 mm wedge, which serves as the weld groove.
- **Length and tapers:**
  - Length: side outer planes − `keps.len_clearance` at leg 1's middle.
  - No stag. The taper's virtual corner sits midway between the ear mid-plane and the keps end (S45 at 1200 wide: ±361).
- **Not offered below S40:** S30 and S30/180 warn and build without it.
- **Bending:**
  - t10 on V80 is 121 t/m, over the 100 t/m rating. `PL1200_S45` therefore bends its keps on the verified R10/V160 pair (Ri 16, K 0.33), about 57 t.
  - The tapered ends are short on V160 for the last 50 mm, accepted as on PL1600/PL1800.
- **Mass:** about 25 kg at S45 / 1200 mm, 23 kg at S40 / 1100 mm. A thinner keps for S40 would need V2's section generalised in t; not done.
- **Section:** `docs/families/pl_keps_plain_ears.png`.
- **Unchanged:** S60 and S70 (slotted V2 keps with stag).

**Open:** plate table for Filip to correct; keps thickness for S40 (t10 now).

**Small VA (task after round 14):** VA profile from inputs, as PL (`families/va/profile.py`, `tools/fit_va_profile.py`),
and `VA500_S45` from `VA 500-vinklad-V2 2018-03-01.dxf` (Filip round 13: the DXF is next to the DWG). Details and
assumptions in `docs/families/va.md`:
- The drawing is the 2011 MALL construction (tube eye, flat roof) with sides leaning about 15°; built in today's stor
  construction (round 4: the bent box roof replaced the eye/tube), plain S45 ears (round 14).
- Leaning sides make side-view plates bevelled; above 0.5 mm over the side t they are made square-edged inside their
  mating geometry (wedge gaps welded). VA900 unchanged.
- Shared module `families/s_ears.py` (plain S-class ears) now serves PL and VA.
- To confirm: S45 class, ribs t15, roof flange 120, back straight to the roof underside.

## Filip's correction, 2026-11-27 (round 15)

**The S40–S50 ears were the wrong way round.** The long slope must run down towards the back, to spread the load over the
unsupported part of the roof. The library had taken the drawings' left hole as the front pin, which put the slope at
the front (reaching 78–93 mm past the front pin, overhanging the roof front).
- `tools/make_ear_library.py` now turns a plate without a hook leg end for end when it reaches further past its left
  hole than its right: S40, S45 and S50 turned (`turned_end_for_end` in `library/ears/*.json`). S30 and S70 are
  symmetric; the S60 hook ear stays as drawn.
- Applies to PL and VA alike (shared `families/s_ears.py`). The front pin stays centred on the roof flange; the plates
  now reach about 35–40 mm ahead of the roof front with their rounded end.
- Rebuilt: VA500_S45 and PL1200_S45 (with keps), all checks OK; 35 tests pass.

## Filip, 2026-11-27 (round 16)

**Legs on the small VA ears.** The plain S-class ears on VA buckets get a leg down the roof flange's front face; the leg
is the flange minus 15 mm (`coupler.leg`, `coupler.leg_short`, VA default on).
- Read as: the flange's outer face reaches Tt + Ri + L2 below the roof's top face (VA500: 10 + 16 + 104.8 = 130.8); the
  leg ends 15 above its bottom edge (115.8), room for the weld. The leg continues the plate's front edge straight down,
  its back face on the flange (S45: 38 wide).
- VA500_S45 rebuilt: all checks OK, ear/roof contact without overlap, 350.8 kg. Section: `docs/families/va500_ear_leg.png`.
- PL keeps its plain S30–S50 ears (round 14); the leg applies to VA only, as asked.
- **Round 17 (Filip: "too blocky"):** the leg tapers. Its front edge runs from the plate's front corner to a tip
  `coupler.leg_tip` wide (15) at the bottom, back face on the flange; the tip's corners rounded R5. S45: 38 → 15 wide.

## Filip, 2026-11-27 (round 18)

**VA500_S45: the four open points confirmed as built** ("no corrections"): S45 coupler class; wear ribs t15 (sidoslit
15 proud, skär t25); roof flange 120 on the sidoskär face; the svep's back straight running to the roof underside
(201.8, not the 2018 svep's 183.4).

## Tandskopor: inventory and questions (round 19, asked 2026-11-27)

HR holds `tandskopa 5tonni` (today's construction, the VA900 stor layout at R360 / 627 wide) and `tandskopa
2000liter` (the old tube-eye construction, R792 / 1584 wide, Hardox 15 svep). The `tand 90liter s30` folder shows no
files. Neither set has a lip, tooth adapters or teeth. Details: `docs/families/tand.md`.

Proposal: tandskopor are built on the VA engine (profile inputs, tilted sides, front wear plate as the sidoskär, split
sidoslit, bent box roof, plain S-class ears with the flange leg), plus a lip carrying tooth adapters. Questions to
Filip in the session (tooth system, lip, plates, which reference).

## Filip's answers, 2026-11-27 (round 19, tandskopor)

| Question | Answer |
|---|---|
| Tooth system | Unsure. Default: CAT J-system by S class, from SRF's 'Grävskopa & VA-skopa' product sheet (S30/S40 J200, S45/S50 J250, S60 J300, S70 J350); SRF calls the J-system the most common on the market |
| Adapters | Two-strap (weld-on, straddling the cutter plate) |
| Lip | Cutter plate, Hardox 500 (the VA skär; t20 on the 5-tonne, J200 class 20) |
| Layout | The outermost teeth centred on the sidoslit, even spacing between |
| Grades | S355 and Hardox 450/500 |
| Coupler | S40 for the 5-tonne; S45 is about 8 t |
| 90 l S30 | DWG not found |

Built: `TAND5T_S45` on the VA engine (details and the UTKAST list in `docs/families/tand.md`). Engine additions:
`profile.svep_ahead` (the svep may start ahead of the side tip), `teeth` (adapters and tips as bought parts, det 11,
in the assembly and the stycklista, no cut data), the sidoskär notched round the outer top straps. Fixed on the way:
the coupler check crashed on S30/S40 (no L5/L8 in the 2011 S-standard table), and the VA rib flats with the ribs off.
The environment now also allows cdn.starwebserver.se (SRF's product sheets).

## Filip, 2026-11-27 (round 20, tandskopa 5 t)

- Coupler S45, not S40 (S40 too small for this size): preset renamed `TAND5T_S45`. Teeth kept at J200 for the t20 cutter
  plate (SRF pairs S45 with J250; to confirm).
- Wear ribs: yes, the thin ones, t10 (80 wide by the shop rule): 7 ribs. The sidoslit stands 10 proud and the cutter
  plate is svep + rib = 20, as before.
- Four teeth: confirmed. The framreslit notch round the outer top strap: confirmed.
- Open: the outer adapters overhanging the cutter plate ends (explained again); the profile. Filip: tandskopor are
  usually shorter from the teeth to the coupler (SRF's 125 l S40 photo); this HR profile suits heavier machines.
  Now 210.2 kg, 233 / 289 l, tooth tip to front pin 780 back, 754 up (1085).

## Filip, 2026-11-27 (round 21, tandskopa 5 t)

- Outer teeth: kept centred on the sidoslit; the cutter plate grows 15 mm at each end so it fills the outer adapters
  (`teeth.extend_lip`, default on).
- Profile: a shortened variant to compare, with "the sides (and sidoslit) following a larger radius curve, it seems very
  elbow-like": `TAND5T_S45_kort` (`tools/tand5_kort.py`): svep R450 (from R360; the sides' lower edge and the sidoslit
  follow it), floor 150 shorter, side front edge 150 shorter with R350 at its bend (from R230), the framreslit band
  following, the roof line lowered so the roof front keeps its height. Tooth tip to front pin 996 (from 1085), 223 / 272 l
  (from 233 / 289), 205.9 kg. Both variants: all checks OK. Comparison image removed with the variant in round 22 (in history before `b84e3b0`).
- Found: the S45 ear (566 long) overhangs the original's roof back end by 63 mm (roof 455 to the bend); on the short
  variant the roof is 529 and the ear stays on it.

## Filip, 2026-11-27 (round 22, tandskopa 5 t)

- Keep the longer (HR) version; the short variant (`TAND5T_S45_kort`, round 21) is dropped.
- Side profile like Filip's reference (an SE tandskopa): the side's front edge one sweeping curve, R550 at its bend (shop
  file R230.4, which read as an elbow); the framreslit band follows at R320 (R380 folds over at the top, the band's upper
  edge keeping the shop's 99.3 deg); the sidoslit's tongue runs into its inner arc with R120 (shop R14.4).
- Teeth J250: 4 at 215 spacing; the J250 adapter takes 25-30, so the cutter plate is t25, 5 mm below the t10 ribs (the
  build warns: not flush with the ribs; to confirm). Cutter plate 20 longer at each end under the outer adapters.
- Result: all checks OK, 224.2 kg, 233 / 289 l. `docs/families/tand5_sidprofil.png` compares the old and new profiles.
- Still open: the S45 ear overhangs the roof's back end by 63 mm (roof 455 to the bend).

## Filip, 2026-11-27 (round 23, tandskopa 5 t)

- The S45 coupler looked far too big for the bucket and did not fit: back to S40 (the width suggests S40), on the
  reshaped long version. Preset `TAND5T_S40` again.
- Teeth and cutter plate back to the S40 set: J200, cutter plate t20 = svep + rib, flush with the floor and the t10
  ribs (the round 22 warning is gone). The S40 ear (416 long) stays 73 mm inside the roof's back end.
- Result: all checks OK, no warnings, 202.1 kg, 233 / 289 l.

## Overnight 2026-11-27/28 (Filip asleep; no decisions taken for him)

Filip round 24: the framreslit and the sidoslit stay one piece each (no övre/nedre split).

1. **Roof stiffener (05 Takförstärkning) on the tandskopa**, by the PL Det 5 rule (the shop's own takförstärkning):
   - Its short leg meets the roof flange's lower edge edge to edge and its long leg runs up to the roof's underside,
     making a closed box under the roof front.
   - Legs 90 / 161 to the bend line, as on the shop's flat. The bend is 42° as on PL (the tandskopa file has no angle: UTKAST).
   - Full width between the side planes, then cut round the sides and the framreslit: 607 → 594 on the 627 bucket. That
     is a 12.8 mm taper against the shop's 13.2 (747 → 734 on the 757 bucket).
   - S355 t8, 9.4 kg, bent R10/V80 at 43 t.
   - TAND5T_S40: all checks OK, 211.5 kg, 225 l struck (the box closes 9 l). Section: `docs/families/tand5_takforstarkning.png`.
2. **Fusion add-in, VA presets** (`tests/test_addin.py::test_dialog_round_trips_every_preset`): every preset of every
   family opens in the dialog and reads back unchanged for all ~70 keys. Fixed on the way:
   - The tandskopa's automatic tooth count (blank) came back as 2: optional whole numbers were spinners. They are now
     text fields like optional decimals; blank = the rule.
   - Optional switches and dropdowns with no value were set with `.value = ''`, which real Fusion may reject. An empty
     switch is now shown unticked and stays empty unless ticked; an empty dropdown has nothing selected.
3. **Size sweep** (`tools/sweep.py`, report `docs/sweep_report.md`): 45 cases with every check, covering PL presets and
   widths, side and svep variants, S30–S70 on scaled profiles, keps on and off, VA900 / VA500 widths and classes, and the
   tandskopa's widths, tooth counts, J250, S30/S45, no teeth, no stiffener, no ribs. None crashed. Found:
   - **Fixed:** at `profile.scale` 0.5 (S30 size) PL's Det 5 (takförstärkning) and roof flange stayed at template size,
     and Det 5 reached 12–19 cm³ into the svep. Both now scale with the profile; a roof flange given in the spec stays
     absolute. PL1600/1800 are unchanged; PL1200_S45 (scale 0.8) gets a 96.5 flange and 0.8 × legs.
   - **Fixed:** S30/180 (pin c/c 230.25) had only the S30/150 ear plate (c/c 200), with its rear hole 2.75 mm off the
     plate. A plate shorter than its class c/c is now stretched between the pins, both bosses kept (UTKAST until there
     is a drawing).
   - **Fixed earlier tonight:** the coupler check on S30/S40, and the VA rib flats with the ribs off.
   - **Real limits, not bugs:**
     - PL1800 at 2200 wide: the svep plate is 2147, over the 2000 mm rolls. About 2050 is the widest PL1800 the rolls take.
     - PL1600 with a section-bent svep: Hardox t10 on R10 gives Rp/t 1.0 against SSAB's 3.5, and 112 t/m against the
       100 t/m punch. Section bending needs a larger punch; rolling (the default) is fine.
   - **Open (old):** the S60 V2 stag positions are kept from the 1600 build at other widths (warning on every non-1600 PL1600).
4. **750-wide tandskopa** (`TAND750_S40`; presets can now say `base: OTHER` and list only what differs):
   - TAND5T_S40 at width 777.0 reproduces the shop's "svep 750 bred" flat: 756.8 / 730.2 / 725.9 against 756.8 / 730.1 / 725.8.
   - Roof 725.6 / 752.8 against takbockat 723 / 747; the shop roof flat is drawn at the nominal 1.511°.
   - Stiffener 737 → 724 between the side plates' inner faces, against the shop's 747 → 734. The shop flat is the
     flange's full width, which would overlap each side by about 5 mm.
   - Teeth: 5 × J200 at 194.
5. **Tandskopa 2000 l drafted in today's construction** (`TAND2000_S70`, UTKAST; details in `docs/families/tand.md`):
   - The profile, front edge (tangent R888 sweep), front skär band and sidoslit come from the 2018–2022 drawings; the svep
     is 1584 / 1512 wide as on the shop flat.
   - S70 plain ears with leg, J350 × 6, Hardox 15 svep, the rest VA900-like.
   - All checks OK except a bends warning: Hardox 15 is outside the rolls' rating plate.
   - 1500 kg, 2509 / 3180 l.

## Findings during the PL port

1. **The r3 source is not on Drive.** Only its output `PL1800 S70/PL1800_S70_r3_fusion.zip` is there. The r3 golden numbers are taken from that package.
2. **The r3 sidoslit differs from r2's.** Its area is +6.4 %, it is 766 mm tall instead of 802, and it lies up to 45 mm off r2's outline. BucketGen uses the r3 outline, mapped into the Det. 3 frame; it lies in the side's inner-face plane to within 0.002 mm. **Confirmed by Filip (2026-11-26): r3 is correct.**
3. **Keps rule details,** measured exactly from `keps_v2.step`:
   - V2 section: legs at 75.000° and 200.000°, a 55° bend with Ri 13 at t 10, extruded 1485 mm.
   - The "20°" end taper is really 100 mm over 275 mm (19.983°). Exactly 20° would miss V2 by about 0.25 cm³.
   - V2's "72.4" slot depth is 72.41328 mm.
   - The ear-depth rule measures the ear's deepest point over the leg's full thickness (its inner face). That gives r3's 76.209 for S70 and 72.80 for V2's own S60 ears, so the PL1600 slots are 0.40 mm deeper than V2's. `check_keps` therefore rebuilds V2 with V2's own slot depth, as a construction check.
   - The keps is notched around the sidoslit tops, which is what r3 did on PL1800; BucketGen applies it to every model. On PL1600 this removes r2's 0.08 cm³ keps/sidoslit contact sliver.
4. **PL1800 clash limit.** The side/sidoslit slivers are 0.07 cm³ with the r3 outline (r2: 0.05 cm³). The accepted limit is set to 0.10 cm³. They are arc chords of the as-fabricated side (built from its polygon flat) against the sidoslit, the same mechanism as PL1600's accepted 0.14 cm³, so snapping the sidoslit edge would not remove them.
6. **Keps flat.**
   - The flat is developed from the same rule regions as the solid: leg 1 + BA (55°, Ri 13, K 0.35) + leg 2, 298.2 mm wide, with the sidoslit notches projected over both faces.
   - Check: t · area + θ·t²·(0.5 − K)·L equals the solid's volume to 0.001 %.
   - In V80 the tapered ends are short of the 45.1 mm the die needs on 3 mm (PL1600) and 12 mm (PL1800) per end. Leg 1 keeps 75–78 mm at the slots.
   - Estimated force 201 t for PL1800 (S355 at 630 MPa upper bound).
5. **Press force estimate** (SSAB formula; constants to verify against SSAB's current brochure):
   - The svep section bends for PL1800 in V160 peak at about 150 t.
   - The roof is 124 t, Det. 5 is 120 t and the half-moon is 89 t. All are within 242 t.

7. **Plate rolls vs the 1.4404 rating** (inference, medium confidence).
   - Scaled by bending moment (yield × t² × width), "16 mm 1.4404 over 2 m" equals Hardox 450 t10 over only about 900–1150 mm. That uses Rp0.2 220–280 MPa for 1.4404 and about 1250 MPa for Hardox 450.
   - Filip has rolled Hardox 450 t10 over 1800 mm, so the stainless rating understates what the rolls do in practice.
   - The check therefore uses the larger of the rating and the known job (Hardox 450 t10 × 1800). Its other checks:
     - whole plate width ≤ 2000 mm
     - inside radius ≥ about 1.2 × the top-roll radius (180 mm; inference)
   - PL1800 sits at 0.75 and PL2000 S70 at 0.86 of the known moment.
   - The moment grows with t²: Hardox 450 t12 warns above about 1250 mm rolled width, t15 above about 800 mm.
8. **Keps at larger widths.** The taper grows with the keps length:
   - PL2000 S70's tapered ends are 62 mm short of V80's 45 mm flange at each end.
   - The keps bend needs about 225 t (S355 at 630 MPa upper bound), which gives a WARN at > 85 % of 242 t.

## Round 25 (2026-11-28): Filip's answers to the morning list

| # | Answer |
|---|---|
| 1 | The shop flat was cut long and trimmed at fit-up (not preferred). Make the stiffener fit between the sides as drawn |
| 2 | Tandskopa plates OK |
| 3 | Teeth: continue with CAT J200 two-strap |
| 4 | 2000 l: a one-off delivered without coupler, for a 60 t machine. Use the coupler class for that tonnage |
| 5 | Svep bought pre-bent (Hardox 15 cannot be formed in-house): no roll check, bought-in forming |
| 6 | "2000 l" was a ballpark name; the computed volume stands |
| 7 | S60 outer stag midway between the ear and side mid-planes at every width (the S70 rule); the inner pair stays in the ear planes. Confirmed 2026-11-28 |
| 8 | PL1800 ≤ about 2050 when rolled. Multi-bend: the Amada's 3000 die length is the limit |
| 9 | Plates-per-class table (SRF fit, S30–S50 rows) confirmed as it stands 2026-11-28; no longer UTKAST |
| 10 | S30/180 stretched ear OK |
| 11 | Keps on S40: t6 S355 |
| 12 | Fusion test waits for the work PC |

**Built (2026-11-28):**
1. **Roof stiffener fits as cut.** Before, the 3D was trimmed by the roof and the flange. A square-cut plate can't copy that trim: at the old position, a square end sat 3.3 mm into the roof. Now:
   - The 3D is the square-cut plate itself, placed by contact.
   - The flange's lower end rests on the short leg, 1.0 mm under the flange's inner corner. The leg's front is flush with the flange's outside, for a corner weld.
   - The long leg meets the roof at 34.9°, its inner corner touching, with a 6.6 mm wedge outside for the weld.
   - The flat is unchanged: legs 90 / 161, 607 → 594. It equals the 3D to 0.001 %. The part moved 5.4 mm.
   - No overlap with the roof, sides or sidoskär, and in contact with them.
2. **S60 outer stag midway** (`_outer_stag`, shared with S70). The keps taper follows.

   | Width | Outer stag | Shift from V2 |
   |---|---|---|
   | 1400 | ±418.4 | −49.1 |
   | 1600 | ±468.4 | +0.9 (my earlier "15–25 mm" estimate was wrong) |
   | 2000 | ±568.4 | +100.9 |

   The regression explains the PL1600 move. Its spec's V2 345 bracket gives ±469.2, 1.7 mm against r2.
3. **S40 keps t6 S355.**
   - The keps section is general in thickness. The plain-ear keps keeps leg 1's upper face and free edges, so the ears still seat with zero gap. The slotted S60/S70 keps keeps the outer mould line. At t10 both give V2.
   - Class rule in `library/couplers.json` (`keps_t`, `keps_bend`): R10/V80, Ri 13 (the Amada chart's natural radius for V80), K 0.41 (DIN 6935), provisional.
   - 37.6 t/m, 43 t, no short ends. 15.2 kg against 25.5. The flat equals the 3D to 0.008 %. `keps.t` overrides the class.
   - `accepted.short_ends` may now list several dies.
4. **2000 l on S90** (`TAND2000_S90`).
   - S80 and S90 ear plates are drafted (`tools/make_ear_library.py --drafted`) by rules that redraw the shop's S70 plate to 0.03 mm:
     - boss R = M2 − 5, capped so the plate stays within K_max (the S70 plate is exactly K_max);
     - seat F_min + 5 below the pins;
     - vertical ends;
     - a waist at the pin line over the middle third of the c/c, with tangent lines to the bosses.
   - S80: 829.25 × 219.5, t35. S90: 960.25 × 265, Ø90.5 at 750.25, 752 inside, t45. Thickness is the classes' 0.55 × L5.
   - The S90 plate's rear end is 94.6 mm inside the roof's back end. 1585.7 kg, all checks OK.
5. **Bought pre-bent svep** (`sweep.forming: bought`, VA): no roll notches, and the bends check lists it without checking it. The flat label reads "Köps förformad"; the bend sheet says "leverantör".
6. **Die length:** `press.die_length_mm: 3000`. Every press-brake bend longer than 3000 fails, and the bend sheet prints the limit.
7. **Confirmations recorded:** the plates table, the tandskopa plates and the S30/180 stretched ear are no longer marked UTKAST, and J200 is confirmed. Adapter and tip dimensions stay marked as estimates.
8. **New measurement:** how far the ear plate's rear end stays inside the roof's back end (`ear_rear_inside_roof` in the report).
   - Your verified designs overhang: the PL1600 V2 S60 bracket by 52 mm and PL1800's S70 by 9 mm. So an overhang is shop practice; it is a note, not a warning.
   - It reproduces round 21's S45-on-5 t overhang (64 mm).
9. **Snapshots re-blessed** with these changes: tand5, tand750 and tand5 without teeth (stiffener), pl_s40_keps (t6 keps), tand2000 (S90, bought svep). The other seven cases are unchanged.

## Round 26 (2026-11-29): Filip's answers to the round 25 questions

| # | Answer | Done |
|---|---|---|
| 1 | S90 ear plates: never made in the shop (the 2000 l was delivered without). Use the standard; non-critical contours may be modified | The S80/S90 plates are from the S-standard (no longer marked UTKAST); the pins, seat and boss radii follow the standard, the rest may be changed |
| 2 | Teeth on large buckets: case dependent; buckets that size are always made to order | The system is chosen per order (J350 on the 2000 l is a placeholder); a class beyond the table warns to choose one |
| 3 | PL Det 5 is always trimmed by hand at assembly. "Edit it so that it works in the 3D file" | Built (below) |
| 4 | Ear plates never go past the roof; if they do, the bucket is too small for that size (extreme fringe cases aside) | Now a warning. Finding below |
| 5 | Waterjet is never used for buckets; plasma and oxy-fuel are more than capable | Recorded; no process hint |
| 6 | OmniWin import not tried yet | Open |
| 7 | Fusion test: at home | Open |
| 8 | No design load: standards and industry norms | No strength calculation; filler 5 closed |

**Built:**
1. **PL Det 5 fits as cut** (shared `geom.bend.contact_strip`, also used by the tandskopa stiffener, whose result is unchanged):
   - **PL1600:** the part moves 7.1 mm. The flange rests on the short leg's front corner (1.5 mm under its inner corner), and the long leg meets the roof at 33.4° with an 8.4 mm weld wedge.
   - **PL1800:** the short leg rises 18.5° towards the back, so the flange rests on its inner corner (4.0 mm gap at the outer one). The part moves 10.4 mm, and the long leg meets the roof at 48.5° with an 8.0 mm wedge.
   - **The flat:** the legs are the template's, unchanged, and the flat equals the 3D to 0.002 %. Its width grows 1.1 mm (PL1600) and 0.8 mm (PL1800), because the part sits a few mm lower between the tapered sides.
   - **Mass:** PL1600 462.7 → 462.9 kg (the full plate, no longer trimmed).
   - The regression explains it.
2. **Ear plates past the roof** now warn (`ear_rear_inside_roof` in every report).
   - **Finding:** the PL1600 and PL1800 reference models, carried over from r2, break the rule. At the ear's own plane, PL1600's roof ends 578 mm behind its front corner and the svep's back at 583 mm, but the V2 S60 ear plate reaches 630 mm: 52 mm past the roof. PL1800's S70 plate is 9 mm past. Both presets warn until Filip says which is wrong in the model (question 1).
   - My scaled S45/S50 test buckets also warn (64 and 35 mm), as the rule intends: PL1600's profile × 0.8 is too small for the shop's S45 plate.
   - The sweep makes it sharper: the shop's own "s60 grind pl1600 bockat tak" plate, drawn for the PL1600 bent roof, also reaches 32 mm past our PL1600 roof (the S70 grindar plate on PL1800: 15 mm). That points at the model's roof being about 30–50 mm short of the real one (inference).
3. **Review page:** on Filip's Linux PC the models now show (badge: Software: the desktop app has no WebGL there). Tapping the badge where there is nothing to switch to now shows the reason.

## Round 27 (2026-11-29): the ears at the rear

Filip had read question 1 as the rear pins overshooting. His answer: "The 1600 stays the same in this case, just trim
the load spreading bar that protrudes off a bit before flush with the rear. The 1800 needs to be redimensioned so that the
ears fit with 10 mm to spare before flush with the rear."

**Built:**
1. **Trim rule (PL):** an ear plate whose load-spreading tail passes the roof's back end is cut square, 10 mm before it. "A bit before flush" is read as the same 10 mm as PL1800. The cut is made only where the rear pin's boss stays clear (pin + the class's M2). Otherwise nothing is trimmed and the build warns.
   - PL1600 (V2 S60): 62.8 mm off the tail, boss clear by 58 mm, both holes kept. With the shop's grindar S60 plate: 42 mm off, boss clear by 78.
   - The scaled S50 test bucket is trimmed too. The S45 test bucket still warns: its boss would be cut.
2. **PL1800:** the S70 plate's rear end is its pin boss, so there is nothing to trim. The preset is grown 19.158 mm instead: floor 584.587 → 603.745 and roof 660.842 → 680.0, so the front moves forward and every front relation stays. The ears end 10.5 mm before the rear.
   - The r3 regression still builds the archive geometry.
3. **Masses:** PL1600 462.5 kg (r2 462.7: +0.2 for Det 5 uncut, −0.4 for the ear tails). Picture: `docs/families/pl_ears_past_roof.png`.

## Round 28 (2026-11-29): OmniWin import

Filip imported the layer test pack (a coupon with every element type plus four real tandskopa flats) into OmniWin:
"Everything worked good! No input needed." The DXF conventions stay as they are: R2010, mm, net shape, CUT (closed
polylines and circles), BEND (bend and roll lines with text), TEXT (label).

## Away work (2026-11-29, Filip away; no decisions taken for him)

Filip: "work on: 1. Point 1-6 on the custom list. 2. A virtual prototype generator artifact that should work like
the finished product as close as possible. 3. Whatever new issue or filler that might surface." The custom list:
(1) såll/profilskopor, (2) couplers beyond S, (3) edges and teeth, (4) PL extras, (5) size to volume, (6) shapes
outside the input set. Defaults I stated before starting: search Drive myself; parametric pin-on if no OQ/Lehnhoff
drawings; no invented bolt-on/Combi hole patterns; the prototype is a browser port of the engine's rules.

| Item | Result |
|---|---|
| Archive search (Drive) | **Sållskopor:** found the 450 l set (sides 584.6 × 1004.8 with an R404.8 back arc, intermediate arc ribs R328–R404.8 (76.8 wide, 64°), roof 545 × 1400, side wear strips 111.6 × 645.2, every part with teardrop positioning holes) and an S40 VA-model set (sides with R15.5 half-round notches every 90 mm along the svep line: round bars Ø30 across the width; sidoslit, roof with 2 bends, Det 5 with 1 bend). No thickness or text in any of them. **Profilskopa traktorgrävare:** a dimensioned drawing in two sizes (svep rolled R500 / R400, developed 1190 / 952, t10 S355; sides t10; Hardox t10 and t20 edges; 224 kg): a trapezoid bucket whose svep flat is the rolled cylinder cut by the two inclined side planes. "DIKESSKOPA.dxf" is only a link plate. **Not found:** OilQuick, Lehnhoff, Combi adapter or bolt-on edge drawings (only "Låsöra niveleringskolv Combi", a lug) |
| 2. Virtual prototype page | https://claude.ai/artifact/CveyfXiY7A9wE5aAH6MyfX (private). `tools/prototype_page.py` builds every preset with all checks and writes the page; `tools/prototype_core.js` is the browser's rule core. **What it does:** the dialog is generated from the registry exactly as the Fusion add-in builds it (family, preset, Main / Profile / Advanced tabs, groups, units, ranges, `when` visibility, nullable "rule" fields), with every field marked LIVE (previewed) or ENGINE (applied by the engine build only). For a preset it shows the engine's own build: model, mass, ISO 7451 volumes, checks, stycklista and warnings. A changed input stretches that build by the engine's rules instead of redrawing it: a wider bucket moves the sides out and keeps the ears; a longer PL floor moves the cutter forward and shears the side's first front straight (round 12); a longer VA floor moves the back away from the tip, and the roof front either rises along the roof line (VA500) or stays with the back (tandskopa, fixed roof length), as measured on the engine's own geometry. A higher roof lifts everything above the arc. `profile.scale` scales the side view. Points slide along the sloping side planes, and the width is held where the engine measures it. Mass comes from the stretched parts' mesh volumes; the volume is the cavity's centre section integrated with the local inside width. The size-dependent checks are recomputed: rolls width and moment, press length 3000 and force, plate 2000 × 4000, tooth pitch, and the ears between the sides. The others show the preset's result, marked PRESET. Size to volume runs in the page. **Build** shows the files the engine writes and the job file (the add-in's `TAG_rev_job.json`) with a copy button, and the command line that builds it exactly. **Accuracy:** 15 engine builds of changed presets compared (`node tools/prototype_check.js`): width changes on every family within 0.2 % mass and 0.03 % volume. Filip's custom PL1600 (floor +200, roof −100) is within 1.6 % mass and 0.04 % volume (543.9 vs 543.7 l). The largest errors are scale 1.1 (2.0 % mass, 1.5 % heaped) and a tandskopa widened to 900 (1.7 % mass: the engine adds a tooth, the page cannot). Not previewed: radius, angles, coupler class, construction choices; they go to the engine in the job file and are listed under the warnings. Tested in jsdom (load, every family, field edits, bad input, reset, size, build, part pick: no script errors); not looked at in a real browser from here |
| Custom list 2. Pin-on bracket | `coupler.type: PIN_ON` on PL and VA (dialog: Coupler; `coupler.pin_d`, `coupler.pin_cc`, `coupler.ear_inside`, optional `coupler.ear_t`, `coupler.pin_height`). The ear plate is drafted from the pin by the proportions of the shop's own S-class plates (library/ears S40–S90): boss radius the larger of the pin and pin/2 + 25 (shop 1.0–1.5 × pin), pin line 1.75 × pin above the roof (shop 1.66–2.0), plate 0.45 × pin to the nearest stock thickness (S60 25/60, S70 30/70, S90 45/90), holes pin + 0.5, waist between the pins as the drafted S80/S90. It is seated like the S plates: on the roof, front pin centred on the flange. The VA leg down the flange is kept. No keps (it belongs to the S coupler). The coupler check verifies the inside spacing and c/c as ordered, and a boss ligament of at least half the pin. Every build says UTKAST: check against the machine's stick and link drawing. PL1600 with pin 80, c/c 500, 400 inside: OK, ligament 39.7; it warns that the plate reaches 7 mm past the roof's back end (round 26 rule), which is right for a 660 mm plate on that roof. VA500 with pin 60, c/c 420, 300 inside: OK. **OilQuick, Lehnhoff, tilt brackets: still parked** (no drawings in Drive). Tests: `tests/test_pin_on.py` |
| Custom list 4/6. Conical (trapezoid) sides | `lean_deg` already leaned the PL walls (template 3°, registry to 30°). Leaning them far exposed one defect: the skär and the svep cut the sidoslit at an angle, so the plate got a bevelled edge a flat plasma cut cannot make (Fusion mock 1.3 mm off at 15°; a 2.2 mm svep overlap at 25°). Both now cut square through the plate: `geom/cad.square_cut` (projected outline of the skär) and `square_cut_swept` (the svep swept along the plate normal, the plate rebuilt as a straight prism), with a weld gap on the outer face. They apply only beyond the templates (lean > 5°, or an overlap over 0.5 cm³), so every preset is unchanged (regression 0 unexplained, snapshots 12/12). PL1200 at 15° and at 25° (half-moon or plain): every check OK. New preset **PROFIL600_S30** (UTKAST): a profilskopa from HR 'profilskopa traktorgrävare' (svep R500, sides about 27°): 600 at the bottom, 27°, plain sides, S30, 144.5 kg, 230 / 299 l. The shop's tractor bucket is 183 at the bottom, below the PL engine's 600 minimum: asked below |
| Custom list 3/4. Teeth and wear ribs on a PL | `teeth.*` and `wear_ribs.*` in the PL registry (Construction group, off by default), by the VA rules. Ribs: Hardox 500, t = skär − svep (flush with the skär's underside), the first 100 behind the lip, 60 apart, to the end of the radius, between the side plates' outer planes, width by the shop rule; cut flats `13 Slitlist NN`. Teeth: CAT J two-strap adapters on the skär; the outermost 5 mm inside the side plates over the adapter's whole footprint (a PL sidoslit reaches onto the skär, and the sides converge 10.5° towards the back). When the class system's lip range does not take the skär's thickness, the largest system that does is used, with a note: PL1600's t25 skär takes J250, not S60's J300 (30–40 mm lip). PL1600 with both: OK, 570 kg, 7 ribs 15×80, 7 × J250. **Not built:** side wear plates (14) and corner protectors (15). No shop rule exists for them in the archive, and inventing one would be a guess: asked below. Bolt-on edges and Combi adapters: no data (as said before starting) |
| Custom list 1. Sållskopa | `sweep.kind: bars` on the VA engine (dialog: Construction › Bottom; `screen.bar_d`, `screen.pitch`, `screen.first`). This is the construction of HR 's40 sållskopa VAmodell' (Drive): round bars across instead of the svep plate, each in a half-round notch in the sides' svep edge (shop: Ø30 in R15.5, 90 mm pitch along the floor and round the radius), the bar centre on the edge, the ends flush with the sides' outer faces. The first bar sits 75 behind the side tip (shop 76), the last Ø/2 + 10 below the roof. No svep flat, valsmall, ribs or roll check. The bars go in the stycklista as a cut list by length (round bar stock, not plasma). `sidoslit.enabled: false` drops the 06 wear plate (the shop's S40 sållskopa has only the front band; their file calls it 'sidoslit'). New preset **SALL_S40** (UTKAST): the tandskopa 5 t's plates with the shop side's svep line R320, floor 349, front edge 29° / R204.8 / vertical, and the front band fitted to their band file. Result: 158.5 kg, 230 / 290 l, 11 bars, every check OK. Side flat 669.1 × 568.0 against the shop's 668.7 × 557.1 (the 11 mm in height is the roof line: the shop files give no roof height). **Not built:** the 450 l set's other construction: flat bars on edge (R328–R404.8, 76.8 high) following the profile, spaced across the width, with teardrop holes (probably for tie rods). Its sides have no notches. Asked below which one Filip builds today, and the bar grade (S355 assumed) |
| Custom list 6. Double bottom; narrow profile buckets | `wear_ribs.kind: plate` (VA and PL; dialog: Construction › Under the svep) replaces the cross ribs with one wear plate (14 Slitplåt botten) over the same span: from `first_gap` behind the skär to the end of the radius, t = slitlist, the ribs' grade. Its flat is the developed trapezoid; where it goes round the radius it is marked rolled with the svep's outer radius, so the roll check sees it. VA500: OK, roll index 0.94, but WARN because t15 is beyond the rolls' rating plate (12). PL1600: WARN, 2.0 × the largest known roll job. Both read as "buy it pre-bent", as the 2000 l svep (round 25). **Narrow profile buckets:** the PL registry's 600 minimum was the only limit: PROFIL600 at 200 and at 183.4 (the shop drawing's bottom) builds with every check OK (94.6 kg, 109 / 133 l at 183). The minimum is now 150, and a straight-sided PL under 600 warns. **The shop's profilskopa differs, though:** their svep flat is an hourglass (685 / 688 at the ends, 183 in the middle, developed 1190, R500), so their svep starts high at the front and the ditch bottom is the deepest point of the arc. The engine's conical PL has the lip at the bottom (svep flat 217 at the lip, 609 at the top). Asked below. **Not built:** a two-radius svep and a stepped roof. Both reshape the profile code of both families (svep, side, sidoslit, flats, rolling) and no shop file shows one: asked below |
| Prototype page v2 | Republished at the same link with the new presets (PROFIL600_S30, SALL_S40) and **the coupler class as a LIVE field**: for every preset on the S-class ear plates, the engine builds the ears (and keps / stag) of all ten classes and the page swaps the exact parts in. A class that does not fit says so as the engine does: VA500 on S90 fails, the ears reaching into the sides and 177 mm past the roof. 20 validation builds now (5 new: class changes, the sållskopa, the profile bucket): mass within 2.0 %, struck within 0.9 %, heaped within 1.5 %; class swaps within 0.07 % |
| Self-review: ear-tail trim | The round 27 trim looked up the pin size by the ear's name. 'S30-180' and 'S40-240' do not match the table's 'S30/180' and 'S40/240', and pin-on ears have no class, so it fell back to an S60 hole, found no pins and never trimmed: it warned where it should have cut. It now uses the ear's own hole, the S-standard's M2 boss for the shop plates, and the drafted boss for drafted and pin-on plates. No preset changes (snapshots 12/12, regression 0 unexplained). My first version took the plate's whole reach behind the pin as the boss: the S50 snapshot caught it (the tail stopped being trimmed), and that is fixed |
| Prototype: radius LIVE; found an engine bug | `profile.radius` (PL) and `profile.Ri` (VA) are LIVE. In the cutter-fixed frame the engine keeps the floor and the front, lifts the arc's centre by ΔR and moves the back with the arc's end. The roof front either rides with the back (PL, tandskopa) or slides up its own line (VA500); the page does the same, offsetting the arc radially so plates keep their thickness. Wear ribs: the engine adds whole ribs over a longer floor or radius, so the page adds the expected count (within half a rib). 24 validation builds: mass within 2.0 %, struck 0.9 %, heaped 1.5 %. **Engine bug found by the validation:** PL1800 with any radius under its template's 472 (even 450) built an empty sidoslit and crashed in the flats. The lower roof leaves the side's last front straight shorter than the sidoslit's compound back rounding (sb 30; 22.7 mm left at radius 422), so the outline crossed itself. The rounding now scales to the straight that is there, with a build note. PL1800 at radius 422: OK on every check; the presets are unchanged. Test: `test_pl_smaller_radius_keeps_the_sidoslit` |
| Sweep of the new variants | 19 new cases in `tools/sweep.py` (sållskopa at three widths, other bars, S45; bars on a VA500; profile bucket at 600, 183 and 1000/S40; 15° lean; teeth and ribs on PL1600 and PL1800; double bottoms; pin-on on PL, VA and tandskopa; sized builds). 66 cases: none crashed after one fix. A PL1200 double bottom has skär 24 − svep 10 = t14, a rib thickness the shop rule does not list; the plate needs no rib width, and ribs of an unlisted thickness now take the nearest listed width with a warning. The 2 FAILs are the known shop limits (PL1800 wider than the rolls, section-bent Hardox t10), the double bottoms WARN on the rolls. `docs/sweep_report.md` |
| Fuzzing the generator | `tools/fuzz.py`: random parameter sets around every preset within the registry's ranges (width, floor, radius, roof height / back length, scale, lean, class, svep t, side construction, teeth, ribs / double bottom, bars), as quick builds or full builds with every check. 60 quick + 144 full builds. Every crash and every FAIL that was not a real shop limit was fixed, each with a test: (1) **PL1800 at radius < 472:** the sidoslit's compound back rounding ran past the side's last front straight (found by the prototype validation). (2) **PL1800 at floor 456:** the steeper first front straight put the sidoslit band's lower line below the floor at the tip; the tip now moves back along the floor. (3) **Tandskopa at Ri 302:** the sidoslit's inner arc lay outside its outer edge; a degenerate band falls back to 10 % of the radius. (4) **Profile bucket with a welded half-moon:** bevelled plate (Fusion mock 1.5 mm), now square-edged. (5) **PL1600 at 22°:** a 0.16 mm spike at a keps end notch crossed the CUT contour; the outline is opened by 0.2 mm. (6) **VA500 with S60 teeth:** the tooth notch, cut along X, bevelled the leaning sidoskär; re-squared. The class system J300 does not take the t25 cutter plate, so J250 is used with a note (`teeth.system` keeps J300; as on the PL). (7) **Tandskopa on a longer floor:** the fixed roof (455 + 80) left its flange behind the side's front, through the side plates; the roof is lengthened to clear, with a warning naming the new length. Rounds 4–5 (192 more full builds) found the tandskopa at smaller radii again: (8) a 12 mm sidoslit band (Ri 332, t12 svep) too thin for its R21.6 end round, so the fallback now triggers below one end-round radius; (9) at Ri 293 the side's front-edge round R550 needed more straight than the lower roof left, so the edge crossed itself and the sidoskär came out empty. A round now shrinks to the legs it has, with a note. Round 6 (96 builds): no crash or FAIL; two clean refusals, both PL1800 below radius ~400, where the roof comes down onto the side's front-edge round and the sidoslit cannot close. That is a limit of the profile, so it is refused with what to change (raise `profile.roof_h`, a larger radius, or smaller front rounds); radius 399 with roof_h 300 builds OK. Round 7 (96 full builds, wider knobs: width definition, keps, rolled/section svep, plan angle, pin-on couplers, VA wear ribs on/off, VA roof stiffener): (10) **05 Roof stiffener ticked on a VA without legs** (VA500, VA900) crashed; it is now a refusal naming `roof.stiffener.leg_flange` / `leg_roof` (no rule sizes the legs outside the tandskopa yet: open question). Two FAILs, both real limits: PROFIL600 with a section-bent t6 Hardox 450 svep at R10 (Rp/t 1.67 < SSAB 3.0) and PL1800 width 2286 (svep 2233 > rolls 2000). A 24-case quick fuzz (seed 11) now runs in CI. **And a guard for whatever comes next:** a plate that still comes out empty stops the build with a message naming the part (a refusal, not a crash in the flats). Real limits left as FAIL: a PL1800 at 22° lean whose svep is 2146 wide (rolls 2000). Every preset is unchanged (regression 0 unexplained, snapshots 12/12). The prototype's validation still passes (24 cases; the tandskopa +60 floor case now 1.7 % on struck, because the engine lengthens the roof and the page does not) |
| 5. Size to volume | `bucketgen/sizing.py`, `python -m bucketgen size`, and `sizing.target_l / basis / vary` in both registries (the dialog's Sizing group). It solves one parameter (width by default, or a profile length, or `profile.scale`) for a struck or heaped ISO 7451 volume by secant steps from a proportional guess. PL1600 S60 for 700 l heaped: width 1409.4 in 3 steps (16 s); VA500 for 400 l struck by floor length: 408.6 in 3 steps; an unreachable 50 m³ stops at width 2000 with a warning. **Found on the way:** the dialog's Check (quick) measured PL capacity with the unbent side, the build with the bent half-moon side, so Check showed 809.2 l where the sheet printed 816.0 for PL1600. Quick now measures the fabricated side as well (+1.5 s per Check). Tests: `tests/test_sizing.py` |

## Round 29 (2026-12-03): Fusion on the work PC

Filip installed BucketGen on the work PC (Windows PowerShell 5.1, a user folder with Ö). The first package's installer
turned Ö into a division sign; fixed the same day (`bucketgen/textsafe.py`, current rules: Swedish characters). With the
new package: "It worked. I also successfully generated a PL1600 in fusion via the Add In utility (BucketGen: New Bucket)."
The installer's step 2 now says it downloads about 150 MB and shows pip's progress (it looked stuck while quiet).
Test sheet step 1 (PL1600_S60): all five points pass: Check about 462.6 kg and 607 / 816 l; 15 bodies named 01 Svep …
10 S60 stag 4; *Placement check: all 15 parts within 1.0 mm*; the output folder with STEP, flats, Fusion package, both PDFs
and the report; plates as sketch + extrude, bent parts as bodies. Steps 2–6 under way.

## Round 30 (2026-12-03): Filip's answers to the open questions

| # | Question | Filip | Consequence |
|---|---|---|---|
| 2 | Sållskopa construction | "We use tear drop shaped Hardox 500 bars that are fit through slots and welded from the outside. These sållskope models are based on the VA Sall_s40 except often wider with a banana shaped reinforcement plate following the outer shape of the profile centred inbetween the sides." | The round bars in half-round notches (SALL_S40 as built) are not the shop's construction. To build: teardrop Hardox 500 bars through teardrop slots in the sides, welded from outside; a banana plate following the outer profile, centred between the sides, the bars through it as well. Inference (about 80 %): the archive's 450 l set is this construction: its 'arc bands' R328–R404.8 (76.8 wide, 64°) are the banana plate and the teardrop holes in the sides and bands (about 32 × 17, R6 end) are the bar slots. To verify against the files before building |
| 3 | Profilskopa | "Look up Profilskopa S45 online and use those as reference." | Market S45 profile buckets (web, 2026-12-03): 45° V-profile sides, bottom 200–300, top 1400–1700, 200–450 l, 184–305 kg (Steelwrist VB8-S45 1700/300, 400 l, 290 kg; Redskapsfabriken 1600/300 300 l 229 kg and 1400/200 200 l 184 kg; KTS 1600/300; Arkmix 300/1700 400 l; Partrex ROBUST 1700, 400 l, 305 kg; Anleggsgruppen SKV 10 1700/250, 270 kg). PROFIL600_S30 (27° sides) is replaced as the reference by a 45° S45 preset sized to these |
| 4 | PL extras | "Cross placed wear ribs are often used on bigger PL buckets. The thickness and width matching so that they are flush with the bottom of the cutter. (Svep+wear rib thickness = cutter thickness). Extra wear plates or corner protectors are more seldom used but possible on large bucket." | Confirms the engine's rib rule (t = skär − svep, cross ribs) on a PL. Wear plates (14) and corner protectors (15): possible on large buckets, not built (no rule yet) |
| 5 | Pin-on ears | "That is okay." | The pin-on draft is confirmed as the starting rule |
| 6 | Two-radius svep, stepped roof | "Not made here before." | Not built; closed |
| 7 | Double bottom | "Never used." | Option stays available in the engine but is not used on any preset; closed |
| 8 | Roof stiffener on other VA | "Roof stiffeners are always used to make the box shape. Otherwise the buckets would buckle immediately under load." | Every VA bucket has a closed box at the roof. VA500 and VA900 stor close it with the bent box roof (round 4); the tandskopor and SALL_S40 with the roof and Det 5. Asked whether a separate Det 5 also goes under a bent box roof |
| 9 | OPERATOR.md options section | "Provide this md here" | Sent in the chat; still UTKAST until confirmed |

## Round 31 (2026-12-03): Filip's answers to the round 30 questions

| # | Question | Filip | Consequence |
|---|---|---|---|
| 2 | Det 5 under a bent box roof | "Yes." | Det 5 (05 Takförstärkning) on every VA, VA500 and VA900 stor included (`860671c`). The shop files give its legs only for the tandskopa 5 t (90 / 161 on an 80 flange), so legs not given come from a draft rule: short = flange + 10, long = 2 × flange (UTKAST). VA500: 130 / 240, VA900 stor: 150 / 280. Grade: `materials.05`, else the roof's. VA500 375.4 kg, VA900 stor 714.6 kg (was 686.2). Det 5 closes a box with the roof and its flange, and the closed box is not bucket volume (ISO 7451 counts the cavity material can reach): VA900 stor 935 / 1149 l (was 972 / 1186) |
| 3 | Sållskopa bars | "Galler i 50x27mm kamprofilstål 500HBW. From SB Gallerskopa S45. Use that as reference and extrapolate/interpolate information from that type." | Built (`f11de7d`), see below |
| 4 | PL wear ribs by default | "S40 and up." | Cross ribs on by default from class S40 (`89be046`): S-plates by their size, pin-on by the pin Ø, OQ/Lehnhoff by the number in the type. The presets PL1200_S45, PL1600_S60 and PL1800_S70 have them; the r2/r3 regression builds without them. PL1600_S60 539.6 kg (was 462.6), PL1800_S70 807.0 kg. PROFIL600_S30 (S30) had inherited PL1200_S45's explicit "on"; it now follows the rule (off) |

**Gallerskopa (`screen.bar: kamprofil`; presets SALL_S40, GALLER_S45; UTKAST).**
- SB Gallerskopa S45 (manufacturer listing): 1200 wide, 350 l, 195 kg, kamprofil gap 60, kamprofil and skär 500 HB,
  side cutters 400 HB. SB S60: 1600, 890 l, 670 kg, gap 75.
- Kamprofil 92, from Borox's dimensioned drawing and table (borox.com, grouser bars, part 3592300 / 3592610, BOROX 500HB,
  3000 / 6100 long): H 50; W 27 at the shoulder; a 7 flat at the foot (W1) with 45° chamfers out to the shoulder, 10 above
  the foot; flanks narrowing to 21 (W2) where the rounded top starts; top R10. Entrack lists 24.0 kg per 3 m. Modelled
  exactly so, the top as the arc tangent to the flanks through W2 and the apex (R 10.55: an R10 cannot span 21): 1054 mm²,
  8.28 kg/m, 3.5 % over Entrack's 8.0 (rolled corners and tolerance). The first model (flat 27 base, taper to 6) is gone.
- Orientation (`screen.bar_dome`): first built rounded top inwards, from my reading of Borox's grid-bucket photo
  (inference, about 70 %). **Round 33, Filip: the rounded top outwards**, so stones do not jam; built so (see round 33). The narrowest gap is between the shoulders, 40 out, so a stone that enters the 66 gap at the top can
  meet the 60 gap; `out` turns the bars over. Pitch = gap + 27 (87 at gap 60), the gap measured at the shoulders. The bars
  run from the tip round the radius until their inner part is 10 below the roof's underside. Borox's photo also shows the
  bar ends standing out of the side plates, welded round; ours end flush.
- Each bar goes through a closed slot (1.0 clearance) in each side and is welded from outside. The side gets a band below
  the bar line (bar height + 20, UTKAST) to carry the slots, rising from the skär's underside at the tip.
- 17 Mittplåt (the banana plate): on the centre line, along the bar line, 15 inside it to 20 outside the bars (UTKAST),
  the sides' thickness, the bars through it. On by default from an inner width of 900 (UTKAST).
- Results: SALL_S40 (730 wide) 190.6 kg, 232 / 294 l, 11 bars, no banana plate. GALLER_S45 (1200, S45) 329.6 kg,
  473 / 623 l, 13 bars, banana plate t8. All checks OK.
- GALLER_S45 needs floor 510 and roof 520 / 600 to seat the S45 ears (they may not pass the roof, round 26). That makes
  it deeper than SB's 350 l. SB's 195 kg is also hard to square with full-length 50 × 27 bars at a 60 gap: 13 bars of
  about 1.16 m are 125 kg on their own. SB's page could not be read: it sits behind a browser check (Vercel security
  checkpoint) that no fetch passes. Inference: SB's bars cover less of the profile, or their bucket is shallower
  with a smaller bracket. To confirm against a drawing or a measured bucket.
- The round bars in notches (the shop's 's40 sållskopa VAmodell') remain as `screen.bar: round`.
- SB Gallerskopa S45 450 l 1300 mm (art. 1339848; screenshot from Filip, 2026-12-03): sortering 70 mm, kamprofiler and
  skär 500 HB, sidoskär 400 HB; no mass stated. The photo shows the bars across the floor and up the radius, the upper
  back closed by plate under the roof, and one centre plate: two bays (Filip round 32; I first read three), as ours. GALLER_S45 at 1300 with a 70 gap: 513.8 l struck / 680.5 l heaped, 329.2 kg; SB's 450 l (basis not
  stated) is 12 % under our struck. Their 1200 is 350 l, ours 473: the gap between the two sizes is 100 l for SB and
  41 l for us, which points to SB's 1200 being a shallower body, not only a narrower one (inference).

**Profilskopa S45 (round 30 #3; preset PROFIL_S45; UTKAST).**
- Reference: Steelwrist VB8-S45 1700 / 300, 45°, 400 l, 290 kg; the other S45 listings span 184–305 kg and 200–450 l.
- The engine's wall angles were measured in the GA frame (back vertical, floor rising 12°), but the bucket stands on its
  floor in the output. 45° with plan 0 in GA came out 44.4° from the floor with an 11.7° plan, and the slope it cut
  changed along the edge. New `wall_ref: floor` (Rules, Advanced): lean and plan are taken from the floor. Plan 0 then
  puts the floor direction in the side plane, so the whole front edge cuts one 45° slope; that is GA plan 11.74° /
  lean 44.36° at a 12° floor. The default stays GA: the templates and every other preset are unchanged (regression
  0 unexplained, snapshots 12 / 12). The lean limit is now 50°.
- Sized on the cutting edges, which make the ditch: 300 cutting width over the skär, 1699 over the sidoslits at the top
  (profile × 0.945; 1594 over the side plates).
- Svep and sides t8 Hardox 450: the 45° sides cut the slope and wear as the bottom does (t6 is about 20 kg less). Ribs by
  the S40+ rule, t = 20 − 8 = 12, width 80.
- Result: 236.0 kg, 349 l struck / 423 l heaped (ISO 7451), all checks OK. Steelwrist does not state its volume basis.
  Their 290 kg is 54 kg more: thicker edges or side cutters, or heavier plates, are likely, but their listing does not say.
- PROFIL600_S30 keeps its GA angles (27° with the PL plan 10.5°): asked below.

## Round 32 (2026-12-03): the gallerskopa bars and coupler

| Filip | Consequence |
|---|---|
| "Thicker rounded facing inside the bucket. Otherwise stones will jam." | The rounded top inwards stays the default (`screen.bar_dome: in`), now confirmed. **But** Borox's dimensioned profile 92 is not thickest at the rounded end: it is 21 where the rounding starts and 27 at the shoulder 10 above the chamfered foot. Rounded-in, the gap is 66 below the rounding and closes to 60 at the shoulders, 40 deep: a 3° (half-angle 5.7°) wedge, inside the friction angle, so a 61–65 stone that enters can lock there. To check on a real bar with a calliper: is the rounded end the widest? If it is (a true teardrop, not Borox's 92), the bucket does what Filip says. If Borox's drawing holds, either the foot goes inwards (`out`) or that jam band is accepted |
| "The coupler sits beyond the front by about 2 times the pin diameter if you look again." | New `coupler.ahead_pins` (VA, Advanced): the front pin that many pin diameters ahead of the roof flange's front face (empty: centred on the flange, round 12). GALLER_S45 sets 2 (S45: 90). The ears' rear end is then 30 inside the roof on SALL_S40's own body, so round 31's lengthened floor (510) is gone: 391 / 515 l, 291.8 kg at 1200 (SB 350 l); 425 / 562 l at 1300 with a 70 gap (SB 450 l). The round 16 leg down the flange becomes a gusset from the overhanging plate: 133 wide at the roof, tapering to 15 at 73.5 below its top |
| "It is only two bays." | One centre plate, as built. My note on SB's photo said three bays: corrected |

## Round 33 (2026-12-03): the bars' rounded top outwards

Filip: "Rounded side pointing outwardly, I misunderstood. So that stones won't jam." `screen.bar_dome` now defaults to
`out`: the chamfered foot (7) on the svep line, the 27 shoulders 10 out from it, the rounded top 50 out. The narrowest
gap (60 at a 60 gap setting) is at the shoulders, 10 in from the inner face; outwards from there it opens to 66 below
the rounding and wider past it, so what passes the shoulders falls through. Inside the shoulders the chamfers leave a
V that opens inwards, where a stone can sit but not lock. Mass, volume and bar count unchanged (SALL_S40 190.6 kg,
11 bars; GALLER_S45 291.8 kg, 391 / 515 l, 11 bars). The round 32 note on the 60–66 wedge applied to the rounded-in
orientation and is resolved by this. My round 31 reading of Borox's photo (rounded in) was either the wrong way round
or their bucket differs; Filip's practice governs.

## Round 34 (2026-12-03): bar ends, the leg, coupler ahead only when needed

| Filip | Consequence |
|---|---|
| "Stand out 10mm to be welded." | The kamprofil bars are cut square and stand 10 out of the sides' outer faces at their shortest point (on leaning sides the longer corner stands out more), welded round from outside (`screen.stick_out`, 10). Each bar about 20 longer: SALL_S40 192.5 kg, GALLER_S45 293.6 kg. A kamprofil bottom has no 06 sidoslit: on VA500 with bars the ends ran into it (round 34 sweep: clash FAIL); the shop's sållskopa has none either |
| "Keep the leg. This is only needed if the coupler won't fit without being moved forward to hang over the front as this case." | The leg down the flange stays, a tapered gusset from the overhanging plate when the coupler sits ahead |
| "Ahead only if it won't fit the roof." | `coupler.ahead_pins` empty: the front pin centred on the flange (round 12); only when the plate would pass the roof's back end, the coupler moves ahead just far enough that the plate ends 10 inside it (the round 26 margin), at most 2 × the pin (SB's); beyond that the "too small for this class" warning stays. GALLER_S45 no longer fixes 2: its S45 plate (64 past centred) moves 74 ahead, front pin 70 ahead of the flange face (1.56 × the pin). SALL_S40 on S45 now fits too. Every other preset fits centred and is unchanged (snapshots 12 / 12, regression 0 unexplained). VA only: the PL keeps its round 26–27 rule (tail trimmed, warning when the boss would be cut) |

## Round 35 (2026-12-03): ear tail before ahead, no sidoskär on a sållskopa, flush with the cutter

| Filip | Consequence |
|---|---|
| "Trim the ear tail until it get to the point of looking like a symmetrical standard ear, then move it ahead if needed." | One rule for the VA and the PL S plates and pin-on ears (`families/s_ears.fit_ears`). Centred on the flange; if the plate does not end 10 inside the roof's back end, the tail is trimmed, never inside the symmetrical silhouette: the plate's front end mirrored about the midpoint of its pins, so the rear end gets the front end's contour. The shop's S45 and S50 plates have a 93 tail behind the rear pin against 43 ahead of the front one; S30, S40 and S70–S90 are already symmetrical. Only then the coupler moves ahead by the rest (at most 2 × the pin), the VA leg kept. Hook ears are trimmed but never moved. GALLER_S45 and TAND5T on S45: tail 50, then 24 ahead (round 34 moved it 74). PL1200_S45 reached 64 past its roof with only a warning (the old PL rule stopped at the pin boss): now tail 50 and 24 ahead, it fits; snapshot pl_s45 re-blessed (only the ear plates changed, one warning fewer). The PL template ears (PL1600 S60 V2, PL1800 S70 P1800) are unchanged (regression 0 unexplained) |
| "The sidoslit are not needed on the sållskopa, only sides in hardox 450." | The shop's front band (their file name 'sidoslit', the engine's 12 Sidoskär) is gone from the sållskopa: `sidoskar.enabled: false` on SALL_S40, GALLER_S45 inherits it. The side plate (Hardox 450, t8) takes the band's outline to the nose; the cutter's ends are flush with the sides' outer faces; the 1200 is measured over the sides; the roof is notched by the side where the band reached 0.7 above its underside. (The 06 sidoslit was already off.) |
| "Make the design more flush with the cutter." | Taken as: nothing hangs below the cutter. `screen.bar_seat: flush` (default): the sides' lower edge, and the centre plate's, on the cutter's underside plane; the bars inside it with 20 of side below their slots - their rounded top 21 inside the cutter's underside, their foot 51 inside the svep line. Before, the bars hung 30 below the cutter and the side band 50. The bars are now spaced shoulder to shoulder, so the 60 gap holds on the radius too (spaced along the svep line it would close to about 49 there); the volume is measured to the bars' inner faces. GALLER_S45: 343.6 / 470.4 l (SB 350 l), 265.9 kg, 10 bars; SALL_S40: 206.6 / 270.7 l, 170.4 kg, 10 bars; all checks OK. The other reading, the bars' inner faces flush with the cutter's top and the bars below it, is `bar_seat: svep` |

## Round 36 (2026-12-03): the sållskopa's roof and sides

Filip confirmed round 35 (flush with the cutter as built; 20 below the slots and the centre plate as built; bars over the
whole floor and radius) and found gaps and small errors where the roof and sides mate, front and back. A section in the
side plane showed three, all from merging the sidoskär into the side:
- Front: the end of the box under the roof front (roof flat, bend, flange and Det 5) was open - the band's outline
  stopped 30-40 behind the flange. The side plate now fills it up to the roof's inner faces; Det 5 runs between the sides.
- Front: the band's top edge stood 0.7 above the roof's underside, so the side notched the roof. The side is now clipped
  to the roof's underside and the roof is not notched.
- Back: with no svep the roof's back end stood where the svep's outside would be, 10 behind the sides' back edge, while
  the side band below reached 20 out and ramped back. The band now runs at full depth up to the roof and the roof's back
  end is flush with it (the flat 10.6 longer, bend and flange where they were); the band and the centre plate stop at the
  roof's underside.
GALLER_S45 266.9 kg, 344 / 470 l (its S45 coupler now 13 ahead, the roof being longer); SALL_S40 171.2 kg, 207 / 271 l.
All checks OK; a test checks all three joints.

## Round 37 (2026-12-03): answers to the round 36 list

| # | Filip | Consequence |
|---|---|---|
| 1 | Det 5 legs short = flange + 10, long = 2 × flange; same grade as the roof (S355): "Yes and yes." | The draft rule is confirmed (VA500 130 / 240, VA900 stor 150 / 280), grade S355J2+N; no longer UTKAST |
| 2 | Profilskopa S45 svep and sides t8 Hardox 450: "Yes." | Confirmed |
| 3 | PROFIL600_S30 angles: "Same as S45." | `wall_ref: floor`, plan 0, lean 27° from the floor: one ditch slope along the edge. 148.8 kg, 241 / 309 l (was 144.5 kg, 230 / 299 l with the PL plan 10.5°); all checks OK |
| 4 | OPERATOR.md: "Provide this markdown file here for me to read." | Sent in the chat |

## Round 38 (2026-12-03): OPERATOR.md

Filip read `docs/OPERATOR.md`: "Utkast confirmed and OK". The options section (size to volume, pin-on, teeth on a PL,
wear ribs / double bottom, profilskopa, gallerskopa) is confirmed; its UTKAST heading is dropped.

## Round 39 (2026-12-03): the Fusion test on the work PC

| Step | Filip | Consequence |
|---|---|---|
| 1 New PL1600_S60 | "Worked fine, numbers correct!" | — |
| 2.2 Edit, width 1800 | Numbers correct; Build in the Edit dialog made a new bucket in a new design | Edit bucket's Build now regenerates the design it was opened on: the parts BucketGen put there (tagged; by name in a design built before the tag) are removed and rebuilt, the stored job and the `pkg_` parameters updated; components the user added stay. A drawing of the design follows the new parts |
| 2.3 floor 595.09, roof height 93.2579 | "A large open gap on the lower roof" (image) | With the roof length fixed (round 12), the sidoslit's top front ended 14 behind the roof's front instead of 34.9 ahead, open down to Det 5. Its two upper straights now slide forward, both angles kept, until it stands `roof.front_behind_slit` ahead of the roof's front, as fitted; a build note says by how much (here 45.4). The presets are untouched (regression 0 unexplained). 551.6 kg (was 547.5: the longer sidoslits), 543.7 / 780.8 l |

## Round 40 (2026-12-04): Edit bucket in Fusion

Filip's retest of step 2.2 (Edit, width 1800; screenshot): the engine build was right (602.8 kg, 695 / 938 l), but in
the design every STEP part (01, 02, 03 H/V, 05, 09, 13 01-07) failed with `RuntimeError: 2 : InternalValidationError :
results`, and the plates (06, 07, 08, 10) were built and then gone ("An API Object refers to a deleted Object"); the old
bucket was back on screen.

| Finding | Basis | Consequence |
|---|---|---|
| Fusion refuses `importManager.importToTarget` into the design of the command that is running: the import runs a command of its own. New bucket never met it: it imports into a document it has just created | Autodesk forum thread "RuntimeError: 2 : InternalValidationError : results" (importToTarget inside a command handler); New worked and Edit failed on the same Fusion. Inference, not confirmed by Autodesk | Edit bucket imports the bent parts into a scratch document (the import New bucket uses), copies their bodies (TemporaryBRepManager) and adds them to the edited design as base features; the scratch document is closed unsaved. The edited design gets no import at all |
| After the failed import Fusion rolled the command's changes back: the old parts returned, the new plates were deleted | The screenshot (old bucket on screen, every plate "deleted"); consistent with an aborted transaction. Inference | The scratch import runs first: if a bent part cannot be read, the design is not touched ("Nothing was changed in the design") |
| "Placement check FAILED for 9 of 0 parts" counted only the parts that passed | Code | Now "N of M parts", M = the parts checked |

The add-in test's Fusion mock refuses an import into the running command's design, so the test failed as Filip's
Fusion did before the fix. The base-feature copy and the scratch tab inside a command were then untested in real
Fusion; confirmed on Filip's Fusion on 2026-12-04 (round 42).

## Round 41 (2026-12-04): two BucketGen entries in Fusion

Filip: Fusion lists two BucketGen add-ins, one at the folder he chose and one in `%APPDATA%\Autodesk\Autodesk Fusion
360\API\BucketGen`. The installer makes neither of those: it links `...\API\AddIns\BucketGen` (a junction to the
unzipped `fusion_addin\BucketGen`, a copy only if a junction fails) and writes `settings.json` there. Fusion runs one
Python for all add-ins, so with two entries both start, the last one owns the commands (it deletes and re-creates
them) and the `bgaddin` code is whichever folder imported it first: an older copy can run the Edit build. Now the
add-in always loads its own folder's code, warns when a second BucketGen is running (both folders listed), and every
build message ends with `Add-in: <version>, <folder>` (plus a warning if settings.json points to another engine
folder). The installer notes a stray `API\BucketGen` and says to keep one entry.

## Round 42 (2026-12-04): Fusion test steps 1-2 passed

Filip, with one BucketGen entry (`API\AddIns\BucketGen`) and the round 40 package; every message ended with
`Add-in: round 40 (2026-12-04), ...\Desktop\Fusion Test\mitt\fusion_addin\BucketGen`.

| Step | Result |
|---|---|
| 1 New PL1600_S60 | 539.6 kg, 607 / 816 l, 22 parts, placement all 22 within 1.0 mm: as documented |
| 2.2 Edit, width 1800 | 602.8 kg, 695 / 938 l; "Regenerated in the open design: 22 old parts replaced by 22", placement all 22: the round 40 fix works in real Fusion (scratch document + base features) |
| 2.3 Edit, floor 595.09, roof height 93.2579 | 551.6 kg, 544 / 781 l, 22 replaced by 23, placement all 23; "no gap" at the roof front (Filip's image): the round 39 fix confirmed |

Before steps 3-6, their figures were re-checked against today's engine. Steps 3, 5 and 6 are current (step 3 masses
within 0.2 kg by `check`, volumes exact; step 6 width 1409.36 for 700.0 l heaped). Step 4 was wrong since the round 31
docs: the pin-on PL1600 gets 7 **J250** teeth, not J350, because J350's lip takes 35-45 mm and the skär is t25 (the rule
of 2026-11-29). Its warning also said "J350 used" while J250 was built: the warning (PL and VA) now names the system
actually built and why, and the "class system" note is left out when there was no class system (test). My own
expectation for step 1 in the chat, "≈ 547.0 kg", was wrong: the documented 539.6 kg is what Filip got.

## Round 43 (2026-12-04): the Family box in New bucket

Filip (image): in New bucket, Family `va` still listed the PL presets and showed PL fields, so no VA bucket could be
made in Fusion (step 3 blocked).

| Finding | Basis | Consequence |
|---|---|---|
| The dialog built the Family list, Preset list and fields once, from the family it opened with (`pl`), and had no handler for a Family change: picking `va` changed only the box's text. Build would have built the PL preset still shown | Code (`dialog.py` create, `BucketGen.py` input handler); matches the image | The dialog makes both families' fields (each in groups of its own) and shows only the chosen family's; a Family change refills the Preset list, loads that family's first preset and swaps the fields. Edit bucket greys the Family box out (it rebuilds the same design) |
| With that fixed, every VA preset failed when it came through the dialog, while the same presets built from the command line: a blank optional field was sent as an explicit None. VA900_stor (no `profile` block: the stored template) then went down the parametric-profile path; the S-ears got `leg_tip` None; Det 5 got `deg` None | The new add-in test (Check of TAND5T_S40 through the dialog), then all 12 presets probed: 7 VA failed, 5 PL passed | A blank optional field is left out of the job when the preset does not have it, so an untouched dialog gives exactly the preset. Test: every preset of both families goes dialog -> job -> engine and matches the command-line mass |

Never caught before: the dialog tests opened each preset with its family already set, and the only build through the
dialog was a PL. Add-in version line: round 43.

## Round 44 (2026-12-04): roof reach, flats from the solids, two new checks

Filip: "Proceed with A" (the profile probe's findings; the B questions are being answered separately).

| Change | Result |
|---|---|
| The roof and Det 5 (and the svep and ribs) are extruded past the side walls, then cut flush with the walls' outer faces (the existing rule). They were extruded to a fixed W_CUT/2 + 400 (svep + 700); on PROFIL_S45 (300 cutting width, 45 deg) that is 550 while the walls stand at 691-824 at roof height, so the ends stayed square and open | PROFIL_S45: the roof reaches +-819.7, Det 5 too, both touch the sides. 253.1 kg (+17.1). 314 / 389 l (was 349 / 423): the open ends had joined the box behind Det 5 to the cavity; closed now, it is excluded as on VA900. Every other preset is bit-identical (the old extent is kept where it was enough) |
| A part that still reaches the end of its extrusion after the wall cut stops the build ("does not reach the side walls") | Guards the roof, Det 5 and the svep: their ends lie on the wall planes along the whole section, or there is no build |
| The roof and Det 5 flats (PL and VA) are sampled out to the part's own extent, not a width estimate | PROFIL_S45: the roof flat 1611 wide (was cut at 900) |
| New check Fogar (`joints`): every joint in the weld list touches within 2 mm (limits.json) | Worst on the 12 presets 1.64 mm (the keps slots round the ears, by design). Joint parts are matched by name first ('11 Tandhållare', not the '11 Tand' tips), then by Det number |
| New check Plåt mot 3D (`flat3d`): area x t plus the bend allowance theta t^2 (0.5 - K) L against the part's volume, within 2 %; a flat read off a face against that face | Worst on the 12 presets -0.42 % |

Found by `flat3d` on its first run (faults in the cut files, older than this round):

- **PL half-moon ribs too long.** On PL1200_S45, PL1600_S60 and PL1800_S70 (bent half-moon sides) the ribs on the radius end on
  the half-moon facets, like the svep, but their flats were drawn between the side planes: up to a third too long on
  PL1600_S60 (rib 05: 1117 mm in the file, 871 in the model on the snapshot case), half again on PL1800_S70. The rib flats
  are now read off the ribs. The PL presets' rib cut files are shorter from this round on.
- **VA500 roof flat clipped.** Its flat was sampled to W/2 + 200 = 450 while the roof reaches 480: 889 mm wide in the
  file, 961 in the model. Fixed by the same change as the PL roof.
- Not a fault: the ribs on the radius are arc strips in the model (t x (1 + t/2R) per unit width), 1.2-2.0 % more than
  their flat; the flats carry that allowance.

Limit (stated to Filip): the joint check measures the smallest gap per joint, so a joint that touches at one end and
opens along its length (PROFIL_S45 at a 33-36 deg lean, before this round) passes it. For the roof and Det 5 the reach
guard covers that case; for other joints it is not checked.

Snapshots re-blessed for the rib flats (pl_s40, pl_s40_keps, pl_s45, pl_s50) and the VA500 roof flat (va500, va500_s40);
the r2/r3 regression is unchanged (0 unexplained).

The size sweep then ran every case through the new checks (74 cases, 0 crashed). Besides the two known shop limits
(`bends`: PL1800 at 2200 has a svep wider than the 2000 mm rolls; a section-bent t10 svep is under SSAB's minimum radius)
it found two more faults, both fixed:
- **No keps, still stags.** PL1800_S70 with the keps off kept its four stags, one 78 mm off the roof. The stags brace the
  keps (the plain S-ear path already said "no stag: they belong to the keps option"): they and their flats now go with it.
- **Double-bottom plate.** On a half-moon PL1200 its flat was drawn between the side planes, 18 % too big. It is read
  off the plate like the ribs, and developed on its neutral axis (K 0.5) where it is rolled with the svep (it was
  developed on the svep's surface, a few mm short over the radius).

## Round 45 (2026-12-04): profilskopor after SRF's drawings

| # | Filip | Consequence |
|---|---|---|
| 1 | "Continue with the 1600/300 but keep the other one as reference." | PROFIL_S45 is SRF's 1600/300 construction (below). The round 30-38 bucket is PROFIL1700_S45 (same build: 253.1 kg, 314 / 389 l) |
| 2 | "Bent box roof with stiffener underneath as usual." | The PL bent roof with Det 5, its front where SRF's tube front is. The svep's back is trimmed to the roof underside (`back_rule: roof_underside`); its square-cut top now stands under the roof at both corners (all PL buckets: it went 0.07 mm into the roof on the PL presets, 0.7 mm at the S30's roof angle) |
| 3 | "Separate cutters, Hardox 500 following the online example as reference. Use extra- or interpolation and the image 'profilskopa S45 300 liter Grande' in the Extra folder to calculate dimensions." | New `sidoslit.kind: cutter`: a straight cutter on a straight side front edge, standing on the skär, its back edge the side's front edge (the side butts onto it), running `protrude` along the edge past the roof's top line, cut level. Dimensions below, from that drawing (S45, 3.0 mm/px) and SRF's S30/180 drawing (2.2 mm/px, the same construction) |
| 4 | "Cross welded ribs as usual, flush with the cutter. Only on the sweep part and not the sides." | As built: ribs by the class rule (S40 and up), t = skär - svep (flush with the skär's underside), under the svep between the side planes. S45: 5 ribs; S30: none |
| 5 | "Use image from 3. to calculate this." | ISO 7451 from SRF's own drawings: S45 struck 251-263 l, heaped (1:1) 317-353 l against the listed 300; S30 struck 88-89 l, heaped 108-117 l against the listed 90 (the range: where the opening's rear edge is taken on the tube). Not one basis: the S30's 90 l is struck; the S45's 300 l lies between, about a CECE (1:2) heap. Inference: SRF's figures are nominal. We keep stating ISO 7451 struck and heaped |
| 6 | "Look up market S30 profilskopor and use as base for this question." | Market S30 profilskopor (2026-12-04: SRF, SE Equipment, ESON, Scandcon, Maskinia): 900/200, 60-90 l, 87-95 kg, machines 0-2 t. PROFIL_S30 is SRF's S30/180 900/200 (90 kg, 1-2 t) from its drawing, replacing PROFIL600_S30 (241 l, 149 kg: S40-S45 size) |

Read off the drawings and fitted on the PL engine (S45 / S30):

| | S45 1600/300 | S30/180 900/200 | Basis |
|---|---|---|---|
| Angle between the sides | 94° (lean 47° from the floor) | 71° (35.5°) | Drawn. SRF's listings say "45 graders" for both |
| Bottom | 300 over the cutters at the skär's top | 200 | Drawn ("bredd vid stål") |
| Svep | outer R748 (fit rms 4.7 mm), 61°, floor 68 | R409 (rms 2.7), 83°, floor 26 | Arc fitted to 9 / 14 points of each side view |
| Length, skär tip to the back | 936 | 635 | Drawn |
| Roof to the floor | 21.6° | 21° | Drawn 21°; with the side angle it gives the top views' 46° / 31° |
| Skär | 20 x 200, 50 ahead of the cutters' feet | the same | Drawn |
| Cutters | 150 wide, t20, tips 735 high (195 past the roof) | 140 wide, t15, tips 640 high (178 past) | Widths from the top views (the side view agrees on the S45: 155); tip heights drawn; thicknesses assumed (not readable at 2-3 mm/px) |
| Svep, sides | t8 Hardox 450 (round 37) | t6 Hardox 450 (the S30 row) | |
| Result | 239.4 kg (SRF 229), 230 / 277 l | 93.4 kg (SRF 90), 73 / 87 l | Mass within 4.5 %: the assumed plates are about right. All checks OK |

The bent roof instead of SRF's tube costs 10-17 % of the volume (its flange lowers the opening's rear edge, the box behind
Det 5 is closed: S45 230 / 277 l against 255 / 317 drawn) and the side plates stop under it: their tops about 25 mm lower
than SRF's tube top, 1550 over them instead of 1602 on the S45. The S45's cutter tips are about 1800 over against the
drawn 1872; the drawing is 2 % inconsistent there (its 94° and 735 give 1834), so the angle and the tip height were kept.

Verified: 102 tests, regression OK (0 unexplained), 12 snapshots unchanged (the svep top-cut moves no PL mass by 0.1 kg),
sweep 75 cases, 0 crashed; the two bends FAILs (PL1800 at 2200, section-bent svep) are the known tool-limit refusals.

## Round 46 (2026-12-04): the S45 drawing decides the cutters

| Filip | Consequence |
|---|---|
| "For s45 the profilskopa-s45-300liter_grande.jpg decides the cutter thickness and tip width" | Read off the drawing itself (`docs/REFERENCES.md`): its 300 is between the cutters' **inner** faces at the skär's top (the extension lines drop from their inner bottom corners), its 1872 is over their **outer** top corners at 735, and each tip's end face is about 18 mm wide. 1872 = 300 + 2 x 715 tan 47° + 2 t / cos 47° gives t 12.75; the end face gives t 12.4. **t12** (Hardox 500 stock; t13 would give 1873, if it is stocked) |

What changed (round 45 had the cutters' outer faces 300 apart and the tip height on the inner corner: 1800 over the tips):

- PROFIL_S45: `width_def: clear_tips`, width 300 (inner faces), cutters t12. The skär runs under the cutters to their
  outer faces: 335 long (SRF's ends at the inner corners, the cutters beside it; ours stand on it, as in round 45).
- `sidoslit.kind: cutter` (both presets): the plate is cut square (plasma), its top raised t tan(lean) so the **outer**
  corner is on the level the outline gives: 1870 over the tips at 735.5, the inner corner t sin(lean) = 8.8 mm higher.
  The drawing shows the end face level: grinding that corner off (or a 43° bevel) gives it. A level-cut model was tried
  and dropped: no flat can carry the bevel, and the Fusion placement check was 3.3 mm off.
- PROFIL_S30 read the same way (it is SRF's same drawing set): 200 between the inner faces; its 1121 over the tips gives
  t 14.9, the t15 already assumed, so the reading checks out on a second drawing. 1119 over the tips at 639.
- Result: PROFIL_S45 229.5 kg (SRF 229), 248 / 299 l (SRF 300 listed); PROFIL_S30 97.7 kg (SRF 90), 79 / 95 l (SRF
  90). The side tops are now 1574 / 891 over (drawn 1602 / 900: SRF's sides wrap the tube, ours stop under the roof).
- SRF as drawn, recomputed with this reading: S45 262 / 327 l, S30 90 / 111 l. The round 45 conclusion holds: the S30's
  90 l is struck, the S45's 300 l lies between struck and heaped. Our heaped S45 matching the listed 300 is chance: the
  bent roof still costs 5-15 % against SRF's tube.

## Round 47 (2026-12-04): the cutters go past the roof edge

| Filip | Consequence |
|---|---|
| "Edit the profilskopor so that the roof isn't all the way up between the widest points of the cutters. This makes it wrong. Use the reference images and dimensions as examples. The cutters go past the roof edge." (priority 1) | The roof was the fault: round 45 meant to put its front where SRF's tube front is, but it stood 49 mm (S45) / 46 mm (S30) further forward along its slope: ahead of the cutting edge and 27-32 mm higher, so it filled the cutters' upper part. `roof.length` 637 -> 585 (S45) and 424 -> 374 (S30) put it back |

SRF's drawings dimension the tube: S45 centre 395 behind the skär's tip, 574 high, Ø102 (front 344, top 625); S30 275,
474, Ø70 (front 240, top 509). Now:

| | Roof front behind the tip | Roof top at the front | Cutting edge ahead of the roof | Tips above the roof | Roof over / tips over |
|---|---|---|---|---|---|
| PROFIL_S45 | 344 (SRF tube 344) | 633 (tube 625) | 20 (SRF 28 at its tube top) | 102 (SRF 110) | 1616 / 1870 (SRF 1602 over the sides / 1872) |
| PROFIL_S30 | 240 (240) | 523 (509) | 15 (SRF 17) | 116 (SRF 131) | 918 / 1119 (900 / 1121) |

The roof's top stays 8-14 mm above SRF's tube top: the bent roof's plate lies on the roof line SRF's flat roof is tangent
to. Mass and volume: PROFIL_S45 224.6 kg, 223 / 275 l (was 229.5, 248 / 299); PROFIL_S30 94.8 kg, 68 / 84 l (was 97.7,
79 / 95). The heaped S45 no longer happens to hit SRF's 300: the bent roof costs 15 % against SRF as drawn (262 / 327).
Comparison: `docs/img/profil_roof_vs_srf.png` (side and front, round 47 filled, round 45-46 roof dotted, SRF's tube
and tips dashed). The test checks the roof front at the tube front, its top within 25 of the tube top, the tips 90+ above.

## Round 48 (2026-12-04): the volume correlates with SRF's

| Filip | Consequence |
|---|---|
| "The volume should correlate with the SRF example." | The whole shortfall was the closed box behind Det 5: the PL1600's full-size flange (121) and Det 5 legs (121 / 255) on these small buckets shut off 41 l (S45) and 23 l (S30) that SRF's Ø102 / Ø70 tube does not. New `roof.box` (Profile tab, Roof): the flange's and Det 5's legs' own scale against the PL1600, empty = `profile.scale` (so every other preset is unchanged). Solved per preset so ISO 7451 matches SRF's drawing |

| | roof.box | Flange / Det 5 legs | Pocket | Struck / heaped | SRF as drawn | Mass (SRF listed) |
|---|---|---|---|---|---|---|
| PROFIL_S45 | 0.47 | 67 / 57, 120 | 10 l | 262.3 / 329.0 | 262 / 327 | 209.6 kg (229) |
| PROFIL_S30 | 0.45 | 64 / 54, 115 | 5 l | 89.2 / 110.7 | 90 / 111 | 86.4 kg (90) |

- The S30's 0.45 rather than 0.42 (which matches to 0.1 l): its t6 roof flange needs 56.6 on V80; 0.45 gives 57.1, OK.
- So SRF's listed figures, by the same basis as their drawings: S30 90 l = struck, S45 300 l = between struck (262) and
  heaped (329). Ours now carries the same relation.
- The roof's top line and front corner stay (round 47); the shorter flange's lower edge, its frontmost point, ends 367 /
  264 behind the tip, inside SRF's tube (front 344 / 240, centre 395 / 275): the cutters stand further clear.
- Mass falls 15 / 8 kg: the S45 is now 8 % under SRF's 229 kg (their tube, and side plates wrapping it, weigh more than
  our small box). The test checks struck and heaped within 3 % of SRF's drawing.

## Round 49 (2026-12-04): cutters, tips and roof slots as SRF's S45

| # | Filip | Consequence |
|---|---|---|
| 1 | Cutter thickness: "Use the same as the SRF S45 Profilskopa" | SRF's pages give no thickness; its drawing's dimensions give 12.75 (round 46): **t13**, 1873 over the tips (drawn 1872). PROFIL_S30 keeps t15 (its drawing gives 14.9) |
| 2 | The tips' inner corner: "Match SRF drawing" | The tip is cut level across the thickness at the drawn height (735.5; S30 638.6): the square-cut plate's inner corner comes off. The cut file is the outer face's square plasma outline; its note: "Toppen fasas inifrån så den blir vågrät: innersidan 13.9 mm kortare, ytterkanten orörd" (S30 10.7). In the Fusion package the cutter is a body (STEP), as a straight extrusion cannot carry the bevel (round 46 found the placement 3.3 mm off that way) |
| 3 | SRF's roof slots: "Build" | New `roof.slots` (Profile tab › Roof slots): a slot each side in the roof, a trapezoid with rounded corners in the roof plane, cut square through the plate and in the roof flat. Read off SRF's top and front views (the front view's 64 mm height = 175 sin 21.6°, a check) |

| | From the roof's back corner | Length up the roof | Width back / front | R | Centre from the centre line |
|---|---|---|---|---|---|
| PROFIL_S45 | 65 | 175 | 90 / 122 | 20 | 445 |
| PROFIL_S30 | 37 | 111 | 55 / 80 | 15 | 240 |

Result: PROFIL_S45 210.3 kg, 262 / 329 l; PROFIL_S30 85.6 kg, 89 / 111 l; every check OK. The holes check took a rounded
slot (its points clustered in the corner arcs) for a circle written as a polyline: it now needs every point on one
radius (3 %) and a circle's area; a test keeps both cases.

## Round 50 (2026-12-04): S60 tandskopor and a kabelskopa from the drafts

| # | Filip | Consequence |
|---|---|---|
| - | "I want S60 tand and kabelskopa based on these drawings but use our already defined and in use boxed roof and couplers." | Three UTKAST presets on the VA engine (today's tandskopa construction): `TAND1200_S60`, `TAND900_S60` (a third draft Filip added) and `KABEL450_S60`, from the drafts in Drive (Extra documentation, one folder each: Måttritning + Sammanställning with mass and capacity) |
| 1 | Coupler: default | S60 ear plates (S_GRIND) with the leg, no keps, as drawn |
| 2 | Teeth: default | CAT J300 by the class rule, 5 at 272 (1200) / 4 at 263 (900) as drawn: new `teeth.spacing` (centred; empty = the shop rule, outermost on the sidoslit) |
| 3 | "Use our system from the other S60 buckets" (wear strips) | Ribs 80 wide (PL1600_S60), flush with the skär (our rule): t22 on the t30 skär (tand), t17 on the t25 (kabel); the drafts' strips are t12 / t6 and stop above the ground |
| 4 | Volume and weight in the folders | 1200: 532.4 kg, struck 631 / heaped 731 l; 900: 460 kg, 420 / 498; kabel: 267.9 kg, 274 / 319 |

Fitted by pixel tracing at the printed scales (1200 / 900: 3.177 mm/px, kabel 3.148; each checked on 2-3 printed
dimensions) and overlaying the builds on the drafts: svep arc (rms 1.0-2.5 mm), back, floor on the skär's top, 25° / 24°
roofs (ours within 1 mm of the 1200's), the front band (the drafts' side top plate, t16 / t20) on the traced front curve
(rms 4 mm), the side plate's front edge on the drafts' seam, the roof front at the drafts' tube.

| | Mass | ISO struck | Heaped (drafts' 2:1 basis / ISO 1:1) | Length | Front pin to tip | Front width |
|---|---|---|---|---|---|---|
| TAND1200_S60 | 567.5 (532.4, +6.6 %) | 631.7 (631) | 720 (731) / 808 | 1382 (1401) | 1304 (1350) | 1199 (1200) |
| TAND900_S60 | 454.9 (460, -1.1 %) | 459.1 (420) | 515 (498) / 570 | 1382 (1396) | 1304 (1347) | 899 (900) |
| KABEL450_S60 | 299.4 (267.9, +11.8 %) | 295.4 (274) | 313 (319) / 330 | 1344 (1327) | 1338 (1357) | 414 (450) |

What the numbers say (inference, moderate confidence):
- The drafts' heaped figures are a 2:1 (CECE-style) heap: their heap is half of ISO's 1:1 over the same opening, on all three.
- The 900's listed 420 l does not follow from its own 1200: the same side view, every width 300 less, so the struck
  volume scales with the inside width (ours 1.376); the listed pair gives 1.50. Ours keeps the geometry.
- The extra mass is mostly our ribs (t22 / t17 flush against the drafts' t12 / t6) and the sidoslit's t10 minimum (the
  kabel's is t5); the drafts' tubes, gussets and hooks are not built (our box roof and ears).
- Pins: our ears stand over the roof flange (round 12) and our S60 plates put the pin line 110 above the roof (the drafts
  96-105): the front pin is 30 forward and 20-27 higher; J300 reaches 19 less than the drafts' tooth.
- Widths: the 1200 / 900 are 1200 / 900 over the side cutters (separate t12 wings outside the band, which we do not
  build): our band is 1176 / 876 over, so the side plates stand 16 wider than drawn; the 2° plan taper as drawn, the sides
  leaning in 1.9° so the back is 1061-1115 over (drawn about 1064-1099). The kabel is 450 over a 38 mm side build-up per
  side (side plate t8, top plate t20, wear strips): our in-plane band can give 374 inside (as drawn, the volume) or 450
  over, not both; built 374 inside / 414 over. Its band stops flush with the roof top so the S60 ears (382 over) stand on
  the roof over the 374 inside.

## Round 51 (2026-12-04): the S60 tand / kabel answers

| # | Filip | Consequence |
|---|---|---|
| 1 | Kabelskopa width: "Alternative option." | `KABEL450_S60` 450 over the band (the nominal cutting width), 410 inside (drawn 374); the band's top back to our standard 20 above the roof underside (the S60 ears clear it at 410 inside) |
| 2 | "These side cutters (12) are not used in our case. 1200 between sidoslit tips is correct." | The drafts' side cutters (item 12, t12 wings) stay out. New VA `width_def: clear_sidoslit_tips`: clear between the sidoslits' inner faces at their front tips, the round 1 meaning of "between the sidoslit tips" (PL `clear_tips`, Filip's "1800 clear" on PL1800). The VA sidoslit lies on the side's outside, so it is the width over the side plates at the sidoslit's front-bottom corner. `TAND1200_S60` 1200, `TAND900_S60` 900 |
| 3 | Ribs: "T12/T6" | Wear ribs t12 (tandskopor) and t6 (kabel), 80 wide, as drawn: the skär stands 10 / 11 below them, as the drafts' strips stop above the ground. The engine's "skär not flush" warning becomes a note on these presets (`accepted: {skar_not_flush: true}`). The sidoslit follows the ribs (proud 12 / 6) |

| | Mass (drawn) | ISO struck (drawn) | 2:1 heaped (drawn) | Widths |
|---|---|---|---|---|
| TAND1200_S60 | 529.1 (532.4, -0.6 %) | 657.9 (631, +4.3 %) | 751 (731) | 1200 clear between the sidoslit tips, 1224 over them, 1221 over the band at the svep front (1242 at the nose), 1189 inside at the front |
| TAND900_S60 | 430.1 (460, -6.5 %) | 485.2 (420, +15.5 %) | 546 (498) | 900 clear between the tips, 924 over them, 889 inside at the front |
| KABEL450_S60 | 285.9 (267.9, +6.7 %) | 323.9 (274, +18 %) | 345 (319) | 450 over the band, 410 inside |

- The thin ribs take the 1200's mass to the draft's (-0.6 %); the volumes rise with the widths Filip set (the tandskopor
  are now wider inside than drawn: 1189 against about 1112 at the front).
- Correction to round 50: the J300 tooth tip stands 31 behind the drafts' tooth tip, not 19 - round 50 compared the
  overall length with the sidoslit's 22 mm proud at the back. The svep's back is where drawn: 1116 behind the skär's front
  on the tandskopor, 1327 from the skär tip on the kabel (the test checks both).

## Round 52 (2026-12-04): confirmations, and a new filler queue

| # | Filip | Consequence |
|---|---|---|
| 1 | Kabelskopa 450 over, 410 inside: "This is OK." | Confirmed as built in round 51 |
| 2 | "Between means the measured distance between inner and inner." | Confirms round 51's `clear_sidoslit_tips`: TAND1200_S60 / TAND900_S60 are 1200 / 900 between the sidoslits' inner faces at their front tips (the VA sidoslit lies on the side's outside, so that is over the side plates there: 1184 / 884 inside). No change |
| 3 | Ribs t12 / t6: "For which size? S45?" | Answered: the three S60 presets from the drafts only (TAND1200_S60, TAND900_S60 t12; KABEL450_S60 t6). No S45 bucket changed; every other preset keeps the flush rib rule (skär - svep) |
| - | "Find more tasks for the Filler Queue" and "Sort the Filler Queue out while waiting for inputs" | The queue below (the 2026-11-28 queue is done: see the filler log); worked in order, one commit per item, logged in the filler log |

## Round 53 (2026-12-04): ease of use, and a web configurator later (Filip, low priority)

| # | Filip | Consequence |
|---|---|---|
| 1 | "The generator should be easy to use and easy to understand, it is after all a tool to help design custom buckets for when a customer has an idea but not the exact dimensions." (low priority) | A standing goal, weighed in every proposal. Today the Fusion dialog's main tab holds 39 inputs on a PL and 51 on a VA (35 more each under Advanced): an engineer's tool, where a customer conversation answers about six questions. Most of a customer level exists already (presets, the class rules, size to volume, the checks, the review and prototype pages); missing are a short input layer, plain results and a customer dimension sheet. Filler items 10-12 (no geometry change); the design choices are open question 4 |
| 2 | Future, very low priority: likely a "design and order your own bucket" option on holmbergs.ax, selling in-house made equipment to mainland Finland and Sweden | Nothing built. Kept possible: the engine stays headless (Fusion is only the shop's CAD route) and customer-facing text stays separable for translation. Claude's recommendation, not decided: a quote-request configurator with a person releasing each order, not a self-service order, until a strength basis, the confirmed weld and bend rules and a validated range exist. Filler item 13 (a feasibility note, docs only) |
| 3 | (Claude's own error) Round 52's queue item 6 asked to note small holes for the waterjet | It contradicts round 26 ("Waterjet is never used for buckets ... no process hint") and the cut-file check's scope (routing is Filip's in OmniWin): withdrawn |

## Round 54 (2026-12-05): "Continue without my input. Use extrapolation and interpolation to your best capacity."

Filip's instruction, taken as: work the queue on, and where a choice is his, take the best answer the shop's own data
supports, mark it UTKAST, record it here, and keep it easy to overrule.

| # | Choice (by extrapolation) | From | Consequence |
|---|---|---|---|
| 1 | Customer inputs (open question 4a): type, machine weight or coupler, width or volume, edge, wear, profilskopa slope | Round 53's proposal | Built, not only proposed: `bucketgen/customer.py`, `python -m bucketgen customer`; the dialog unchanged |
| 2 | Machine weight to class (4b): the smallest class whose load-table maximum covers the machine; S30 to 1 t, S30/180 to 2 t, light S40 plates for 2-3.5 t | The load table (round 12, `library/couplers.json`) and the SRF plate table | `class_for_machine`: 3 t S40, 9 t S45, 14 t S60, 25 t S70, 35 t S80, 60 t S90; over 70 t a refusal asking for the pins |
| 3 | A class between presets: the smaller preset's profile grown by the cube root of the machine weight (the volume follows the weight, the proportions stay), at most x1.35; a smaller class than every preset keeps the profile, with a note | Interpolation on the shop's presets; trials: TAND1200_S60 x1.18 / x1.34 and TAND5T_S40 x1.26 build with every check OK, x0.85 fails the Fusion placement check | A tandskopa for 8 t is TAND5T grown x1.21 (784 mm, 454 l, 312 kg) instead of TAND1200 kept (1200 mm, 562 kg). PL S30-S50 keep the shop's class variants (scale 0.50-0.85 with the class plates). The engine's checks stay the judge: a planeringsskopa for 60 t (x1.35, 2430 mm) fails plate fit and bends |
| 4 | Volume basis for customers: the 2:1 heap by default (the suppliers' basis); `sizing.basis` gains `heaped_2to1` | Rounds 45-51, filler 4 | Dialog, CLI, page and customer level size on it |
| 5 | Website (4c): quote request, no direct order, no prices shown | My round 53 recommendation | The working assumption for filler 13 |
| 6 | Languages (4d): Swedish, then Finnish, then English | Markets in round 53 | Customer text (the måttskiss) in Swedish now, kept apart for translation |
| 7 | VA rib width off the table (open question 5): the nearest width with a warning, as the PL | The PL's rule; the table's 80 for t10-t20 | t6 / t12 ribs without `wear_ribs.width` build at 80 with a warning. The PL called the VA's rule and added its warning on the exception; now one rule serves both (the snapshots caught the PL S40-S50 builds losing the warning on the way) |

## Round 55 (2026-12-05): the customer configurator on the prototype page

Filip: "I want the customer to be able to adjust parameters and sliders on a chosen model and size while seeing the
result in a preview window. For example: Planeringsskopa S60 With keps. After locking those baseline choices in the
customer/me/colleague should be able to tweak and adjust the width, length, profile, height etc. All while a preview
window shows the result."

| # | Built | Choice made here (UTKAST, overrule any) |
|---|---|---|
| 1 | The prototype page opens in **Kund** mode: step 1 picks the type, the coupler class (or the machine weight, by the round 54 load table) and, on a planeringsskopa, the keps; the baseline is `brief_to_spec` with the full figures. **Lås grunden** opens step 2 | The page's default is planering S60 with keps (Filip's example). The workshop dialog is one click away (**Verkstad**, or `#verkstad` in the link); opening a bucket's link goes straight to it |
| 2 | Step 2: sliders over the live preview. PL: width, floor length, roof height over the radius, svep radius, size (profile scale). VA: width, floor length, back length, svep radius. Each has a number box beside it; the figures under the model show the 2:1 heap, mass and width with the change from the baseline, then struck, ISO 1:1 and B x D x H | Slider span 0.5-1.6 x the baseline (size 75-130 %), cut to the registry's limits. The 2:1 heap leads (the suppliers' basis, round 54 #4) |
| 3 | Outside the range tried by the validation builds the value turns amber with "utanför provat område: verkstaden kontrollerar"; the engine's warnings show under the sliders | A warning, not a stop: the engine build is the judge, as on the workshop page |
| 4 | **Skapa förfrågan**: a plain Swedish request text (type, class, keps, each changed figure against the baseline, the figures) and the job JSON, both with copy buttons. Nothing is sent anywhere | Round 54 #5 (a quote request, no order, no prices). The page has no back end; the text is pasted into a mail or the web form later |
| 5 | The keps is a baseline choice (engine): `brief_to_spec(keps=...)`, planeringsskopa only, from S40 (none on S30, S30/180, round 14). Off on PL1600 / PL1800 / PL1200 takes the shop's own S_GRIND plates for the class | The page carries the coupler parts of each class with and without keps (`S60` / `S60+keps`) from engine builds, so the ears and the keps swap without a rebuild. 3 more validation builds (31): PL1600 without keps 507.0 kg on the page against 507.1 by the engine; PL1200 S40 with keps at scale 0.7 reads the heap 2.35 % low (the scale stretch), explained on the page |

Open from this round: the engine's warnings are in English in Kund mode (the round 54 language order puts Swedish first;
translating them is the i18n step of `docs/WEB.md`). The phone layout keeps the model at the top (36 % of the screen)
and the three main figures under it while the sliders scroll.

## Round 56 (2026-12-05): a working, sleek customer generator, no new options

Filip: "Let's shift focus on to getting a working and sleek looking customer side generator. We have enough buckets as
references for now. Let's make the generator better and more efficient without adding any new options now."

| # | Built | Choice made here (UTKAST, overrule any) |
|---|---|---|
| 1 | The customer side is a page of its own, **Skopkonfigurator** (private artifact https://claude.ai/artifact/6KeTbfDq45fYTP5afumpuQ), built by `tools/prototype_page.py` into `out/kund` from `tools/kund_page.html`, the core and a new viewer module `tools/view3d.js`. The round 55 Kund mode is gone from the workshop page, which links to it | One customer interface, kept free of the workshop's dialog, checks and parts list: it is the page that can later go on the website (`docs/WEB.md`) |
| 2 | Three steps (Välj grund, Anpassa, Förfrågan) in a step bar; the bucket and three readouts (2:1 volume, mass, width, each with its change) stay in view, pinned at the top on a phone. The same inputs as round 55: type, machine weight or class, keps; width, floor length, height, svep radius, size; a 2:1 volume target | No new options (Filip). Every customer-facing word is Swedish; the engine's English notes go only into the request's line for the workshop |
| 3 | The scales: the baseline engraved on each as a mark, the tried range as a band, the change filled in orange; a number box beside each, clamped to the scale's ends | The look of a measuring instrument: aluminium ground, graphite, safety orange; the bucket drawn graphite with the Hardox parts bare steel. Light and dark themes |
| 4 | Efficiency: the customer data is the engine build trimmed to what the core reads (no section caps, parts list, checks or flat shapes), and each class's coupler parts are a file of their own fetched when that class is picked. PL1600_S60 loads 237 kB instead of 1 380 kB (-83 %); a class 25-85 kB. A scale move re-evaluates once per frame and draws only the bucket: under one frame (16 ms) per step in headless Chromium | The workshop page keeps the full files (it shows every class, the checks and the flats) |

Measured (headless Chromium, local server): the model shows 0.3-0.7 s after the page opens; no script errors on PC
(1366 x 860) or phone (390 x 844) size, in light and dark. The preview's accuracy is unchanged (31 validation builds:
mass within 2.9 %, volume within 2.4 %).

## Round 57 (2026-12-05): the Skopkonfigurator as a file for colleagues without AI access

Filip: "Can you provide the Skopkonfigurator in a downloadable form so that I can share it with colleagues that don't
have access to AI?"

| # | Built | Why |
|---|---|---|
| 1 | `tools/prototype_page.py` also writes `out/kund/Skopkonfigurator_<date>.html`: one self-contained file (7.3 MB) with the 13 baseline buckets and the 78 coupler variants the choices can reach as JSON script tags, the core, the viewer and the Geist font (OFL 1.1, `tools/fonts/`, licence at the end of the file). No network use at all | A page opened from disk cannot `fetch()` its data files (browsers block file:// requests), so a zipped folder would not work from a double-click. Only the reachable variants are embedded: 91 of the 167 files, 7.3 MB instead of 11.8 |
| 2 | Its footer says "Fristående kopia, version <date> (<commit>): fråga verkstaden efter den senaste" | Copies spread and go stale; the version tells which one a colleague has |
| 3 | Copy works from a local file (the clipboard API, else the browser's copy command); the colours no longer need `light-dark()` (light values, dark under `prefers-color-scheme` and `data-theme`), with plain fallbacks for `color-mix()` and `svh` | Shop PCs may run older browsers. By the features the page uses, Chrome / Edge 90 or Firefox 90 (2021) should be enough, where `light-dark()` needed 2024 releases (inferred, not tried on an old browser) |

Checked: opened from file:// with every network request blocked, all 78 type x class x keps choices load with no
errors, none tries the network, the font is the embedded one, copy works; the model shows 0.5 s after opening.

## Round 58 (2026-12-05): Holmbergs AB and Filip Nordlund on the shared page; the shared file trimmed

Filip: "A good thing to add might be Holmbergs AB & Filip Nordlund watermarks and such. If I share this HTML around
anyone can use it without crediting me"

| # | Built | Why |
|---|---|---|
| 1 | (Row superseded by round 59: a maker's mark, no ©.) Credit on the customer page and the shared file: "Holmbergs AB" beside the title; a watermark in the 3D view (Holmbergs AB, Filip Nordlund); the footer "© 2026 Holmbergs AB. Utvecklad av Filip Nordlund. Får delas vidare i oförändrat skick; ändringar och annan användning kräver tillstånd från Holmbergs AB."; every request text opens "Förfrågan till Holmbergs AB" and closes with the credit and the version; the page title, author and copyright tags; the file is named `Holmbergs_Skopkonfigurator_<date>.html` | Filip's ask. Claude's assumptions (overrule any): the company holds the copyright and Filip is named as the developer (the usual order for a program made in one's job; Finnish law, upphovsrättslagen 40 b §); the terms sentence is a draft |
| 2 | The customer files keep only what the preview reads: the spec and the preset input set cut to the 23 keys the core reads (width, profile, plate thicknesses, coupler class, keps), the parts to geometry, mass and number (grade only as "Hardox" for the colour), no bend or flat data, no variant or customer-level notes, the validation as its two summary figures | The shared file carried the engine's full recipe for every bucket (template, grades, weld table, bend tooling), the bend data and flat sizes per part (a cutting list) and internal notes, eight naming SRF, that reached the customer's request text. Checked: all 78 choices and 409 figure states identical to the full data |
| 3 | The workshop's hand-off is the build command (`python -m bucketgen build --preset ... --set ...`: the customer level's overrides and the changed scales) instead of the full job file | A job file needs the full recipe in the page (the engine merges a job file into its preset section by section, so a partial one would drop the rest of a section). Seven choices' commands resolved by the engine at the page's widths |
| 4 | `test_customer_files_keep_what_the_preview_reads`: the keys the core reads from a job or a spec must be in the kept list | A new core lookup would otherwise preview the shared file wrong without a sound |

What the credit cannot do (said to Filip): anyone can edit an HTML file and remove it; it marks the work and travels
with every request, it does not lock the file. The 3D shape of each bucket is in the file by necessity (it is what the
page shows). The online link has not been republished with the branding: it names a real company, so Filip decides.

## Round 59 (2026-12-05): Filip's answers on the shared file

| # | Filip | Done |
|---|---|---|
| 1 | "Handle this issue" (the first, unbranded file carried the engine recipe and notes naming SRF) | Every copy on Claude's side deleted (the out/kund build and a scratch copy kept for the figure comparison); it was never in git. Files already delivered in the conversation cannot be recalled from here: Filip deletes the first two attachments (`Skopkonfigurator_2026-12-05.zip` / `.html`) and asks anyone who got them to delete them. The online customer link still serves the full data (private; on hold, row 4) |
| 2 | Made privately, for Holmbergs AB | The mark reads "Utvecklad av Filip Nordlund för Holmbergs AB" |
| 3 | "I don't want copyright, just a visible makers mark." | No ©, no rights or sharing terms anywhere (page, request text, metadata). The mark stands in the footer and closes every request; "Holmbergs AB" beside the title and the 3D-view watermark stay |
| 4 | The online link: hold off | Untouched (round 57's page and data) |
| 5 | "Förfrågan till Filip Nordlund (filip@holmbergs.ax) - Skärhallen/Södra Verkstaden Holmbergs AB" | The request's first line, word for word, then the bucket; step 3 names Filip and the address, and *Öppna i e-post* opens the mail program with the subject and the request filled in (it sends nothing by itself). The standalone file's footer says the latest copy is with Filip |

## Round 60 (2026-12-05): Skopguiden, a simple customer prototype to share and collect input with

Filip: "Make an easy to use, customer prototype, generator for non tech savvy people. For me to share and collect input
from". Confirmed: the input comes by e-mail; the three feedback questions are in the form.

| # | Built | Why |
|---|---|---|
| 1 | `tools/enkel_page.html`, built by `tools/prototype_page.py` into `out/kund/Holmbergs_Skopguiden_<date>.html`: one self-contained file (7.5 MB) with the same data, core and viewer as the Skopkonfigurator, opens with a double-click, works offline | Customers have no claude.ai account, so an online form that gathers answers is out; a file and e-mail reach everyone |
| 2 | Four steps, one question each, plain Swedish: (1) the machine's weight (nine ranges from the S-standard load table, or a number; the coupler is chosen and shown small), (2) the use, as picture cards drawn from the engine builds (`render_thumb`, at build time), with the keps as a plain yes/no on a planeringsskopa, (3) the size: the 3D bucket, three readouts (rymmer, väger, bredd), the width with large - / + buttons and a slider, the other dimensions folded under *Finjustera* in plain words, (4) send | No S-classes, profile terms or engineering text on screen; large targets (56 px) and 18 px text; a step bar; Tillbaka / Nästa on every step |
| 3 | Step 4: name, company, phone, e-mail, message; the three feedback questions (how easy, 1-5; what was hard; what was missing); *Skicka till Filip* opens the mail program with the subject and one fixed text layout (KUND / SKOPA / SYNPUNKTER PÅ GUIDEN / FÖR VERKSTADEN, one "key: value" a line, so the answers gather into a spreadsheet); *Kopiera texten* for when no mail program opens; the text can be seen before sending | Filip's two confirmations. The page never says a mail was sent: the person presses Skicka in the mail program. A filled-in mail is about 1 300 characters as a link, inside what mail programs take |
| 4 | The same maker's mark, the request line to Filip (round 59), the build data for the workshop (`--preset ... --set ...`) and the version in every mail | The workshop can rebuild any answer exactly; the version tells which copy a tester used |

Checked (headless Chromium, the file opened from disk, network blocked): every machine class x use x keps (70) loads,
no script errors, no network requests, PC (1366 x 900) and phone (390 x 844), copy works on both. Not tried: a real
phone, an old browser, a real mail program (the link is standard mailto).

## Filler queue (no-input work, in order; rounds 52-53)

Rules (Filip 2026-11-28): filler never changes confirmed geometry, plates or rules; design questions go to the open
questions, not decided; one commit per item; each round's report lists the filler done.

| # | Item | Done when |
|---|---|---|
| 1 | ~~Snapshots for the presets added since 2026-11-28~~ (done: filler log) | `tools/snapshot.py` covers them and the test runs them |
| 2 | ~~Self-review of the round 44-51 code and a pyflakes tidy (21 findings)~~ (done: filler log) | Bugs found are fixed with tests; latent edge cases (a given tooth spacing that puts teeth outside the bucket, `clear_sidoslit_tips` without a sidoslit) refused or warned |
| 3 | ~~Fuzz the round 45-51 knobs (roof.box, roof.slots, teeth.spacing, clear_sidoslit_tips, the cutter) and a full 80-case sweep~~ (done: filler log) | Crashes and bugs fixed; design questions logged |
| 4 | ~~Report the 2:1 heaped volume (CECE; the suppliers' basis, rounds 45-50) beside ISO 7451's 1:1~~ (done: filler log) | In the report, summary, dialog Check and OPERATOR |
| 5 | ~~GALLER_S45 with round bars against SRF's gallerskopa 1500 S45 (Ø40 c/c 105, 392 kg, 550 l)~~ (done: filler log) | Compared and logged; nothing changed |
| 6 | ~~Cut-process advice: small holes noted for the waterjet~~ withdrawn (round 53): it contradicts round 26, "Waterjet is never used for buckets ... no process hint" | - |
| 7 | ~~Docs pass for rounds 44-51 (OPERATOR, README, SKILL, va.md, tand.md)~~ (done: filler log) | The new knobs and width definitions described where an operator looks |
| 8 | ~~Prototype page: the 5 validation cases over the mass limit~~ (done: filler log) | Better estimates for profile changes, or the limits explained on the page |
| 9 | ~~Test-suite time (about 10 min)~~ (done: filler log) | Shared builds or parallel runs, the same tests |
| 10 | ~~Customer dimension sheet (måttritning)~~ (done: filler log): one A4 PDF per build like the suppliers' (SRF's, the S60 drafts): side and front views with the main dimensions, ISO 1:1 and 2:1 heaped volume, mass, coupler, teeth; marked UTKAST until Filip has seen the layout (round 53) | Written by every build; a test checks its figures against the report |
| 11 | ~~Customer inputs: a proposal (docs only)~~ (built in round 54: filler log) for a short customer level of about six inputs (type, coupler class, width or volume, edge, profile angle where it applies, wear package) and how each maps onto the presets, class rules and size to volume (round 53) | The proposal and its open questions written; no dialog change before Filip decides |
| 12 | ~~Plain messages~~ (done: filler log): every refusal and warning says what is wrong and what to do, in shop terms; the engineering detail stays in the build log (round 53) | Audited across the registry and the engine; tests updated |
| 14 | ~~The customer level's range~~ (done: filler log) (`tools/customer_range.py`: 7 types x 12 machine weights, full builds). First run: 74 of 84 OK; fixed the S40/240 plate crash; open: a kabelskopa from 20 t carries S70-S90 ears wider than its inside (they clash with the band), so the customer level should raise a narrow type's width to the class's ear span; planering from 50 t is past the plate stock and the press (the edge, FAIL as it should) | The range table in `docs/customer_range.md`, every case OK or a known edge |
| 13 | ~~Web configurator feasibility note (docs only)~~ (done: `docs/WEB.md`): the engine as a server behind a quote request, the prototype page as the live front end, and what is missing (strength basis, validated range, price model, translations, the Åland tax border) (round 53) | Written; nothing built |

On Filip's go only (new buckets, not filler): PROFIL_S60 from SRF's 520 l drawing (`docs/REFERENCES.md`).

## Filler log (no-input work between rounds)

| Date | Item | Result |
|---|---|---|
| 2026-11-28 | 1. Snapshots for the builds without an r2/r3 golden | `tools/snapshot.py`, `tests/snapshots/` (12 cases: VA500 S45/S40, TAND5T with and without teeth, TAND750, TAND2000, PL S30, S30/180, S40, S40 keps, S45, S50). Fingerprint per 3D part (volume, centroid, mass) and per flat (area, perimeter, extents, centroid, loops, holes, layer counts), ±0.5 mm / ±0.5 %. Blessed on `183cc4d`; a re-run matches 12/12; `tests/test_snapshot.py` proves changes are caught |
| 2026-11-28 | 2. Automatic tests on GitHub | `.github/workflows/tests.yml`: on every push, pytest (44 tests, about 3 min) and, in parallel, the r2/r3 regression plus the snapshot regression; build outputs kept 7 days when a run fails. Python 3.13 (the version tested here; the requirements note said 3.12) |
| 2026-11-28 | Proposed changes (Filip: go) | The current-rules summary at the top of this file. Legacy r2 removed from the branch: it lives in history at `234f486` (a tag push was refused by this session's access); `tools/make_pl_templates.py --r2 <checkout>` regenerates both PL templates byte-identical from it. `tests/test_docs.py`: every committed image is named by a doc and every named image exists (found the deleted round 21 comparison still named). The image-bloat worry was overstated (11 PNGs, 1.9 MB): nothing moved |
| 2026-11-28 | 3. Cut-file check (hygiene only) | `checks/cutfiles.py` in every build. Each written DXF is read back as the CAM imports it. FAIL on: an open, degenerate or self-intersecting contour; repeated points; a loop or hole outside the outline; contours under 0.5 mm apart; a duplicate; text or other entities on CUT; units not mm; negative coordinates. It reports the cut length and the narrowest web per file. Cut down from the proposal: no plasma/waterjet routing, since round 1 leaves routing to Filip in OmniWin (asked as a question). Found repeated points (segments under 0.01 mm) in 12 of 645 sweep files (keps flats, three small-PL svep flats); the DXF writer now drops them. Geometry unchanged: snapshots 12/12, regression 0 unexplained. `tests/test_cutfiles.py` makes each defect and checks it is caught |
| 2026-11-28 | 4. Material and cut-length figures | Already in every build since the exporter phase (`quote.json`, `underlag_offert.csv`: cut length, pierces, net and rectangle area, mass per material and thickness and per part); proposed without checking. Nothing to do |
| 2026-11-28 | 5. Draft strength checks | Parked: a strength check needs a design load (for example breakout force per machine class), and neither the files nor Filip's answers give one; any utilisation figure without it would be invented. Asked as a question |
| 2026-11-28 | 6. 3D review page | `tools/review_page.py` builds every preset (all checks), meshes the parts (16-bit quantised, about 5,000 triangles and 0.1–0.2 MB per bucket, loaded when picked) and writes a page with three.js. The page lets you turn the model, use Iso/Front/Side/Top views and edges, and tap a part or a stycklista row to show it alone. It also shows the mass, ISO 7451 volume, width, coupler, checks with their notes, warnings and build notes. Published as a private artifact: https://claude.ai/artifact/4Qt4pi8RVZYfwd9i5uyGvm (republish to the same URL after a round: run the tool, then publish out/review_page/index.html with data/*.json). The local browser screenshot was blocked in this session; the script was syntax-checked and every stycklista row was checked to map to its 3D parts |
| 2026-11-28 | 7. More coupler sources | S80 and S90 are covered by the drafted plates (round 25). OilQuick, Lehnhoff, pin-on and tilt brackets need their drawings or data (on the data list) |
| 2026-11-28 | 9. Operator page | `docs/OPERATOR.md`: the files of one build and what each is for, the DXF conventions, how to read every check (what fails, what is only noted), the markings (UTKAST, riktvärde, accepted), the review page. Linked from the README |
| 2026-11-28 | 8. Code health: build time | Timed each step of a VA500 build. The roof flat took 33 of its 38 s: it found the plate's edge at about 1,200 sample lines by bisection, 37 point-in-solid tests each, and every test rebuilt OpenCascade's classifier (about 45,000 builds). Now one line-intersection per sample (the outermost exit, so past an internal hole), with the classifier and intersector built once per shape: about 100 times faster per sample, identical results (largest difference 0.0001 mm, snapshots 12/12, regression 0 unexplained). Builds: VA500 61 → 20 s, VA900 48 → 25 s, TAND5T 39 → 19 s, PL1600 19 → 12 s, PL1800 27 → 18 s; the test suite 202 → 118 s. The Fusion dialog's Build waits that much less. Splitting the large geometry files was not done: nothing in them is slow or wrong, and the tests and snapshots now guard a later split |
| 2026-11-28 | Found after the queue: assembly sheet | The assembly PDF drew each hidden or visible edge with its own plot call (about 13,000 for a tandskopa): two line collections per view draw the same sheet in 1.8 s instead of 6.4 |
| 2026-11-28 | Review page fixed and confirmed | The first versions failed in the viewer (CDN scripts blocked: "Script error"), then drew the plates shredded: painting triangles back to front by their centres fails for long plate triangles and thin plates. Now the browser's own WebGL with a depth buffer, nothing loaded from outside. Filip 2026-11-28: the models look right on his Android phone |
| 2026-11-28 | Stiffener section redrawn | `docs/families/tand5_takforstarkning.png` showed the old, pre-round 25 placement. Now cut from the solids by `tools/section_view.py stiffener` (rerunnable), with the flange on the short leg, the long leg's inner corner on the roof and the weld wedge dimensioned |
| 2026-11-28 | Review page: section view, finer mesh | A Section button cuts every model at the centre plane and turns it to the side view: the cut faces are filled per part and outlined. The sections are cut from the solids at build time, as for the stiffener drawing. The mesh is finer for smoother curves (0.3 mm / 7°; 5,500–9,300 triangles, 0.14–0.24 MB per bucket) |
| 2026-11-28 | Self-review of the day's code | I read the round 25 and filler changes for bugs. Two latent ones, both fixed with tests and neither affecting today's presets: (1) a tandskopa on S80/S90 with no tooth system set fell back to J200 without a word (the class table stops at S70); it now takes the largest system in the library and warns to choose. (2) The keps' slot depth was measured over V2's t10 band even when `keps.t` is overridden on a slotted (S60/S70) keps; it now measures the keps' own plate. Checked and found sound: the stiffener's contact maths, the ray cache's lifetime, the drafted plates on VA, the bought-svep path, the cut-file check, the DXF dedupe, the PDF line collections. Regression 0 unexplained, snapshots 12/12 |
| 2026-11-28 | Review page on the Linux PC | Filip: his Linux PC could not show the models (the phone could). The likely cause is no WebGL: desktop apps on Linux often run with the GPU disabled or blocklisted, and Chromium no longer falls back to software WebGL. This is an inference until his PC shows the reason. The page now: (1) when WebGL fails, shows the browser's own reason in the viewer and draws the same picture with a software depth buffer (about 30–40 ms a frame, coarse while turning); (2) shows a GPU / Software badge, which, where WebGL exists, switches renderer to compare. `tools/review_render_check.js` checks the software core without a browser (depth order, and a real bucket rendered to PNG); `tests/test_docs.py` runs its depth test |
| 2026-12-03 | Round 31 fuzz (24 cases, seed 31, 6 full) and sweep | New knobs: lean 30 and 45°, `wall_ref`, kamprofil or round bars, gap 45/60/75, banana plate on/off; any bar knob turns the bottom to bars. 23 OK, one refusal: PROFIL_S45 with a welded half-moon and ribs. The half-moon facets leave the ribs on the radius no room at a steep lean, and the message blamed the profile inputs; it now names the ribs and says use plain sides or leave the ribs off (test). The sweep found VA500 with a kamprofil bottom 1.0 mm off in the placement check: its 14.8° sides were bevelled by the X-cut slots and band; the side is square-edged again after the bar cuts (flat = 3D). Noted, not changed: ribs ticked on a bar bucket are ignored (no svep to carry them); the round bars' edge notches keep their 2.6 mm bevel on VA500 (the old construction; squaring them fails in OpenCascade) |
| 2026-12-04 | Extra documentation: new reference drawings | Seven images Filip added (SRF profilskopa S45 and S60, SRF gallerskopa S45, planeringsskopa / tandskopa / kabelskopa S60, SRF VA grävskopa S60) catalogued in `docs/REFERENCES.md` with their printed dimensions, the preset each can set or check, and a cross-check of the round 45 cutter reading against the fully dimensioned S60 profilskopa (both drawings 38-45 mm wider at the cutter tips than round 45's reading gives: open question 2). Nothing built or changed |
| 2026-12-04 | Review and prototype pages after round 45 | Both artifacts republished with 13 presets (PROFIL_S30, the SRF PROFIL_S45, PROFIL1700_S45; PROFIL600_S30 removed). The prototype page now swaps the class-rule wear ribs with the coupler class: PROFIL_S30 on S40 was 16.6 % light against the engine, now 4.0 %; max mass error over the 26 validation builds 4.8 % |
| 2026-12-04 | Queue 1: snapshots for the newer presets | `tools/snapshot.py` now also fingerprints PROFIL_S30, PROFIL_S45, PROFIL1700_S45, GALLER_S45, SALL_S40, TAND1200_S60, TAND900_S60 and KABEL450_S60 (20 cases; CI runs them on every push). Blessed from today's builds, so the rounds 45-51 geometry Filip set is now guarded like the rest. `--only` takes a comma list |
| 2026-12-04 | Queue 2: self-review of rounds 44-51, pyflakes tidy | Read the rounds 44-51 changes for bugs. Five latent ones, none affecting a preset (snapshots 20/20, regression 0 unexplained). Fixed: (1) `width_def: clear_sidoslit_tips` was accepted on a kamprofil bucket, which builds no sidoslit, so the width came off a part that does not exist; now refused with the reason. (2) The widths report listed the sidoslit-tips widths on such buckets; now only where a sidoslit exists. (3) A given `teeth.spacing` that puts the outer adapters past the bucket's outside was only a note, worded for the shop rule ("centred on the sidoslit"); now a warning naming the spacing and the overhang (TAND900_S60 at 300: 8.3 mm past); the shop rule's own reach stays a note. (4) The PL roof-slot loop reused the name of the line helper `L` in the same function: renamed. (5) The cutter's level cut would stop on Python's bare "empty sequence" error if the cutter's outer face was not found: now an error that says what failed. Test: `test_clear_sidoslit_tips_width_and_its_limits`. Pyflakes 21 → 3; the 3 left are the mock Fusion package's intentional re-exports. Unused imports and dead variables removed from tests and tools |
| 2026-12-04 | Queue 3: fuzz of the round 45-51 knobs, full sweep | `tools/fuzz.py` also turns roof.box, the roof slots, the cutter kind and its run past the top (PL) and teeth.spacing, width_def, the plan taper and the rib thickness (VA): 96 cases (seeds 53-55: every preset, the profilskopor, the S60 buckets; 14 full builds). Two bugs, fixed with tests: (1) a plan taper with a level roof taper leans a VA's sides in with height (5° on the kabel: 11°); they crossed below the roof, the roof came out a 16 mm sliver and the build still said OK (with a longer back: an empty roof and a crash in the ears' fit). Now refused with the reason and what to change ("The side taper closes the bucket ..."), and an empty roof is caught before the ears. (2) A kamprofil bottom on TAND1200_S60: the side's bar band started inside the sidoskär's nose (its svep stands 45 ahead of the side tip), a 1.0 cm³ clash a side; the band now stops at the sidoskär, as it does at the roof. After the fixes: 79 OK, 13 refused with a reason, 0 crashes, and 4 FAIL by the checks as they should: three section-bent Hardox sveps under SSAB's Rp/t (round 4: roll them) and pin-on ears 400 inside on the 410-inside kabel, which hit its band (filler 12 can say that earlier and plainer). The fuzz now prints a failing bend's reason. Sweep: 80 of 80 built, every mass, volume, check and warning as the committed report (the same two known bend FAILs: PL1800 at 2200 wide, PL1600 section svep). Snapshots 20/20, regression 0 unexplained, 109 tests |
| 2026-12-04 | Queue 4: the 2:1 heaped volume, and the widths as reported | Every build's capacity has `heaped_2to1_l`: the 2:1 heap (CECE; the basis of SRF's sheets and the S60 drafts) is ISO's 1:1 heap at half the height, so struck plus half the 1:1 heap (TAND1200_S60 751.1 l, as round 51 worked out by hand; PL1600_S60 711.5 l). Shown in the dialog's Check, the build message, `report.json` and the assembly sheet ("Rågad 2:1 (CECE, som leverantörerna anger)"); OPERATOR explains both bases. Found on the way and fixed: (1) on the VA engine (VA, tand, kabel, galler, såll) the dialog's Check showed "Cutting width 0.0 \| clear tips 0.0 \| clear at lip 0.0 mm" (the PL's keys) and the build message "cutting width 0.0 mm"; it now shows the bucket's own widths, and the build message the width as ordered with its definition. (2) The assembly sheet did not show the S60 tandskopor's defining width, 1200 / 900 clear between the sidoslit tips (round 51): Huvudmått now starts with the width as ordered and how it is measured, and lists the sidoslit-tips width. The add-in reports itself as "round 53" (FUSION_TEST updated; a new package for step 3). Test: `tests/test_reporting.py`. Not done (not asked): a 2:1 basis for Size to volume, and the 2:1 figure on the review and prototype pages |
| 2026-12-05 | Queue 5: GALLER_S45 against SRF's gallerskopa 1500 S45 | Built at 1500 with SRF's round bars (Ø40 c/c 105, `screen.bar: round`): all checks OK, 320.0 kg, ISO 7451 491 l struck / 658 l heaped, 575 l on the 2:1 heap, 1515 x 985 x 776 overall, 9 bars. SRF (`docs/REFERENCES.md`): 392 kg, 550 l, 925 deep, 680 high to the ear top. Volume: SRF's 550 l lies between our struck and 2:1 figures (-11 % / +5 %); its basis is not stated, and round 48 found SRF's listed figures on different bases (S30 struck, S45 near the 2:1 heap). Our body is the SALL_S40 / tandskopa 5 t one, 60 deeper and 96 higher at the ear top, so ours holding more on a like basis fits. Mass: 72 kg (18 %) under SRF. Ours: 9 bars 131 kg, skär t20 x 277 66 kg, roof t8 50 kg, Det 5 23 kg, sides t8 2 x 16 kg, S45 ears 2 x 9 kg, no rib. SRF's extra mass most likely comes from more bars on its own bar line, the banana-shaped rib the bars sit outside, and heavier plates for its 10-12 t class (inference: SRF gives no parts list). With Filip's kamprofil at 1500: 319.8 kg, 431 / 598 l, 515 l on 2:1 (the bars sit inside the svep line). Nothing changed: GALLER_S45 stays kamprofil through slots (round 31); SRF's bars-outside-a-rib construction would be a new option, only on Filip's go |
| 2026-12-05 | Queue 7: docs pass for rounds 44-51 | Where an operator looks: OPERATOR's options table has teeth as drawn and the width between the sidoslit tips, ribs thinner than the flush rule (warning, or a note where accepted) and tapered VA sides (with filler 3's stop); va.md the `clear_sidoslit_tips` definition, the taper that closes a bucket and the accepted skär; pl.md the profilskopa roof (rounds 47-49: `roof.length`, `roof.box`, `roof.slots.*`) and the cutter top as round 49 made it (pl.md still described round 46's square cut); SKILL the VA width definitions, `teeth.spacing`, the roof box and slots, and the two volume bases; README the S60 widths and tooth spacing, and the såll / galler row (it still described round bars Ø30: kamprofil since round 31, GALLER_S45 missing). tand.md already had rounds 50-51 |
| 2026-12-05 | Queue 3, follow-up: the CI fuzz and eight more seeds | The CI's own fuzz (seed 11) failed on filler 3's commit: with `sidoslit.kind` among the knobs it turned PROFIL_S45's single straight front edge to a band sidoslit, which needs a round on that edge, and stopped on a bare ValueError (a crash). Now a refusal that says to use the cutter kind, the mirror of the cutter's own refusal. Seeds 53-55 had not drawn it, so eight more seeds (1-8, 192 quick builds) were run: 5 crashes, all one cause: a VA rib thickness the shop table has no width for (t6, t12) without `wear_ribs.width` stopped on a bare ValueError; now a refusal with the same advice. The PL takes the nearest width with a warning instead (open question 5). After both: seeds 1-8 and 11, 0 crashes. Tests for both |
| 2026-12-05 | Queue 8: the prototype page's mass estimate | Five of the 28 validation builds were over the 2.5 % mass limit (worst +4.8 %); now none is, one explained, worst 2.85 %, volumes within 2 % as before. Per part against the engine: (1) the page added fractional wear ribs (+1.4) where the engine lays whole ones (+1, 0, 0): it now counts them by the engine's rule (first gap, rib width, pitch, ribs while one still ends within the span to the radius' end) and adds or takes the last rib's mass; (2) the floor's shear stretched ribs straddling the arc's start (27 kg on PL1600): ribs now move as whole bodies; (3) a narrow bottom (PROFIL_S30's 200 mm skär) lay inside the ear zone and did not widen: bottom plates stretch from the centre line, the zone holds only the roof's parts, and a part on the centre line (the banana plate) keeps its thickness; (4) a VA's Det 5 stretched with the floor: it rides under the roof front as one body; (5) a VA sidoslit keeps its inner arc's radius about the svep centre (`families/va/profile.py`), so a bigger radius thickens the band, as in the engine (VA500 at Ri 550: -3.8 % -> -1.6 %). The one left, Filip's custom PL1600 (floor +200, roof -100), reads 2.9 % light: the engine redraws the PL sidoslit band and the sides along the new front edge. It is listed as explained in `tools/prototype_check.js`, and the page notes it for large floor or roof changes on a PL. Republished |
| 2026-12-05 | Queue 9: test-suite time | The suite took 585 s in series; 25 tests made 465 s of it, the dialog's every-preset check alone 119 s. (1) That test now runs its two quick builds per preset in a process pool (the dialog work stays in the test): 32 s, the same assertion. (2) `tools/run_tests.py` runs the test files in parallel, one pytest process per file, longest first by the last run's times: 114 tests in 227 s on 4 cores, the same tests; a failing file's output is printed whole. pytest-xdist (parallel tests within pytest) was not installed: the session's auto mode refused the install, so the runner uses the standard library only. CI keeps `python -m pytest tests -q` (its pytest job runs beside the regression job). README and SKILL had stale counts (57 tests, 47 sweep builds, 12 snapshots): updated |
| 2026-12-05 | Queue 10: the customer dimension sheet | Every build writes `TAG_r1_mattskiss.pdf` (UTKAST, A4), the page a seller sends for the customer's yes, like the suppliers' sheets: the side view with the depth, height, pin c/c and the tip to the front pin; the front view with the overall and the ordered width; a table with the type, the width as ordered and how it is measured, the largest dimensions, the volume (ISO 7451 struck and 1:1 heaped, and the 2:1 heap), mass, coupler and teeth; a note that it is for quoting and approving the dimensions and that the build's workshop files are the manufacturing basis. The pins are the ear plate's full-turn holes (a PL ear's outline rounds are part turns: the first try took one for a pin). Checked: TAND1200_S60 480.25 c/c and 1304 tip to the front pin (round 50's figure), PL1600 / PL1800 / PROFIL_S45 / GALLER_S45 / VA900 c/c by their class. Layout and content are a draft for Filip to judge. Test: `test_customer_sheet_dimensions` |
| 2026-12-05 | Queue 11 (built, round 54): the customer level | `bucketgen/customer.py` turns a brief - type, machine weight or coupler, width or volume (2:1 by default), edge, wear, a profilskopa's slope - into a preset and overrides by round 54's rules, and gives the quick figures; `python -m bucketgen customer ... [--build OUT]` also builds it with every file (the måttskiss included). Examples: tand 14 t at 700 l -> TAND1200_S60 at 1125 mm; tand 25 t -> TAND1200 grown x1.20 to S70, 1439 mm, 1298 l, 760 kg; planering 3 t at 1100 -> PL1200_S45 at S40 scale 0.7 with the light plates, 121 kg; kabel 4 t -> KABEL450 on S40 ears with a size note. `sizing.basis` gained the 2:1 heap (dialog, CLI, prototype page). Test: `tests/test_customer.py` |
| 2026-12-05 | Queue 12: plain messages | Every refusal now says what is wrong and what to do in the dialog's own words, with the key in brackets for the command line. The range and option checks, which every out-of-range input hits, were code ("width: 2500 outside 300..2000 mm"); now "Width [width]: 2500 mm is outside the range the generator builds, 300-2000 mm: type a value in it", options listed by their dialog labels, one problem a line; the prototype page says the same. The engine's own refusals use the dialog's names ("A straight cutter (9 Sidoslit kind = Straight cutter) needs ...", "This bucket has no sidoslits ... set Width definition to ..."). Of the 30 warnings, four lacked what to do and got it (tooth system against the skär, a strap past the skär, the keps' leg at the slots, the stiffener's legs); the rest already said it |
| 2026-12-05 | Queue 13: the web feasibility note | `docs/WEB.md`: what exists (the engine, the customer level, the live preview, the måttskiss, the quote basis, the validation), what is missing (a strength basis, a validated public range, a calibrated price model, translations), the checkout points (the Åland tax border, CE under 2023/1230 to be confirmed, no public DXF / STEP) and the order: the seller first, a quote-request page next, a direct order last. Docs only |
| 2026-12-05 | Filler (Filip): the commands and skills installed | No custom commands; 11 synced plugins and the account's skills, reviewed for this work. Use: `plate-cutting-quote` (Filip's own: OmniWin plan reports -> cutting time and plate, the half of the quote BucketGen leaves to OmniWin; past jobs calibrate the web price model), `deep-research` (the CE status of a bucket under 2023/1230, FI / SE market prices), a fresh session per round with `/session-report` once (the usage limit). Replace: `bucket-dxf-to-fusion` (Filip's own, pre-BucketGen: drives pl_bucket_toolkit r3, PL1600 / PL1800 only, none of the later rounds) with this repo's `skill/bucket-generator`, the package on Drive as the skill expects. Trim: `superpowers` (its rules load into every session and overlap zizi-skills and engineering). Later (web phase): design, i18n, marketing. Not for this work: reverse engineering, Meshy, app store, grant writing, plugin and keybinding tools |
| 2026-12-05 | Queue 14: the customer range | A kabelskopa from 20 t had S70-S90 ears wider than the bucket (clash, joints FAIL). The customer level now gives a VA type at least the ears' span + 58 mm (KABEL450_S60's spare: 450 over the S60 ears' 392), rounded up to 10: S60 450 (unchanged), S70 570, S80 720, S90 900. Full builds: the span + 58 builds OK on S70 / S80 / S90, 30 mm less clashes on S80 and S90. A width given below it is refused with the least width; a width solved from a volume is raised, with a note. `docs/customer_range.md` rerun: 84 cases, 82 OK, 2 FAIL (planering 50 t bends, 65 t plate fit and bends: past the plate stock and the press, the range's edge). Test: `test_narrow_type_widened_to_the_class_ears` |

## Open questions for Filip (updated 2026-12-05, round 55)

1. **Fusion:** steps 3–6 of `docs/FUSION_TEST.md` (steps 1–2 passed in round 42; step 3 now has PROFIL_S30, PROFIL_S45,
   TAND1200_S60, TAND900_S60 and KABEL450_S60).
2. **Profilskopa (rounds 45-49):** settled from SRF's drawings (cutters t13 / t15, level tips, roof slots, roof box
   0.47 / 0.45); next is the Fusion test of the two presets.
3. **S60 tand / kabel (rounds 50-51):** settled (450 over on the kabel, 1200 / 900 clear between the sidoslit tips, ribs
   t12 / t6); next is the Fusion test of the three presets (step 3).

4. **Customer use (round 53):** decided by extrapolation in round 54 (UTKAST: overrule any of it): (a) the customer level's
   inputs are type, machine or coupler, width or volume, edge, wear and the profilskopa's slope (`bucketgen/customer.py`);
   (b) machine weight to class by the S-standard load table already confirmed in round 12; (c) the website asks for a
   quote, no direct order, no prices shown until a price model is calibrated; (d) Swedish first, Finnish next, English
   last, customer text kept apart for translation. The profile growth for a class above a preset (round 54) is the one
   to look at first: it makes buckets no shop drawing has.

5. **Wear-rib width off the shop table:** decided by extrapolation in round 54: the VA takes the nearest width with a
   warning, as the PL (the table's 80 from t10 to t20 carried to its neighbours). Overrule if a t6 or t12 rib should be
   another width.

6. **Customer page (rounds 55-56):** try the Skopkonfigurator (phone and PC), link in round 56. To judge: which sliders a
   customer should get (now width, floor length, roof height, svep radius, size), how far they may go (now 0.5-1.6 x the
   baseline, amber outside the validated builds), and what the request text should say.

7. **Kabelskopa on S80 / S90 (round 55, customer range):** the S80 / S90 ears need 720 / 900 mm of width, so a
   kabelskopa for 35-70 t comes out 720-900 wide, 1040-1350 l. Is that still a kabelskopa the shop would sell, or should
   the customer level stop the kabelskopa at S70 (570 wide) and offer a smalskopa above it?

**Data for later phases:** Combi adapter models and STEP; bolt-on edge supplier drawings; coupler sources (OQ,
Lehnhoff, tilt brackets); the 90 l S30 tandskopa DWG.
