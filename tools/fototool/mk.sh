# builds ShinkansenFototool.exe, needs mingw-w64
cd "$(dirname "$0")" && x86_64-w64-mingw32-windres fototool.rc -O coff -o /tmp/fototool.res && x86_64-w64-mingw32-g++-posix -std=c++17 -O2 -municode -mwindows -static -s -Wall fototool.cpp /tmp/fototool.res -o "${1:-ShinkansenFototool.exe}" -lcomctl32 -lgdi32 -luser32
