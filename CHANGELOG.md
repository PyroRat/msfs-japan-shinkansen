# Version 2.0 – Tohoku Shinkansen, Real Timetable and Sound

## New
- **Real timetable:** the trains of the Tokaido, Sanyo and Tohoku Shinkansen (Tokyo - Omiya) run as on a weekday or at the weekend in January 2027, with their real names, numbers, stops and departure times. They follow the time of the simulator, so there are no trains between about midnight and 6 a.m. in Japan.
- **Real platforms:** trains use the platform of the timetable. In Tokyo they spread over tracks 14 to 19 and 20 to 23, and about as many of them stand there as in reality.
- **Turning round:** a train that ends at the platform from which it leaves again stays there. Otherwise it leaves the station empty and another set comes in.
- **Shin-Osaka Station:** a model of its own with all eight tracks (20 to 27), platform gates and the points on both sides.
- **Hakata Station:** a model of its own with all six tracks (11 to 16), platform gates, the car park on the roof and the points in front of it.
- **Tohoku Shinkansen, Tokyo - Ueno - Omiya:** the first 30 km of a second line, with its own tracks, viaducts and tunnel entrances.
- **E5 and H5 series:** 10-car trains with opening doors run on it.
- **Platform gates on every track:** wherever a train stops, the gates open and close with its doors, now also at the side tracks (for example Kyoto, Nagoya and Shin-Yokohama), track 24 of Shinagawa and all ten tracks of Tokyo. The tracks of Omiya without trains have closed gates.
- **Omiya Station** and the part of **Ueno Station** above the ground, each with a model of its own.
- **Sound:** trains, doors, announcements and station halls can be heard. The E5 and H5 have a driving sound of their own, and every station from Tokyo to Hakata and Omiya has its announcement. The announcements follow the timetable and give name, destination and platform of the train, in Japanese and English. The platform gates close a moment before the train doors, with a melody.
- **EFB map 1.9.0:** the new line with its trains, Ueno and Omiya, and their departure boards, now with train number and platform. Update the map together with the main package: old and new versions do not work with each other.
- **Trains as camera targets:** programs such as ChasePlane list every visible train as traffic, for example "Shinkansen Nozomi to Hakata", so the camera can follow it.

## Improved
- **Performance:** trains exist only where you can see them, about 6 km around your camera, and not while they are deep in a tunnel.
- **Doors on both sides:** the N700S has doors that open on the right as well, for platforms on that side.

## Updating from 1.5.0
1. Close the simulator.
2. Delete the old folders `japan-shinkansen` and `japan-shinkansen-efb-map` from your Community folder.
3. Copy the new folders into your Community folder. Update both, old and new versions do not work with each other.

# Version 1.5.0 – Japan Shinkansen, Hakata Extension

The add-on has a new name. It was called Tokaido Shinkansen N700S and is now called **Japan Shinkansen**, because it covers more than one line.

## New
- **Line extended to Hakata:** about 390 km more of the Sanyo Shinkansen west of Okayama, with 13 new stations and 103 tunnels. The whole Tokaido and Sanyo Shinkansen from Tokyo to Hakata is now included, about 1,070 km with 35 stations. Trains run through from end to end.
- **New N700S:** a much more detailed train in which all 16 cars have their own model. The platform gates match the doors of every car.
- **Something special is out there:** every now and then, a very rare guest passes along the line. Spotting it is said to bring good luck. Keep your eyes open!
- **Tokyo Station:** the whole upper level with curved platforms, including the platforms of the Tohoku Shinkansen and the conventional lines.
- **Shinagawa Station:** a model of its own. The trains run into the station building, and the JR and Keikyu platforms beside it are included in simplified form.
- **River bridges and noise barriers** in areas with photogrammetry, the barriers between Tokyo and Shin-Yokohama.
- **EFB map 1.7.0:** new design, the line to Hakata, seven languages (English, German, French, Spanish, Italian, Japanese and Chinese) and smoother zooming. There are also badges to collect.

## Improved
- **Photogrammetry cities:** the cut-outs along the line are narrower and follow the outlines of the houses, so fewer buildings are cut or stretched. Roads, footbridges and railways above the line are kept.
- **Low tunnel portals** at street level south of Shinagawa instead of a high earth bank.
- **Track height** corrected near Shimbashi and in cuttings, and the terrain beside low tracks adjusted so that it no longer covers the rails.
- Trains glow less from afar at night.
- Up to five trains are shown around your camera instead of three, so they appear further away.

## Fixed
- Tunnel entrances are no longer filled with grass.
- The track no longer runs into the high-rise building behind Tokyo Station.

## Updating from 1.0 or 1.1
The folders have new names, so the old ones are **not** overwritten.
1. Close the simulator.
2. Delete the old folders `n700s-tokaido-shinkansen` and `n700s-efb-map` from your Community folder. If they stay there, the line and the trains are in the simulator twice.
3. Copy the new folders `japan-shinkansen` and `japan-shinkansen-efb-map` into your Community folder.

## Notes
- **Photogrammetry:** we tried to remove most of the photogrammetry errors along the line, but with about 1,070 km of track we could not check every place. **If you find a bug, please report it**, ideally with a screenshot and the coordinates or the nearest station.
- **Not compatible with SamScene3D Fukuoka (RJFF Fukuoka Wow).** One of its buildings stands on the platforms of Hakata Station.
- Most stations are simplified. Sound is not included.
- N700S model by kimuj5090, converted and optimised for the simulator with the author's permission.
- Track data © OpenStreetMap contributors (ODbL). Elevation and map tiles: Geospatial Information Authority of Japan (GSI).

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
