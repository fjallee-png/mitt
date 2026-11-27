# Shop ear plates (HR › grindar), one per S class

| File | Source in HR › grindar |
|---|---|
| S30.dxf | s30 standerd.dxf |
| S40.dxf | S40 grind.dxf |
| S45.dxf | s45 grind.dxf |
| S50.dxf | s50 grind.dxf |
| S60.dxf | s60 grind pl1600 bockat tak PLASMA.dxf (the box-roof S60 ear; "s60 grind.dxf" is a tall 250 mm plate for other tools) |
| S70.dxf | s70 standardert.dxf |

`python -I tools/make_ear_library.py` turns them into `../S30.json` … `../S70.json`.

Frame used by the engine: u along the ear from the front pin towards the rear pin, v downward from the pin line. The front pin is the drawings' left hole: s70 standardert shares its coordinates with "s70 VA-planer stor bockat tak", whose hook leg sits by that hole.
