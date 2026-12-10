# Worked examples: four precedents on the Grasshopper generators

Made 1 November 2026 in Rhino 8 through the Rhino MCP, for the ARCH 540 review. Each precedent is one set of files:

| Precedent | Files | Components | What the picture shows |
|---|---|---|---|
| **Keio University roof garden** (Michel Desvigne, Tokyo 2005; after Philip Belesky's Groundhog reverse-engineering) | `keio-roof-garden.3dm`, `.ghx`, `.png`, `-pavers.csv`, `-photo.jpg` | `pavers_on_surface.py` | an L-shaped roof of 500 mm granite slabs in five types (holes Ø375, 300, 200, 150, none), the type read from the photograph and dithered; trees in the biggest holes, grasses in the others; 444 slabs |
| **Roche pocket park** (Bryum, Basel 2021) | `roche-pocket-park.3dm`, `.ghx`, `.png`, `-pavers.csv` | `pavers_on_surface.py` | a 24 × 14 m court of 400 mm concrete pavers; around ten trees the paving thins out (401 cells left out and planted), two paths kept solid; 1,537 pavers |
| **Gantenbein Winery** (Gramazio Kohler with Bearth & Deplazes, Fläsch 2006) | `gantenbein-wall.3dm`, `.ghx`, `.png`, `-browser-bricks.csv`, `-generator-robot.csv`, `-generator-robot.src` | `bricks_from_csv.py`, `bricks_on_surface.py` | left, the browser's own panel rebuilt from its `-bricks.csv` (255 bricks, nothing re-solved); right, a 12 m wall laid by the generator on a plan line, each brick turned by attractor points under the bearing rule (1,456 bricks), with its robot placement list and KUKA program |
| **Church of Christ the Worker** (Eladio Dieste, Atlántida 1960) | `dieste-church.3dm`, `.ghx`, `.png`, `-vault-ribs.csv` | `bricks_on_surface.py`, `vault_between_walls.py` | two serpentine walls (a sine in plan, two waves, 900 mm amplitude over 16 m, 3 m high, 2,740 bricks each, every course joint to joint with closers) 8 m apart, and a catenary vault of 23 ribs lofted between their tops |

- **Nave assembly** (3 Nov): `nave-assembly.3dm`, `nave-assembly.png`, `nave-assembly-inside.png`, `nave-assembly-vault-ribs.csv`, `nave-assembly-units.csv`, `nave-assembly-wall-a-robot.csv`, `-wall-b-robot.csv`, `-wall-a-robot.src`; the definition is `../assembly.ghx` (`assembly.py`). A 12 m wall bowed 900 mm in plan and a second 6 m away (1,485 + 1,050 bricks in 30 courses, running bond, closers at the ends), 21 catenary ribs at 600 mm between their tops (rise 2,400), 296 umbrella units on a honeycomb of 600 mm over the vault, driven by the sun. Checked in Rhino 8: 0 overlapping bricks in either wall; every rib foot on its wall (the arch line sits on the outer face and the depth is held to 101 mm so the foot, 132 wide where the catenary leans, stays inside the 115 wall); 0 unit vertices inside a rib after the units were stood 125 mm off the shell with their mechanisms upward (below, they ran into the ribs). Built in about 22 s. The `.ghx` was built by script, then opened on a canvas and solved on 3 Nov (18 s, every output filled: 1,485 + 1,050 bricks, 21 ribs, 5,920 skin parts, no runtime messages); the first output must be the component's own `out` stream or the first result is lost.

`gallery.html` lays every model made so far out in a grid with a caption naming the building each one stands for; open it in a browser from this folder (the pictures are referenced relatively).

## How to use one

1. Open the `.3dm` in Rhino 8 (the geometry on named layers; the bricks and pavers are one mesh per layer so the files stay small).
2. Open the `.ghx` in Grasshopper. The script sits in a **GhPython Script** component with every input named as in the script's docstring; the sliders are at the precedent's values; the geometry (`Geo`, or `A` and `B`) is internalised in a parameter on the left. The panel at the top left says what the file is.
3. Replace the internalised geometry with your own: right-click the `Geo` parameter, *Set one Curve* (or *Surface*), and pick yours. Move the sliders. Wire `Csv` or `Krl` to a *Write File* when you want the schedule or the robot program.

For the Keio file, `Image` is the path of `keio-roof-garden-photo.jpg` on this machine; point it at the copy on yours (or any picture).

## What is not in them

Dieste's walls lean and his vaults undulate in both directions; here the walls stand vertical and each arch spans straight, which is as far as `vault_between_walls.py` goes today. The vault carries no bricks yet (brick rings along the span are the next step). The Gantenbein generator wall is driven by three attractor points, not the winery's picture of grapes. The Roche trees and paths are made up for the example; the real plan is on landezine.com/roche-pocket-park-by-bryum/.

The `.3dm` files were written as Rhino 7 files with `File3dm` (no render meshes) and have not been opened in Rhino by hand since; the `.ghx` files were solved on the canvas they were saved from. `test-shots/` holds the viewport captures from the Rhino runs that tested each generator (the arc wall, the wave-corbelled tower, the kinked wall, the square tower, bricks on a leaning surface, the three kinetic units, the sphere ribs, tiles and holes on a bowed face, the cut plate, the vault, the paved slope).
