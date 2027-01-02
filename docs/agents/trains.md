# Train models and packages

Files: `train/`, `community/japan-shinkansen-*-trains/`. Doors and gates: `gates.md`.

- Titles the module expects per car `C01` to `C16`: `N700S_A_Cxx`, `N700S_A_Door_Cxx` (both also with `_H` and `_K`), `N700S_A_Leaf_Cxx_F` and `_B`, `N700S_A_Gate_Cxx_F` and `_B`, plus `N700S_A_Light_Near` and `N700S_A_Light_Far`.
- Our models were invisible when they came from the SDK project, and visible as a ready-made package in the Community folder. Cause unknown. Moving models therefore live in `community/`.
- Keep one mesh primitive per glTF file. Files with several primitives came out scrambled.
- New objects first fall to the ground. Set their position again about once a second.
- `emissiveFactor` is in cd/m2. A value of 1 is black, we use values around 1200 for lamps.
- Trains have one title per service: no ending for Nozomi, `_H` for Hikari, `_K` for Kodama. Module and `sim.cfg` must match.
- E5 and H5 (`community/japan-shinkansen-tohoku-trains`), titles per car `01` to `10`: `E5_Carnn`, `E5_Door_Carnn`, `E5_Room_Carnn`, `E5_Leaf1_Carnn`, `E5_Leaf2_Carnn` (not for cars 09 and 10), the same with `H5_`. For platforms on the right `E5_Door_Carnn_R` for cars 02 to 09. Cars 01 and 10 also exist with the ending `_Tail`; the module turns the last car round. If the package is missing, the Tohoku line stays empty and the rest runs on.
- Head light of E5 and H5 (node `Fernlicht`): it has to stand in front of the tip of the nose (z = 14 m). Placed at the lamps on the roof it lit the long nose.
