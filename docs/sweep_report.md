# Size sweep

Every family built across S classes, widths and profile variants with all checks (`python tools/sweep.py`). One row per case; "checks" lists only the ones not OK. Masses in kg, volumes ISO 7451 struck / heaped in litres.

| Case | Preset + overrides | Result | Checks not OK | Mass | Struck / heaped | Warnings | s |
|---|---|---|---|---|---|---|---|
| pl_s40_keps | PL1200_S45 (coupler.type=S_GRIND, coupler.size=S40, profile.scale=0.7, width=1200, keps.enabled=True, thickness.svep=6, thickness.sida=5, thickness.tak=6, thickness.takf=6, thickness.slit=12, thickness.skar=15, skar_w=150) | built | – | 147.1 | 222.3 / 296.2 | – | 21 |
