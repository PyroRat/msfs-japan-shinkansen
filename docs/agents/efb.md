# EFB app

Edit `efb/app_vorlage.js` and `efb/sprachen.json`; `ShinkansenMap.js` is generated from them by `efb/bau.py`.

- The EFB app is at 1.9.0, redesigned by the project owner; keep that design and build on it, never go back to an older one. The simulator has no Arial and draws NOTHING for a character that the font lacks: run `efb/schrift.py` after every change of texts, in any language.
- EFB app texts are in `efb/sprachen.json` (7 languages, English is the default; same keys everywhere). After a change run `efb/bau.py`, and after a change to Japanese or Chinese also `efb/schrift.py`. Language and night mode are chosen on the Settings tab; a performance mode is to be added there. If the titles are missing, the module goes back to the N700S. `drive/dytest.cpp` checks this without the simulator.
- Folder, main file and `internalName` must have the same name.
- The app sends `N700S_EFB_PING` with a station number (or -1) every 2 seconds. The module answers once a second with `N700S_EFB_STATE`, a JSON text described in `drive/efb.h`. Station numbers are 0 to 34 for Tokyo - Hakata, 35 Ueno, 36 Omiya. Train and board rows end with the train number, the platform and the H5 flag, so app and module must come from the same version. Station numbers: the same order as in `efb/strecke.json`, where `p` is the line to Hakata and `q` the Tohoku line.
- The browser of the EFB is old. Avoid optional chaining, `ResizeObserver`, `replaceChildren` and `roundRect`.
