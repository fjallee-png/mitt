# Tandskopor (tooth buckets): inventory (2026-11-27)

Status: **first preset built (UTKAST): `TAND5T_S45`**, the 5-tonne set on the VA engine with CAT J200 teeth. Figures measured from the HR DXFs (`tools/dxf_inventory`-style
dumps); "inference" marks conclusions drawn from geometry.

## Sources on Drive (HR)

| Folder | Files | Dates |
|---|---|---|
| tandskopa 5tonni | sammanställning, sida, svep, svep 750 bred, tak, takbockat, takförstärkning, framreslit (+ övre/nedre), sidoslit övre/nedre, Sida2 | 2019-09 – 2022-02 (Sida2 2026-11-05) |
| tandskopa 2000liter | tandskopa 2000liter (sheet), svep, tand 2000 sida, främre skär, tak 20mm, slit, sidoslit (+ övre/nedre/bitar), Sida2 | 2018-08 – 2022-05 (Sida2 2026-11-05) |
| tand 90liter s30 | the connector lists no files in it | – |

Part sheets: `tand_5tonni_parts.png`, `tand_2000l_parts.png`.

## Tandskopa 5 tonni: today's construction (inference, high confidence)

The same construction as VA900 stor:
- **Sides:** flat plates tilted about 1.8° (the svep curve on the side flat is an ellipse with ratio 0.9995, VA's).
  - Floor 392.2, svep R360, back straight 135.7, roof line 375.4 rising 20.45° to the front.
  - Front edge: tip R28.8, 294.8 at 29.0°, R230.5, an upper straight at 88.4° to the roof.
- **Framreslit = the sidoskär:**
  - nose 252 ahead of the side tip (R14.4), front 511.4 at 23.0°
  - an R144 / R230.4 band (86.4 wide) along the side's R230
  - upper straight at 99.3°, top R58.5, top edge parallel to the roof
  - a face perpendicular to the roof (53.6) for the bent roof's flange
  - split into övre / nedre for nesting
- **Svep:** rolled R360.
  - Flat 626.8 wide at the cutting edge (757 in the "750 bred" version).
  - Floor 493.4 with edges at 1.547° per side, VA's floor taper. Back 135.4.
  - Roll marks every 50 mm. The floor runs 101 mm ahead of the side tip.
- **Roof:**
  - Tak: flat 596 → 620 over 455 (1.511° per side). Takbockat: 723 → 747, with an 80 mm flange.
  - Takförstärkning: 734 → 747 × 251, bent 90 mm from the top edge.
- **Sidoslit:** split into an upper arc piece and a lower piece along the floor with a tongue, as on VA.
- **Not in the files:** a lip, tooth adapters, teeth and side cutters. There is no BOM, so no thicknesses or grades
  either.

## Tandskopa 2000 liter: the old tube-eye construction

- **Side:** floor 700.5, R792 through 84.3° (the arc meets the vertical back straight 323.9 with a 5.7° kink), roof
  line 705.6 at 24.4°. Front edge 442.1 at 33.45°, then large concave arcs (R888, R956) to an eye boss.
- **Främre skär:** the front piece with a Ø180 tube eye, 130 nose and a 30 step under the svep front.
- **Svep:** 15 mm Hardox R792, flat 1584 → 1512 over 2184.8 (0.944° per side over the whole length).
- **Roof:** flat t20, 1512 → 1517 × 800.
- **Sidoslit:** in pieces ("bitar") for nesting; a "40x5 flatstål" note on the sheet.
- **Sida2** (2026-11-05, in both folders) is this side's geometry, copied.

## Filip's answers (round 19) and what was built

| Question | Answer | Built |
|---|---|---|
| Tooth system | Unsure | CAT J-system by class, from SRF's product sheet (S30/S40 J200, S45/S50 J250, S60 J300, S70 J350; `library/teeth.json`) |
| Mounting | Two-strap | Weld-on adapters straddling the cutter plate's front edge |
| Lip | Cutter plate, Hardox 500 | The VA skär (07): from the framreslit noses back to the svep front, top flush with the floor, t20 (J200 class 20) |
| Layout | Outermost centred on the sidoslit, even spacing between | As stated; count = the fewest that keep the spacing within 220 (J200, est) |
| Grades | S355 and Hardox 450/500 | Roof and ears S355; svep, sides, sidoslit, framreslit Hardox 450; cutter plate Hardox 500 |
| Coupler | S40 (S45 is about 8 t) | S40 plain ears with the flange leg |
| 90 l S30 | DWG not found | Not built |

**TAND5T_S45** (`presets/va/TAND5T_S45.yaml`, inputs from `tools/fit_tand5.py`):
- **Profile:** Ri 360, floor 392.1, back 135.7, roof 20.42°, svep starting 101.15 ahead of the side tip (new input
  `profile.svep_ahead`; VA 0). The framreslit is the sidoskär; the sidoslit and its R21.6 end follow the shop parts.
- **Checks against the shop's flats:**
  - Svep developed 1200.3 (shop 1200).
  - Svep width 626.8 / 600.0 / 595.8 at the front, the roll start and the top (shop 626.8 / 600.1 / 595.8).
  - Roof 595.4 at its back end (shop 596).
- **Side tilt:** 1.78°. b from the svep floor (1.547°), c 0.0155 from the side drawing's ellipse axis (−29.9°); its
  cosine is the ellipse ratio 0.9995. The shop's roof flat is drawn at 1.511°: with it the svep top would be 12 mm
  narrower than the shop's svep flat, so the roof flat is taken as nominal.
- **Teeth:**
  - 4 × J200 at ±322.4, spacing 215.
  - Adapter (est. in part): CAT J200 two-strap, 180.7 long, bottom strap 108, top 80, strap width 40, for a 19–20 mm edge.
  - Tip reach 163 ahead of the cutter plate. The outer adapters reach 15 past the cutter plate ends.
  - The framreslit noses are notched 82 × 14 round the outer top straps.
  - Detail: `tand5_teeth_detail.png`.
- **Plates (drafted, UTKAST):** svep 10, sides 8, sidoslit 10, framreslit 18 (= side + sidoslit), cutter plate 20,
  roof 8 S355 on R10/V80 (the 80 flange is too short for V160), no wear ribs (none in the files).
- **Result:** all checks OK. 174.3 kg, ISO 7451 233 l struck / 289 l heaped. SRF's S40 700 mm / 240 l with J200 weighs
  185 kg. Sheet: `tand5_sammanstallning-1.png`.
- **Not modelled:** the 757-wide variant (one width input). The övre / nedre split is not wanted (Filip round 24).

## Rounds 20-21

- **Round 20:** S45 coupler (preset `TAND5T_S45`), t10 wear ribs (7 × 80), four teeth and the framreslit notch confirmed.
- **Round 21:** outer teeth stay centred on the sidoslit; the cutter plate grows at each end to fill the outer
  adapters. A short variant was tried and dropped in round 22.
- **Round 22:**
  - The long (HR) version kept.
  - Side front edge one sweeping R550 curve, framreslit band R320, sidoslit tongue R120 (after Filip's reference image).
  - J250 teeth on a t25 cutter plate.
  - All checks OK, 224.2 kg, 233 / 289 l. Comparison: `tand5_sidprofil.png`.
  - Open: the S45 ear overhangs the roof's back end by 63 mm.
- **Round 23:** back to S40 (the S45 bracket was too big and did not fit), J200 on a t20 cutter plate flush with the
  floor and the t10 ribs, on the reshaped profile. All checks OK, no warnings, 202.1 kg, 233 / 289 l. Preset
  `TAND5T_S40`.
- **Overnight 1:** roof stiffener (05) by the PL Det 5 rule: legs 90 / 161, 42° (UTKAST), a box under the roof front,
  between the sides' inner faces (607 → 594). `tand5_takforstarkning.png`. 211.5 kg, 225 l struck.
