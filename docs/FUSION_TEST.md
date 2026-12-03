# Fusion test (work PC)

Package of 2026-12-03: folders and tags with å ä ö work (the first package's installer turned Ö into a division
sign). Unzip the new package over the old folder or into a new one and run the installer again.

About 30–45 minutes. Note anything that differs from **Expect** (a screenshot is enough) and send it back.

## 0. Install (once)

1. Unzip `bucketgen_fusion_test.zip` somewhere permanent, for example `C:\BucketGen\mitt`. Do not unzip into Downloads:
   the add-in links to this folder.
2. Close Fusion. In that folder, open PowerShell and run:

   ```
   powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
   ```

   **Expect:** 5 steps (`== 1/5 Python 3.12` … `== 5/5 engine check`). Step 5 lists the presets (PL1200_S45 …
   VA900_stor, 10 of them) and the script ends with *Done. In Fusion: …*. If Python 3.12 is missing, the script installs it with winget for your user (no admin). The first run
   downloads about 150 MB of packages.
3. Start Fusion. Go to **Utilities › Add-Ins › Scripts and Add-Ins › Add-Ins**, select **BucketGen**, click **Run** and tick
   **Run on Startup**.
   **Expect:** two commands under **Utilities › Add-ins**: *BucketGen: New bucket* and *BucketGen: Edit bucket*.

## 1. The reference bucket: PL1600_S60

1. Run **BucketGen: New bucket**. Family `pl`, preset `PL1600_S60`.
2. Tick **Check** on the Main tab.
   **Expect** (about 5 s): cutting width 1600, **mass ≈ 462.6 kg, ISO 7451 607 l struck / 816 l heaped**.
3. Press **Build**.
   **Expect** (about 30 s):
   - a new design with 15 bodies, named in Swedish (01 Svep … 10 S60 stag 4);
   - a final message that says *Placement check: all … parts within 1.0 mm*;
   - the output folder opens: STEP, `_flats.zip`, `_fusion.zip`, `_sammanstallning.pdf`, `_bockunderlag.pdf`,
     `_report.json`.
4. Look at the plates in the browser tree. **Expect:** each is a sketch + extrude + move, so you can edit the sketch.
   The bent parts (svep, roof, keps) are bodies.

## 2. A change: width and profile

1. **BucketGen: Edit bucket** on the design from step 1. The dialog should open with PL1600_S60's values.
2. Set Width to **1800** and press **Build**. **Expect: ≈ 512.6 kg, 695 / 938 l**. The ears stay 342 apart.
3. Edit again. On the Profile tab, set *1 Floor length* to **595.09** and *4 Roof height* to **93.2579** (your custom check
   from before). Set Width back to 1600 and press **Build**. **Expect: ≈ 460.1 kg, 543.7 / 780.8 l**.

## 3. The other families (one build each, new designs)

| Family / preset | Expect | Look at |
|---|---|---|
| `va` / `VA900_stor` | 686.2 kg, 972 / 1186 l, 23 bodies | bent box roof, cross wear ribs, S70 ears |
| `va` / `TAND5T_S40` | 211.6 kg, 224 / 280 l, 27 bodies | 4 J200 teeth, Det 5 under the roof front |
| `va` / `SALL_S40` (new, UTKAST) | 158.5 kg, 230 / 291 l, 19 bodies | 11 round bars in notches in the sides, no svep |
| `pl` / `PROFIL600_S30` (new, UTKAST) | 144.5 kg, 230 / 299 l, 10 bodies | sides leaning 27° |

## 4. New options (one build)

On `PL1600_S60`:
- Main › Construction: tick **11 Teeth** and **13 Wear ribs**.
- Main › Coupler: Coupler = **Direct pin-on**, pin diameter **80**; Advanced › Pin centres **500**; Ear inside width **400**.

**Expect:**
- the status is WARN only for "ear plate reaches 7 mm past the roof's back end";
- 7 J250 teeth, 7 ribs, ears with Ø80.5 holes at c/c 500.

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
