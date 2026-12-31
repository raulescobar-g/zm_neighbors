# Play or build Apartment Roulette

## Play a Workshop copy

Everyone needs Black Ops III with Zombies installed on Steam. Only map authors need Mod Tools.

1. Open the link from the host while signed into Steam. The map is unlisted. Anyone with the link can open it, so share it with the people you want to invite.
2. Click **Subscribe**. Wait for Steam Downloads to finish. Restart BO3 if it was already open.
3. For solo, choose **Zombies → Solo Game** and pick **Apartment Roulette**. For co-op, have one player open **Zombies → Private Game**, select the map and invite the others. Look for `zm_neighbors` if the game shows internal names.
4. Let BO3 load the default mod when prompted. Custom maps appear in the Zombies map list. [Treyarch's player guide](https://steamcommunity.com/sharedfiles/filedetails/?id=768774420) explains how Workshop downloads and map selection work.

If the map is missing, check that the subscription is on the Steam account currently playing and that the download has finished. If a friend has an older build, close BO3 and let Steam finish the update before starting another lobby.

## Build from source

**Native status** — The base Mod Tools on Windows indexed 342 assets, generated the ground navmesh, exported high-quality lighting and linked the English map. The installed map loaded into 1A with the revised furniture and daylight. The opening wheel landed on Double Points and the stock 2× bonus activated. After the trim repairs, a second full build completed and all 11 installed files matched the fresh package and menu descriptor. See the [playtest checklist](#5-playtest-checklist) for the remaining coverage.

## 1. Make the local template

Use a legitimate Steam installation of Black Ops III with Zombies, the official **Call of Duty Black Ops III – Mod Tools** and Python 3.10 or newer. Install the game and tools in the same Steam library and use a decimal point in Windows regional settings, as specified in [Treyarch’s guide](https://steamcommunity.com/sharedfiles/filedetails/?id=770558798&l=english). The test build used the base tools without the optional Additional Assets download. The installed `docs_modtools` folder is the reference for that tools version. Finish any initial asset database processing.

**Check both installation paths.** In Steam, choose Manage → Browse local files for each application. The game root contains `BlackOps3.exe`. The tools root contains `bin/modlauncher.exe`, `map_source` and `rex/templates`. The two paths may be identical. On [newer Steam installs](https://steamcommunity.com/app/455130/discussions/0/796716542888891348/) the tools folder may end in `455130`. You can keep them separate. The tested procedure leaves both Steam manifests alone.

1. Download or clone the source repository outside the game directory. Open PowerShell in the repository.
2. If the Launcher works, choose **New**, select **ZM Mod Level** and enter exactly **zm_neighbors**. For a split installation where the Launcher cannot find the game, use the template command below instead. Use a fresh level. If that name already contains work, save a separate copy first. The [community mapping guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3737598953) illustrates the Launcher and Radiant workflow.
3. Close APE, Radiant and the Launcher. Stop any compile, link or game session for the level. After template creation, the stager expects the following paths below the Mod Tools root.

```text
map_source/
  zm/zm_neighbors.map
  _prefabs/zm/zm_core/
usermaps/zm_neighbors/
  scripts/zm/zm_neighbors.gsc
  scripts/zm/zm_neighbors.csc
  zone_source/zm_neighbors.zone
```

The installed template supplies the stock scripts, weapon table, round logic, client setup, asset lists and gameplay prefabs. The repository contains references to stock resources and original source. Do not copy game files into the checkout.

## 2. Check and stage

Set `$BO3` to the tools directory containing `map_source` and `rex\templates`. Set `$Game` to the folder with the game executable. Adjust this example to the paths you found in Steam.

```powershell
$Game = 'D:\SteamLibrary\steamapps\common\Call of Duty Black Ops III'
$BO3 = if (Test-Path "$Game 455130\bin\modlauncher.exe") { "$Game 455130" } else { $Game }
py -3 --version
py -3 tools/build.py --check
py -3 tools/stage.py --check
py -3 tools/check_routes.py
py -3 -m unittest discover -s tests -v
```

If you skipped **New** in the Launcher, run these commands once. The first is read-only. The second creates a fresh local level from the seven installed files in `rex/templates/ZM Mod Level`. It generates new map GUIDs and leaves the two PNGs intact. It refuses an existing map, usermap directory or staging backup. Skip both commands if you already have the template.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --new-level
py -3 tools/stage.py --bo3 "$BO3" --new-level --apply
```

With the template ready, preview the complete staging plan.

```powershell
py -3 tools/stage.py --bo3 "$BO3"
```

`stage.py --check` reads the project alone. It checks gameplay bindings and converts the [editable source art](ART.md) to Mod Tools inputs in memory. No extra Python packages are required.

This command performs a **read-only dry run** against the installation. It also checks the template structure, script hooks, zone entries and local prefab references, including the power switch and Mystery Box pair. Review the resolved paths. The stager replaces only the local map, server GSC and zone file. It also needs about 160 MiB for 259 new art files under the root. Leave extra space for the Mod Tools caches and build products.

| Destination | Contents |
| --- | --- |
| `model_export/zm_neighbors/` | 147 rigid furnishing and landscaping models, six roll props and one animated Lab in `.XMODEL_BIN` format |
| `texture_assets/zm_neighbors/` | 104 color and normal maps in TIFF format |
| `source_data/zm_neighbors_props.gdt` | One asset table for the models, materials and images |

A pre-existing file at a new destination stops staging. Keep other projects’ assets separate and check for conflicting `nb_*` asset names in APE. If the dry run succeeds and the paths are correct, apply the same plan.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --apply
```

Before installing, the stager saves all three originals and a SHA-256 manifest under `$BO3\.zm_neighbors-backup\`. The manifest also records the files created for the art. The stager installs the assets before the map, verifies each change and attempts to roll back completed changes on failure. Repeating the same install leaves matching files alone and can repair missing managed files.

**What changes**

- The art map replaces the test room. Its daylight sky, color lookup, sun volume, lights and probes take precedence. Missing world and sun settings and supplemental atmospheric entities come from the local template. The stager removes the demo’s geometry, models, gameplay prefabs, spawners and triggers, then generates the new gameplay layer. The original art map alone cannot run Zombies.
- The GSC preserves stock imports, `zm_usermap` startup, weapon handling and round management. The stager adds the seven [zone connections](https://wiki.modme.co/wiki/black_ops_3/basics/Setting-up-zones.html), a [server-side roll](../gameplay/roulette.gsc) at each round start and an optional [balcony shortcut](../gameplay/circuit.gsc). The client CSC stays untouched.
- The 31 ground risers use `find_flesh` and the template’s zombie factory settings. See [UGX’s spawner guide](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Mapping/Adding-Zombie-Spawners-Risers-and-Window-Barriers). Six purchases use [stock door handling](https://bo3explorer.zeroy.com/__zm__blockers_8gsc_source.html).
- The [Malik script](../gameplay/malik.gsc) schedules the [stock dog controller](https://bo3explorer.zeroy.com/__zm__ai__dogs_8gsc.html) for every sixth round. One [dog factory](https://wiki.modme.co/wiki/black_ops_3/basics/Setting-up-dog-rounds.html) serves 31 dog locations across the seven zones. The zone file includes seven runtime models and their textures for the Lab, ball, cone, two chips, warning ring and crown.

## 3. Inspect the assets and level

Reopen the Mod Tools Launcher and let the asset database update. Check the Launcher output for GDT errors and duplicate names. Use [Asset Property Editor (APE)](https://wiki.gscode.net/docs/launcher/ape) to filter for `zm_neighbors_props`. Inspect the image `nb_i_planks`, material `nb_planks` and model `nb_sofa_01` in the asset preview. Check that the model’s surfaces have the correct materials. The second sofa piece shares the same pivot. See [custom materials](https://wiki.modme.co/wiki/black_ops_3/basics/Custom-materials.html) and [custom models](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Asset-Conversion/Adding-custom-models) for the local workflow.

If the GDT is missing, check that the Launcher and the stager use the same installation and that the file is directly under `source_data`. If an asset fails conversion, check its source path, material slots, image semantics and the first APE error. Keep changes in the project’s [catalogs and converter](ART.md) for repeat builds. Saving the installed GDT in APE may rewrite it and will cause the restore check to flag a local edit.

Open the staged map from the Launcher. The generated file should have a single worldspawn, a sky shell, sun, Umbra and FPS volumes, four initial players and four respawn structs, seven zone groups, two full stair flights, twelve `zombie_door` triggers paired across six doors and one `nb_return` brushmodel. Use the entity list to inspect objects by targeting name.

- Check the two stacked apartments on each wing. Ground floors are at Z 0 and upper floors at Z 192. Each flight has 20 treads with a 9-unit run and a rise of 9 or 10 units. Check the underside of the common landing and the fire escape landing at the garage.
- Confirm `skybox_default_day`, `default_day`, `luts_t7_default` and `t7_glass_plain_translucent` resolve. Check for daylight through the windows, visible grain on the pale planks and walnut, normal map orientation, reflections and exposure in all rooms. Verify that the Umbra volume covers the reachable space.
- Inspect the 283 model placements with clip brushes visible. Check the scale and pivots of the car, chair, foliage and other resized props. Walk around the sofa, the kitchen island, the plant tables and the car. Check for invisible obstacles and shadow seams between model parts.
- Check the Sheiva and Kuda outlines, all four perk machine fronts, power switch, Pack-a-Punch and Mystery Box. Their actual local origins, trigger sizes, facing and collision are installation-dependent. Each should be visible and usable from clear floor. See [local alignment overrides](#local-alignment-overrides) below.
- Search for `nb_device_1` through `nb_device_5`. Each trigger should be in front of its electronic prop. Verify there is only one starting chest with a matching animated barrier, as required by the [stock box logic](https://bo3explorer.zeroy.com/__zm__magicbox_8gsc_source.html).
- If you save edits in Radiant, the stager will detect the changes. Keep your edits separately before resetting the template.

## 4. Compile and launch

### Build from PowerShell

After **staging**, close the game, Launcher, Radiant and APE. Stay signed into the Windows desktop. The [Windows build helper](../tools/build_windows.py) uses the local asset database, compiler, lighting exporter and linker. Run the first command for a read-only preview, then use the second to build and install.

```powershell
py -3 tools/build_windows.py --bo3 "$BO3" --game "$Game"
py -3 tools/build_windows.py --bo3 "$BO3" --game "$Game" --apply
```

The default is high lighting quality and English. For faster iteration use `--quick`. Use `--language` for another installed game language and repeat any `--prefabs` override used with the stager. If Radiant asks to save the generated map after exporting, choose **No**. Keep the window open until the linker finishes. Logs go in `build/native` in the source checkout. The helper checks the staged inputs, return codes, log errors, fresh map, navmesh, lighting and fastfile outputs, then compares the local package files by SHA-256. See the manual workflow below if a different tools version produces other filenames.

With separate Steam directories, the helper flushes each copied file to disk and verifies the new package before moving an existing recognized local copy to `$Game\.zm_neighbors-previous\<timestamp>\zm_neighbors`. Extra files, incomplete builds and changes during the build stop the swap. To revert, close BO3, move the current `zm_neighbors` folder out of `$Game\usermaps`, then move the retained folder back in. With a shared tools and game directory, the official tools write directly into the playable folder. Back up its `zone` subdirectory before a new build if you need to keep the previous output. Existing menu metadata there is preserved.

The linker sometimes exits with an error after reporting completed conversions with dropped vertices, or fails to finish its localized child process. In those cases the helper checks the inputs again and retries the link once. Review both logs. Installation still requires a successful exit, fresh output and package verification. For English, both the main and localized fastfiles must be freshly written. The English Windows build completed on the second link after a dropped-vertex warning. Automated tests also cover a failed retry and stale output from either fastfile. After a successful install, skip to [Start a match](#start-a-match).

### Manual build

In Mod Tools Launcher select **zm_neighbors**, enable **Compile** (Full), **Light**, and **Link**, then select **Build**. Use a lower lighting quality for iteration and increase it for final checks. Resolve the first meaningful compiler or linker error before continuing. The [Launcher build reference](https://icegrenade.co.uk/guides?s=linker-building) explains which stages are needed after a change. Re-link after GSC-only changes. Recompile, light and link after geometry changes.

When building from a terminal, follow [Treyarch’s Launcher](https://github.com/TreyarchGames/ModLauncher/blob/master/mlMainWindow.cpp). Run each executable from its own directory. In particular, `cod2map64.exe` needs the settings in `bin` to build ground navigation. Check that the build wrote a nonempty `zm_neighbors_navmesh.hkt` and `zm_neighbors.led` under `share/raw/maps/zm`. The flying-unit navigation volume can be empty. Run Radiant in a signed-in Windows desktop session. If it asks to save the generated source after a successful lighting export, keep the staged source unchanged unless you intentionally made edits.

<details>
<summary>PowerShell build commands for separate Steam folders</summary>

Run these in a signed-in Windows desktop session after staging. The example uses high lighting quality and English. For a quick iteration, replace `+high` with `+low`. Use the game’s installed language. The environment settings apply to this PowerShell session.

```powershell
$env:TA_GAME_PATH = "$BO3\"
$env:TA_TOOLS_PATH = "$BO3\"
$env:TA_LOCAL_ASSET_CACHE = "$BO3\share\assetconvert\"
$Source = "$BO3\map_source\zm\zm_neighbors.map"
$Bsp = "$BO3\share\raw\maps\zm\zm_neighbors.d3dbsp"

Push-Location "$BO3\gdtdb"
try {
    & .\gdtdb.exe /update
    if ($LASTEXITCODE) { throw "Database update failed" }
} finally { Pop-Location }

Push-Location "$BO3\bin"
try {
    & .\cod2map64.exe -platform pc -navmesh -navvolume -loadFrom $Source $Bsp
    if ($LASTEXITCODE) { throw "Map compile failed" }
    $argsLighting = '-ledSilent +high +localprobes +forceclean +recompute "' + $Source + '"'
    $light = Start-Process .\radiant_modtools.exe -WorkingDirectory "$BO3\bin" -ArgumentList $argsLighting -Wait -PassThru
    if ($light.ExitCode) { throw "Inspect the lighting output" }
    & .\linker_modtools.exe -language english -modsource zm_neighbors
    if ($LASTEXITCODE) { throw "Inspect the linker output before installing" }
} finally { Pop-Location }
```

Check the timestamps on the exported lighting, ground mesh and fastfiles. The first conversion can warn about small triangles in the detailed models. Check the actual surface and linker diagnostic before continuing. Confirm that `nb_malik` appears in the first mesh conversion or in the APE database on a cached build.

</details>

**If the tools and game share one folder**, choose **Run** in the Launcher. **If Steam created separate folders**, close BO3 and copy the complete linked `zone` folder to the game on this PC. Keep its language files, images and `snd` subdirectories together. This example stops if it finds an existing local map.

```powershell
$Built = Join-Path $BO3 'usermaps\zm_neighbors\zone'
$Local = Join-Path $Game 'usermaps\zm_neighbors'
if ($BO3 -ne $Game) {
    if (Test-Path $Local) { throw "Preserve the existing map at $Local before replacing it." }
    foreach ($file in 'zm_neighbors.ff','zm_neighbors.xpak') {
        if (-not (Test-Path "$Built\$file" -PathType Leaf)) { throw "Missing $file. Check the link output." }
    }
    New-Item -ItemType Directory -Path $Local -Force | Out-Null
    Copy-Item -LiteralPath $Built -Destination $Local -Recurse
}
$Info = Join-Path $Local 'usermap.info'
if (!(Test-Path -LiteralPath $Info)) {
    [IO.File]::Copy((Resolve-Path '.\gameplay\usermap.info').Path, $Info, $false)
}
```

The [map descriptor](../gameplay/usermap.info) sits next to the `zone` folder in the game installation. It supplies a title, a description and a four-player limit for [local map selection](https://steamcommunity.com/sharedfiles/filedetails/?id=3737598953). Leave existing metadata alone if you have customized it.

### Start a match

With Steam open, start a local match from PowerShell. If Steam asks about custom arguments, check that they match the two map options below.

```powershell
Start-Process -FilePath "$Game\BlackOps3.exe" -WorkingDirectory $Game -ArgumentList '+set fs_game zm_neighbors +devmap zm_neighbors'
```

For a co-op test, first install the same build on each PC. Launch BO3 normally, open **Zombies → Private Game** and look for **Apartment Roulette** or **zm_neighbors** in map selection. Invite the other players after selecting the map. [Treyarch’s guide](https://steamcommunity.com/sharedfiles/filedetails/?id=768774420) describes the separate map list and Mods menu. The local build has no Workshop download. Only the direct solo launch has been verified.

The playable copy is independent of the staged source when the folders are separate. For manual updates, move the previous local `zm_neighbors` folder to a safe location outside `usermaps` and repeat the copy. To remove that copy, close BO3 and move only that local map folder out of `usermaps`. The [template restore](#restore-or-update) operates in the tools root.

Test first with developer logging enabled if available. Look for undefined functions, missing assets, invalid entities, light leaks, missing probes and navigation errors. The [console reference](https://icegrenade.co.uk/guides?s=console-commands) describes local developer mode. Keep generated fastfiles and other build output on the build machine.

The solo build logged missing lookups for the map-specific media table, vision preset, network baseline and flying navigation volume. The map uses shared template media, local daylight and ground enemies. These messages did not stop the match from loading. Check any script exception, client field mismatch or missing `nb_*` asset separately.

## 5. Playtest checklist

The first live test of the 42-event wheel used normal solo rules. It confirmed the opening spin, the power-up and game over after the idle player was downed. The game log contained no script exceptions. Earlier tests of the round controller reached wave 16 with accelerated clears and confirmed Malik on 6 and 12. A separate test forced the six purchases, power and five circuit nodes. Scripted MR6 fire registered six Lab kills. Forced purchases skipped the debit. The release scripts contain no automatic wave clears or invulnerability.

1. **Solo start.** Spawn in the lounge of 1A. Verify a useful opening roll, Quick Revive, the first wall buy, score changes, ammunition and round progression. Expect one roll on round 5, doubles on 10, 15 and 20 and a triple on 21.
2. **Progression.** Try both first purchases in separate matches. Check insufficient points, the exact debit, simultaneous purchase attempts, panel motion and two-way traversal. Verify that glass blocks movement before purchase, the whole three-panel partition retracts together and ground-floor doors stay clear of the apartments above. The [door table](markers.md) lists the costs.
3. **AI.** Check zombies rise and chase in each occupied zone. Test both sides of every door, the undercroft, narrow bathroom entries, around the car and both stairs. Watch for stuck or invisible final zombies. Inspect the native navmesh where an actor stalls. The offline walkability approximation cannot certify AI pathing.
4. **Machines.** Check the second wall buy, garden Juggernog, Speed Cola in 1B, Double Tap and the closet Mystery Box in 2B, garage power and Pack-a-Punch. Confirm purchase/upgrade and re-buy behavior, validation of points and power, and a usable box throughout the match.
5. **Optional shortcut.** Before power, verify resets and the fire escape are locked. After power, approach the wrong device and verify the clue. Reset the range timer, 1A TV, 1B radio, 2A amplifier and 2B TV in sequence. The garage shutter should open once for everyone. The route must work both ways for players and zombies.
6. **Malik.** Watch the transition from round five into six, then from six to seven. Check for the black Labs, the shared roll, pathing in each unlocked area, a final Max Ammo and a return to regular zombies. Repeat on twelve. Verify that round thirty stacks the triple roll with the Lab wave.
7. **Co-op.** Check four distinct spawns, revives, round respawns, teammates on different floors, a disconnect between resets and two players using the same device at once. Repeat without developer settings and confirm a new match resets all doors and devices.
8. **Performance.** Profile the view across the gallery, through the windows and down the fire escape with a full wave. Check split models for pop-in, texture streaming, light and probe costs, and native visibility culling. Tune LODs and visibility against measured frame times.
9. **Rolls.** Compare results to [the event list](ROLLS.md). Verify the team sees the same tier, title and tip. Check that two timed bonuses show independent clocks, that downed players are skipped and that nothing persists after round end except native effects and earned rewards or costs. Test a roll with an empty wallet and a nearly empty magazine.
10. **Horde.** Check running speeds after risers emerge and a new zombie spawns mid-round. Check the crowned boss and health meter, stock hit detection under a cone, a headshot bonus and a normal attack. Verify Kingpin pays once and that dying in the last second of a wave cannot leak a bar or attachment.
11. **Props.** Check balls and gold chips for shared awards, 15-second expiry and blocked collection through walls. Ordinary Malik rounds get one ball. Fetch increases that to three. Red chips should rise at players or kills. Check that the moving warning ring matches the flat-floor hit radius and that both floors and solid cover block the penalty. Test clustered Meltdown hits, Vortex movement on stairs and revives next to a hazard.

## Local alignment overrides

The stager resolves stock prefab names from the template or `map_source/_prefabs/zm/zm_core`. It accepts a complete local starting chest or the local template’s stamped use point and matching barrier. The tested base package ships a display stand in `buyable_magic_box_start.map`. For that layout the stager selects just the `start_chest` pair from the installed `zm_giant/script/zm_giant_magicboxes.map` and references the matching wood platform from `zm_giant/geo`. All of that data stays on the build PC.

If the local tools lack a complete starting chest, create a local prefab from the intact stock setup in Radiant and point `box` at it. Use a single `treasure_chest_use` struct paired with its matching `*_zbarrier`. The stock power prefab must contain `use_elec_switch`.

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

Close APE, Radiant, the Launcher and the game. Preview restoration, then restore the three original files and remove the unchanged art files recorded in the manifest.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --restore
py -3 tools/stage.py --bo3 "$BO3" --restore --apply
```

- **Changing builds.** Restore first. Update the repository or the local alignment file, dry run again, then apply. Restoration works without the project art or stock prefabs. It leaves the backup, untracked files, empty directories and native build caches in place. Restart the Launcher to refresh the database.
- **Local edits.** Staging and restoration stop if a managed file has been edited. Preserve the edits separately. For a changed generated asset such as an APE-saved GDT, move the edited file to safety outside the tools tree and retry the restore dry run. For a changed map, GSC or zone file, preserve it and copy the corresponding verified original from `.zm_neighbors-backup` to the location above before retrying. Keep the manifest intact.
- **Interrupted run.** A stale `.zm_neighbors-stage.lock` directory may remain in the tools root. Once no stager is running, remove only that empty lock directory. Retry the restore dry run. Each live file can still be in its original or staged state.
- **Unexpected template or checksum error.** Verify the root, name and templates. Preserve all copies before any manual recovery. Never use a damaged backup to overwrite edits. Generate a fresh stock template in a separate clean setup if necessary.

The installer never invokes the game, uploads a build or changes account settings.
