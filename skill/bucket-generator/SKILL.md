---
name: "bucket-generator"
description: "Builds Holmbergs buckets from typed-in parameters with BucketGen (repo fjallee-png/mitt). Produces Fusion 360 packages, STEP, cut-ready DXF flats, stycklista, quote basis, bend sheets, assembly/weld PDFs and an ISO 7451 capacity report, and adds new bucket families. Replaces bucket-dxf-to-fusion. Use for any bucket (skopa) build, resize, variant or new family."
---

# BucketGen: one engine for every bucket

Filip types the parameters into the Fusion add-in on his PC, or gives them here. In this cloud session you run the same engine. This skill covers:
- builds and variants,
- validation,
- adding families,
- fixing the engine.

Never hand-model a bucket outside the engine.

## Get the engine

1. **Repository:** `fjallee-png/mitt`. It is attached to this session, or add it with the repo tools. Otherwise use the newest `bucketgen_r*.zip` on Drive › Arbete/Skopor.
2. **Dependencies:** run `pip install -r requirements.txt`, or create a Python 3.12 venv first. The engine needs:
   - cadquery-ocp 8.0.1
   - numpy 2.5
   - scipy 1.18
   - shapely 2.2
   - ezdxf 1.4
   - matplotlib
   - PyYAML
3. **Sanity:** `python tools/run_tests.py` (the tests in parallel, about 3.5 minutes on 4 cores) or `python -m pytest
   tests -q` (in series, about 10 minutes) should pass all 114 tests. `python tools/check_keps.py` should print `KEPS_RULE_CHECK: OK`.

## Build or resize

```
python -m bucketgen presets
python -m bucketgen check --preset PL1800_S70 --set width=1900            # widths, mass, capacity in ~5 s
python -m bucketgen build --preset PL1800_S70 --set width=1900 --set tag=PL1900_S70 --out out/PL1900_S70_r1
python -m bucketgen size --preset PL1600_S60 --target 700                  # width for 700 l heaped (ISO 7451)
python -m bucketgen build --preset PL1600_S60 --set sizing.target_l=700    # size, then build
```

Customer variants that need no new code: a direct pin-on bucket (`coupler.type=PIN_ON`, `coupler.pin_d`, `coupler.pin_cc`,
`coupler.ear_inside`), conical / profile sides on a PL (`lean_deg` up to 50, `wall_ref: floor`; `sidoslit.kind: cutter` for straight separate cutters; presets PROFIL_S30, PROFIL_S45, PROFIL1700_S45), a sållskopa
(`sweep.kind=bars` on the VA engine; preset SALL_S40), teeth or wear ribs on a PL (`teeth.enabled`, `wear_ribs.enabled`), teeth at a given spacing (`teeth.spacing`), a
profilskopa's roof box and drain slots (`roof.box`, `roof.slots.*`),
a double bottom (`wear_ribs.kind=plate`). All are UTKAST until Filip confirms them: say so in the summary.

1. **Settle the inputs:**
   - Family and preset.
   - Width and its definition (`width_def`):
     - `cutting`: cutter length over the sidoslit outer planes at the cutter front
     - `clear_tips`: between the sidoslit inner faces at their bottom tips
     - `clear_lip`: between the side plates' inner faces at the lip
     - VA engine (VA, tand, kabel, galler, såll): `over_sidoskar_front` (over the sidoskär, or the sides, at the svep's
       front edge) or `clear_sidoslit_tips` (inner face to inner face at the sidoslits' front tips; the S60 tandskopor)
   - Anything else as `--set key=value`, using the keys in `bucketgen/params/<family>.yaml`.
   - **PL profile** (customer geometry): `profile.floor_len`, `profile.floor_deg`, `profile.radius`, `profile.roof_h`, `profile.roof_deg`, `front.segs.<i>.deg|len|r`, `sidoslit.*`, `halfmoon.*`, `roof.front_behind_slit`. Rules and meaning: `docs/families/pl.md` › Profile from inputs; the sketch is `docs/families/pl_profile_parameters.png`.

   If Filip gives another width notion, convert it and state the conversion.
2. **Read `<TAG>_<rev>_summary.json`:**
   - Status must be OK or WARN.
   - Read every warning.
   - Clash pairs must be only contact slivers within the preset's limit.
   - The mock line must read `MOCK_RESULT: 0 of N parts off`.
3. **Deliver:**
   - `<TAG>_<rev>.step`
   - `_flats.zip`: DXFs, stycklista and quote basis
   - `_fusion.zip`
   - `_bockunderlag.pdf`
   - `_sammanstallning.pdf`

   Add a short summary: mass, widths (say which is the width as ordered), capacity (ISO 7451 struck / 1:1 heaped, and the
   2:1 heap that SRF and the drafts quote: `heaped_2to1_l`), bend data, checks, open questions.
4. **Ask before deciding:** propose any geometry tweak and ask Filip before applying it. Templates are not guaranteed to fit.

## Families

- **PL (working):** `docs/families/pl.md` is the rule book. Read it before changing PL.
  - The profile is built from inputs (`families/pl/profile.py`). A preset made from an archive template gets its inputs from `python tools/fit_pl_profile.py <PRESET>`, which also reports how closely they rebuild it.
- **VA/smal (working, v1):** preset `VA900_stor`. Rule book and open points: `docs/families/va.md`.
  - After a change, run `python tools/compare_va.py`. It must end with `VA COMPARISON: OK (0 unexplained)`. It compares outlines and holes.
  - Template: `python -I tools/make_va_templates.py` rebuilds `families/va/data/VA900_stor.json` from `tests/goldens/va900_stor`.
- **Tandskopor (presets, UTKAST):** TAND5T_S40, TAND750_S40, TAND2000_S90 on the VA engine (`docs/families/tand.md`).
- **Såll/profil (presets, UTKAST):** SALL_S40 (VA engine, bars), PROFIL_S30 / PROFIL_S45 (PL engine, SRF's construction: straight cutters, round 45), PROFIL1700_S45 (reference). Open: the
  450 l flat-bar sållskopa and the shop's hourglass-svep profilskopa (questions in `docs/DECISIONS.md`).
- **The prototype page** (`tools/prototype_page.py`, `tools/prototype_core.js`): after an engine change run
  `python tools/prototype_page.py` and `node tools/prototype_check.js out/prototype` (the preview against engine builds).

  Reference files are in Drive › Arbete/Skopor/HR and HR delar.

## Add a family (the route PL took)

1. **Inventory the reference model** via the Drive connector:
   - GA: "sammanställning" or MALL. The cloud session cannot read DWG. If a file is only a DWG, ask Filip for a DXF: Save As DXF, or ODA File Converter for whole folders.
   - Part DXFs and PDFs; layers AM_VIS, TEXT_DMEKO, AM_5. The newest cut files are often in the Part Databas and Nest Plans Databas folders, not next to the MALL.
   - BOM rows: Det, name, quantity, thickness, material.
   - Run `python -I tools/dxf_inventory.py <files> --png grid.png [--entities]`. It prints texts, dimensions, holes and outlines, and draws the files.
   - Ellipses in a side view with an axis ratio of cos θ mean a plate tilted θ shown in its true shape (VA900: 0.9995 → 1.81°).
2. **Ask Filip:**
   - model and variant
   - thicknesses and grades
   - joint rules: who stands on whom, ledges, flush or proud
   - bend tooling
   - coupler and keps
   - which template parts are known not to fit
3. **Fit once and freeze.** Write a `tools/make_<family>_templates.py` that turns the archive data into `families/<family>/data/*.json`. Builds only evaluate rules on those numbers. Stretch, don't scale.
4. **Write the family code:**
   - `families/<family>/__init__.py` with `build(spec) -> Build`, `capacity(B)`, `quick(spec)` and `joints()`
   - `params/<family>.yaml`
   - one preset

   Use the fixed Det. numbers (see `docs/DECISIONS.md`).
5. **Validate:**
   - flats against the template DXFs (deviation report)
   - all checks
   - a regression case in `tools/regression.py` and `tests/`

   The add-in dialog picks the family up from the registry automatically.

## Conventions (fixed)

- **Part names:** Swedish, with fixed Det. numbers: 01 Svep … 10 Stag. New types get new numbers.
- **DXF:**
  - R2010, mm, one part per file, net shape (OmniWin applies kerf).
  - Layers CUT (closed LWPOLYLINE, holes as CIRCLE), BEND and TEXT.
  - Arcs as 3° polylines.
  - Quantity, thickness and material in the file name.
  - Mirrored pairs drawn once.
- **Stycklista:** CSV, `;`, UTF-8 with BOM.
- **STEP:** AP214 with names and colours. Frame: X width, Y back, Z up; origin at the cutter's front-bottom centre.
- **Fusion:** plates as sketch + extrude + Move feature; bent parts as STEP bodies; placement check at the end. Never place parts by moving occurrences.
- **Shop data:**
  - Holes are true size; no plasma oversize on the Messer.
  - Roofs are S355, not Hardox: Hardox roofs crack around the coupler ears.
  - Grades: skär and wear ribs always Hardox 500; every other wear part Hardox 450 (400 is being phased out); ears S355J2+N.
  - Rolled svep: roll notches 4 × 6 mm every 5° and a valsmall (`flats/verktyg/`).
  - Press: Amada Promecam, 242 t × 4420 mm. Punches R1/2/3/10/25; V-dies 10–160. The R10 punch and the V80 and V160 dies are marked 100 t/m: the bend check compares force per metre with that rating. The air-bending chart is in `library/tooling.json`.
  - Plate rolls: T28, E.T.-Maskiner. Rating plate in the library: D ≥ 400–1000 by thickness, 2 m wide, ≤ 12 mm for stainless. The practical limit is the Hardox 450 t10 × 1800 job.
  - Couplers: `library/couplers.json` holds Open-S Rev A for S45–S90 and the S-standard 2011 (Maskinleverantörerna, Drive › Extra documentation) for every class, S30/S40 from it; the `coupler` check compares ear spacing, pin c/c and holes with it. Any class S30–S70 builds with `coupler.type=S_GRIND`, `coupler.size=S45` etc.: the shop's ear plates from HR › grindar (`library/ears`, rebuilt by `tools/make_ear_library.py`). Pins are drawn at the Open-S nominal: S60 480.25, S70 600.25. The PL1600 S60 bracket (345 inside against 341.5) is flagged on purpose.
  - Preheat: SSAB Welding of Hardox Table 4a in `library/materials.json`. The weld list prints it per joint.
  - Wear ribs: 80 wide for t10–20, 100 for t30, with a 60 mm gap (spacer jig).
  - Verified pair: S355 R10/V160 → Ri 16 / K 0.33. Hardox R25: Ri = 25, K per DIN 6935 (provisional).
  - Die setups: large buckets (PL, VA) load V160 once and keep it for the whole bucket: roof, Det. 5, half-moon, keps, svep sections. Small buckets with thinner plate use R10/V80 (Ri 13.5, K 0.385).
  - Accepted bend conditions are per part and die (`accepted.short_ends: {part: die}`): an acceptance on V80 does not carry over to V160.
  - Svep: usually rolled; section bends on R10/V160.
  - Roll check: plate width ≤ 2000, Ri ≥ about 180, moment within the known job (Hardox 450 t10 over 1800 mm).
  - Keps and stag S355J2+N.
- **Weld sizes:** not mission critical; buckets are welded to shop practice.
  - The weld sheet prints guideline sizes ("riktvärde", rule in `export/welds.py`).
  - Use `welds.mode=strict` for buckets that need confirmed sizes (e.g. mine pits).
  - Any sizes Filip gives go into `library/welds.json` (`{"pl": {"<joint>": {"size": "a5", "sides": "2-sidig", "run": "kontinuerlig"}}}`) and then print as "bekräftad".
  - Plate limit 2000 × 4000 with a 10 mm margin. Ear grade S355J2+N.
  - Process routing and cutting time are Filip's, in OmniWin.

## Change the engine safely

- After any shared change, run `python tools/regression.py`. It must end with `REGRESSION: OK (0 unexplained)`. Intended differences go into its EXPLAINED list, with the reason. Then run `python tools/snapshot.py` (the builds without an r2/r3 golden: VA500, tandskopor, S30–S50). A difference Filip approved is stored with `--bless` and named in the commit message.
- Commit to the session's branch, push, and save a release zip to Drive › Arbete/Skopor (`bucketgen_r<N>.zip`).
- Record Filip's new decisions in `docs/DECISIONS.md` or the family rule book. Shop data goes in `bucketgen/library/`.
