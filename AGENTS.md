# Notes for contributors and coding agents

These facts cost us many test flights with MSFS 2024 (versions around 1.9.37). Where we do not know the cause, it says so.

## Conventions

- The add-on is called Japan Shinkansen, its packages `japan-shinkansen*`. `N700S` stays where it means the train itself, and in internal names that must not change: object titles, message names (`N700S_EFB_*`), stored settings, `n700s.log` and the tool files next to it, the seeds of the model GUIDs.
- Rail top is height 0 of every train and track model. Cars are 25.0 m apart, forward is +Z in glTF, track centres are 4.3 m apart.
- Gradients are built into the track models, so `pitch` stays 0.
- Heights in the scenery files are metres above mean sea level.
- Trains and structures use the same height profile (`infra/line.py`). Change it in one place only, then rebuild `drive/run/n700s_route.bin` with `infra/route3.py`.
- `infra/place.py` writes all scenery XML. Do not edit the XML by hand.
- The line is made in sections (`infra/section.py`, environment variable `SECTION`). `line.py`, `urban.py`, `place.py` and `huegel.py` work on one section, `route3.py` joins them. Run `route3.py` after every change. The top speed is `vmax` in `section.py`.
- The nodes of the Tokaido section must not move, the platform gates stand at them. A new section continues its 10 m grid.
- Section `hakata` (Okayama - Hakata) uses a transverse Mercator grid (`loc`, `geo`, `turn` in `infra/section.py`), because one scale for all latitudes left gaps of up to 20 cm between the pieces. Its stations come from `infra/data/hakata_stations.json`.
- Station signs from number 22 on are in a second atlas, `INFRB_*` (`infra/ipaint_b.py`).
- `drive/run/n700s_route.bin` is format N7R4 (24 characters per station name). Module and file must match.
- After a change of line, stops or `FOLGE` in `drive/fahrplan.h`, check that the log says 0 tight gaps.
- The door positions of the train stand in three places: `train/src/layout.py`, `DOOR` in `infra/imodels.py` (platform gates) and the gate leaves in `train/pack.py`. Change them together.
- `infra/ipaint_add.py` paints only the later tiles into the texture atlas. `ipaint.py` repaints everything, and other fonts then change the old signs.

## Scenery

- `FlattenMode` 1 is ON and 0 is OFF. The SDK documentation had it the other way round when we checked.
- A flatten polygon without a proper altitude pulls ground and houses to sea level.
- In a polygon, `Attribute` elements must come before `Vertex`. Check XML files against `Tools/bin/bglcomp.xsd` before a build.
- `ModelInfo` needs `version="1.1"`, otherwise ModelLib models are refused.

- Tokyo station is made for its place (`infra/tokyo.py`, models `TKD_Tokyo_*`), with the platforms of the Tohoku Shinkansen. `infra/tokyo_line.py` takes tracks 14 to 23 from map data and moves only the first 780 m of the line; the number of nodes stays, so `infra/route_patch.py` can put route and lamps into a finished module. Rail height there is 10.8 m, measured (+-1 m) from the gauge of the photogrammetry tracks on a screenshot. `infra/tokyo_west.py` adds the conventional tracks 1 to 10 (Chuo line one storey higher, height estimated) and `cutouts()`: the cut in the photogrammetry covers the whole station and stays 2 m away from every house that remains, otherwise its wall is pulled to the ground. A future Tohoku line starts at offset 22/23, f = -440 in `data/tokyo.json`.
- A dark tile beside a shining one in an atlas glows from afar at night, because small mip levels mix neighbours. Give it a margin in `EDGE` (`infra/iatlas.py`, `infra/shinagawa_tex.py`), then run `infra/glow.py` in `infra/`: it checks both atlases and must end without `<- glows`.
- Far away, one pixel of a structure covers the whole texture atlas, lit signs included. Structures without lamps therefore have no emissive texture at all (`lit` in `infra/imodels.py`).
- The atlas repeats. Nothing may shine at its lower edge, or it shows at the upper edge of track and concrete.
- `ExcludeTIN` does not cut photogrammetry, it pulls it down to the ground. Whatever is only partly inside becomes a stretched wall. Terrain shaping (`FlattenMode` 1, including its `FlattenFalloff`) bends photogrammetry too. `infra/photo.py` therefore makes the TIN cut-outs separately from the ones for generated houses: none below bridges (`over.pkl` from `overpass.py`), edges along whole houses (`buildings.pkl` from `houses.py`). `CITY` in `photo.py` lists the areas where terrain shaping is kept below our own track.
- The photogrammetry of a wall can stand some metres beside its outline on the map: a cut that ends at the outline leaves the whole facade as a curtain. `AIR` in `photo.py` goes further into the free space.
- The cut has to go on behind the black wall of a tunnel portal, else the photogrammetry hangs down in front of it.
- `huegel.pkl` is not in the repository: run `place.py`, `huegel.py`, `place.py` in this order, or the banks beside the viaducts are missing.
- Photogrammetry: `infra/photo.py` cuts it, but cut photogrammetry still lies on the terrain. The terrain of the simulator is up to 1.5 m off, so `infra/place.py` holds the ground below every low track at the surveyed level or 0.8 m below the rail, whichever is lower. Never set it above the survey: raised ground lifts the scanned track over ours. `FlattenMode` pulls the photogrammetry above it down just like `ExcludeTIN`, so never shape terrain below a bridge or beyond the cut. Run `infra/querungen.py` for each section after `place.py`: it fails if a known crossing is hit.
- The survey has no viaducts, and `line.py` stays above the highest ground nearby. Two repeatable scripts correct the rails afterwards: `infra/hoehe_tokyo.py` (viaduct km 1.25 to 3.15) and `infra/hoehe_einschnitt.py` (cuttings, all sections). Order: `line.py`, `tokyo_line.py`, `hoehe_tokyo.py`, `hoehe_einschnitt.py`, `neighbours.py`, `place.py`, `huegel.py`, `place.py`, `route3.py`.
- River bridges in photogrammetry areas are listed in `RIVER` in `infra/photo.py` (models `TKD_Bridge_*`), noise barriers in `WALL` in `infra/place.py` (models `TKD_Noise*`).
- Real stations can be wider than ours. Where the simulator has photogrammetry, cut out the whole real building (`kobe` in `infra/place.py`), or warped rests remain beside the platforms.

- Shinagawa (`infra/shinagawa*.py`) has its own station, throat and sign models. Its cross-section is not symmetric: our two main tracks stand where track 21 of the real station is, tracks 22 to 24 lie east of them. One polygon removes the photogrammetry of the whole station, `place.py` leaves out the usual strips there. Its edge (`AREA`, `WEST`) is read from the aerial photo and stays 2 m away from houses that remain, the level ground (`FLAT`) lies inside it. `lamps()` moves the platform lights of the module below the ceiling: after a change put them into `drive/run/n700s_bahnhof.txt` (`route3.py` does it) and into the module (`route_patch.py`).
- Heights of the Shinagawa buildings and of the Keikyu ramp are estimated from pictures.

### Stations of the Tohoku line (decided by the project owner)

- The Tohoku Shinkansen (trains E5/H5, first section Tokyo - Ueno - Omiya) gets no generic `TKD_Station_*` pieces. Every station is a model of its own, simplified, with about the detail of Shinagawa: Shinkansen building, conventional tracks and platforms, concourses, cut-out of the photogrammetry. Later the stations down to Hakata are to be rebuilt the same way.
- Shared code: `infra/plan.py` (plan coordinates), `infra/station.py` (`Mesh`, `Yard` for tracks and platforms from map data, `write`), `painter` in `infra/shinagawa_tex.py` (one tile layout for all stations). After a change there the models of Shinagawa must come out byte for byte as before.
- Omiya is built (`infra/omiya*.py`, models `TKD_Omiya_*`, atlas `OMY_*`, `scene/omiya.xml`). It has its own axis from map data, independent of any line: the line has to be fitted to its tracks (`SHIN` in `omiya.py`, rail top `Z` 25.5 m). `Z` and the heights of all buildings are estimated from shadows on the aerial photo. `omiya_models.py` stops if something stands in the way of a train. Build: `omiya_tex.py`, `omiya_models.py`, `omiya.py`, `glow.py`, `pruef.py`.
- Map data: Overture Maps on S3 (`infra/shinagawa_osm.py`), and `api.openstreetmap.org/api/0.6/map?bbox=` for building parts, steps and levels. Overpass did not answer from the cloud session.
- Omiya: Shinkansen tracks 13 to 18, three island platforms on level 3; tracks 19 to 22 of the Saikyo line are underground. Ueno: the Shinkansen lies four levels underground (`layer=-4`), in a tunnel from about Akihabara to Nippori.

## SimObjects

- The N700S of version 1.5.0 is a bought model by kimuj5090. Never add its meshes, its textures, anything converted from them or a finished release ZIP to this repository or to a GitHub release: its licence forbids it.
- Titles the module expects per car `C01` to `C16`: `N700S_A_Cxx`, `N700S_A_Door_Cxx` (both also with `_H` and `_K`), `N700S_A_Leaf_Cxx_F` and `_B`, `N700S_A_Gate_Cxx_F` and `_B`, plus `N700S_A_Light_Near` and `N700S_A_Light_Far`.
- Our models were invisible when they came from the SDK project, and visible as a ready-made package in the Community folder. Cause unknown. Moving models therefore live in `community/`.
- Keep one mesh primitive per glTF file. Files with several primitives came out scrambled.
- New objects first fall to the ground. Set their position again about once a second.
- `emissiveFactor` is in cd/m2. A value of 1 is black, we use values around 1200 for lamps.

- Trains have one title per service: no ending for Nozomi, `_H` for Hikari, `_K` for Kodama. Module and `sim.cfg` must match.
- The add-on contains a surprise for its users. Texts for users (README, CHANGELOG, download page, pull requests) only hint at it and never say what it is, how it looks or when it comes. How it works is in the comments of `drive/engine.cpp` and `drive/fahrplan.h`.
- The EFB app is at 1.7.0, redesigned by the project owner; keep that design and build on it, never go back to an older one. The simulator has no Arial and draws NOTHING for a character that the font lacks: run `efb/schrift.py` after every change of texts, in any language.
- EFB app texts are in `efb/sprachen.json` (7 languages, English is the default; same keys everywhere). After a change run `efb/bau.py`, and after a change to Japanese or Chinese also `efb/schrift.py`. Language and night mode are chosen on the Settings tab; a performance mode is to be added there. If the titles are missing, the module goes back to the N700S. `drive/dytest.cpp` checks this without the simulator.

## WASM module

- A standalone module goes into `modules/` and is listed in `layout.json`. It starts with the simulator.
- Compile with `-mcpu=mvp`. Modules with sign extension instructions were not loaded.
- An unknown import also stops the module from loading. `drive/mkwasm.sh` compares imports with modules that work.
- No threads, no exceptions, no Windows API. `module_init` opens SimConnect and calls `CallDispatch` once.
- Module status: `AsoboReport-RunningSession.txt` in the simulator's `LocalState` folder, section `[Wasm_Modules]`. The module's own log is `n700s.log` in its `work` folder.
- `SimConnect_CameraGet` with reference 2 gives latitude in x and longitude in y, and the heading in the second angle.

## EFB app

- Folder, main file and `internalName` must have the same name.
- The app sends `N700S_EFB_PING` with a station number (or -1) every 2 seconds. The module answers once a second with `N700S_EFB_STATE`, a JSON text described in `drive/efb.h`.
- The browser of the EFB is old. Avoid optional chaining, `ResizeObserver`, `replaceChildren` and `roundRect`.

## Sound (open problem)

We tried WAV files through `soundai.xml` on GroundVehicle and StaticObject models, JetWhine, SimVar and animation triggers, and a Wwise sound bank. All of them stayed silent on spawned objects. The next step would be the Wwise profiler connected to the simulator.

## Rules for contributions

- Only your own work or material whose licence allows it. No files from the SDK, from other add-ons, and no JR logos or recordings.
- Keep the credits for OpenStreetMap and GSI.
- Run `infra/pruef.py` and both tests in `modul/` before a pull request, and say what you tested in the simulator.
