# Version 1.5.0 (not released yet) – Japan Shinkansen, Hakata Extension

- **New name:** the add-on is now called Japan Shinkansen, because it covers more than the Tokaido line. The folders are now `japan-shinkansen` and `japan-shinkansen-efb-map`.
- **Updating from 1.0 or 1.1:** close the simulator and delete the old folders `n700s-tokaido-shinkansen` and `n700s-efb-map` from your Community folder before you copy the new ones. With both versions installed, the line and the trains are there twice.

- Tokyo station: curved platforms as in reality (tracks 14 to 19), new platforms 20 to 23 of the Tohoku Shinkansen with their tracks to the north
- Tokyo station: the whole upper level with the conventional tracks 1 to 10, the raised Chuo line and all platforms. Tracks 14 and 15 run on beyond their platform. The office blocks at the northern end stay whole. The station stands 1.3 m higher, level with the photogrammetry tracks beside it. Not yet tested in the simulator.
- **Line extended to Hakata:** 392 km more of the Sanyo Shinkansen with 13 new stations, 103 tunnels and the trains running through between Tokyo and Hakata.
- **Concrete tubes** where a tunnel crosses a valley.
- **Photo tool** (module 0.8.0, `tools/fototool`): stop all trains, let them run on, place extra trains.
- **Cars that showed up late** (module 0.8.2): up to five trains at a time instead of three, so that they appear further away. The hidden cars of module 0.8.1 are gone, they showed up on the ground.
- New timetable, EFB map to Hakata. Not yet tested in the simulator.
- **Hakata approach corrected:** the rails lay up to 5 m too low at Yoshizuka, and the simulator terrain covered the viaduct up to Hakata station.
- **Photogrammetry cities:** road, footpath and railway bridges above the line stay whole and the trains run through below them. The cut-outs are only as wide as our own track, and follow the outlines of the houses, so that fewer half houses and stretched walls remain. The terrain beside the track is no longer lowered in Tokyo, Yokohama, Kyoto, Osaka and Hiroshima. The track no longer runs into the tower behind Tokyo station. Not yet tested in the simulator.
- **Shinagawa:** no more curtain of stretched facade beside the platforms. The tunnel south of the station has low portals at street level instead of a high earth bank, the streets above it stay whole.
- **Shinagawa station rebuilt:** the trains now run into the station building, with walls, ceiling and lights. The JR and Keikyu platforms, tracks and concourses are included as simplified models, and photogrammetry is removed in the whole station area. Not yet tested in the simulator.
- **Tunnel mouths:** the closed end of the earth cover stood inside the bore and filled it with grass on the whole line. In cities no earth cover where the tunnel is deep enough.
- **Known issue:** not compatible with SamScene3D RJFF Fukuoka. One of its city buildings stands on the platforms of Hakata station.

# Version 1.1.0 – Okayama Extension & New N700S Model

## New
- **Line extended to Okayama:** about 160 km of the Sanyo Shinkansen west of Shin-Osaka, with five new stations: Shin-Kobe, Nishi-Akashi, Himeji, Aioi and Okayama. Trains now run through between Tokyo and Okayama, at up to 300 km/h on the new section.
- **New N700S model:** rebuilt exterior with a more accurate nose, detailed sides, car numbers and new textures.
- **Service displays:** Nozomi (yellow), Hikari (red) and Kodama (blue) can now be told apart by the displays on the side of the cars.
- **EFB map, night mode:** dark map and dark interface. It follows the time of day in the simulator, or can be switched on or off by hand.
- **EFB map, new section:** the line to Okayama and its stations are included in the live map and the departure boards.

## Improved
- Doors, entrance areas and lights adapted to the new train. The platform gates line up with the new door positions.
- The EFB map runs smoother and needs less processing time.
- High embankments across valleys replaced by viaducts.

## Fixed
- Overhead line masts no longer glow at night.
- The line no longer glows when seen from far away at night.
- Light streaks inside tunnels and on platform gates removed.
- Gaps between the tracks closed at stations with side tracks.
- Platform gates no longer stick out beyond the end of the platform.
- Platform buildings no longer hang over the end of the platform.
- Gaps in the platform roofs of curved stations closed.
- Terrain no longer covers the track in several places.
- Flickering surfaces where track sections overlap removed.

## Updating from 1.0
1. Close the simulator.
2. Delete the old folders `n700s-tokaido-shinkansen` and `n700s-efb-map` from your Community folder.
3. Copy the new folders into your Community folder.

## Notes
- Stations are simplified. Sound is not included.
- Track data © OpenStreetMap contributors (ODbL). Elevation and map tiles: Geospatial Information Authority of Japan (GSI).
