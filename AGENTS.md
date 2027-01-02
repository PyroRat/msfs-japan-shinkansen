# Japan Shinkansen (MSFS 2024): notes for coding agents

Add-on made by code: Python writes models and scenery XML, a C++ WASM module moves the trains by a real timetable, a JavaScript app shows them on the EFB. Read this file, then only the topic file for your task.

## Where to look

| Task | Read | Main files |
|---|---|---|
| Route, heights, new section | `docs/agents/line.md` | `infra/section.py`, `line.py`, `route3.py` |
| Terrain, photogrammetry, textures, placing | `docs/agents/scenery.md` | `infra/place.py`, `photo.py`, `imodels.py` |
| A station | `docs/agents/stations.md` (grep its name) | `infra/<station>*.py` |
| Platform gates, door positions | `docs/agents/gates.md` | `infra/gates.py`, `tohoku_gates.py` |
| Train models | `docs/agents/trains.md` | `train/`, `community/` |
| Timetable, platforms | `docs/agents/timetable.md` | `fahrplan/`, `drive/fahrplan.h` |
| Movement, doors, module, camera targets | `docs/agents/module.md` | `drive/engine.cpp`, `fahrplan.h` |
| EFB app, texts | `docs/agents/efb.md` | `efb/app_vorlage.js`, `sprachen.json` |
| Sound, announcements | `docs/agents/sound.md` | `klang/`, `drive/ton_wasm.h`, `stations.h` |
| Build and release commands | `docs/BUILD.md` (only your section) | `mkrelease.py`, `mkefb.py` |

## Save tokens

- Source lines are long (up to 1600 characters). Do not read whole files and do not grep without cutting. Use
  `python tools/zeig.py FILE` (list of functions with line and size), `python tools/zeig.py FILE NAME` (only that function) and `grep -n PATTERN FILE | cut -c1-200`.
- Generated or data, never open whole: `sdk-project/PackageSources/`, `community/`, `infra/data/`, `drive/run/`, `fahrplan/zuege.json`, `efb/ShinkansenMap.js`, `efb/strecke.json`, every `layout.json`, `.gltf`, `.bin`. `.ignore` hides them from ripgrep (`rg -u` or a named file still works), `.gitattributes` from `git diff`. Query them with a few lines of Python.
- Tests: `node modul/alle.mjs` runs all of them at the same time and prints one line each, details only on failure. `node modul/alle.mjs NAME` runs one.
- README, CHANGELOG and licences are for people. Skip them unless the task is about them.
- New facts go into the topic file, one bullet: what, where, why. Keep this file short.

## Rules that always apply

- Never add to the repository or a GitHub release: meshes, textures or conversions of the bought N700S model of version 1.5.0 (kimuj5090), or a finished release ZIP. Its licence forbids it.
- Only your own work or material whose licence allows it. No files from the SDK or other add-ons, no JR logos or recordings. Keep the credits for OpenStreetMap and GSI. No keys or passwords in files.
- The add-on contains a surprise for its users. Texts for users (README, CHANGELOG, download page, pull requests) only hint at it, never what it is, how it looks or when it comes. How it works: comments in `drive/engine.cpp` and `drive/fahrplan.h`.
- Names: the add-on is Japan Shinkansen, packages `japan-shinkansen*`. `N700S` stays for the train itself and in internal names that must not change: object titles, messages (`N700S_EFB_*`), stored settings, `n700s.log` and the tool files next to it, seeds of the model GUIDs.
- Units: rail top is height 0 of every model, cars are 25.0 m apart, forward is +Z in glTF, track centres are 4.3 m apart, heights in scenery files are metres above sea level.
- Do not edit generated files by hand, change the script and run it. Line data (`*.pkl`) is unpacked once after cloning: `python infra/data.py unpack`.
- Keep one mesh primitive per glTF file.
- Before a pull request: `python infra/pruef.py` and `node modul/alle.mjs`. Say what you tested in the simulator and what not.
