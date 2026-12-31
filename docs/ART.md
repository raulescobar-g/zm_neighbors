# Apartment art

The map keeps the scale, furnishings and daylight of the two Rooms apartments. The lounge in 1A has pale flooring, a timber sofa, a glass table and a reading corner by the patio. Unit 2B has warmer walnut, a chaise, a work desk and a balcony. The other apartments use the same construction and finishes. The plants and radio equipment in 1B and the instruments in 2A help distinguish the units from the shared landing.

## What is editable

- [Apartment plans](../data/apartments.json) and [architecture](../tools/level.py) describe the measured homes. [Courtyard geometry](../tools/courtyard.py) defines the other pair, the stairs, the gallery and the return flight. Floors are at Z 0 and 192. Interior ceiling heights are 162 and 171 units above the floor.
- [Model sources](../art/models/) are triangulated Wavefront OBJ files. They include geometry adapted from the project’s own Rooms designs at revision `8f626c0` and pieces made for this map. The prints use original abstract designs. The apartment data and art in this repository are self-contained.
- [Model catalog](../art/models.json) groups 147 pieces into 77 props. Each group has a plan pivot in inches, a list of model names and a combined triangle count. Select all parts of one prop in a 3D editor and import together at the same origin, Z up. Leave scale at one. [The MTL](../art/neighbors.mtl) provides editor texture references.
- [Placements and clips](../tools/furnish.py) put 283 model instances into the map. Move a group with `place()` to keep its visible and blocking geometry together. The pivot is on the local floor. OBJ coordinates are already in world units. A quarter turn rotates around Z. The separate clip rectangles use plan inches for their footprint and height. Small fittings, leaves and hanging lights have no individual player clips.
- [Materials](../art/materials.json) connect named surfaces to [TIFFs](../art/textures/). Color swatches and the three original wall prints each have a shared atlas. Normal maps use a DirectX-style green channel. The OBJ material `glass_clear_model` is an editor alias. Models, windows and glazed doors use the installed `t7_glass_plain_translucent` material.

For a quick visual check, look for the sleeping Shiba and green throw on the sofa in 1A, the display on the range timer, and the workstation’s blind cords and woven chair in 2B. An upside-down print or neon furniture often points to an inverted texture coordinate. The rigid OBJ converter changes V to 1 − V.

After editing, run the [source checks](../README.md#build-the-map). Review the [marker positions](markers.md) when moving a wall, machine or door. Check the cabinet doors and furniture overhangs as well as the player clips.

## Local asset conversion

The [converter](../tools/art_assets.py) accepts a single named object per file, positive one-based `v/vt/vn` indices, triangles, unit normals and a `usemtl` name from the catalog or the local glass material. Keep `o` and the filename stem identical. For a re-export, remove extra groups, smoothing statements and editor-specific records. Update the catalog’s combined triangle count. Split large props into pieces sharing one pivot. The current pieces each have at most 9,960 triangles. Subdivide long, narrow trim along its length. The native converter can discard very thin triangles as degenerate, even when they have three distinct corners.

`python tools/stage.py --check` converts in memory. During [installation](INSTALL.md) the same writer prepares rigid XMODEL v7 inputs with a single `tag_origin` bone, clockwise triangle order and per-corner normals and UVs. It wraps each model in a literal LZ4 block and generates the local image, material and XModel entries in one GDT. The TIFF reader checks the dimensions and pixel strips of single-page, little-endian, 8-bit RGB files with uncompressed or Deflate data. Mark sheer materials explicitly in the catalog and use straight-alpha RGBA for the curtain, roller shade and chair mesh. Use power-of-two sides between 16 and 4096 pixels.

Format references include the [Blender CoD binary reader](https://github.com/CoDEmanX/blender-cod/blob/master/io_scene_cod/PyCoD/xbin.py), a [public BO3 asset table](https://github.com/janoantelo7/zm_montecalo/blob/main/source_data/zm_montecalo_assets.gdt) and the [Radiant brush conventions](https://github.com/hetri-courses/mcp-radiant). These are references only. The project build uses Python’s standard library.

## Event models and HUD art

The [shared mesh builder](../tools/event_mesh.py) makes bevels, tapered parts, bent tubing and round profiles for the [mixed](../tools/mixed_props.py), [adverse](../tools/roll_props.py) and [city](../tools/hazard_props.py) events. Work in map units and preserve each pivot. A reel spins around its own center, the tram sits on the rails and a toll arm rotates at its hinge. Moving pieces are separate rigid meshes. The server gives the engine a destination and duration so it can interpolate between script updates.

The [finish assignments](../tools/event_finishes.py) split each mesh by surface at conversion time. Brass, steel, lacquer, rubber, timber, cloth and stone have different highlight widths. Indicator lamps use separate emissive surfaces. The [event textures](../art/events/) combine the credited apartment scans with generated wear, brushed metal, a soft contact patch and a wraparound glass tint. The reflections painted on vehicle glass and the darkening under machine bases are approximations. Transparent effects such as snow, steam and rain have their own UVs and alpha masks.

Each [result card](../art/rolls/) contains a studio render, a title, a short instruction and rarity trim. The illustrated deck uses the in-game prop meshes plus [purpose-built miniatures](../tools/card_details.py) for effects without a single recognizable object. The ball and wheel turn independently during the preview. A settled card uses one HUD element. Food, water, temperature and game scores use separate live numeric fields so changing totals need no new strings.

Five [screen masks](../tools/bake_lenses.py) shape the light falloff during night, Red Moon, fog, snow and the caffeine rush. The snow mask grows ice crystals around the perimeter while individual flakes move through the scene. The masks leave the crosshair area clearer. Time changes and power cuts reuse the same layer so a change of state can fade across the scene. The map keeps its daylight bake throughout.

The [blackjack cards](../tools/playing_cards.py) share one printed sheet. Each rank maps the same rounded mesh to a different face, with a common reverse and edges. Suits are decorative. The dealer uses the rank drawn for the score to select each model. The raised felt keeps the faces clear of the table when the client rounds a resting position to whole units.

### Regenerate the artwork

The game build reads the committed TIFFs using only the Python standard library. The optional authoring steps below use Blender with Cycles, Pillow, NumPy and a local variable Noto Sans font with weight and width axes. Run from the repository root. Replace the font path with your own.

```sh
python3 tools/bake_event_finishes.py
python3 tools/bake_playing_cards.py --font /path/to/NotoSans.ttf
blender --background --factory-startup --python-exit-code 1 --python tools/render_event_art.py
python3 tools/bake_roll_cards.py --font /path/to/NotoSans.ttf
python3 tools/stage.py --check
```

The renders go to `build/roll-icons/`. Keep a full set there for the final bake. For a partial rerender, append `-- M04 M22` to the Blender command to redraw just the slot machine and dice table, or `-- wheel` for the preview. Changing a title, instruction, rarity or score label requires rebaking the cards. The [manifest check](../tools/event_cards.py) rejects stale captions or mismatched art. A mesh change also needs an updated render if that prop appears on a card.

## Permanent cabinets

[The cabinet generator](../tools/cabinet_props.py) creates two painted models. The soda machine has a carousel of eight bottles, twin coils and a raised question mark. The kitchen jukebox has a walnut arch, selector keys, a fluted grille and a grooved record. They use separate clip brushes and appear once each, independent of round effects.

## Malik

[Malik’s authoring source](../tools/malik.py) builds the black Labrador from a 46-joint bind pose, 13,904 weighted vertices and 27,496 triangles. It generates the coat, fur normal and detail atlas, including the orange collar. [The converter](../tools/art_assets.py) writes `nb_malik` as an animated XModel. It checks the skin weights and uses two material slots. The level precaches the dog separately from the rigid scenery.

The [dog setup hook](../gameplay/malik.gsc) sets the model on each native dog actor and clears the fire effect after it becomes visible. The [native dog controller](https://bo3explorer.zeroy.com/__zm__ai__dogs_8gsc_source.html) keeps the original factory, spawn lightning, attack logic, hitbox and last-dog reward. Check the animated model on a native build, including the paws during a run, turning, leaping, biting and death. Mesh validation alone cannot confirm how the installed animations will move the joints.

## Lighting and native checks

[The exporter](../tools/build.py) uses the daytime sky, neutral color lookup, a sun volume, 68 local lights and 30 box reflection probes. Radiant expects a multiplier such as `4x` for the probe resolution. Of the 39 spotlights, 13 cast shadows. Daylight comes through the windows, with cooler fill near the glass and warm overhead fixtures. The bulbs and appliance displays have emissive surfaces. Their light on the surrounding room comes from separate light entities.

In 2B the entry and sideboard turn now use a single capture. Its local plan box runs from `(-6, 105)` to `(188, 203)`, from the floor to the ceiling. This covers the gap at X 139–188 and Y 157–203 beside the robot vacuum. The [map tests](../tests/test_level.py) reconstruct its world bounds from the serialized origin and both size vectors and check the route around the dock. The V3 Windows release completed a high-quality Light bake with local probes. Check reflections and exposure in game by walking past the dock in both directions.

Large props use `clip_full` brushes for bullets, players and zombies. The rigid models use `BulletCollisionLOD=None` to avoid duplicating every visual triangle in the bullet mesh. Leaves, small details and open spaces outside a prop's clip do not stop bullets. Inspect the clips when changing the shape of cover. The desk chairs, lounge chair, ottoman, small end table and glass coffee table have player-only clips up to the ceiling. These clips keep players off surfaces the horde cannot reach while preserving sight lines and gunfire.

[Window passages](../tools/entries.py) add nine outside approaches with their own overhead lighting. The level supplies the sill and player-only barrier. The installed wood receiver supplies the repair interaction, boards and traversal animations. [Runtime models](../tools/art_assets.py) for the draw and cabinets come from four procedural mesh generators. They and Malik are linked as script assets, separate from the static furnishing counts below.

The furniture, railings and landscaping contain 987,370 unique triangles. Counting placed copies gives 2,009,153 before visibility culling, plus structural brushes and stock gameplay assets. The models currently have one detail level. Use APE and a full Light build to check shading, gloss, glass, image orientation, shadows, seams and exposure. Check the native player and zombie hulls against the clips. Profile the gallery and courtyard on a Windows build before deciding which props need lower detail levels. Offline validation cannot measure those results.

The Windows converter initially discarded 237 extremely thin triangles. After subdividing trim and adjusting nearly collinear vertices, the next full conversion discarded three triangles across the rug and sedan. The follow-up link completed with the cached conversions. Inspect the rug edge and car trim in a match when reviewing these models.

## Finish credits

The named source textures below are [Poly Haven CC0 assets](https://polyhaven.com/license). The project uses resized, recolored or channel-adjusted versions. File stems below omit `nb_` and `.tif`.

| Source | Image stems |
| --- | --- |
| [Laminate Floor 02](https://polyhaven.com/a/laminate_floor_02) | `planks`, `floor_n` |
| [Natural Walnut Veneer](https://polyhaven.com/a/natural_walnut_veneer) | `walnut`, `walnut_n`, `sidegrain` |
| [Washed Grey Oak Veneer](https://polyhaven.com/a/washed_grey_oak_veneer) | `grey` |
| [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01) | `oak`, `oak_n`, `walnut_dark`, `walnut_red` |
| [Ash Veneer](https://polyhaven.com/a/ash_veneer) | `ash`, `grain_n` |
| [White Oak Veneer](https://polyhaven.com/a/white_oak_veneer) | `natural`, `honey`, `pecan`, `pale_n` |
| [White Maple Veneer](https://polyhaven.com/a/white_maple_veneer) | `maple` |
| [Trident Maple Bark](https://polyhaven.com/a/trident_maple_bark) | `bark`, `bark_n` |
| [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02) | `slab`, `slab_n` |
| [Brushed Concrete](https://polyhaven.com/a/brushed_concrete) | `concrete`, `concrete_n` |
| [Beige Wall 001](https://polyhaven.com/a/beige_wall_001) | `wall_n` |
| [Rough Linen](https://polyhaven.com/a/rough_linen), [Wool Bouclé](https://polyhaven.com/a/wool_boucle) | `linen_n`, `woven_n` |
| [Waffle Piqué Cotton](https://polyhaven.com/a/waffle_pique_cotton), [Cotton Jersey](https://polyhaven.com/a/cotton_jersey) | `quilt_n`, `stretch_n` |
| [Terry Cloth](https://polyhaven.com/a/terry_cloth), [Brown Leather](https://polyhaven.com/a/brown_leather) | `rug_n`, `hide_n` |

The `stone` finish uses [Marble 019 by ambientCG](https://ambientcg.com/view?id=Marble019) under [CC0](https://docs.ambientcg.com/license/). These licenses cover the named third-party source textures. The remaining colors, patterns and swatches come from Rooms and this project.
