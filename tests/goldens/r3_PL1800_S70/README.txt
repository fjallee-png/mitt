PL1800_S70 utan rör + S70 — Fusion 360 package (r3)
=================================================

Contents
  PL_bucket_builder/        Fusion script folder (PL_bucket_builder.py + manifest)
  PL1800_S70_parts.json          Part list: plates as flat outlines + placement, bent parts as STEP references
  PL1800_S70_*.step              Bent parts as solid bodies in assembly coordinates (01 Svep, 02 Tak, 03 Sida H/V, 05, 09)

Run
  1. Unzip anywhere, keeping all files in the same folder as PL1800_S70_parts.json.
  2. Fusion: Utilities > Add-Ins > Scripts and Add-Ins > Scripts tab > "+" > select the PL_bucket_builder folder.
  3. Select PL_bucket_builder and click Run, then pick PL1800_S70_parts.json.
  4. Read the final message: "Placement check: all 15 parts within 1.0 mm" means everything landed where the
     package says.

What you get
  * Plates (06 Sidoslit, 07 Skär, 08 S70 öra, 10 S70 stag): a sketch "Flat <name>" (the cut contour), an extrusion,
    and a Move feature that puts the body in place. The sketch sits hidden at the origin; show it to edit the
    outline and the part updates in place.
  * Bent parts: imported solid bodies with their bend radii (roof flange and Det. 5 Ri 16, half-moon Ri 25).
  * User Parameters "pkg_*": the design rules used to build this package (documentation only).

Frame: X width, Y towards the back, Z up; origin at the centre of the cutting edge's front-bottom edge. Units mm.
