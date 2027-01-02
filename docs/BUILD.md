# Build and test

You need Python 3 with `numpy`, `scipy`, `Pillow` and `shapely`. Run the commands from the main folder.

## Line data

Run this once after cloning. The simulator project in `sdk-project/` already contains the result, so you only need it to change the line:

    python infra/data.py unpack
    cd infra
    python imodels.py ml                              # viaducts, banks, tunnels, stations (optional)
    python place.py ../sdk-project/PackageSources/scene
    python huegel.py                                  # finds banks beside the viaducts to flatten
    python place.py ../sdk-project/PackageSources/scene

The first run downloads elevation tiles from the Geospatial Information Authority of Japan.

## Sections

The line is made in sections, listed in `infra/section.py`: `tokaido` (default) and `sanyo`. The environment variable `SECTION` picks one. A section that continues an older one takes over its position, direction and height at the seam, so the older one stays as it is. To make the Sanyo section from new map data:

    export SECTION=sanyo                              # PowerShell: $env:SECTION='sanyo'
    cd drive
    python route1.py rail.parquet                     # rail segments of Overture Maps, needs pyarrow
    cd ../infra
    python line.py gsi
    python urban.py
    python place.py ../sdk-project/PackageSources/scene
    python huegel.py
    python place.py ../sdk-project/PackageSources/scene
    python route3.py                                  # joins all sections for the trains and the EFB app
    python data.py pack sanyo

## Shinagawa

This station has models of its own: the building the Shinkansen runs into, the JR and Keikyu platforms, tracks and concourses. `infra/shinagawa.py` holds the layout, `infra/data/shinagawa.json` the tracks and platforms from the map. After a change:

    cd infra
    python shinagawa_osm.py                           # map data anew (optional, needs pyarrow)
    python shinagawa_tex.py tex                       # textures (optional, needs a Japanese font)
    python shinagawa_models.py ml/sgw
    python place.py ../sdk-project/PackageSources/scene

Copy the content of `ml/sgw` to `sdk-project/PackageSources/modelLib` and `tex/SGW_*` to its folder `texture`.

## Tohoku line, Tokyo - Ueno - Omiya

30 km with two tracks of their own, in `infra/tohoku_*.py`. `infra/data/` holds the map data. After a change, from `infra/`:

    export SECTION=tohoku                             # PowerShell: $env:SECTION='tohoku'
    python tohoku_line.py                             # centre lines, heights, speeds, stops
    python tohoku_near.py DIR                         # houses and roads beside the line, only with new Overpass answers in DIR
    python urban.py
    python place.py ../sdk-project/PackageSources/scene
    python huegel.py
    python place.py ../sdk-project/PackageSources/scene
    python tohoku_cross.py ml/uen ../sdk-project/PackageSources/scene    # crossover north of Tokyo
    python route3.py
    python data.py pack tohoku

Then build the WASM module again, it contains the route.

## Ueno

Only the part above the ground is modelled, the Shinkansen platforms lie deep below it. From `infra/`:

    python ueno_tex.py tex                            # textures (optional, needs a Japanese font)
    python ueno_models.py ml/uen
    python ueno.py ../sdk-project/PackageSources/scene

Copy the content of `ml/uen` to `sdk-project/PackageSources/modelLib` and `tex/UEN_*` to its folder `texture`.

## Omiya

The northern end of the Tohoku line. From `infra/`:

    python omiya_osm.py                               # map data anew (optional)
    python omiya_tex.py tex                           # textures (optional, needs a Japanese font)
    python omiya_models.py ml/omy
    python omiya.py ../sdk-project/PackageSources/scene

## Scenery

Open `sdk-project/Japan-Shinkansen_Project.xml` in the developer mode of MSFS 2024 and choose "Build and Mount".

## WASM module

Needs clang 18, lld 18, Node.js, the MSFS 2024 SDK and the C++ headers of wasi-sdk 13:

    MSFS_SDK=/path/to/sdk WASI13=/path/to/wasi-sdk-13 bash drive/mkwasm.sh [other .wasm modules that work in the simulator]

The optional modules are only read, to check that ours imports nothing the simulator does not offer.

On Windows the compiler of the SDK is enough, in Git Bash: `bash drive/mkwasm_win.sh [other .wasm modules]`.

## EFB app

`python efb/bau.py` puts the line into `efb/ShinkansenMap.js`.

## Train

`community/japan-shinkansen-trains/` already contains the finished train of version 1.1.0. To make it again after a change in `train/`, without the SDK (also needs `texture2ddecoder`):

    cd train
    python pack.py ../community/japan-shinkansen-trains ../out/japan-shinkansen-trains 1.1.0 tex

`train/tex/` holds the finished textures. `train/src/paint.py` paints them from scratch and needs Windows fonts; after it run `src/fartail.py` and `src/ziel.py`.

## Packages

    python mkrelease.py sdk-project/Packages/japan-shinkansen-scenery path/to/trains,community/japan-shinkansen-tohoku-trains,community/japan-shinkansen-sound,community/japan-shinkansen-camera out 2.0.0 modul/japan-shinkansen.wasm
    python mkefb.py out 1.9.0

`path/to/trains` is a folder with the `SimObjects` of 16 different cars. Copy the folders from `out` into your Community folder. Do not mount the SDK project at the same time, or the line is there twice.

## Test without the simulator

    node modul/alle.mjs                                                        # all tests below, one line each


    node modul/pruef.mjs modul/japan-shinkansen.wasm 35.1709 136.8815 60
    node modul/efb_test.mjs modul/japan-shinkansen.wasm 35.1709 136.8815 60 9 state.json
    node modul/pruef.mjs modul/japan-shinkansen.wasm 34.8264 134.6907 60       # Himeji
    node modul/tohoku_test.mjs modul/japan-shinkansen.wasm 35.9060 139.6232 1800 community/japan-shinkansen-tohoku-trains   # Omiya
    node modul/ton_test.mjs modul/japan-shinkansen.wasm community/japan-shinkansen-sound 35.9064 139.6239 400 fahrt_e5_ankunft,ansage_omiya   # sound

They run the module against a stand-in for SimConnect, the first two here for 60 seconds at Nagoya. The second one also prints what the EFB app receives, the last one checks trains and doors of the Tohoku line.

    python infra/pruef.py

checks the scenery files, models and track data: missing models, ids used twice, gaps in the track.
