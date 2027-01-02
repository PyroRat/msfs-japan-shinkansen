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
- Timetable: `fahrplan/lesen.py` reads downloaded pages into `fahrplan/zuege.json` (trains of a weekday and of a Saturday with their platforms, edition valid to 12 March 2027), `fahrplan/gleise.py` writes the ways to the platforms of Tokyo (`drive/run/n700s_gleise.bin`), `fahrplan/bauen.py` chooses the seconds and ties arrivals to departures (`drive/run/n700s_fahrplan.txt`, format in its head). After a change of line, stops or tracks run `gleise.py` and `bauen.py` again: the last round must print `0 []`, no rule about distance, platform or crossing broken. Then `modul/fahrplan_test.mjs` over whole days at the stations concerned.
- Track offsets and speeds beside the stations stand twice, in `fahrplan/bauen.py` and `drive/fahrplan.h`, those of Shin-Osaka also in `infra/shinosaka.py`, those of Hakata in `infra/hakata.py`. They must be equal, or trains touch at the points.
- The module follows the time of the simulator (`simulator_zeit`), converted to Japan. From about 0:00 to 6:00 there are no trains, as in reality.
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
- Shin-Osaka (`infra/shinosaka*.py`, models `TKD_ShinOsaka_*`, atlas `SOS_*`, `scene/shinosaka.xml`) has all eight tracks 20 to 27 and the points on both sides, 1330 m long. Its axis is the route of the trains. It lies on the seam of the sections `tokaido` and `sanyo`: `place.py` leaves out everything of ours between `S0` and `S1`, so run it for both sections after a change there. The rails lie at 9.1 m as before, in reality higher: the subway and the road that pass below the real hall are not modelled, and the walls are closed there. The tower north of track 27 stays photogrammetry. Build: `shinosaka_tex.py`, `shinosaka_models.py` (stops if something stands in the way of a train), `place.py` twice, `shinosaka.py`, `glow.py`, `pruef.py`.
- Hakata (`infra/hakata*.py`, models `TKD_Hakata_*`, atlas `HKT_*`, `scene/hakata.xml`) is made in the same way, with the six tracks 11 to 16, the car park on the roof and the points to the north. The route ends 180 m behind the platforms, the tracks there are only scenery. Track 11 belongs to the Hakata-Minami line and stays empty. Ground is not shaped across the river. Build: `shinosaka_tex.py TEXDIR HKT`, `hakata_models.py`, `SECTION=hakata place.py`, `hakata.py`, `glow.py`, `pruef.py`. `infra/data/hakata_osm.json` is its map data, the other `hakata_*` files belong to the section Okayama - Hakata.

### Stations of the Tohoku line (decided by the project owner)

- The Tohoku Shinkansen (trains E5/H5, first section Tokyo - Ueno - Omiya) gets no generic `TKD_Station_*` pieces. Every station is a model of its own, simplified, with about the detail of Shinagawa: Shinkansen building, conventional tracks and platforms, concourses, cut-out of the photogrammetry. Later the stations down to Hakata are to be rebuilt the same way.
- Shared code: `infra/plan.py` (plan coordinates), `infra/station.py` (`Mesh`, `Yard` for tracks and platforms from map data, `write`), `painter` in `infra/shinagawa_tex.py` (one tile layout for all stations). After a change there the models of Shinagawa must come out byte for byte as before.
- Omiya is built (`infra/omiya*.py`, models `TKD_Omiya_*`, atlas `OMY_*`, `scene/omiya.xml`). It has its own axis from map data, independent of any line: the line has to be fitted to its tracks (`SHIN` in `omiya.py`, rail top `Z` 25.5 m). `Z` and the heights of all buildings are estimated from shadows on the aerial photo. `omiya_models.py` stops if something stands in the way of a train. Build: `omiya_tex.py`, `omiya_models.py`, `omiya.py`, `glow.py`, `pruef.py`.
- The line Tokyo - Omiya (`infra/tohoku_line.py`, `SECTION=tohoku`) is fitted to both stations: down from track 21 of Tokyo to track 17 of Omiya, up from track 14 over a crossover (`TKD_Tokyo_Cross`) to track 22. Heights between the stations are estimated: ground + 11 m on viaducts, gradients as on the real line. From 5240 to 5720 m the survey shows the bank of the real tracks, the rails lie 0.7 m above it: 1 m lower, and the photogrammetry covered them.
- Cuts beside a viaduct of the Tohoku line: neighbouring tracks only limit the cut if they are raised too (`raised` in `infra/tohoku_near.py`). Otherwise the edge, barrier and masts of the real viaduct stay as curtains. `HALL` and the substation polygon in `infra/place.py` are made by hand. The tunnel from Akihabara to Nippori lies below the ground and is not modelled.
- Ueno (`infra/ueno*.py`, models `TKD_Ueno_*`, atlas `UEN_*`, `scene/ueno.xml`) is the part above the ground only. Trains stop below it, out of sight.
- Map data: Overture Maps on S3 (`infra/shinagawa_osm.py`), and `api.openstreetmap.org/api/0.6/map?bbox=` for building parts, steps and levels. Overpass did not answer from the cloud session.
- Omiya: Shinkansen tracks 13 to 18, three island platforms on level 3; tracks 19 to 22 of the Saikyo line are underground. Ueno: the Shinkansen lies four levels underground (`layer=-4`), in a tunnel from about Akihabara to Nippori.

- Lights that must work without the module can sit in the scenery models: `lights` in `infra/station.py` (ASOBO_street_light). Omiya has them on platforms and car park, not yet confirmed in the simulator. The cars on its roof are models `TKD_Omiya_Cars_*`.

## SimObjects

- The N700S of version 1.5.0 is a bought model by kimuj5090. Never add its meshes, its textures, anything converted from them or a finished release ZIP to this repository or to a GitHub release: its licence forbids it.
- Titles the module expects per car `C01` to `C16`: `N700S_A_Cxx`, `N700S_A_Door_Cxx` (both also with `_H` and `_K`), `N700S_A_Leaf_Cxx_F` and `_B`, `N700S_A_Gate_Cxx_F` and `_B`, plus `N700S_A_Light_Near` and `N700S_A_Light_Far`.
- Our models were invisible when they came from the SDK project, and visible as a ready-made package in the Community folder. Cause unknown. Moving models therefore live in `community/`.
- Keep one mesh primitive per glTF file. Files with several primitives came out scrambled.
- New objects first fall to the ground. Set their position again about once a second.
- `emissiveFactor` is in cd/m2. A value of 1 is black, we use values around 1200 for lamps.

- Trains have one title per service: no ending for Nozomi, `_H` for Hikari, `_K` for Kodama. Module and `sim.cfg` must match.
- The add-on contains a surprise for its users. Texts for users (README, CHANGELOG, download page, pull requests) only hint at it and never say what it is, how it looks or when it comes. How it works is in the comments of `drive/engine.cpp` and `drive/fahrplan.h`.
- The EFB app is at 1.9.0, redesigned by the project owner; keep that design and build on it, never go back to an older one. The simulator has no Arial and draws NOTHING for a character that the font lacks: run `efb/schrift.py` after every change of texts, in any language.
- EFB app texts are in `efb/sprachen.json` (7 languages, English is the default; same keys everywhere). After a change run `efb/bau.py`, and after a change to Japanese or Chinese also `efb/schrift.py`. Language and night mode are chosen on the Settings tab; a performance mode is to be added there. If the titles are missing, the module goes back to the N700S. `drive/dytest.cpp` checks this without the simulator.

- E5 and H5 (`community/japan-shinkansen-tohoku-trains`), titles per car `01` to `10`: `E5_Carnn`, `E5_Door_Carnn`, `E5_Room_Carnn`, `E5_Leaf1_Carnn`, `E5_Leaf2_Carnn` (not for cars 09 and 10), the same with `H5_`. For platforms on the right `E5_Door_Carnn_R` for cars 02 to 09. Cars 01 and 10 also exist with the ending `_Tail`; the module turns the last car round. If the package is missing, the Tohoku line stays empty and the rest runs on.

- Head light of E5 and H5 (node `Fernlicht`): it has to stand in front of the tip of the nose (z = 14 m). Placed at the lamps on the roof it lit the long nose.
- The Tohoku tracks north of Tokyo station (f = -440 to -150) belong to the model of the station, so their cut comes from `tokyo_west.cutouts()` in the Tokaido section (`approach()`). `SECTION=tohoku python infra/luecken.py` fails if the open track lies outside every cut. The city motorway crosses right behind the start of the Tohoku line and must stay whole.
- A cut that reaches only 0.3 m beyond a narrow deck is not enough: points of the photogrammetry left and right of it stay up and a wall spans across the tracks (Tokyo, f = -98). Go 2.5 to 4.4 m beyond it where no house stands.
- Gates for E5 and H5: `infra/tohoku_gates.py` writes the fixed parts (`TKD_Gate_Fixed_O01` to `T10`, `scene/tohoku_gates.xml`) and the 40 moving leaves (`E5_Gate_O01_F` ...) in the train package. Their door positions are `_E5` in `infra/imodels.py`. Omiya and tracks 22 and 23 of Tokyo have them, Ueno has no modelled platform. The real stations have none yet, this is a wish of the project owner. Test: `GATES=40 node modul/tohoku_test.mjs ...`.
- Gates at all other tracks: `infra/gates.py` -> `scene/gates.xml` (Tokyo 14, 15, 16, 19, 20, 23, Shinagawa 24, side tracks between running line and platform, closed fences at Omiya 13, 15, 16, 18). The module makes one set of moving leaves for every track that the timetable uses (`initGates`), in the direction that has the platform on its left. A train of the other direction at the same platform is shown turned round while its doors are open (nobody sees it: `train/seiten.py` gives every car the right wall of the car that then stands in its place, run it on new train models) and stops at the same place (`apart` in `drive/fahrplan.h`). Test: `TORE=FILE.json node modul/fahrplan_test.mjs ...` compares open doors with open gates at every stop, then `python infra/gates_pruef.py FILE.json ...` compares the leaves with the fixed parts. After `shinosaka.py` or `hakata.py` run it once with `--setzen`. Tracks that are newly used need fixed parts with gaps, not `closed()`.

## WASM module

- Tracks 0 and 1 of the route file are Tokaido and Sanyo, 2 and 3 Tohoku (to Omiya, to Tokyo). Lamps only know tracks 0 and 1 (`mainTracks()` in `drive/fahrplan.h`). The photo tool (`tools/fototool`, C#) knows all four; `TOOLTYPE` in `drive/fototool.h` and `CODES` in `fototool.cs` belong together. Test: `modul/fototool_test.mjs`, with a folder as second argument it runs against the real tool.
- Both directions of the Tohoku line share one track north of Tokyo. `fahrplan/bauen.py` keeps them apart (`cross`); run `modul/tohoku_test.mjs` at Tokyo after every change of line or timetable.

- A standalone module goes into `modules/` and is listed in `layout.json`. It starts with the simulator.
- Compile with `-mcpu=mvp`. Modules with sign extension instructions were not loaded.
- An unknown import also stops the module from loading. `drive/mkwasm.sh` (Linux) and `drive/mkwasm_win.sh` (compiler of the SDK) compare imports with modules that work.
- No threads, no exceptions, no Windows API. `module_init` opens SimConnect and calls `CallDispatch` once.
- Module status: `AsoboReport-RunningSession.txt` in the simulator's `LocalState` folder, section `[Wasm_Modules]`. The module's own log is `n700s.log` in its `work` folder.
- `SimConnect_CameraGet` with reference 2 gives latitude in x and longitude in y, and the heading in the second angle.

## EFB app

- Folder, main file and `internalName` must have the same name.
- The app sends `N700S_EFB_PING` with a station number (or -1) every 2 seconds. The module answers once a second with `N700S_EFB_STATE`, a JSON text described in `drive/efb.h`. Station numbers are 0 to 34 for Tokyo - Hakata, 35 Ueno, 36 Omiya. Train and board rows end with the train number, the platform and the H5 flag, so app and module must come from the same version. Station numbers: the same order as in `efb/strecke.json`, where `p` is the line to Hakata and `q` the Tohoku line.
- The browser of the EFB is old. Avoid optional chaining, `ResizeObserver`, `replaceChildren` and `roundRect`.

## Sound

- **Only objects of category "airplane" can be heard** when they are created through SimConnect. Listening test in the simulator on 2027-01-01 with the same sound bank: airplane audible at 20 m and 400 m, `GroundVehicle` and `StaticObject` silent. So every sound is a 26 mm small airplane object (`aircraft.cfg` and `flight_model.cfg` are both needed) with a `soundai.xml`. Creating it starts the sound, removing it ends the sound.
- The simulator limits the number of sounding objects. `drive/ton_wasm.h` keeps to the three nearest trains, one station and nine single sounds.
- **Such objects pass only some simulation variables on to the sound**, the list is in the SDK documentation under "Audio For AI Aircraft". The heading is not among them, so nothing is controlled from outside. There is a sound for arrival, departure and four speeds, and the module changes the object. A standing train is silent.
- **Other programs take the sound objects for aircraft.** Found on 2027-01-01 with recordings of single processes: the simulator was silent, the jet noise came from the separate program Traffic Audio. It plays engines for every object of category "airplane", without a fitting type a jet. It leaves out objects with "dummy object" in title, ATC type or ATC model, so `atc_type` and `atc_model` in `klang/wwise/aircraft.cfg` have to stay `DUMMY OBJECT`. Before looking for a wrong sound in our files, check in the Windows mixer which program makes it.
- **The bus decides which volume slider counts.** The buses ending in `_ai` hang on "other aircraft", which is at 0 % for many people who use such a program: nothing of ours was heard. "Environment" was at 0 % as well. The sounds are on `miscellaneous_outside` ("aircraft miscellaneous").
- The objects have no engine (`icao_engine_type = "None"`, `engine_type = 2`) and `tonSet` sets their speed to zero, because held objects picked up speed of up to 85 knots.
- Arrival and departure fit the braking and acceleration in `drive/fahrplan.h`. Whoever changes `BRK` or `ACC` has to run `klang/aufnahmen.py` again.
- `klang/tonbank.py` builds `community/japan-shinkansen-sound` from `klang/wav` and `klang/wwise` with Wwise 2022.1.13 and the SDK, which is only read. One bank per sound. Without a licence key Wwise takes 200 sounds, so the aircraft of the sample project are left out. Register the project with Audiokinetic before a release.
- `klang/ansagen.py` speaks the announcements with Open JTalk, `klang/ansagen_elevenlabs.py` does the same with two voices of ElevenLabs, Japanese and then English in one file (only the owner of the account runs it, never put the key into a file). Announcements and melodies go through a queue in `drive/stations.h`, one at a time in each station. `klang/aufnahmen.py` makes the N700S from the first sounds of the project in `klang/original`, the E5 and H5 and the doors from free recordings, all with real wheel beats, the voices in the stations are the original file. Keep the credits in `klang/CREDITS.txt`. How loud each sound is stands in `LEVEL` in `klang/tonbank.py`.
- The module creates the objects with `AICreateSimulatedObject`, which works in the simulator.
- Announcements of a certain train are put together in `drive/stations.h` from the parts `teil_...`. They use `type`, `no`, `start` and the stops (`st`, `gl`, `dep`) of `Plan`. Where a part is missing, the general announcement is played. `drive/ton_laengen.inc` belongs to exactly one build of the sound package: replace both together.
- Ueno is below the ground: only announcements, melodies and the hall are heard there, no train.

## Camera targets

- Camera programs such as ChasePlane list objects of category "airplane" as traffic. Seen on 2027-01-01 with a sound object of a train, which could be chosen and followed. So every train carries one silent airplane object of its own (`drive/kamera_wasm.h`), named after train and destination.
- `train/kamera.py` makes `community/japan-shinkansen-camera` with one title for every kind of train and destination. Run it again after a new timetable and give the folder to `mkrelease.py` with the trains and sounds. `modul/fahrplan_test.mjs` checks that every train has exactly one target and that its title exists.

## Rules for contributions

- Only your own work or material whose licence allows it. No files from the SDK, from other add-ons, and no JR logos or recordings.
- Keep the credits for OpenStreetMap and GSI.
- Run `infra/pruef.py` and both tests in `modul/` before a pull request, and say what you tested in the simulator.
