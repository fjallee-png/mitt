# Using a build

What a BucketGen build gives you, how to read its checks, and what the markings mean. Installing and running are in
the README (Fusion add-in on the work PC, `python -m bucketgen build` anywhere, including the Linux PC at home).

## The files of one build

A build of tag `TAG` and revision `r1` writes one folder:

| File | What it is | Used for |
|---|---|---|
| `TAG_r1_flats.zip` | One DXF per part, plus `TAG_r1_stycklista.csv` and `TAG_r1_underlag_offert.csv` | OmniWin / Intelli-MAX import, ordering, quoting |
| `flats/verktyg/` (inside the zip) | Shop aids that are not parts: the valsmall (roll check gauge) | Cut once, keep |
| `TAG_r1_sammanstallning.pdf` | Assembly sheet: four views, main dimensions, ISO 7451 volume, stycklista; page 2 the weld list (ISO 2553, riktvärden, SSAB preheat) | The shop floor |
| `TAG_r1_mattskiss.pdf` | Customer dimension sheet (UTKAST, A4): side and front views with depth, height, pin c/c, tip to the front pin, the overall and the ordered width; the width as ordered and how it is measured, the volume (ISO 7451 and 2:1), mass, coupler, teeth | The customer: the quote and their yes to the dimensions |
| `TAG_r1_bockunderlag.pdf` | One page per bent or rolled part: flat, bend lines, angle, Ri/K, tooling, position, force | The press brake and the rolls |
| `TAG_r1.step` | The assembly, one solid per part | Fusion, or any CAD |
| `TAG_r1_fusion.zip` | The Fusion package: parts placed, plates as sketches | The add-in builds it into a new design (BucketGen: New bucket), or regenerates the open one in place (Edit bucket) |
| `TAG_r1_report.json` | Everything: the spec, every check with its details, meta figures, warnings, notes | Claude, the review page, comparisons |
| `TAG_r1_quote.json` | Cut length, pierces, net and rectangle area and mass, per part and per material and thickness | Quotes (geometry only; cutting time comes from OmniWin) |

**DXF conventions** (every flat):
- Tested in OmniWin by Filip (2026-11-29): imports as wanted.
- R2010, millimetres, net shape. OmniWin applies the kerf; holes are true size (Filip round 4).
- Layers: `CUT` (closed polylines, holes as circles), `BEND` (bend and roll lines with their angle text), `TEXT` (the label under the part).
- File name: `TAG_Det_Benämning_t<thickness>_<material>_x<quantity>.dxf`. A mirrored pair is drawn once with quantity 2: cut one of them mirrored (the label says so).

## Reading the checks

Every build runs every check. A build is FAIL if any check fails, and WARN if any warns.

| Check | FAIL means | Typical notes that do not fail |
|---|---|---|
| Krock (clash) | Two parts overlap by more than the limit and the overlap is thicker than a contact sliver | Contact slivers of the polygon flats, listed with their volume |
| Plåtpassning (plate fit) | A part does not fit on a 2000 × 4000 plate with 10 mm margin | — |
| Hål (holes) | A pin hole is missing, doubled or at the wrong centre distance | — |
| Bockning / valsning (bends) | Over the press, the die length (3000), the tool rating, SSAB's R/t for Hardox, or the rolls | Accepted conditions (Filip's), bought pre-formed parts |
| Fäste (coupler) | Ears outside the S-standard (spacing, pin centres, plate) | — |
| Skärfiler (cut files) | A DXF that would import wrong: open or crossing contours, repeated points, holes outside the outline or touching, wrong units | Cut length and narrowest web per file |
| Fusion-paket | The package would not place correctly in Fusion (tested against a mock of Fusion's API) | — |
| Fogar (joints) | Two parts that the weld list joins are more than 2 mm apart somewhere none of them touch (round 44) | The worst gap per joint; designed clearances such as the keps slots round the ears (1-2 mm) |
| Plåt mot 3D (flat3d) | A flat is not its 3D part: area × t plus the bend allowance differs from the part's volume by more than 2 %, or a flat read off a face differs from that face (round 44) | The difference per flat |

The two failures you will see in the size sweep are real shop limits, not bugs:
- a PL1800 wider than about 2050 has a svep plate wider than the 2000 mm rolls;
- a section-bent Hardox t10 svep on R10 is below SSAB's minimum radius. Rolling is the method.

## Markings

- **UTKAST**: a draft the engine had to assume (a dimension, a plate, a rule) and Filip has not confirmed. Every UTKAST
  says what was assumed in the build notes and in `docs/DECISIONS.md`. Examples today: the S80/S90 ear plates (drafted from the
  S-standard), the S40 keps tooling (Ri 13 / K 0.41), adapter and tip dimensions.
- **Riktvärde** (weld sizes): guideline sizes from the draft rule (about 0.5 × the thinner plate). The buckets are welded
  to shop practice, not to a procedure (Filip round 3). `welds.mode: strict` marks them UTKAST instead, for a bucket that
  needs a procedure.
- **Accepted by Filip**: a condition outside a rule that Filip has accepted for a part on a die, for example the keps'
  short tapered ends on V160. It is listed, but the build stays OK.

## The customer level (round 54, UTKAST)

For a customer's idea before there are dimensions: `python -m bucketgen customer --type tand --machine 14 --volume 700`
answers with the preset it starts from, the class, what it changed and why (notes), and the mass, volumes and width;
`--build OUT` also makes every file, the customer sheet (måttskiss) included.

| Input | Meaning |
|---|---|
| `--type` | planering, profil, tand, kabel, galler, sall or smal |
| `--machine` / `--coupler` / `--pin` | The machine's weight (the class by the S-standard load table), or the class, or pin-on (pin Ø, c/c, ear inside) |
| `--width` or `--volume` | The width in the type's own definition, or litres (the width is solved); `--basis` heaped_2to1 (default, as the suppliers quote), heaped or struck |
| `--edge`, `--wear` | teeth or plain; standard, ribs or double (a wear plate under the svep) |
| `--slope` | A profilskopa's ditch side, degrees from the horizontal |

Between the shop's presets it grows the smaller preset's profile with the machine (the cube root of the weight, at most
x1.35); a planeringsskopa from S30 to S50 uses the shop's class variants of PL1200_S45. Everything it makes is UTKAST;
the full build's checks are the judge. The rules are in `docs/DECISIONS.md`, round 54.

## Volumes and widths as reported

- **Volumes.** Every build gives ISO 7451: *struck* (to the plane through the cutting edge and the roof's front edge) and
  *heaped* (plus a heap at 1:1, 45°). Beside them is the **2:1 heap** (26.6°), the basis SRF and the S60 drafts quote
  (CECE): struck plus half the 1:1 heap. Compare a supplier's heaped figure with the 2:1 one unless the supplier states
  ISO 7451. Size to volume solves on ISO (struck or 1:1 heaped). In the Check, the build message, `report.json`
  (`capacity`: `struck_l`, `heaped_l`, `heaped_2to1_l`) and the assembly sheet (filler 4).
- **Widths.** The width typed is measured as *Width definition* says. The assembly sheet starts Huvudmått with it, for
  example "Nominell bredd 1200 mm: fritt mellan sidoslitarnas spetsar", and lists the other widths below. The Check
  shows a PL's cutting width, clear between the tips and clear at the lip; on the VA engine (tandskopa, kabel, galler,
  såll) the width over the sidoskär (or the sides) at the front, clear between the sidoslit tips where there are
  sidoslits, and inside at the front. The build message says the width as ordered and how it is measured.

## Options beyond the presets (confirmed by Filip, round 38)

| You want | Set (dialog group) | What happens |
|---|---|---|
| A given volume | Sizing › Size to volume (litres), basis, solve for | The width (or a profile length) is solved for the ISO 7451 volume within 0.3 %, about 3 s a step; the build note says what was solved |
| A direct pin-on bucket | Coupler › Coupler = Direct pin-on, pin diameter, pin centres (Advanced), ear inside width | Ears drafted from the pin by the shop's S-plate proportions; no keps; the coupler check verifies spacing, c/c and ligament |
| Teeth on a PL | Construction › 11 Teeth | CAT J two-strap adapters on the skär, the outermost 5 mm inside the sides; a system whose lip takes the skär's thickness |
| Wear ribs or a double bottom | Construction › 13 Wear ribs; Under the svep = ribs or plate | On by default from class S40 (Filip round 31); untick to leave them off. The VA rule: t = skär − svep, the first 100 behind the skär, 60 apart; the plate is rolled with the svep and roll-checked |
| A profilskopa (conical sides) | Rules › Wall outward lean, Wall plan taper, Wall angles measured from = The floor (Advanced) | Sides lean out up to 50°; plates meeting them at an angle are cut square; narrow bottoms from 150. Measured from the floor with plan 0, the whole front edge cuts one ditch slope. Presets after SRF's drawings (round 45): PROFIL_S45 1600/300 (94° V) and PROFIL_S30 900/200 (71° V), with separate straight Hardox 500 cutters (Profile tab › 9 Sidoslit kind = Straight cutter) running past the side tops, the width between the cutters' inner faces at the skär (Width definition = Clear between the sidoslit tips), cutters t13 / t15 from the drawings with their tips level (round 49: the cut file is the square outer face, the note says how much to bevel off the inside), two roof slots (Profile tab › Roof slots) and a small roof box (6 Roof box scale) so the volume matches SRF's; PROFIL1700_S45 is the earlier 45° bucket, kept as reference |
| Teeth as drawn, or the width between the sidoslit tips (the S60 drafts) | Advanced › Rules › Tooth spacing (centred); Width › Width definition = Clear between the sidoslit tips (VA) | The teeth spaced as given and centred (272 / 263 on the S60 tandskopor); a spacing that puts the outer adapters past the outside is a warning. The width is measured inner face to inner face at the sidoslits' front tips (round 52); a kamprofil bottom has no sidoslit and refuses it |
| Wear ribs thinner than the flush rule | Plates › 13 Wear rib t | The skär then stands below the ribs: a warning, unless the preset records Filip's acceptance (the S60 drafts' t12 / t6 ribs, round 51: a note) |
| Tapered VA sides | Advanced › Rules › Side taper on the svep floor, along the roof | The plan taper of the S60 drafts (2° floor, 1° roof). With the roof taper level, a floor taper leans the sides in with height; where they would cross below the roof the build stops and says what to change |
| A gallerskopa / sållskopa | Construction › Bottom = Bars across; 16 Bar = Kamprofil; 16 Gap; 17 Banana plate (VA family) | No sidoskär: the Hardox 450 sides alone, their lower edge flush with the cutter's underside. Kamprofil 92, 50 × 27 (500 HBW, Borox's section) across instead of the svep, inside the sides, rounded top outwards so stones do not jam (16 Rounded top), through slots in the sides, the ends 10 out of them and welded round from outside; the sides get a band below the bars; a banana plate (17 Mittplåt) on the centre line from an inner width of 900. Presets SALL_S40 (730) and GALLER_S45 (1200, S45). The bars come as a cut list by length. 16 Bar = Round gives the old round bars in notches |

When inputs do not make a bucket, the build stops with a message saying which part and what to change (for example a
roof brought down onto the side's front round). When the engine adjusts something to make it fit, it says so as a warning
or a build note: a fixed roof lengthened to reach the front, a round reduced, a tooth system changed.

Paths, tags and names may contain å ä ö. The files the engine writes get plain-letter names (`PL_ÖREBRO` →
`PL_OREBRO_r1.step`); the text inside them keeps the letters.

## Reviewing a build on the phone

The review page (`python tools/review_page.py`, published as a private artifact) shows every preset as a 3D model:
- turn it with a finger, and switch between the Iso, Front, Side and Top views;
- tap a part, or a stycklista row, to show that part alone with its material, thickness and mass;
- press Section to cut the model at the centre plane and see the profile: the cut faces are filled per part;
- the badge in the model's lower right corner says how it is drawn: GPU (WebGL), or Software where the viewer has no WebGL
  (the reason is shown above the model). Where both work, tapping the badge switches between them;
- read the mass, ISO 7451 volume, width and coupler, every check with its notes, the warnings and the build notes.

It is rebuilt after each round. The link is in `docs/DECISIONS.md` (filler log).

## Trying a bucket on the phone: the prototype page

The prototype page (`python tools/prototype_page.py`, a private artifact; link in `docs/DECISIONS.md`, away work) is the
generator's dialog in a browser, for when the work PC is out of reach:
- pick the family and preset, change fields on the Main, Profile and Advanced tabs exactly as in the Fusion dialog;
- LIVE fields (width, floor length, roof height / back length, profile scale, thicknesses) redraw the model and the
  figures at once; ENGINE fields go into the job file and are applied by the engine build;
- the badge on the model says ENGINE BUILD (the preset as the engine built it) or PREVIEW (stretched by the rules);
  checks marked LIVE are recomputed for the change, PRESET ones are the preset's result until the engine re-runs them;
- Size to volume solves the width for a target struck or heaped volume;
- Build shows the files and the job file to copy; on the work PC, `python -m bucketgen build --params <job>.json` (or the
  add-in) makes the exact files. Over the 28 validation builds the preview is within 2 % of the
  engine on volume and 2.5 % on mass (filler 8, 2026-12-05: whole wear ribs counted by the engine's rule, narrow
  bottoms widened, a VA's Det 5 and sidoslit following their rules). One known exception, shown as a note on the page:
  a large floor or roof change on a PL (floor +200 and roof -100 reads 2.9 % light), because the engine redraws the
  sidoslit band and the sides along the new front edge. The engine build is the figure.

## The customer page (Skopkonfigurator, round 56, UTKAST)

A page of its own for a customer, a seller or a colleague (`python tools/prototype_page.py` writes `out/kund`, a
private artifact; link in `docs/DECISIONS.md`, round 56). The workshop page above links to it (*Kundsidan*).
1. **Välj grund:** the type, the machine weight (the coupler class follows the load table) or the class itself and, on a
   planeringsskopa, the keps. The model shows the baseline as the engine built it.
2. **Anpassa:** a scale per dimension: width, floor length, height over the svep, svep radius and size on a PL; width,
   floor length, height at the back and svep radius on a VA. The black mark on each scale is the baseline, the grey
   band the range the validation builds tried (outside it the value turns amber: allowed, the workshop checks it). The
   model and the three readouts (2:1 volume, mass, width) follow the scale as it moves; *Grunden* draws the baseline's
   outline over the model. *Sikta på en volym* solves the width for a 2:1 volume. The table lists every figure against
   the baseline.
3. **Förfrågan:** the request text (addressed to Filip Nordlund, with the maker's mark), *Öppna i e-post* (the mail
   program opens with it filled in) and, under *För verkstaden*, the
   build command: `python -m bucketgen build --preset ... --set ...` with the customer level's overrides and the changed
   scales, which makes the exact files on the work PC. Nothing is sent: copy the text into a mail.

The page loads the chosen bucket only (90-245 kB) and the coupler parts of the chosen class when it is picked
(25-85 kB), not every class at once as the workshop page does.

**For colleagues without the artifact:** the same build writes `out/kund/Holmbergs_Skopkonfigurator_<date>.html`, one
file of about 7 MB with everything in it (the buckets, the coupler parts every choice can reach, the font). Send it by mail or
put it on a shared drive; it opens with a double-click in Chrome, Edge or Firefox and works offline. It is a snapshot:
its footer gives the version (date and commit), so send a new file after a round that changes the buckets. On a phone
an attached HTML file often opens as a preview that runs no scripts: open it from the phone's files in Chrome, or use the
artifact link.

The page and the file carry a maker's mark, no copyright notice (Filip, round 59): "Holmbergs AB" beside the title, a
watermark in the 3D view, and "Utvecklad av Filip Nordlund för Holmbergs AB" in the footer and in every request text.
Requests are addressed to Filip Nordlund (filip@holmbergs.ax), Skärhallen/Södra Verkstaden, Holmbergs AB. The customer files hold only what the preview reads
(round 58): no engine recipe, bend or flat data, plate grades or internal notes.

## Skopguiden: the simple page to share (round 60)

`out/kund/Holmbergs_Skopguiden_<date>.html` (written by the same build) is the page for customers and colleagues who
are not used to such tools: four steps (machine weight, use, size, send), picture cards, large buttons. Send the file
(or the .zip for mail); it opens with a double-click and works offline. Every answer arrives as an e-mail to
filip@holmbergs.ax in one fixed layout: the customer, the bucket (with the build data under FÖR VERKSTADEN) and the
three feedback answers, one "key: value" a line, ready to paste into a spreadsheet. The Skopkonfigurator stays for
those who want every scale.

## Where the decisions are

`docs/DECISIONS.md` opens with the current rules (what holds today). Below them is every round of answers, oldest
first, with what was built. The open questions are at the end. The family pages (`docs/families/`) hold the rule
details and the measurements behind them.
