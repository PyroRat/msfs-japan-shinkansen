# Scenery: terrain, photogrammetry, textures

Files: `infra/place.py` (writes the XML), `photo.py` (cuts), `huegel.py`, `imodels.py` (models), `iatlas.py`/`ipaint*.py` (texture atlas), `glow.py`.

- Heights in the scenery files are metres above mean sea level.
- `infra/place.py` writes all scenery XML. Do not edit the XML by hand.
- Station signs from number 22 on are in a second atlas, `INFRB_*` (`infra/ipaint_b.py`).
- `infra/ipaint_add.py` paints only the later tiles into the texture atlas. `ipaint.py` repaints everything, and other fonts then change the old signs.
- `FlattenMode` 1 is ON and 0 is OFF. The SDK documentation had it the other way round when we checked.
- A flatten polygon without a proper altitude pulls ground and houses to sea level.
- In a polygon, `Attribute` elements must come before `Vertex`. Check XML files against `Tools/bin/bglcomp.xsd` before a build.
- `ModelInfo` needs `version="1.1"`, otherwise ModelLib models are refused.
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
- Cuts beside a viaduct of the Tohoku line: neighbouring tracks only limit the cut if they are raised too (`raised` in `infra/tohoku_near.py`). Otherwise the edge, barrier and masts of the real viaduct stay as curtains. `HALL` and the substation polygon in `infra/place.py` are made by hand. The tunnel from Akihabara to Nippori lies below the ground and is not modelled.
- The Tohoku tracks north of Tokyo station (f = -440 to -150) belong to the model of the station, so their cut comes from `tokyo_west.cutouts()` in the Tokaido section (`approach()`). `SECTION=tohoku python infra/luecken.py` fails if the open track lies outside every cut. The city motorway crosses right behind the start of the Tohoku line and must stay whole.
- A cut that reaches only 0.3 m beyond a narrow deck is not enough: points of the photogrammetry left and right of it stay up and a wall spans across the tracks (Tokyo, f = -98). Go 2.5 to 4.4 m beyond it where no house stands.
