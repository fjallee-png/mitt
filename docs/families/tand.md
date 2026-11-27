# Tandskopor (tooth buckets): inventory (2026-11-27)

Status: **inventory, waiting on the tooth system.** Figures measured from the HR DXFs (`tools/dxf_inventory`-style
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

## Open (asked 2026-11-27)

See `docs/DECISIONS.md`, round 19.
