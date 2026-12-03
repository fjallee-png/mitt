# Size sweep

Every family built across S classes, widths and profile variants with all checks (`python tools/sweep.py`). One row per case; "checks" lists only the ones not OK. Masses in kg, volumes ISO 7451 struck / heaped in litres.

| Case | Preset + overrides | Result | Checks not OK | Mass | Struck / heaped | Warnings | s |
|---|---|---|---|---|---|---|---|
| pl_1600_s60 | PL1600_S60  | built | – | 539.6 | 607.1 / 816.0 | – | 11 |
| pl_1600_s60_w1400 | PL1600_S60 (width=1400) | built | – | 476.0 | 519.1 / 694.3 | – | 10 |
| pl_1600_s60_w2000 | PL1600_S60 (width=2000) | built | – | 666.2 | 783.0 / 1059.3 | – | 11 |
| pl_1800_s70 | PL1800_S70  | built | – | 807.0 | 920.3 / 1235.9 | – | 11 |
| pl_1800_s70_w1600 | PL1800_S70 (width=1600) | built | – | 724.0 | 802.6 / 1073.5 | – | 11 |
| pl_1800_s70_w2200 | PL1800_S70 (width=2200) | built | bends FAIL | 972.2 | 1155.8 / 1560.7 | – | 11 |
| pl_1800_nokeps | PL1800_S70 (keps.enabled=False) | built | – | 770.6 | 920.3 / 1235.9 | – | 10 |
| pl_1600_section_svep | PL1600_S60 (sweep.forming=section) | built | bends FAIL | 539.6 | 607.1 / 816.0 | – | 10 |
| pl_1600_welded_side | PL1600_S60 (side.construction=welded_halfmoon) | built | – | 540.2 | 600.3 / 809.2 | – | 7 |
| pl_1600_plain_side | PL1600_S60 (side.construction=plain) | built | – | 557.9 | 608.7 / 817.6 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 6 |
| pl_1600_long_low | PL1600_S60 (profile.floor_len=695.09, profile.roof_h=120.0) | built | – | 573.7 | 599.0 / 881.1 | – | 10 |
| pl_s30 | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=4, thickness.takf=4, thickness.slit=10, thickness.skar=10, skar_w=150) | built | – | 47.1 | 77.1 / 104.5 | – | 7 |
| pl_s30_180 | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S30/180, profile.scale=0.55, width=1000, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=5, thickness.takf=5, thickness.slit=10, thickness.skar=12, skar_w=150) | built | – | 68.4 | 118.1 / 159.7 | – | 7 |
| pl_s40 | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=False, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 157.5 | 221.9 / 295.8 | Wear ribs t9: no shop width for that thickness; the t10 width 80 used (give wear_ribs.width). | 9 |
| pl_s40_keps | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=True, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 172.7 | 221.9 / 295.8 | Wear ribs t9: no shop width for that thickness; the t10 width 80 used (give wear_ribs.width). | 9 |
| pl_s40_240 | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S40/240, profile.scale=0.75, width=1300, keps.enabled=False) | built | – | 215.9 | 283.0 / 382.0 | Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear_ribs.width). | 9 |
| pl_s45 | PL1200_S45  | built | – | 218.4 | 289.2 / 386.7 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class.; Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear | 9 |
| pl_s45_keps | PL1200_S45 (keps.enabled=True) | built | – | 243.8 | 289.2 / 386.7 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class.; Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear | 9 |
| pl_s50 | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S50, profile.scale=0.85, width=1400, keps.enabled=False) | built | – | 269.3 | 384.9 / 514.5 | Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear_ribs.width). | 9 |
| pl_s60_grind | PL1600_S60 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S60, keps.enabled=False) | built | – | 507.1 | 607.1 / 816.0 | – | 10 |
| pl_s70_grind | PL1800_S70 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S70, keps.enabled=False) | built | – | 761.6 | 920.3 / 1235.9 | – | 9 |
| pl_s30_keps_refused | PL1200_S45 (coupler.type=S_GRIND, wear_ribs.enabled=None, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=True) | built | – | 78.5 | 79.0 / 110.1 | Keps is not offered below S40 (Filip round 14): built without it. | 7 |
| va900 | VA900_stor  | built | – | 714.6 | 935.0 / 1149.4 | – | 14 |
| va900_w700 | VA900_stor (width=700) | built | – | 611.6 | 703.5 / 835.4 | – | 14 |
| va900_w1100 | VA900_stor (width=1100) | built | – | 812.0 | 1153.9 / 1457.7 | – | 14 |
| va900_s60_grind | VA900_stor (coupler.type=S_GRIND, coupler.size=S60, coupler.ear_t=None) | built | – | 688.8 | 935.0 / 1149.4 | – | 14 |
| va900_noribs | VA900_stor (wear_ribs.enabled=False) | built | – | 588.4 | 935.0 / 1149.4 | – | 12 |
| va500 | VA500_S45  | built | – | 375.4 | 480.3 / 580.9 | – | 12 |
| va500_w400 | VA500_S45 (width=400) | built | – | 344.0 | 411.7 / 490.4 | – | 12 |
| va500_w700 | VA500_S45 (width=700) | built | – | 450.0 | 643.2 / 802.3 | – | 12 |
| va500_s40 | VA500_S45 (coupler.size=S40) | built | – | 366.0 | 480.3 / 580.9 | – | 12 |
| va500_s50 | VA500_S45 (coupler.size=S50) | built | – | 375.2 | 480.3 / 580.9 | – | 13 |
| va500_noleg | VA500_S45 (coupler.leg=False) | built | – | 374.4 | 480.3 / 580.9 | – | 13 |
| tand5 | TAND5T_S40  | built | – | 211.6 | 224.3 / 280.2 | – | 11 |
| tand5_w500 | TAND5T_S40 (width=520) | built | – | 184.8 | 176.4 / 214.1 | – | 10 |
| tand5_w757 | TAND5T_S40 (width=777) | built | – | 241.5 | 273.3 / 349.4 | – | 10 |
| tand5_w900 | TAND5T_S40 (width=920) | built | – | 274.0 | 327.2 / 426.1 | – | 10 |
| tand5_3teeth | TAND5T_S40 (teeth.count=3) | built | – | 209.4 | 224.3 / 280.2 | – | 10 |
| tand5_5teeth | TAND5T_S40 (teeth.count=5) | built | – | 213.8 | 224.3 / 280.2 | – | 10 |
| tand5_j250 | TAND5T_S40 (teeth.system=J250, thickness.skar=25) | built | – | 224.5 | 224.2 / 280.1 | Skär t25 is not svep t10 + wear rib t10: it is not flush with both the floor and the ribs | 10 |
| tand5_s45 | TAND5T_S40 (coupler.size=S45) | built | – | 220.8 | 224.3 / 280.2 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| tand5_s30 | TAND5T_S40 (coupler.size=S30) | built | – | 206.6 | 224.3 / 280.2 | – | 10 |
| tand5_noteeth | TAND5T_S40 (teeth.enabled=False) | built | – | 202.5 | 224.4 / 280.3 | – | 10 |
| tand5_nostiff | TAND5T_S40 (roof.stiffener.enabled=False) | built | – | 202.1 | 233.3 / 289.2 | – | 10 |
| tand5_noribs | TAND5T_S40 (wear_ribs.enabled=False) | built | – | 185.1 | 224.3 / 280.2 | – | 9 |
| tand2000 | TAND2000_S90  | built | – | 1647.1 | 2443.2 / 3114.1 | – | 11 |
| tand2000_s80 | TAND2000_S90 (coupler.size=S80) | built | – | 1587.1 | 2443.2 / 3114.1 | – | 10 |
| sall_s40 | SALL_S40  | built | – | 190.6 | 232.2 / 293.6 | – | 15 |
| sall_s40_w500 | SALL_S40 (width=500) | built | – | 148.1 | 154.4 / 186.5 | – | 14 |
| sall_s40_w1100 | SALL_S40 (width=1100) | built | – | 263.1 | 357.3 / 468.1 | – | 16 |
| sall_s40_d25p75 | SALL_S40 (screen.bar=round, screen.gap=None, screen.bar_d=25, screen.pitch=75) | built | – | 154.5 | 230.1 / 291.5 | – | 9 |
| sall_s45 | SALL_S40 (coupler.size=S45) | built | – | 199.8 | 232.2 / 293.6 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 14 |
| galler_s45 | GALLER_S45  | built | – | 291.8 | 391.1 / 515.3 | – | 17 |
| galler_s45_gap75 | GALLER_S45 (screen.gap=75) | built | – | 272.4 | 391.1 / 515.3 | – | 16 |
| galler_s45_w1600 | GALLER_S45 (width=1600) | built | – | 365.5 | 526.4 / 704.0 | – | 18 |
| galler_s45_nobanana | GALLER_S45 (screen.banana.enabled=False) | built | – | 287.4 | 391.2 / 515.4 | – | 14 |
| va500_bars | VA500_S45 (sweep.kind=bars, wear_ribs.enabled=False) | built | – | 356.6 | 480.3 / 580.9 | – | 38 |
| va500_bars_round | VA500_S45 (sweep.kind=bars, wear_ribs.enabled=False, screen.bar=round) | built | – | 315.6 | 477.6 / 578.1 | – | 15 |
| profil600 | PROFIL600_S30  | built | – | 144.5 | 229.7 / 298.9 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| profil183 | PROFIL600_S30 (width=183.4) | built | – | 94.6 | 108.9 / 132.8 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| profil_w1000_s40 | PROFIL600_S30 (width=1000, coupler.size=S40) | built | – | 241.3 | 345.8 / 459.9 | Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear_ribs.width).; Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| profil_s45 | PROFIL_S45  | built | – | 236.0 | 349.0 / 423.4 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| profil_s45_w200 | PROFIL_S45 (width=200) | built | – | 214.9 | 307.1 / 367.6 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| profil_s45_s40 | PROFIL_S45 (coupler.size=S40, profile.scale=0.8) | built | – | 173.6 | 226.4 / 278.2 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 7 |
| pl1200_lean15 | PL1200_S45 (lean_deg=15) | built | – | 236.4 | 328.2 / 438.2 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class.; Wear ribs t14: no shop width for that thickness; the t15 width 80 used (give wear | 9 |
| pl1600_teeth_ribs | PL1600_S60 (wear_ribs.enabled=True, teeth.enabled=True) | built | – | 570.4 | 606.6 / 815.5 | – | 11 |
| pl1800_teeth | PL1800_S70 (teeth.enabled=True) | built | – | 859.5 | 919.5 / 1235.1 | – | 12 |
| pl1200_double_bottom | PL1200_S45 (wear_ribs.enabled=True, wear_ribs.kind=plate) | built | bends WARN | 250.4 | 289.2 / 386.7 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| va900_double_bottom | VA900_stor (wear_ribs.kind=plate) | built | bends WARN | 813.0 | 935.0 / 1149.4 | – | 12 |
| pl1600_pin80 | PL1600_S60 (coupler.type=PIN_ON, coupler.ear_t=None) | built | – | 537.3 | 607.1 / 816.0 | The pin80 ear plate reaches 7 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 9 |
| va500_pin60 | VA500_S45 (coupler.type=PIN_ON) | built | – | 384.8 | 480.3 / 580.9 | – | 13 |
| tand5_pin50 | TAND5T_S40 (coupler.type=PIN_ON) | built | – | 218.2 | 224.3 / 280.2 | – | 10 |
| pl1600_sized_700 | PL1600_S60 (sizing.target_l=700) | built | – | 479.1 | 523.2 / 700.0 | – | 20 |
| va500_sized_struck_400 | VA500_S45 (sizing.target_l=400, sizing.basis=struck, sizing.vary=profile.floor_len) | built | – | 338.7 | 400.2 / 493.2 | – | 27 |

## Check notes on the cases not OK

- **pl_1800_s70_w2200 / bends:** 01 Svep: plate 2147 mm wide > rolls 2000 mm
- **pl_1600_section_svep / bends:** 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5
- **pl1200_double_bottom / bends:** 14 Slitplåt botten: t14 is outside the roll's rating plate (max 12 mm): check before rolling; bending moment 1.31 x the largest known roll job (shop practice Hardox 450 t10 x 1800 mm): check the rolls
- **va900_double_bottom / bends:** 14 Slitplåt botten: t20 is outside the roll's rating plate (max 12 mm): check before rolling; bending moment 2.16 x the largest known roll job (shop practice Hardox 450 t10 x 1800 mm): check the rolls
