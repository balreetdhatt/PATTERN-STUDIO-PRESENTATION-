# Timber forms: schedules and their Rhino rebuild (6 Nov 2026)

Four schedules written headless from Pattern Studio (v67/v68 defaults, a noise field), one per wood-precedent logic:

| File | Form | Pieces |
|---|---|---|
| `portals.csv` | serial timber portal frames (gable, 12 m line, 1.2 m pitch) | 1,081 timber pieces + 24 brace rods |
| `canopy.csv` | canopy on clustered posts (9.6 x 7.2 m, 2.4 m grid, studs cut to the field) | 673 |
| `corbel.csv` | corbelled corridor (9 m, 2.4 m clear, 150 mm corbel step) | 930 |
| `leanwall.csv` | curved two-layer wall leaning into a canopy (members laid flat, spacers) | 2,982 |

The portal schedule here predates pass 65, which re-panels the frames to the shallowest depth (about 1,341 pieces at the defaults); export again from the tool for the current one.

Each row has its end points `ax..bz`, its section `w x d`, its depth direction `dx,dy,dz` and its leaf offset `ox,oy,oz`, in the tool's frame (mm, y up).

**Rebuild in Rhino 8:** open `../../timber_frames_from_csv.py` in a GhPython (Python 3) component with inputs `Path` (str) and `Build` (bool), or set `PATH` at the bottom and run it as a script. Rhino is z up; the reader maps (x, y, z) to (x, -z, y).

**Checked on 6 Nov through the Rhino MCP:** all four rebuilt in 1.9 s, every timber piece a closed solid (5,666). Checked by count only: the viewport capture returned nothing that evening, so look at it in the viewport before showing it.
