# WASM module and camera targets

Files: `drive/engine.cpp` (trains, doors, gates), `fahrplan.h` (timetable, movement), `stations.h` (announcements), `efb.h` (data for the app), `ton_wasm.h` (sound objects), `kamera_wasm.h` (camera targets), `fototool.h` (photo tool). `*test.cpp`, `mock.cpp`: native tests.

- Tracks 0 and 1 of the route file are Tokaido and Sanyo, 2 and 3 Tohoku (to Omiya, to Tokyo). Lamps only know tracks 0 and 1 (`mainTracks()` in `drive/fahrplan.h`). The photo tool (`tools/fototool`, C#) knows all four; `TOOLTYPE` in `drive/fototool.h` and `CODES` in `fototool.cs` belong together. Test: `modul/fototool_test.mjs`, with a folder as second argument it runs against the real tool.
- A standalone module goes into `modules/` and is listed in `layout.json`. It starts with the simulator.
- Compile with `-mcpu=mvp`. Modules with sign extension instructions were not loaded.
- An unknown import also stops the module from loading. `drive/mkwasm.sh` (Linux) and `drive/mkwasm_win.sh` (compiler of the SDK) compare imports with modules that work.
- No threads, no exceptions, no Windows API. `module_init` opens SimConnect and calls `CallDispatch` once.
- Module status: `AsoboReport-RunningSession.txt` in the simulator's `LocalState` folder, section `[Wasm_Modules]`. The module's own log is `n700s.log` in its `work` folder.
- `SimConnect_CameraGet` with reference 2 gives latitude in x and longitude in y, and the heading in the second angle.
- Camera programs such as ChasePlane list objects of category "airplane" as traffic. Seen on 2027-01-01 with a sound object of a train, which could be chosen and followed. So every train carries one silent airplane object of its own (`drive/kamera_wasm.h`), named after train and destination.
- `train/kamera.py` makes `community/japan-shinkansen-camera` with one title for every kind of train and destination. Run it again after a new timetable and give the folder to `mkrelease.py` with the trains and sounds. `modul/fahrplan_test.mjs` checks that every train has exactly one target and that its title exists.
