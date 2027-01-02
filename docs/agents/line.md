# Line: route, heights, sections

Files: `infra/section.py`, `line.py`, `route3.py`, `tohoku_line.py`, `data.py`. Build steps: `docs/BUILD.md`.

- Gradients are built into the track models, so `pitch` stays 0.
- Trains and structures use the same height profile (`infra/line.py`). Change it in one place only, then rebuild `drive/run/n700s_route.bin` with `infra/route3.py`.
- The line is made in sections (`infra/section.py`, environment variable `SECTION`). `line.py`, `urban.py`, `place.py` and `huegel.py` work on one section, `route3.py` joins them. Run `route3.py` after every change. The top speed is `vmax` in `section.py`.
- The nodes of the Tokaido section must not move, the platform gates stand at them. A new section continues its 10 m grid.
- Section `hakata` (Okayama - Hakata) uses a transverse Mercator grid (`loc`, `geo`, `turn` in `infra/section.py`), because one scale for all latitudes left gaps of up to 20 cm between the pieces. Its stations come from `infra/data/hakata_stations.json`.
- `drive/run/n700s_route.bin` is format N7R4 (24 characters per station name). Module and file must match.
