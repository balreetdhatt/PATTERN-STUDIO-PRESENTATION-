# Facade system catalogue

The next phase of Pattern Studio: a parametric 3D facade modeler built from **system cards**. A card describes one documented facade, screen, paver or roof system the way *Flux: Architecture in a Parametric Landscape* (Berman & Kudless) writes its Generative Logic / Process / Matrix spreads:

| Part of a card | What it holds | Flux equivalent |
|---|---|---|
| `host` | the surface and how it is split (courses, grid, Voronoi, chain) | the base wall / site |
| `unit` | the repeated element and its generator | the brick, batten, cell |
| `parameters` | named symbols with values and ranges (`bL = 152 mm`, `d1 = 0°`) | the parameter list beside each matrix drawing |
| `fields` | what varies across the host: image, gradient, radial, noise, sun, attractor, heightfield, programme | "Pattern = Image Map", "Heightfield" |
| `mappings` | field → parameter with a domain `[d1, d2]` and a remap | "Define domain start and end… remap" |
| `fabrication` | method, the rules that bound the parameters, the outputs | the text on robots, bearing, moulds |
| `process` | the numbered build steps | Generative Process |
| `matrix` | named variants, each changing one or two parameters | Generative Matrix |
| `provenance` | pages, photos, which values are printed vs inferred, confidence | the figure numbers |

## Files

- `schema.json` the card schema (JSON Schema 2020-12).
- `cards/*.json` one card per system; the file name is the card id.
- `validate.py` checks every card against the schema and the cross-references. `python catalogue/validate.py` → `validate-report.md`.
- `sources/flux/*.jpg` the photographed book pages the cards were read from (study copies of a book the author owns; not for redistribution).
- `PROGRESS.md` the step list and the exact resume point.

## Cards so far

| id | taxonomy | unit | driver | status in the tool |
|---|---|---|---|---|
| ps-cut-pattern | pattern-studio-native | cut opening | gradient, picture | built |
| ps-ombrae-tiles | pattern-studio-native | hinged disc | picture + design sun | built |
| ps-perforated-image | pattern-studio-native | hole | picture | built |
| gantenbein-winery | stacked-aggregates | rotated brick | rendered image | partial (Brick courses tab) |
| casa-la-roca | stacked-aggregates | translated or rotated block | gradient, radial, image map | partial (Brick courses + Field) |
| church-of-christ-the-worker | stacked-aggregates | brick on sine-wave courses | the host curve | partial (Brick courses on a ruled wave host) |
| mantra-hookah-den | stacked-aggregates | timber chain | diameter curve | planned (late) |
| chi-she-gallery | stacked-aggregates | salvaged brick | attractor + gradient + found-unit data | partial (Brick courses + attractor field) |
| flight-assembled-architecture | stacked-aggregates | foam module | profile | reference |
| berlin-free-university | modular-assemblages | facade panel in two module widths, nested sub-panels | the room programme behind | partial (Pavers: Nested modules) |
| ravensbourne-college | modular-assemblages | four tiles from a 325 mm triangle and θ | aperiodic tiling, cluster openings | planned (tile shapes not fully printed) |
| bloom-game | modular-assemblages | three-slot component | seeds, collision checking | out of scope (Grasshopper) |
| little-island | cellular-clusters | Voronoi column cell | heightfield | partial (Pavers: Voronoi with a uniform grid zone, a height per type) |
| beijing-national-stadium | woven-meshes | tube | programme | reference |
| memorial-murdered-jews | pixelated-fields | stela | site border, nodes, curve, image | partial (Pavers: stack bond, eight heights, the cull) |
| kait-workshop | pixelated-fields | column | point distribution, voids | partial (Pavers: point field of flat columns) |
| rodovre-skyvillage | pixelated-fields | voxel | boundary frame, erosion | reference |
| montreal-biosphere | cellular-clusters | strut | polyhedron subdivision | partial (a triangular lattice on a sphere host) |
| kapsarc | cellular-clusters | hex cell | guide curves, sun | planned |
| aqua-tower | serial-iterations | slab edge | picture, floor values | built (Serial sections) |
| zero-fold-screen | serial-iterations | rib | picture, zero waste | built (Serial sections) |
| foxtel-walls | serial-iterations | rib | picture, two series | partial (Serial sections) |
| roka-akor-bar-wall | serial-iterations | rib | picture, zero waste | built (Serial sections) |
| one-main | serial-iterations | rib | surface | partial (Serial sections) |
| signal-box-auf-dem-wolf | serial-iterations | band | daylight, picture | partial (Serial sections, Twist) |
| taichung-theater | woven-meshes | Voronoi column cell | point placement, floors | reference |
| los-manatiales | emergent-surfaces | hypar vault | radial | planned (Rhino) |
| basento-viaduct | emergent-surfaces | relaxed membrane | gravity, springs | reference |
| confluence-park | emergent-surfaces | catenary petal on Cairo pentagons | the tiling | partial (Cairo pentagons, cut pattern and Pavers) |
| p-wall | emergent-surfaces | dowel field under fabric | image | partial (perforated halftone) |
| stranded-sears-tower | multi-agent-networks | strand | site curves | reference |
| white-noise-white-light | multi-agent-networks | stalk | walker | built (Kinetic units, walker) |
| al-bahar-towers | not-in-flux | umbrella | sun | built (Kinetic units, sun, on a cylinder host) |
| waterloo-international-terminal | serial-iterations | three-pin arc truss per bay | base site curves, bay count | planned (Rhino) |
| henderson-wave-bridge | serial-iterations | rib every 1 m, section f1-f4 | nested cosine waves (A, lambda, dx) | planned (needs a periodic field) |
| mud-frontiers | serial-iterations | printed earth layer toolpath | undulation per layer, twist, scale graph | planned (Serial sections on a cylinder, needs a periodic field) |
| serpentine-pavilion-2002 | woven-meshes | line lattice, solid/void cells | recursion ratios per generation | planned (cut pattern) |
| resolution-wall | modular-assemblages | concrete cube 5/10/20/40 cm | resolution by function | planned (quadtree in Pavers) |
| seat-slug | modular-assemblages | Truchet-like tile on a printed block | tile turn | partial (cut: Truchet arcs) |
| porter-house | modular-assemblages | zinc panel, three widths and three types | stochastic shift in bands | partial (Pavers: Nested modules) |
| 290-mulberry-street | stacked-aggregates | corbelled brick in precast panel | code-limited facets | partial (Brick courses, shift) |
| cirriform | multi-agent-networks | rotating rhomboid crystal | passers-by (web cams) | partial (Kinetic units, walker) |
| windscreen | multi-agent-networks | micro-turbine light | wind | partial (Kinetic units, wind) |
| unseen-current | emergent-surfaces | hanging catenary string (~3,000) | endpoint grids, lengths | out of scope (reference) |
| polymorph | woven-meshes | ceramic knot module (3 types) | triangulated geometry | out of scope (reference) |

## Rules for writing a card

1. Use the book's symbols where it prints them (`bL`, `bH`, `d1`, `d2`, `wc1`, `cNum`). List them in `provenance.printed_values`.
2. Anything the author filled in without a printed value goes in `provenance.inferred`, and `confidence` drops to `mostly-printed` or `inferred`.
3. Every mapping must name a real field and a real parameter; the validator refuses otherwise.
4. A fabrication constraint is `enforced: true` only when code actually clamps or refuses.
5. `pattern_studio.status` says what the tool can do today: built, partial, planned, out-of-scope.
