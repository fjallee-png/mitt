# The customer level's range (round 54)

Every type at a row of machine weights, the default size (`python -m bucketgen customer --type T --machine M`), built in full with every check by `tools/customer_range.py`. FAIL marks the edge of what the shop can make from these presets (plate stock, rolls, press); a grown profile is an interpolation, UTKAST.

| Type | Machine t | Class | From | Grown | Width | 2:1 l | kg | Build | Failed / warned checks |
|---|---|---|---|---|---|---|---|---|---|
| planering | 1 | S30 | PL1200_S45 |  | 800 | 91 | 47 | OK |  |
| planering | 1.5 | S30/180 | PL1200_S45 |  | 1000 | 139 | 68 | OK |  |
| planering | 3 | S40 | PL1200_S45 |  | 1200 | 260 | 131 | OK |  |
| planering | 5 | S40 | PL1200_S45 |  | 1200 | 259 | 158 | OK |  |
| planering | 6.5 | S40/240 | PL1200_S45 |  | 1300 | 332 | 216 | OK |  |
| planering | 9 | S45 | PL1200_S45 |  | 1200 | 338 | 218 | OK |  |
| planering | 14 | S60 | PL1600_S60 |  | 1600 | 712 | 540 | OK |  |
| planering | 20 | S70 | PL1800_S70 |  | 1800 | 1078 | 808 | OK |  |
| planering | 25 | S70 | PL1800_S70 |  | 1800 | 1078 | 808 | OK |  |
| planering | 35 | S80 | PL1800_S70 | x1.134 | 2041 | 1535 | 959 | OK |  |
| planering | 50 | S90 | PL1800_S70 | x1.277 | 2299 | 2149 | 1218 | FAIL | bends |
| planering | 65 | S90 | PL1800_S70 | x1.350 | 2430 | 2517 | 1328 | FAIL | plate_fit, bends |
| profil | 1 | S30 | PROFIL_S30 |  | 200 | 100 | 85 | OK |  |
| profil | 1.5 | S30/180 | PROFIL_S30 |  | 200 | 100 | 86 | OK |  |
| profil | 3 | S40 | PROFIL_S45 |  | 300 | 296 | 201 | OK |  |
| profil | 5 | S40 | PROFIL_S45 |  | 300 | 296 | 201 | OK |  |
| profil | 6.5 | S40/240 | PROFIL_S45 |  | 300 | 296 | 201 | OK |  |
| profil | 9 | S45 | PROFIL_S45 |  | 300 | 296 | 210 | OK |  |
| profil | 14 | S60 | PROFIL_S45 | x1.159 | 348 | 458 | 284 | OK |  |
| profil | 20 | S70 | PROFIL_S45 | x1.305 | 392 | 651 | 368 | OK |  |
| profil | 25 | S70 | PROFIL_S45 | x1.350 | 405 | 719 | 398 | OK |  |
| profil | 35 | S80 | PROFIL_S45 | x1.350 | 405 | 719 | 423 | OK |  |
| profil | 50 | S90 | PROFIL_S45 | x1.350 | 405 | 719 | 481 | OK |  |
| profil | 65 | S90 | PROFIL_S45 | x1.350 | 405 | 719 | 481 | OK |  |
| tand | 1 | S30 | TAND5T_S40 |  | 647 | 252 | 207 | OK |  |
| tand | 1.5 | S30/180 | TAND5T_S40 |  | 647 | 252 | 207 | OK |  |
| tand | 3 | S40 | TAND5T_S40 |  | 647 | 252 | 212 | OK |  |
| tand | 5 | S40 | TAND5T_S40 |  | 647 | 252 | 212 | OK |  |
| tand | 6.5 | S40/240 | TAND5T_S40 | x1.130 | 731 | 367 | 268 | OK |  |
| tand | 9 | S45 | TAND5T_S40 | x1.260 | 815 | 512 | 339 | OK |  |
| tand | 14 | S60 | TAND1200_S60 |  | 1200 | 751 | 529 | OK |  |
| tand | 20 | S70 | TAND1200_S60 | x1.113 | 1336 | 1037 | 675 | OK |  |
| tand | 25 | S70 | TAND1200_S60 | x1.199 | 1439 | 1298 | 760 | OK |  |
| tand | 35 | S80 | TAND1200_S60 | x1.341 | 1609 | 1819 | 960 | OK |  |
| tand | 50 | S90 | TAND2000_S90 |  | 1614 | 2779 | 1647 | OK |  |
| tand | 65 | S90 | TAND2000_S90 |  | 1614 | 2779 | 1647 | OK |  |
| kabel | 1 | S30 | KABEL450_S60 |  | 450 | 345 | 260 | OK |  |
| kabel | 1.5 | S30/180 | KABEL450_S60 |  | 450 | 345 | 261 | OK |  |
| kabel | 3 | S40 | KABEL450_S60 |  | 450 | 345 | 266 | OK |  |
| kabel | 5 | S40 | KABEL450_S60 |  | 450 | 345 | 266 | OK |  |
| kabel | 6.5 | S40/240 | KABEL450_S60 |  | 450 | 345 | 266 | OK |  |
| kabel | 9 | S45 | KABEL450_S60 |  | 450 | 345 | 275 | OK |  |
| kabel | 14 | S60 | KABEL450_S60 |  | 450 | 345 | 286 | OK |  |
| kabel | 20 | S70 | KABEL450_S60 | x1.113 | 570 | 556 | 390 | OK |  |
| kabel | 25 | S70 | KABEL450_S60 | x1.199 | 570 | 643 | 432 | OK |  |
| kabel | 35 | S80 | KABEL450_S60 | x1.341 | 720 | 1040 | 583 | OK |  |
| kabel | 50 | S90 | KABEL450_S60 | x1.350 | 900 | 1351 | 712 | OK |  |
| kabel | 65 | S90 | KABEL450_S60 | x1.350 | 900 | 1351 | 712 | OK |  |
| galler | 1 | S30 | GALLER_S45 |  | 1200 | 407 | 253 | OK |  |
| galler | 1.5 | S30/180 | GALLER_S45 |  | 1200 | 407 | 254 | OK |  |
| galler | 3 | S40 | GALLER_S45 |  | 1200 | 407 | 258 | OK |  |
| galler | 5 | S40 | GALLER_S45 |  | 1200 | 407 | 258 | OK |  |
| galler | 6.5 | S40/240 | GALLER_S45 |  | 1200 | 407 | 258 | OK |  |
| galler | 9 | S45 | GALLER_S45 |  | 1200 | 407 | 267 | OK |  |
| galler | 14 | S60 | GALLER_S45 | x1.159 | 1391 | 645 | 367 | OK |  |
| galler | 20 | S70 | GALLER_S45 | x1.305 | 1566 | 932 | 487 | OK |  |
| galler | 25 | S70 | GALLER_S45 | x1.350 | 1620 | 1039 | 510 | OK |  |
| galler | 35 | S80 | GALLER_S45 | x1.350 | 1620 | 1039 | 539 | OK |  |
| galler | 50 | S90 | GALLER_S45 | x1.350 | 1620 | 1039 | 595 | OK |  |
| galler | 65 | S90 | GALLER_S45 | x1.350 | 1620 | 1039 | 595 | OK |  |
| sall | 1 | S30 | SALL_S40 |  | 730 | 239 | 166 | OK |  |
| sall | 1.5 | S30/180 | SALL_S40 |  | 730 | 239 | 167 | OK |  |
| sall | 3 | S40 | SALL_S40 |  | 730 | 239 | 171 | OK |  |
| sall | 5 | S40 | SALL_S40 |  | 730 | 239 | 171 | OK |  |
| sall | 6.5 | S40/240 | SALL_S40 | x1.130 | 825 | 349 | 220 | OK |  |
| sall | 9 | S45 | SALL_S40 | x1.260 | 920 | 493 | 284 | OK |  |
| sall | 14 | S60 | SALL_S40 | x1.350 | 986 | 611 | 334 | OK |  |
| sall | 20 | S70 | SALL_S40 | x1.350 | 986 | 611 | 357 | OK |  |
| sall | 25 | S70 | SALL_S40 | x1.350 | 986 | 611 | 357 | OK |  |
| sall | 35 | S80 | SALL_S40 | x1.350 | 986 | 611 | 385 | OK |  |
| sall | 50 | S90 | SALL_S40 | x1.350 | 986 | 611 | 441 | OK |  |
| sall | 65 | S90 | SALL_S40 | x1.350 | 986 | 611 | 441 | OK |  |
| smal | 1 | S30 | VA500_S45 |  | 489 | 531 | 361 | OK |  |
| smal | 1.5 | S30/180 | VA500_S45 |  | 489 | 531 | 361 | OK |  |
| smal | 3 | S40 | VA500_S45 |  | 489 | 531 | 366 | OK |  |
| smal | 5 | S40 | VA500_S45 |  | 489 | 531 | 366 | OK |  |
| smal | 6.5 | S40/240 | VA500_S45 |  | 489 | 531 | 366 | OK |  |
| smal | 9 | S45 | VA500_S45 |  | 489 | 531 | 375 | OK |  |
| smal | 14 | S60 | VA500_S45 | x1.159 | 567 | 834 | 506 | OK |  |
| smal | 20 | S70 | VA900_stor |  | 906 | 1042 | 715 | OK |  |
| smal | 25 | S70 | VA900_stor |  | 906 | 1042 | 715 | OK |  |
| smal | 35 | S80 | VA900_stor | x1.134 | 1027 | 1265 | 802 | OK |  |
| smal | 50 | S90 | VA900_stor | x1.277 | 1156 | 1520 | 911 | OK |  |
| smal | 65 | S90 | VA900_stor | x1.350 | 1223 | 1657 | 956 | OK |  |

Total 84: OK 82, FAIL 2.
