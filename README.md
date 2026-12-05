# BucketGen

One engine for all of Holmbergs' buckets. You type the bucket's parameters into a dialog in Fusion 360. The engine builds it and the bucket lands in a new design. Every build also writes cut-ready flats and workshop documents to a folder.

| Output | Details |
|---|---|
| Assembly STEP | AP214, named and coloured parts. Frame: X width, Y back, Z up; origin at the cutter's front-bottom centre |
| Cut-ready DXF flats | R2010, mm, net shape (OmniWin applies kerf). Layers CUT / BEND / TEXT, one part per file, mirrored pairs drawn once |
| Stycklista | CSV, `;`, UTF-8 with BOM |
| Quote basis | Cut length, pierces, net and rectangular area per part and per thickness. Cutting time comes from OmniWin plan reports |
| Bend sheets PDF | Bend positions, angle, Ri/K, punch/die, estimated force, rolling-direction notes |
| Assembly/weld drawing PDF | Hidden-line views, Det. balloons, main dimensions, ISO 7451 capacity, stycklista, weld schedule with guideline sizes (strict mode for mine-pit buckets) |
| Fusion package | Plates as editable flat sketches + extrude + Move feature, bent parts as STEP bodies, placement check |
| Report and summary JSON | Mass, CoG, capacity, every check |

## Status (2026-12-05)

| Family | State |
|---|---|
| PL planer-/dikesskopor (utan rör) | **Working.** Profile from inputs: floor length and angle, svep radius, roof height and angle, side front edge, sidoslit, half-moon (Profile tab). Presets PL1600_S60 and PL1800_S70 are input sets that rebuild their archive templates within 0.5 mm. Couplers S30–S70 from the shop's ear plates, S80/S90 drafted from the S-standard (`S_GRIND`), direct pin-on ears drafted from the machine's pin (`PIN_ON`, UTKAST), `profile.scale` for the shop's % variants. Any width from 150 (narrow only with leaning sides), bent/welded/plain sides, conical sides (`lean_deg` to 30°; the sidoslit cut square), rolled (default) or section-bent svep with roll notches and a valsmall, keps with its own flat (S60/S70), optional teeth, wear ribs or a double bottom (UTKAST on a PL). Plates per class fitted to Svenska Redskapsfabriken's published weights for S30–S50 (`library/plates_by_class.json`, confirmed round 25; draft preset PL1200_S45). **Profilskopa:** PROFIL_S30 and PROFIL_S45 after SRF's drawings (UTKAST: separate straight Hardox 500 cutters, 71° / 94° V), PROFIL1700_S45 as reference |
| VA- och smalskopor | **Working (v2).** Presets VA900_stor (S70, bent box roof on R10/V160, cross wear ribs by the shop rule) and VA500_S45 (UTKAST: the 2018 VA500 vinklad drawing, ~15° sides, plain S45 ears). Any width and side taper; profile, side front edge, sidoskär and sidoslit from inputs (`families/va/profile.py`; VA900 stor rebuilds within 1 mm). Side, sidoslit and ear flats match the VA900 shop files within 0.05 mm, holes included (`tools/compare_va.py`). Double bottom (`wear_ribs.kind: plate`), pin-on ears |
| Tandskopor | **Presets (UTKAST): TAND5T_S40, TAND750_S40, TAND2000_S90, TAND1200_S60, TAND900_S60; kabelskopa KABEL450_S60 (round 50, from S60 drafts).** TAND5T_S40 on the VA engine from HR 'tandskopa 5tonni' (svep flat reproduced to 0.2 mm), CAT J200 two-strap teeth on a Hardox 500 cutter plate, outermost centred on the sidoslit, or at a given spacing (`teeth.spacing`, round 50); the S60 tandskopor's width clear between the sidoslit tips (`width_def: clear_sidoslit_tips`, round 51) (`docs/families/tand.md`) |
| Såll- och gallerskopor | **Presets (UTKAST): SALL_S40 and GALLER_S45** (`sweep.kind: bars`): kamprofil bars 50 × 27 (500 HBW) through slots in the sides, welded round from outside (rounds 31-34), no sidoskär (round 35); the gallerskopa with a banana plate on the centre line. Round bars in R notches in the sides, the shop's old S40 VA-model, as `screen.bar: round` (Ø, pitch); bars as a cut list |
| Size to volume | `sizing.target_l` (dialog: Sizing) or `python -m bucketgen size`: one parameter solved for a struck or heaped ISO 7451 volume, or the 2:1 heap the suppliers quote |
| Customer level | `python -m bucketgen customer --type tand --machine 14 --volume 700` (a web page later: `docs/WEB.md`): a customer's brief to a bucket by the load table, the presets and the class rules (UTKAST, round 54; `bucketgen/customer.py`) |
| Prototype page | The generator in a browser (private artifact; `tools/prototype_page.py`): the registry's dialog, every preset's engine build, live preview of width, profile lengths, scale, thickness and coupler class within about 2 % of the engine, checks, size to volume, the add-in's job file |

**Hole positions (fixed 2026-11-27):** DXF and Fusion-sketch hole centres used to be the mean of the hole's sample points, which counts the closing point twice. Each hole sat r/121 off its true centre: 0.25 mm on Ø60.5, 0.29 mm on Ø70.3. r2/r3 have the same offset. Pin c/c and the STEP were not affected. Re-export any flat with holes from an earlier build.

Regression against Filip's toolkit r2/r3 (`python tools/regression.py`) passes with **0 unexplained differences**:

- **PL1600 @1600 vs r2:** every flat is identical (Hausdorff distance 0.000 mm) and every body is within 0.006 mm. The mass is 462.7 kg, the same as r2.
- **PL1800 S70 @1800 clear vs r3:** every body is within 0.007 mm, with a symmetric difference of 0.0 mm³ for the bent parts and the keps.

## Install (Windows, Fusion 360)

1. Get this folder onto the PC: clone `fjallee-png/mitt`, or unzip a release from Drive › Arbete/Skopor.
2. Run the installer:

   ```
   powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
   ```

   Optionally add `-OutRoot "G:\My Drive\Arbete\Skopor\builds"`.

   The installer does the following:
   - finds or installs Python 3.12
   - creates the engine's own environment in `%LOCALAPPDATA%\BucketGen\venv`. Fusion's Python is never touched.
   - links the add-in into Fusion's AddIns folder: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\BucketGen` becomes a
     junction to this folder's `fusion_addin\BucketGen` (a plain copy only where a junction cannot be made)
   - writes `settings.json` into `fusion_addin\BucketGen` (through the junction it is the same file)

   Fusion should list **one** BucketGen add-in: the one in `API\AddIns\BucketGen`. Remove any other BucketGen entry
   (one added by hand with **+**, or a folder directly under `API`). With two, both start and the last one started owns
   the commands; the add-in now says so in a message. To update: unzip the new version, run the installer from it,
   restart Fusion. Every build message ends with `Add-in: <version>, <folder>`, the code that actually ran.
3. In Fusion, open **Utilities › Add-Ins › Scripts and Add-Ins › Add-Ins**, select **BucketGen**, click Run and tick "Run on Startup".
4. Open **Utilities › Add-ins › BucketGen: New bucket**:
   1. Pick a preset and change the fields.
   2. Press **Check** for widths, mass and capacity (about 5 s).
   3. Press **Build** (about 30 s).

   **BucketGen: Edit bucket** reopens the parameters stored in a BucketGen design so you can change them; its Build regenerates that design in place
   (BucketGen's parts replaced, components you added kept).

What a build gives you, how to read its checks and what UTKAST / riktvärde mean: `docs/OPERATOR.md`.

## Command line (and the Claude skill)

```
python -m bucketgen presets
python -m bucketgen check --preset PL1800_S70 --set width=1900
python -m bucketgen build --preset PL1800_S70 --set width=1900 --set tag=PL1900_S70 --out out/PL1900_S70_r1
python -m bucketgen build --params job.json --out DIR      # job.json as written by the add-in
python -m bucketgen schema                                 # parameter definitions + presets (drives the dialog)
python -m bucketgen size --preset PL1600_S60 --target 700  # solve the width for 700 l heaped (ISO 7451)
python -m bucketgen size --preset VA500_S45 --target 400 --basis struck --vary profile.floor_len
python -m bucketgen build --preset PL1600_S60 --set sizing.target_l=700 --set tag=PL_700   # size, then build
```

**Size to volume:** `sizing.target_l` (dialog: Sizing group on the main tab) solves one parameter, the width by
default or any profile length or `profile.scale`, so that the built bucket holds the target struck or heaped volume.
That is the volume the assembly sheet prints, within 0.3 %. Each step is one quick build of about 3 s, and 3–4 steps
usually suffice. A target the parameter's range cannot reach stops at the bound with a warning.

`--set` takes the dotted keys from `bucketgen/params/<family>.yaml`, for example `coupler.ear_inside=452`, `thickness.svep=12` or `side.construction=welded_halfmoon`.

## How it works

- **Parameter registry** (`bucketgen/params/<family>.yaml`): every input with its unit, range, choices, Main/Advanced tab and help text. The engine validates against it and the Fusion dialog is generated from it, so new parameters need no add-in change.
- **Presets** (`bucketgen/presets/<family>/*.yaml`): validated value sets, one reference per family.
- **Template assets** (`bucketgen/families/<family>/data/*.json`):
  - The values once fitted to the archive drawings: profile, Det. 3 points and front edge, sidoslit contour, facet plane, wall fit.
  - These are extracted once (`tools/make_pl_templates.py`), so a build only evaluates rules on numbers.
  - Template curves are stretched at their datums, never scaled.
- **Families** (`bucketgen/families/<family>/`):
  - geometry: OpenCascade solids
  - flats, developed with the shop's Ri/K pairs
  - capacity
  - weld joints
- **Libraries** (`bucketgen/library/`):
  - press brake and tooling: 242 t × 4420 mm; R1/2/3/10/25 punches; V10–V160 dies; verified Ri/K pairs
  - plate rolls: 16 mm 1.4404 over 2 m; top roll about Ø300
  - materials
  - plate limit: 2000 × 4000 with a 10 mm margin
  - weld joint table, which Filip supplies
- **Checks on every build:**
  - clash on all part pairs
  - plate fit
  - holes are single circles at the right centre distance
  - bends: SSAB R/t, die flange, press force and length (3000 mm of die at most); rolled parts against the rolls; bought pre-formed parts listed
  - cut files: every DXF read back as the CAM imports it (closed contours, no repeated points, loops and holes inside the outline and apart, mm units, nothing but polylines and circles on CUT); cut length and narrowest web per file
  - Fusion API mock with the placement check
  - capacity

## Layout

```
bucketgen/            engine: registry, pipeline, geom/, families/, export/, checks/, library/, params/, presets/
fusion_addin/         Fusion 360 add-in (dialog from the registry, engine runner, importer)
install/              Windows installer
tests/                pytest (engine, add-in end to end), goldens (r2 builds, r3 package)
tools/                template extraction, keps check, regression, part comparison
docs/                 decisions, family rule books
skill/                the Claude skill (bucket-generator) that replaces bucket-dxf-to-fusion
```

## Tests

```
python tools/sweep.py            # 80 builds across families, classes and widths -> docs/sweep_report.md
python tools/review_page.py      # every preset as a 3D review page -> out/review_page (published as a private artifact)
python tools/run_tests.py        # the tests in parallel, one process per file: about 3.5 min on 4 cores
python -m pytest tests -q        # the same 114 tests in series (about 10 min): keps rule vs V2, keps flat and radius, keps on plain ears, registry, bends, rolls, tool ratings, short ends per die, hole centres, PL profile inputs vs templates, custom profile, S-class ears, profile scale, capacity, welds, r2/r3, VA vs the shop files, VA profile inputs vs the stor template, VA500, tandskopa 5 t with teeth, add-in
python tools/check_keps.py       # KEPS_RULE_CHECK: OK
python tools/regression.py       # REGRESSION: OK (0 unexplained)
python tools/snapshot.py         # SNAPSHOT: 20 cases, 0 not matching (VA500, tandskopor, S30-S50, the newer presets)
```

## Adding a family

The VA, tand and såll work follows this route:

1. Inventory the reference model's GA and part DXFs. Fit the joint rules once, and write the template asset.
2. Write `families/<family>/` (geometry, flats, capacity, joints), `params/<family>.yaml` and one preset.
3. Compare the reference preset's flats with the template DXFs (deviation report). Explain every deviation and ask Filip before applying a geometry tweak.
4. Add the regression case. The dialog picks the new family up from the registry with no add-in change.

See `docs/DECISIONS.md` and `docs/families/pl.md`. Reference drawings of market buckets (Drive › Extra documentation): `docs/REFERENCES.md`.
