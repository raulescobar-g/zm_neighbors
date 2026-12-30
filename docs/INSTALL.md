# Build Neighbors in Black Ops III Mod Tools

**Native status** — Source conversion and staging have been tested offline. This project has not been built in APE, compiled, linked or played in Black Ops III. A maintainer with the Windows game and Mod Tools must verify asset conversion, stock prefabs, lighting, navigation, performance and multiplayer behavior.

## 1. Make the local template

Use a legitimate Steam installation of Black Ops III with Zombies, the official **Call of Duty Black Ops III – Mod Tools** and Python 3.10 or newer. Install the game and tools in the same Steam library and use a decimal point in Windows regional settings, as specified in [Treyarch’s guide](https://steamcommunity.com/sharedfiles/filedetails/?id=770558798&l=english). The installed `docs_modtools` folder is the reference for that tools version. Finish any initial asset database processing.

1. Download or clone the source repository outside the game directory. Open PowerShell in the repository.
2. In the Mod Tools Launcher, choose **New**, select **ZM Mod Level** and enter exactly **zm_neighbors**. Use a fresh level. If that name already contains work, save a separate copy first. The [community mapping guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3737598953) illustrates the Launcher and Radiant workflow.
3. Close APE, Radiant and the Launcher. Stop any compile, link or game session for the level. The stager expects the following paths below the Mod Tools root.

```text
map_source/
  zm/zm_neighbors.map
  _prefabs/zm/zm_core/
usermaps/zm_neighbors/
  scripts/zm/zm_neighbors.gsc
  scripts/zm/zm_neighbors.csc
  zone_source/zm_neighbors.zone
```

The Launcher supplies the stock scripts, weapon table, round logic, client setup, asset lists and gameplay prefabs. The repository contains references to stock resources and original source. Do not copy game files into the checkout.

## 2. Check and stage

Set `$BO3` to the directory containing **both** `map_source` and `usermaps`. If the tools are installed under a different directory name, use the folder containing the newly generated files. The example path below is illustrative.

```powershell
$BO3 = 'C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops III'
py -3 --version
py -3 tools/build.py --check
py -3 tools/stage.py --check
py -3 tools/check_routes.py
py -3 -m unittest discover -s tests -v
py -3 tools/stage.py --bo3 "$BO3"
```

`stage.py --check` reads the project alone. It checks gameplay bindings and converts the [editable source art](ART.md) to Mod Tools inputs in memory. No extra Python packages are required.

The last command performs a **read-only dry run** against the installation. It also checks the template structure, script hooks, zone entries and local prefab references, including the power switch and Mystery Box pair. Review the resolved paths. The stager replaces only the local map and GSC. It also needs about 119 MiB for 205 new art files under the root. Leave extra space for the Mod Tools caches and build products.

| Destination | Contents |
| --- | --- |
| `model_export/zm_neighbors/` | 129 rigid `.XMODEL_BIN` inputs |
| `texture_assets/zm_neighbors/` | 75 color and normal maps in TIFF format |
| `source_data/zm_neighbors_props.gdt` | One asset table for the models, materials and images |

A pre-existing file at a new destination stops staging. Keep other projects’ assets separate and check for conflicting `nb_*` asset names in APE. If the dry run succeeds and the paths are correct, apply the same plan.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --apply
```

Before installing, the stager saves both originals and a SHA-256 manifest under `$BO3\.zm_neighbors-backup\`. The manifest also records the files created for the art. The stager installs the assets before the map, verifies each change and attempts to roll back completed changes on failure. Repeating the same install leaves matching files alone and can repair missing managed files.

**What changes**

- The art map replaces the test room. Its daylight sky, color lookup, sun volume, lights and probes take precedence. Missing world and sun settings and supplemental atmospheric entities come from the local template. The stager removes the demo’s geometry, models, gameplay prefabs, spawners and triggers, then generates the new gameplay layer. The original art map alone cannot run Zombies.
- The map GSC retains the stock imports, `zm_usermap` startup, weapons callback and round manager. The stager disables dog rounds before startup, inserts the seven [adjacency links](https://wiki.modme.co/wiki/black_ops_3/basics/Setting-up-zones.html) in the stock zone callback and starts the original [Service Call script](../gameplay/circuit.gsc). The script is appended to the same map GSC, so the existing [zone manifest](https://icegrenade.co.uk/guides?s=zone-files) and CSC remain unchanged.
- The map uses ground risers with `find_flesh` and the template’s local zombie factory settings. See [UGX’s spawner guide](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Mapping/Adding-Zombie-Spawners-Risers-and-Window-Barriers). The six purchases use [stock door handling](https://bo3explorer.zeroy.com/__zm__blockers_8gsc_source.html). The return has a separate quest-controlled shutter.

## 3. Inspect the assets and level

Reopen the Mod Tools Launcher and let the asset database update. Check the Launcher output for GDT errors and duplicate names. Use [Asset Property Editor (APE)](https://wiki.gscode.net/docs/launcher/ape) to filter for `zm_neighbors_props`. Inspect the image `nb_i_planks`, material `nb_planks` and model `nb_sofa_01` in the asset preview. Check that the model’s surfaces have the correct materials. The second sofa piece shares the same pivot. See [custom materials](https://wiki.modme.co/wiki/black_ops_3/basics/Custom-materials.html) and [custom models](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Asset-Conversion/Adding-custom-models) for the local workflow.

If the GDT is missing, check that the Launcher and the stager use the same installation and that the file is directly under `source_data`. If an asset fails conversion, check its source path, material slots, image semantics and the first APE error. Keep changes in the project’s [catalogs and converter](ART.md) for repeat builds. Saving the installed GDT in APE may rewrite it and will cause the restore check to flag a local edit.

Open the staged map from the Launcher. The generated file should have a single worldspawn, a sky shell, sun, Umbra and FPS volumes, four initial players and four respawn structs, seven zone groups, two full stair flights, six `zombie_door` triggers and one `nb_return` brushmodel. Use the entity list to inspect objects by targeting name.

- Check the two stacked apartments on each wing. Ground floors are at Z 0 and upper floors at Z 192. Each flight has 20 treads with a 9-unit run and a rise of 9 or 10 units. Check the underside of the common landing and the fire escape landing at the garage.
- Confirm `skybox_default_day`, `default_day`, `luts_t7_default`, `glass_clear` and `glass_clear_model` resolve. Check for daylight through the windows, visible grain on the pale planks and walnut, normal map orientation, reflections and exposure in all rooms. Verify that the Umbra volume covers the reachable space.
- Inspect the 255 model placements with clip brushes visible. Check the scale and pivots of the car, chair, foliage and other resized props. Walk around the sofa, the kitchen island, the plant tables and the car. Check for invisible obstacles and shadow seams between model parts.
- Check the Sheiva and Kuda outlines, all four perk machine fronts, power switch, Pack-a-Punch and Mystery Box. Their actual local origins, trigger sizes, facing and collision are installation-dependent. Each should be visible and usable from clear floor. See [local alignment overrides](#local-alignment-overrides) below.
- Search for `nb_device_1` through `nb_device_5`. Each trigger should be in front of its electronic prop. Verify there is only one starting chest with a matching animated barrier, as required by the [stock box logic](https://bo3explorer.zeroy.com/__zm__magicbox_8gsc_source.html).
- If you save edits in Radiant, the stager will detect the changes. Keep your edits separately before resetting the template.

## 4. Compile and launch

In Mod Tools Launcher select **zm_neighbors**, enable **Compile** (Full), **Light**, and **Link**, then select **Build**. Use a lower lighting quality for iteration and increase it for final checks. Resolve the first meaningful compiler or linker error before continuing. Use **Run** in the Launcher to load the local map. The [Launcher build reference](https://icegrenade.co.uk/guides?s=linker-building) explains which stages are needed after a change. Re-link after GSC-only changes. Recompile, light and link after geometry changes.

Test first with developer logging enabled if available. Look for undefined functions, missing assets, invalid entities, light leaks, missing probes and navigation errors. The [console reference](https://icegrenade.co.uk/guides?s=console-commands) describes local developer mode. Keep generated fastfiles and other build output on the build machine.

## 5. Playtest checklist

1. **Solo start.** Spawn in Raul’s living room. Verify the opening message, Quick Revive, first wall buy, point awards, ammunition, round progression and safe first wave. Continue through several rounds, including the usual dog-round window.
2. **Progression.** Try both first purchases in separate matches. Check insufficient points, the exact debit, simultaneous purchase attempts, panel motion and two-way traversal. Verify that glass blocks movement before purchase, the whole three-panel partition retracts together and ground-floor doors stay clear of the apartments above. The [door table](markers.md) lists the costs.
3. **AI.** Check zombies rise and chase in each occupied zone. Test both sides of every door, the undercroft, narrow bathroom entries, around the car and both stairs. Watch for stuck or invisible final zombies. Inspect the native navmesh where an actor stalls. The offline walkability approximation cannot certify AI pathing.
4. **Machines.** Check the second wall buy, garden Juggernog, Maya’s Speed Cola, Eddie’s Double Tap, the upstairs Mystery Box, garage power and Pack-a-Punch. Confirm purchase/upgrade and re-buy behavior, validation of points and power, and a usable box throughout the match.
5. **Quest.** Before power, verify resets and the fire escape are locked. After power, approach the wrong device and verify the clue. Reset the range timer, Raul’s TV, Maya’s radio, Luis’s amp and Eddie’s TV in sequence. The garage shutter should open once for everyone. The route must work both ways for players and zombies.
6. **Co-op.** Check four distinct spawns, revives, round respawns, teammates on different floors, a disconnect between resets and two players using the same device at once. Repeat without developer settings and confirm a new match resets all doors and devices.
7. **Performance.** Profile the view across the gallery, through the windows and down the fire escape with a full wave. Check split models for pop-in, texture streaming, light and probe costs, and native visibility culling. Tune LODs and visibility against measured frame times.

## Local alignment overrides

The stager resolves stock prefab names from the template or `map_source/_prefabs/zm/zm_core`. It also accepts a complete local starting chest, or the local template’s stamped use point and matching barrier. If your installation lacks a complete starting chest, create a local prefab from the intact stock setup in Radiant and point `box` at it. Use a single `treasure_chest_use` struct paired with its matching `*_zbarrier`. The stock power prefab must contain `use_elec_switch`.

For different local filenames or pivots, make a JSON file outside the repository. These examples show the format and do not ship any assets.

```json
{
  "power": {"model":"_prefabs/zm/zm_core/power_switch.map","yaw":90,"offset":[0,0,0]},
  "wallbuy_1": {"yaw":-90,"offset":[0,0,-52]}
}
```

`model` is relative to `map_source` and must be under `_prefabs`. Use forward slashes. `yaw` replaces the default angular correction in degrees and is added to the placement yaw. `offset` replaces the default translation in marker-local coordinates (forward, left, up). The wall-buy correction lowers the chest-height chalk marker to the prefab’s floor pivot. Other roles default to zero translation. The provisional front-axis corrections live in [stage_map.py](../tools/stage_map.py).

Valid keys are `quick_revive`, `juggernog`, `speed_cola`, `double_tap`, `power`, `pap`, `wallbuy_1`, `wallbuy_2` and `box`. Supply the same override file to dry run and apply.

```powershell
$Overrides = Join-Path $HOME 'neighbors-prefabs.json'
py -3 tools/stage.py --bo3 "$BO3" --prefabs "$Overrides"
py -3 tools/stage.py --bo3 "$BO3" --prefabs "$Overrides" --apply
```

## Restore or update

Close APE, Radiant, the Launcher and the game. Preview restoration, then restore the two original files and remove the unchanged art files recorded in the manifest.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --restore
py -3 tools/stage.py --bo3 "$BO3" --restore --apply
```

- **Changing builds.** Restore first. Update the repository or the local alignment file, dry run again, then apply. Restoration works without the project art or stock prefabs. It leaves the backup, untracked files, empty directories and native build caches in place. Restart the Launcher to refresh the database.
- **Local edits.** Staging and restoration stop if a managed file has been edited. Preserve the edits separately. For a changed generated asset such as an APE-saved GDT, move the edited file to safety outside the tools tree and retry the restore dry run. For a changed map or GSC, preserve it and copy the corresponding verified original from `.zm_neighbors-backup` to the location above before retrying. Keep the manifest intact.
- **Interrupted run.** A stale `.zm_neighbors-stage.lock` directory may remain in the tools root. Once no stager is running, remove only that empty lock directory. Retry the restore dry run. Either live file can still be in its original or staged state.
- **Unexpected template or checksum error.** Verify the root, name and templates. Preserve all copies before any manual recovery. Never use a damaged backup to overwrite edits. Generate a fresh stock template in a separate clean setup if necessary.

The installer never invokes the game, uploads a build or changes account settings.
