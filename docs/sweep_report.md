# Size sweep

Every family built across S classes, widths and profile variants with all checks (`python tools/sweep.py`). One row per case; "checks" lists only the ones not OK. Masses in kg, volumes ISO 7451 struck / heaped in litres.

| Case | Preset + overrides | Result | Checks not OK | Mass | Struck / heaped | Warnings | s |
|---|---|---|---|---|---|---|---|
| pl_1600_s60 | PL1600_S60  | built | – | 463.0 | 607.1 / 816.0 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| pl_1600_s60_w1400 | PL1600_S60 (width=1400) | built | – | 412.7 | 519.1 / 694.3 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 9 |
| pl_1600_s60_w2000 | PL1600_S60 (width=2000) | built | – | 562.9 | 783.0 / 1059.3 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| pl_1800_s70 | PL1800_S70  | built | – | 671.0 | 897.5 / 1211.3 | The S70 ear plate reaches 9 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 11 |
| pl_1800_s70_w1600 | PL1800_S70 (width=1600) | built | – | 609.2 | 782.9 / 1052.4 | The S70 ear plate reaches 9 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 11 |
| pl_1800_s70_w2200 | PL1800_S70 (width=2200) | built | bends FAIL | 794.2 | 1126.7 / 1529.3 | The S70 ear plate reaches 9 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 11 |
| pl_1800_nokeps | PL1800_S70 (keps.enabled=False) | built | – | 634.6 | 897.5 / 1211.3 | The S70 ear plate reaches 9 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| pl_1600_section_svep | PL1600_S60 (sweep.forming=section) | built | bends FAIL | 463.0 | 607.1 / 816.0 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 10 |
| pl_1600_welded_side | PL1600_S60 (side.construction=welded_halfmoon) | built | – | 463.6 | 600.3 / 809.2 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 6 |
| pl_1600_plain_side | PL1600_S60 (side.construction=plain) | built | – | 470.2 | 608.7 / 817.6 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class.; Plain sides on a PL profile are a rule-based variant without a template: check th | 6 |
| pl_1600_long_low | PL1600_S60 (profile.floor_len=695.09, profile.roof_h=120.0) | built | – | 476.7 | 599.0 / 881.1 | The S60 ear plate reaches 52 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 9 |
| pl_s30 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=4, thickness.takf=4, thickness.slit=10, thickness.skar=10, skar_w=150) | built | – | 47.1 | 77.1 / 104.5 | – | 8 |
| pl_s30_180 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30/180, profile.scale=0.55, width=1000, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=5, thickness.takf=5, thickness.slit=10, thickness.skar=12, skar_w=150) | built | – | 68.4 | 118.1 / 159.7 | – | 8 |
| pl_s40 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=False, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 131.9 | 221.9 / 295.8 | – | 9 |
| pl_s40_keps | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=True, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 147.1 | 221.9 / 295.8 | – | 9 |
| pl_s40_240 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40/240, profile.scale=0.75, width=1300, keps.enabled=False) | built | – | 173.3 | 283.0 / 382.0 | – | 9 |
| pl_s45 | PL1200_S45  | built | – | 180.6 | 289.2 / 386.7 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 8 |
| pl_s45_keps | PL1200_S45 (keps.enabled=True) | built | – | 206.0 | 289.2 / 386.7 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 9 |
| pl_s50 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S50, profile.scale=0.85, width=1400, keps.enabled=False) | built | – | 214.9 | 384.9 / 514.5 | The S50 ear plate reaches 35 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 8 |
| pl_s60_grind | PL1600_S60 (coupler.type=S_GRIND, coupler.size=S60, keps.enabled=False) | built | – | 430.5 | 607.1 / 816.0 | The S60 ear plate reaches 32 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 9 |
| pl_s70_grind | PL1800_S70 (coupler.type=S_GRIND, coupler.size=S70, keps.enabled=False) | built | – | 625.6 | 897.5 / 1211.3 | The S70 ear plate reaches 15 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 8 |
| pl_s30_keps_refused | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=True) | built | – | 78.5 | 79.0 / 110.1 | Keps is not offered below S40 (Filip round 14): built without it. | 8 |
| va900 | VA900_stor  | built | – | 686.2 | 971.6 / 1186.0 | – | 15 |
| va900_w700 | VA900_stor (width=700) | built | – | 590.2 | 731.2 / 863.0 | – | 15 |
| va900_w1100 | VA900_stor (width=1100) | built | – | 777.0 | 1198.9 / 1502.6 | – | 15 |
| va900_s60_grind | VA900_stor (coupler.type=S_GRIND, coupler.size=S60, coupler.ear_t=None) | built | – | 660.4 | 971.6 / 1186.0 | – | 15 |
| va900_noribs | VA900_stor (wear_ribs.enabled=False) | built | – | 560.0 | 971.6 / 1186.0 | – | 12 |
| va500 | VA500_S45  | built | – | 350.4 | 509.0 / 609.5 | – | 13 |
| va500_w400 | VA500_S45 (width=400) | built | – | 321.6 | 437.5 / 516.1 | – | 13 |
| va500_w700 | VA500_S45 (width=700) | built | – | 418.8 | 678.7 / 837.8 | – | 13 |
| va500_s40 | VA500_S45 (coupler.size=S40) | built | – | 341.0 | 509.0 / 609.5 | – | 13 |
| va500_s50 | VA500_S45 (coupler.size=S50) | built | – | 350.2 | 509.0 / 609.5 | – | 13 |
| va500_noleg | VA500_S45 (coupler.leg=False) | built | – | 349.4 | 509.0 / 609.5 | – | 13 |
| tand5 | TAND5T_S40  | built | – | 211.6 | 224.3 / 280.2 | – | 10 |
| tand5_w500 | TAND5T_S40 (width=520) | built | – | 184.8 | 176.4 / 214.1 | – | 11 |
| tand5_w757 | TAND5T_S40 (width=777) | built | – | 241.5 | 273.3 / 349.4 | – | 10 |
| tand5_w900 | TAND5T_S40 (width=920) | built | – | 274.0 | 327.2 / 426.1 | – | 11 |
| tand5_3teeth | TAND5T_S40 (teeth.count=3) | built | – | 209.4 | 224.3 / 280.2 | – | 11 |
| tand5_5teeth | TAND5T_S40 (teeth.count=5) | built | – | 213.8 | 224.3 / 280.2 | – | 11 |
| tand5_j250 | TAND5T_S40 (teeth.system=J250, thickness.skar=25) | built | – | 224.5 | 224.2 / 280.1 | Skär t25 is not svep t10 + wear rib t10: it is not flush with both the floor and the ribs | 10 |
| tand5_s45 | TAND5T_S40 (coupler.size=S45) | built | – | 220.8 | 224.3 / 280.2 | The S45 ear plate reaches 64 mm past the roof's back end. Ear plates never go past the roof (Filip round 26): the bucket is too small for this coupler class. | 11 |
| tand5_s30 | TAND5T_S40 (coupler.size=S30) | built | – | 206.6 | 224.3 / 280.2 | – | 11 |
| tand5_noteeth | TAND5T_S40 (teeth.enabled=False) | built | – | 202.5 | 224.4 / 280.3 | – | 11 |
| tand5_nostiff | TAND5T_S40 (roof.stiffener.enabled=False) | built | – | 202.1 | 233.3 / 289.2 | – | 10 |
| tand5_noribs | TAND5T_S40 (wear_ribs.enabled=False) | built | – | 185.1 | 224.3 / 280.2 | – | 10 |
| tand2000 | TAND2000_S90  | built | – | 1585.7 | 2509.5 / 3180.4 | – | 11 |
| tand2000_s80 | TAND2000_S90 (coupler.size=S80) | built | – | 1525.7 | 2509.5 / 3180.4 | – | 10 |

## Check notes on the cases not OK

- **pl_1800_s70_w2200 / bends:** 01 Svep: plate 2147 mm wide > rolls 2000 mm
- **pl_1600_section_svep / bends:** 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5
