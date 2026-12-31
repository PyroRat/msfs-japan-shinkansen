# Shinkansen Fototool

Small Windows program for screenshots and tests: stops all trains at once, lets them run on, places extra trains. Needs the module 0.8.0 or newer.

It does not use SimConnect. Tool and module exchange two text files in the work folder of the package (format: `drive/fototool.h`). Without the tool the module only looks for the file four times a second.

Build with mingw-w64: `bash tools/fototool/mk.sh`. Check of the module side without the simulator: `drive/tooltest.cpp`.
