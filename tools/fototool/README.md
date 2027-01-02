# Shinkansen Fototool

Small Windows program for screenshots and tests: stops all trains at once, lets them run on, places extra trains on the Tokaido, Sanyo and Tohoku Shinkansen (Tokyo - Omiya). An extra train comes on the track that is closest to the camera; timetable trains that would meet it give way. Needs the module 0.8.0 or newer, for the Tohoku Shinkansen Japan Shinkansen 1.7.2 or newer.

It does not use SimConnect. Tool and module exchange two text files in the work folder of the package (format: `drive/fototool.h`). Without the tool the module only looks for the file four times a second.

Build: `build.cmd`. It uses the C# compiler of the .NET Framework that is part of Windows. Check of the module side without the simulator: `node modul/fototool_test.mjs modul/japan-shinkansen.wasm`.
