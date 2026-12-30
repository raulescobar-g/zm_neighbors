# Apartment art

The map keeps the scale, furnishings and daylight of the two Rooms apartments. Raul’s lounge has pale flooring, a timber sofa, a glass table and a reading corner by the patio. Eddie’s has warmer walnut, a chaise, a work desk and a balcony. The other apartments use the same construction and finishes. Maya’s plants and radio equipment and Luis’s instruments help distinguish the units from the shared landing.

## What is editable

- [Apartment plans](../data/apartments.json) and [architecture](../tools/level.py) describe the measured homes. [Courtyard geometry](../tools/courtyard.py) defines the other pair, the stairs, the gallery and the return flight. Floors are at Z 0 and 192. Interior ceiling heights are 162 and 171 units above the floor.
- [Model sources](../art/models/) are triangulated Wavefront OBJ files. They include geometry adapted from the project’s own Rooms designs at revision `8f626c0` and pieces made for this map. The prints use original abstract designs. The apartment data and art in this repository are self-contained.
- [Model catalog](../art/models.json) groups 129 pieces into 77 props. Each group has a plan pivot in inches, a list of model names and a combined triangle count. Select all parts of one prop in a 3D editor and import together at the same origin, Z up. Leave scale at one. [The MTL](../art/neighbors.mtl) provides editor texture references.
- [Placements and clips](../tools/furnish.py) put 255 model instances into the map. Move a group with `place()` to keep its visible and blocking geometry together. The pivot is on the local floor. OBJ coordinates are already in world units. A quarter turn rotates around Z. The separate clip rectangles use plan inches for their footprint and height. Small fittings, leaves and hanging lights have no individual player clips.
- [Materials](../art/materials.json) connect named surfaces to [TIFFs](../art/textures/). The catalog supplies diffuse and optional normal maps to APE. Color swatches share one atlas. The normal images have a DirectX-style green channel. Glass uses the installed `glass_clear` brush material and `glass_clear_model` model material.

After editing, run the [source checks](../README.md#build-the-map). Review the [marker positions](markers.md) when moving a quest device, wall, machine or door. Check the cabinet doors and furniture overhangs as well as the player clips.

## Local asset conversion

The [converter](../tools/art_assets.py) accepts a single named object per file, positive one-based `v/vt/vn` indices, triangles, unit normals and a `usemtl` name from the catalog or the local glass material. Keep `o` and the filename stem identical. For a re-export, remove extra groups, smoothing statements and editor-specific records. Update the catalog’s combined triangle count. Split large props into pieces sharing one pivot. The current pieces each have at most 9,800 triangles.

`python tools/stage.py --check` converts in memory. During [installation](INSTALL.md) the same writer prepares rigid XMODEL v7 inputs with a single `tag_origin` bone, clockwise triangle order and per-corner normals and UVs. It wraps each model in a literal LZ4 block and generates the local image, material and XModel entries in one GDT. The TIFF reader checks the dimensions and pixel strips of single-page, little-endian, 8-bit RGB files with uncompressed or Deflate data. Use power-of-two sides between 16 and 4096 pixels.

Format references include the [Blender CoD binary reader](https://github.com/CoDEmanX/blender-cod/blob/master/io_scene_cod/PyCoD/xbin.py), a [public BO3 asset table](https://github.com/janoantelo7/zm_montecalo/blob/main/source_data/zm_montecalo_assets.gdt) and the [Radiant brush conventions](https://github.com/hetri-courses/mcp-radiant). These are references only. The project build uses Python’s standard library.

## Lighting and native checks

[The exporter](../tools/build.py) uses the daytime sky, neutral color lookup, a sun volume, 35 local lights and 19 box reflection probes. Interior fill lights are warm white, with cooler fill near the windows. There are no scripted changes to night lighting.

The source includes 793,295 unique model triangles. Counting placed copies gives 1,722,125 before visibility culling, plus the structural brushes and stock gameplay assets. The models currently have one detail level. Use APE and a full Light build to check shading, gloss, glass, image orientation, shadows, seams and exposure. Check the native player and zombie hulls against the clips. Profile the gallery and courtyard on a Windows build before deciding which props need lower detail levels. Offline validation cannot measure those results.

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
