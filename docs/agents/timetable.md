# Timetable

Files: `fahrplan/lesen.py` -> `gleise.py` -> `bauen.py`; read by `drive/fahrplan.h`. Never open `zuege.json` or `n700s_fahrplan.txt` whole.

- Timetable: `fahrplan/lesen.py` reads downloaded pages into `fahrplan/zuege.json` (trains of a weekday and of a Saturday with their platforms, edition valid to 12 March 2027), `fahrplan/gleise.py` writes the ways to the platforms of Tokyo (`drive/run/n700s_gleise.bin`), `fahrplan/bauen.py` chooses the seconds and ties arrivals to departures (`drive/run/n700s_fahrplan.txt`, format in its head). After a change of line, stops or tracks run `gleise.py` and `bauen.py` again: the last round must print `0 []`, no rule about distance, platform or crossing broken. Then `modul/fahrplan_test.mjs` over whole days at the stations concerned.
- Track offsets and speeds beside the stations stand twice, in `fahrplan/bauen.py` and `drive/fahrplan.h`, those of Shin-Osaka also in `infra/shinosaka.py`, those of Hakata in `infra/hakata.py`. They must be equal, or trains touch at the points.
- The module follows the time of the simulator (`simulator_zeit`), converted to Japan. From about 0:00 to 6:00 there are no trains, as in reality.
- Both directions of the Tohoku line share one track north of Tokyo. `fahrplan/bauen.py` keeps them apart (`cross`); run `modul/tohoku_test.mjs` at Tokyo after every change of line or timetable.
