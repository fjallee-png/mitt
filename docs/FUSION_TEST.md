# Fusion test (work PC)

Package of 2026-12-03: folders and tags with å ä ö work (the first package's installer turned Ö into a division
sign). Unzip the new package over the old folder or into a new one and run the installer again.

About 30–45 minutes. Note anything that differs from **Expect** (a screenshot is enough) and send it back.

Figures updated for round 31 (2026-12-03): PL wear ribs are on by default from S40 (PL1600_S60 now 539.6 kg with 7 ribs,
not the 462.6 kg of step 1 in round 29), Det 5 is on every VA, the sållskopa has kamprofil bars, and two presets are new
(GALLER_S45, PROFIL_S45). Take a fresh package for steps 2–6.

Package of round 53 (2026-12-04, filler 4): the Check and the build message also give the volume on the 2:1 heap that
SRF and the drafts quote, and on the VA engine (VA, tand, kabel, galler, såll) the Check shows that bucket's own widths:
the older package showed a VA's widths as 0.0 (only the text was wrong; the builds were right). Take it for step 3.

## 0. Install (once)

1. Unzip `bucketgen_fusion_test.zip` somewhere permanent, for example `C:\BucketGen\mitt`. Do not unzip into Downloads:
   the add-in links to this folder.
2. Close Fusion. In that folder, open PowerShell and run:

   ```
   powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
   ```

   **Expect:** 5 steps (`== 1/5 Python 3.12` … `== 5/5 engine check`). Step 5 lists the presets (PL1200_S45 …
   VA900_stor, 12 of them) and the script ends with *Done. In Fusion: …*. If Python 3.12 is missing, the script installs it with winget for your user (no admin). The first run
   downloads about 150 MB of packages.
3. Start Fusion. Go to **Utilities › Add-Ins › Scripts and Add-Ins › Add-Ins**, select **BucketGen**, click **Run** and tick
   **Run on Startup**.
   **Expect:** two commands under **Utilities › Add-ins**: *BucketGen: New bucket* and *BucketGen: Edit bucket*.
   The Add-Ins list holds **one** BucketGen, in `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\BucketGen` (remove any
   other BucketGen entry). Every build message ends with `Add-in: round 53 (2026-12-04), <folder>`: older text, or
   no such line, means older code is running.

## 1. The reference bucket: PL1600_S60

1. Run **BucketGen: New bucket**. Family `pl`, preset `PL1600_S60`.
2. Tick **Check** on the Main tab.
   **Expect** (about 5 s): cutting width 1600, **mass ≈ 539.6 kg, ISO 7451 607 l struck / 816 l heaped**, and 712 l on the 2:1 heap.
3. Press **Build**.
   **Expect** (about 30 s):
   - a new design with 22 bodies, named in Swedish (01 Svep … 10 S60 stag 4, 13 Slitlist 01 … 07);
   - a final message that says *Placement check: all … parts within 1.0 mm*;
   - the output folder opens: STEP, `_flats.zip`, `_fusion.zip`, `_sammanstallning.pdf`, `_mattskiss.pdf`, `_bockunderlag.pdf`,
     `_report.json`.
4. Look at the plates in the browser tree. **Expect:** each is a sketch + extrude + move, so you can edit the sketch.
   The bent parts (svep, roof, keps) are bodies.

## 2. A change: width and profile

1. **BucketGen: Edit bucket** on the design from step 1. The dialog should open with PL1600_S60's values.
   **Build** in this dialog regenerates *this* design (rounds 39-40). During the import a scratch tab opens and closes
   again by itself: Fusion will not import STEP files into the design a command is running in, so the bent parts
   (svep, tak, sidor, 05, keps, slitlister) are read there and copied in. A component you added yourself stays.
2. Set Width to **1800** and press **Build**. **Expect: ≈ 602.8 kg, 695 / 938 l**, the message "Regenerated in the open
   design: 22 old parts replaced by 22 …" and "Placement check: all 22 parts within 1.0 mm", no Notes. The ears stay
   342 apart. In the timeline the bent parts are now *Base Feature* items (the plates are sketch + extrude + move as
   before). If a part fails, the message says how many and lists them under Notes (send me that screenshot); if a bent
   part cannot be read at all, the message starts "Nothing was changed in the design" and the design is as it was.
3. Edit again. On the Profile tab, set *1 Floor length* to **595.09** and *4 Roof height* to **93.2579** (your custom check
   from before). Set Width back to 1600 and press **Build**. **Expect: ≈ 551.6 kg, 543.7 / 780.8 l**, "22 old parts replaced by 23" (one rib more on the longer floor). At the roof front the
   sidoslit's top stands about 35 ahead of the roof, no gap down to Det 5 (fixed in round 39; a build note says it moved).

## 3. The other families (one build each, new designs)

In **New bucket**, pick the family first: the Preset list then shows that family's presets and the tabs its fields
(round 43; before, changing Family changed nothing but the box). In **Edit bucket** the Family box is greyed out.

| Family / preset | Expect | Look at |
|---|---|---|
| `va` / `VA900_stor` | 714.6 kg, 935 / 1149 l, 24 bodies | bent box roof with Det 5 under it (round 31; the closed box is not volume: 37 l less), cross wear ribs, S70 ears |
| `va` / `TAND5T_S40` | 211.6 kg, 224 / 280 l, 27 bodies | 4 J200 teeth, Det 5 under the roof front |
| `va` / `SALL_S40` (UTKAST) | 171.2 kg, 207 / 271 l, 17 bodies | 10 kamprofil bars 50 × 27 through slots in the sides, rounded top outwards, no svep or sidoskär |
| `va` / `GALLER_S45` (new, UTKAST) | 266.9 kg, 344 / 470 l, 18 bodies | no sidoskär, sides flush with the cutter and the roof, the S45 ears trimmed to symmetrical and 13 ahead of the roof front, bar ends 10 out of the sides, 11 kamprofil bars, 17 Mittplåt (banana plate) on the centre line, the bars through it |
| `pl` / `PROFIL_S30` (new, UTKAST) | 85.6 kg, 89 / 111 l, 10 bodies | SRF's S30/180 900/200 (rounds 45-46): a 71° V, 200 between the cutters' inner faces at the skär, straight t15 Hardox 500 cutters standing on the skär 50 behind its tip, 1119 over their outer top corners 639 above the ground |
| `pl` / `PROFIL_S45` (new, UTKAST) | 210.3 kg, 262 / 329 l, 15 bodies | SRF's 1600/300 (rounds 45-46): a 94° V, 300 between the cutters' inner faces, t12 cutters as on the S30, 1870 over their outer top corners 735 high, standing 100 clear above the roof, whose front is where SRF's tube is (round 47), a small roof box so it holds what SRF's drawing does (round 48), t13 cutters with level tips (they come in as bodies, not extrusions) and two roof slots as SRF (round 49), the bent roof and Det 5 reaching the sides, 5 ribs |
| `va` / `TAND1200_S60` (new, UTKAST) | 529.1 kg, 658 / 844 l, 29 bodies | the 1200 S60 draft (rounds 50-51): 1200 clear between the sidoslit tips, 5 J300 teeth at 272, the front band (Sidoskär t16) on the drawn curve, 2° plan taper, our box roof whose front is at the drawn tube, S60 ear plates with the leg, 7 ribs t12 with the t30 skär 10 below them |
| `va` / `TAND900_S60` (new, UTKAST) | 430.1 kg, 485 / 606 l, 27 bodies | the 900 draft: the 1200's side view, 900 clear between the sidoslit tips, 4 teeth at 263 |
| `va` / `KABEL450_S60` (new, UTKAST) | 285.9 kg, 324 / 365 l, 20 bodies | the 450 cable bucket draft: straight sides, 450 over the band (410 inside), no teeth, 8 ribs t6 with the t25 skär 11 below them |

## 4. New options (one build)

On `PL1600_S60`:
- Main › Construction: tick **11 Teeth** (**13 Wear ribs** is already ticked: on by default from S40).
- Main › Coupler: Coupler = **Direct pin-on**, pin diameter **80**; Advanced › Pin centres **500**; Ear inside width **400**.

**Expect:**
- one warning: "No tooth system for PIN … J250 used (the largest that takes the t25 skär); choose one per order" (a
  pin-on has no S class to pick the teeth by);
- a build note says the ear plates were trimmed to a symmetrical standard ear and the coupler moved 17 mm ahead of
  the front, just enough to end 10 inside the roof's back end (round 35); no warning about the ears;
- 7 J250 teeth (the J350 lip is 35-45 mm, the skär t25), 7 ribs, ears with Ø80.5 holes at c/c 500 and 400 inside;
  ≈ 568.1 kg.

## 5. Two refusals (they must not crash)

1. `PL1800_S70`, Profile tab, *3 Svep inside radius* = **399**: press **Check**.
   **Expect:** the Check box shows *Not valid:* and a message that the roof is down on the side's front-edge round,
   naming `profile.roof_h`. Fusion stays responsive.
2. Same, with *4 Roof height* = **300** as well: press **Build**. **Expect:** a normal build.

## 6. Size to volume

`PL1600_S60`, Main › Sizing: *Size to volume* **700**, basis Heaped, solve for Width: **Build**. **Expect:** about
15 s longer; the design's width ≈ 1409, and the build notes in `_report.json` say *Sized to volume: width = 1409.36
gives 700.0 l heaped*.

## Send back

- Which steps passed. For any that did not: the message or a screenshot, and the step number.
- Fusion's version (Help › About).
- If the installer stops: its last lines in PowerShell.
- If the add-in does not appear or a build hangs: the last lines in Fusion's **Text Commands** window (File › View ›
  Show Text Commands), and `fusion_addin\BucketGen\settings.json` from the unzipped folder.
