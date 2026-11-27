# Size sweep

Every family built across S classes, widths and profile variants with all checks (`python tools/sweep.py`). One row per case; "checks" lists only the ones not OK. Masses in kg, volumes ISO 7451 struck / heaped in litres.

| Case | Preset + overrides | Result | Checks not OK | Mass | Struck / heaped | Warnings | s |
|---|---|---|---|---|---|---|---|
| pl_1600_s60 | PL1600_S60  | built | – | 462.8 | 608.5 / 817.4 | – | 25 |
| pl_1600_s60_w1400 | PL1600_S60 (width=1400) | built | – | 413.0 | 520.3 / 695.5 | S60 stag positions kept where the V2 STEP has them (ear gussets +-182.5, outer +-467.5). At widths other than PL1600 Filip has not decided the rule: confirm. | 24 |
| pl_1600_s60_w2000 | PL1600_S60 (width=2000) | built | – | 560.2 | 784.7 / 1061.1 | S60 stag positions kept where the V2 STEP has them (ear gussets +-182.5, outer +-467.5). At widths other than PL1600 Filip has not decided the rule: confirm. | 24 |
| pl_1800_s70 | PL1800_S70  | built | – | 670.3 | 898.7 / 1212.6 | – | 27 |
| pl_1800_s70_w1600 | PL1800_S70 (width=1600) | built | – | 608.6 | 784.0 / 1053.4 | – | 27 |
| pl_1800_s70_w2200 | PL1800_S70 (width=2200) | built | bends FAIL | 793.4 | 1128.2 / 1530.8 | – | 27 |
| pl_1800_nokeps | PL1800_S70 (keps.enabled=False) | built | – | 633.9 | 898.7 / 1212.6 | – | 27 |
| pl_1600_section_svep | PL1600_S60 (sweep.forming=section) | built | bends FAIL | 462.8 | 608.5 / 817.4 | – | 24 |
| pl_1600_welded_side | PL1600_S60 (side.construction=welded_halfmoon) | built | – | 463.4 | 601.7 / 810.6 | – | 19 |
| pl_1600_plain_side | PL1600_S60 (side.construction=plain) | built | – | 470.0 | 610.0 / 819.0 | Plain sides on a PL profile are a rule-based variant without a template: check the sweep/side joint. | 18 |
| pl_1600_long_low | PL1600_S60 (profile.floor_len=695.09, profile.roof_h=120.0) | built | – | 476.8 | 600.3 / 882.4 | – | 27 |
| pl_s30 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=4, thickness.takf=4, thickness.slit=10, thickness.skar=10, skar_w=150) | built | – | 47.0 | 77.2 / 104.6 | – | 22 |
| pl_s30_180 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30/180, profile.scale=0.55, width=1000, keps.enabled=False, thickness.svep=4, thickness.sida=4, thickness.tak=5, thickness.takf=5, thickness.slit=10, thickness.skar=12, skar_w=150) | built | – | 68.4 | 118.3 / 159.9 | – | 23 |
| pl_s40 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=False, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 139.1 | 199.5 / 266.0 | – | 23 |
| pl_s40_keps | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=True, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 164.6 | 199.5 / 266.0 | – | 24 |
| pl_s40_240 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40/240, profile.scale=0.75, width=1300, keps.enabled=False) | built | – | 179.7 | 261.7 / 353.4 | – | 24 |
| pl_s45 | PL1200_S45  | built | – | 185.2 | 273.3 / 365.4 | – | 23 |
| pl_s45_keps | PL1200_S45 (keps.enabled=True) | built | – | 210.6 | 273.3 / 365.4 | – | 24 |
| pl_s50 | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S50, profile.scale=0.85, width=1400, keps.enabled=False) | built | – | 219.0 | 370.6 / 494.9 | – | 23 |
| pl_s60_grind | PL1600_S60 (coupler.type=S_GRIND, coupler.size=S60, keps.enabled=False) | built | – | 430.3 | 608.5 / 817.4 | – | 25 |
| pl_s70_grind | PL1800_S70 (coupler.type=S_GRIND, coupler.size=S70, keps.enabled=False) | built | – | 624.9 | 898.7 / 1212.6 | – | 22 |
| pl_s30_keps_refused | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S30, profile.scale=0.5, width=800, keps.enabled=True) | built | – | 78.4 | 79.2 / 110.3 | Keps is not offered below S40 (Filip round 14): built without it. | 21 |
| va900 | VA900_stor  | built | – | 686.2 | 971.6 / 1186.0 | – | 48 |
| va900_w700 | VA900_stor (width=700) | built | – | 590.2 | 731.2 / 863.0 | – | 48 |
| va900_w1100 | VA900_stor (width=1100) | built | – | 777.0 | 1198.9 / 1502.6 | – | 48 |
| va900_s60_grind | VA900_stor (coupler.type=S_GRIND, coupler.size=S60, coupler.ear_t=None) | built | – | 660.4 | 971.6 / 1186.0 | – | 50 |
| va900_noribs | VA900_stor (wear_ribs.enabled=False) | built | – | 560.0 | 971.6 / 1186.0 | – | 45 |
| va500 | VA500_S45  | built | – | 350.4 | 509.0 / 609.5 | – | 61 |
| va500_w400 | VA500_S45 (width=400) | built | – | 321.6 | 437.5 / 516.1 | – | 59 |
| va500_w700 | VA500_S45 (width=700) | built | – | 418.8 | 678.7 / 837.8 | – | 58 |
| va500_s40 | VA500_S45 (coupler.size=S40) | built | – | 341.0 | 509.0 / 609.5 | – | 60 |
| va500_s50 | VA500_S45 (coupler.size=S50) | built | – | 350.2 | 509.0 / 609.5 | – | 60 |
| va500_noleg | VA500_S45 (coupler.leg=False) | built | – | 349.4 | 509.0 / 609.5 | – | 59 |
| tand5 | TAND5T_S40  | built | – | 211.5 | 224.6 / 280.5 | – | 39 |
| tand5_w500 | TAND5T_S40 (width=520) | built | – | 184.7 | 176.6 / 214.3 | – | 40 |
| tand5_w757 | TAND5T_S40 (width=777) | built | – | 241.5 | 273.7 / 349.8 | – | 41 |
| tand5_w900 | TAND5T_S40 (width=920) | built | – | 273.9 | 327.6 / 426.6 | – | 40 |
| tand5_3teeth | TAND5T_S40 (teeth.count=3) | built | – | 209.3 | 224.6 / 280.5 | – | 42 |
| tand5_5teeth | TAND5T_S40 (teeth.count=5) | built | – | 213.7 | 224.6 / 280.5 | – | 42 |
| tand5_j250 | TAND5T_S40 (teeth.system=J250, thickness.skar=25) | built | – | 224.4 | 224.5 / 280.4 | Skär t25 is not svep t10 + wear rib t10: it is not flush with both the floor and the ribs | 41 |
| tand5_s45 | TAND5T_S40 (coupler.size=S45) | built | – | 220.7 | 224.6 / 280.5 | – | 42 |
| tand5_s30 | TAND5T_S40 (coupler.size=S30) | built | – | 206.5 | 224.6 / 280.5 | – | 42 |
| tand5_noteeth | TAND5T_S40 (teeth.enabled=False) | built | – | 202.4 | 224.7 / 280.6 | – | 40 |
| tand5_nostiff | TAND5T_S40 (roof.stiffener.enabled=False) | built | – | 202.1 | 233.3 / 289.2 | – | 36 |
| tand5_noribs | TAND5T_S40 (wear_ribs.enabled=False) | built | – | 185.0 | 224.6 / 280.5 | – | 39 |

## Check notes on the cases not OK

- **pl_1800_s70_w2200 / bends:** 01 Svep: plate 2147 mm wide > rolls 2000 mm
- **pl_1600_section_svep / bends:** 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5; 01 Svep: 112 t/m at Rm 1400 > tool rating 100 t/m (R10/V160 marking); Rp/t 1.00 < SSAB 3.5
