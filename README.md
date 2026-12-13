# Pattern Studio

Pattern Studio is a design tool that runs in a web browser. You pick a material (paving, brick, timber, perforated or cut sheet), shape a pattern with curves, points, words or a photograph, and see it in plan and in 3D. It then writes drawings, parts lists and cut files for making the design.

The whole tool is one HTML file. Four website pages sit beside it and explain what it does.

## How to open it

Open `pattern-studio.html` in a browser. There is no build step and nothing to install.

- The tool needs an internet connection the first time, to load one 3D library.
- Chrome or Edge on a laptop or desktop works best.
- To see the real buildings round a site, the folder `vancouver-bldg/` must stay beside the tool. Some browsers block this when the file is opened straight from disk. If the buildings do not show, serve the folder instead: run `python -m http.server 8000` here and open `http://localhost:8000/pattern-studio.html`.

The website starts at `index.html`. The pages link to each other and to the tool with plain file names, so they work from disk and from GitHub Pages.

## Live links

| What | Link |
|---|---|
| Tool | https://claude.ai/artifact/A8SxzEh9iPZWbZHBs2EoqB |
| Start page | https://claude.ai/artifact/65baVMAeHx3dRb7ctv7i3m |
| Designs | https://claude.ai/artifact/5FaaUkmv1oofhR7u6AMWWK |
| Site | https://claude.ai/artifact/VQ2rjdBz5dn3Lp6BMstTCy |
| Logic | https://claude.ai/artifact/GZETno2vkqyF7uzz5fcxLJ |

These links are private until their owner shares them. The copies in this folder are the same pages with the links between them changed to file names.

GitHub Pages: https://balreetdhatt.github.io/PATTERN-STUDIO-PRESENTATION-/

Presentation video: [pattern-studio-presentation.mp4](pattern-studio-presentation.mp4) (9 min 46 s, with voiceover)

## What is in each folder

| Path | What it is |
|---|---|
| `pattern-studio.html` | The tool. One file, about 11 MB. |
| `index.html` | The start page of the website. |
| `designs.html` | The gallery of designs made in the tool. |
| `site.html` | One block shown as a lot, a lane and a plaza. This page is an older build than the other three. |
| `logic.html` | How the tool works, step by step, for each material. |
| `vancouver-bldg/` | Building outlines and heights in 1 km squares. The tool reads them when you pick a real site. |
| `grasshopper/` | Python scripts and definitions that read the tool's files into Rhino and Grasshopper. It has its own README. `examples/` holds sample files and pictures. |
| `catalogue/` | Reference cards, recipes and the scripts that check them. It has its own README. The source photographs are not included. |
| `qa/` | The test runners, the test harness and the test sentences. |
| `tools/update-tool.py` | Copies a new build of the tool over `pattern-studio.html`. Run `python tools/update-tool.py <path-to-new-html>`. |

`pattern-studio-presentation.mp4` is the presentation video, at a smaller file size than the original so that it fits here.

## How to run the tests

You need Python 3 and Chrome or Edge. No other packages are needed.

```
python qa/run-qa.py                 # every check
python qa/run-qa.py --group paver   # one group
python qa/run-prompts.py            # the sentences the tool reads without a model
```

The runner makes a copy of the tool with the harness added, opens it in headless Chrome and writes `qa/report.md`. It does not change `pattern-studio.html`. Exit code 0 means all passed, 1 means a check failed, 2 means the tool did not start. If it cannot find the browser, set `QA_CHROME` to the browser's path.

At the last full run on the previous build, a small number of older checks still failed (one in the host group, one in perforated, three in panels, two in flow). They are known and not yet fixed. The tests were not run again on this exact copy.

## What the tool does not do

- Its checks (a wall stands, paving drains, a part fits the sheet, a fixing holds) are first proposals. An engineer must confirm them before anything is built. Fixing sizes and structural sizes are indicative only.
- It does not design joints, fixings, footings or edge details to a finished standard.
- Real site data covers one city only. The building outlines are from 2015, their heights from a 2009 survey, and the ground contours from 2002. Check them against the site as it is now.
- The path slope check uses those levels. It is not a survey.
- Reading a pattern from a photograph gives a proposal, not a measurement.
- The light on tilted tiles and through perforated sheets is drawn with a simple model. It is not a measured material and not a daylight study. Backlighting is drawn, not simulated.
- The hole and web sizes for perforated sheets follow a common rule of thumb, not a supplier's table. Check them with whoever cuts the sheet.
- Reading a description in plain words works best where the tool can reach a language model. Without one it falls back to matching keywords.
- The Grasshopper scripts were tried on the example files only.
- The tests check that things work and fit. They cannot judge whether a design is good.

## Credits

Libraries

- three.js r128, loaded from cdnjs (`cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js`). A copy is in `qa/_vendor/` for the tests. MIT licence.
- The website pages load their typefaces from Google Fonts.

Open data, in the tool's own words

- "City of Vancouver Open Data (parcels, streets, addresses, public trees, 2015 building footprints)"
- "Buildings: 2015 footprints with heights from the 2009 LiDAR; contains information licensed under the Open Government Licence – Vancouver."
- "Ground levels: the city’s open data, 1 m contours of 2002 (Open Government Licence – Vancouver)."
- "Ground levels: federal elevation data (Open Government Licence – Canada)."

Attribution carried over from the earlier README, which asks that it stay with the files

> **Attribution.** Ombrae™, OpticalTile™ and Sculptural Imaging™ are marks of
> Ombrae Studios Inc. and Keith Panel Systems. The tile geometry here was reconstructed from
> dimensions KPS publish (Ø½" or 1" tiles on a 1¼" grid, tilted ~30°, standing ~3 mm proud)
> and from the stated principle that each tile returns a different tone of light.
> **This is not their process and not their software.** Anything built from it needs their
> licence. Keep this notice with the files.
