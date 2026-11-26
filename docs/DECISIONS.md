# Decisions and findings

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

## Findings during the PL port

1. **The r3 source is not on Drive.** Only its output `PL1800 S70/PL1800_S70_r3_fusion.zip` is there. The r3 golden numbers are taken from that package.
2. **The r3 sidoslit differs from r2's.** Its area is +6.4 %, it is 766 mm tall instead of 802, and it lies up to 45 mm off r2's outline. Neither the r2 README nor the skill documents the rule. BucketGen uses the r3 outline, mapped into the Det. 3 frame; it lies in the side's inner-face plane to within 0.002 mm. **Open: confirm that r3's sidoslit is the intended one.**
3. **Keps rule details,** measured exactly from `keps_v2.step`:
   - V2 section: legs at 75.000° and 200.000°, a 55° bend with Ri 13 at t 10, extruded 1485 mm.
   - The "20°" end taper is really 100 mm over 275 mm (19.983°). Exactly 20° would miss V2 by about 0.25 cm³.
   - V2's "72.4" slot depth is 72.41328 mm.
   - The ear-depth rule measures the ear's deepest point over the leg's full thickness (its inner face). That gives r3's 76.209 for S70 and 72.80 for V2's own S60 ears, so the PL1600 slots are 0.40 mm deeper than V2's. `check_keps` therefore rebuilds V2 with V2's own slot depth, as a construction check.
   - The keps is notched around the sidoslit tops, which is what r3 did on PL1800; BucketGen applies it to every model. On PL1600 this removes r2's 0.08 cm³ keps/sidoslit contact sliver.
4. **PL1800 clash limit.** The side/sidoslit arc-chord slivers are 0.07 cm³ with the r3 outline (r2: 0.05 cm³). The accepted limit is set to 0.10 cm³. A later clean-up is to make the sidoslit's back edge use the side's exact front-edge arcs.
5. **Press force estimate** (SSAB formula; constants to verify against SSAB's current brochure):
   - The svep section bends for PL1800 in V160 peak at about 150 t.
   - The roof is 124 t, Det. 5 is 120 t and the half-moon is 89 t. All are within 242 t.

## Open questions for Filip

- **Sidoslit:** is r3's PL1800 sidoslit outline the intended one? (finding 2)
- **S60 stag:** the rule for the stag positions at PL widths other than 1600. They are kept at the V2 positions for now, and the build warns.
- **Keps flat:** should the keps get a cut-ready flat? It is a bent t10 part with Ri 13 from V2. Today it is listed from STEP, as in r2/r3.
- **Svep section-bend tooling:** the force estimate assumes V160. Which punch and die?
- **Profile changes for PL:** depth and radius are fixed per template set today; width and every rule are free. Changing the profile needs rule-derived side and sidoslit outlines, which is the next PL step.
- **Weld joint table** per family (a-mått, one/two-sided, continuous/intermittent).
- **Data for later phases:**
  - VA900 MALL as DXF
  - Combi adapter models and STEP
  - bolt-on edge supplier drawings
  - coupler sources: S30/40/45 (archive), S50, S80, OQ, Lehnhoff, pin-on, tilt brackets
  - plate rolls capacity
