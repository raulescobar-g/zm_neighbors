# Play or build Apartment Roulette

## Play a Workshop copy

Everyone needs Black Ops III with Zombies installed on Steam. Only map authors need Mod Tools.

1. Open the link from the host while signed into Steam. The map is unlisted. Anyone with the link can open it, so share it with the people you want to invite.
2. Click **Subscribe**. Wait for Steam Downloads to finish. Restart BO3 if it was already open.
3. For solo, choose **Zombies → Solo Game** and pick **Apartment Roulette**. For co-op, have one player open **Zombies → Private Game**, select the map and invite the others. Look for `zm_neighbors` if the game shows internal names.
4. Let BO3 load the default mod when prompted. Custom maps appear in the Zombies map list. [Treyarch's player guide](https://steamcommunity.com/sharedfiles/filedetails/?id=768774420) explains how Workshop downloads and map selection work.

If the map is missing, check that the subscription is on the Steam account currently playing and that the download has finished. If a friend has an older build, close BO3 and let Steam finish the update before starting another lobby.

**Checking your version.** In the Steam library that holds BO3, open `steamapps/workshop/content/311210/<item number>/workshop.json`. Use the number at the end of the host’s link. The current description starts with `Event update.` The earlier V3 build starts with `V3 playtest`. In a match, the first draw on round 2 should show a spinning wheel and an illustrated card.

If Steam has the update but the game still loads an older build, check for a second `usermaps/zm_neighbors` in the BO3 game folder. With BO3 closed, move any older local copy outside `usermaps` and keep it as a backup. Leave Steam’s downloaded files in place.

## Build from source

This source build uses the stock Zombies round controller. Installing it locally is independent of the Workshop copy. If you previously staged a build, [restore the template](#restore-or-update) before staging this one.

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

For a private build with audio, [prepare the optional jukebox library](#jukebox) before staging. A clean checkout needs no music files.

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

The **read-only dry run** with `--bo3` checks the template structure, script hooks, zone entries and local prefab references, including the power switch and Mystery Box pair. Review the resolved paths. The stager manages the local map, server GSC, client CSC, zone declarations and sound configuration. It also checks the common weapon references and prepares the map’s art, weapon and optional audio files. Leave extra space for the Mod Tools caches and build products.

| Destination | Contents |
| --- | --- |
| `model_export/zm_neighbors/` | 147 rigid scenery models and the models used by the game scripts in `.XMODEL_BIN` format |
| `texture_assets/zm_neighbors/` | Apartment finishes, event textures, illustrated draw cards, wheel frames and displays in TIFF format |
| `source_data/zm_neighbors_props.gdt` | Models, materials and images, including the animated Labrador |
| `source_data/zm_neighbors_weapons.gdt` | Four new weapons, four upgrades and four original HUD images |
| `usermaps/zm_neighbors/gamedata/weapons/zm/zm_neighbors_weapons.csv` | Additional [Mystery Box registrations](WEAPONS.md) |
| `sound_assets/zm_neighbors/` | Optional audio from the [local jukebox library](#jukebox) |
| `share/raw/sound/aliases/nb_neighbors_jukebox.csv` | Generated only with local tracks, using the installed tools’ column order |

A pre-existing file at a new destination stops staging. Keep other projects’ assets separate and check for conflicting `nb_*` asset names in APE. If the dry run succeeds and the paths are correct, apply the same plan.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --apply
```

Before installing, the stager saves the original map, GSC, CSC, zone file and sound configuration with a SHA-256 manifest under `$BO3\.zm_neighbors-backup\`. The version 4 manifest also records the generated art, weapon and optional audio files. The stager installs the assets before the map, verifies each change and attempts to roll back completed changes on failure. Repeating the same install leaves matching files alone and can repair missing managed files.

**What changes**

- The art map replaces the test room. Its daylight sky, color lookup, sun volume, lights and probes take precedence. Missing world and sun settings and supplemental atmospheric entities come from the local template. The stager removes the demo’s geometry, models, gameplay prefabs, spawners and triggers, then generates the new gameplay layer. The original art map alone cannot run Zombies.
- The stager adds the seven [zone connections](https://wiki.modme.co/wiki/black_ops_3/basics/Setting-up-zones.html) to the GSC’s zone callback. The template supplies the stock `zm_usermap` startup, weapon handling and round management. The server registers Malik’s actor callback before startup and starts the [endless draw](ROLLS.md) alongside the stock zone manager.
- The GSC and CSC each load one [additional weapon table](WEAPONS.md) after the original table. The zone links that table, four HUD images and all eight weapon assets. The shared game data stays unchanged. Keep the runtime model precaches and matching zone entries together.
- The jukebox and Wunderfizz share the existing look-and-hold interaction system. The two cabinets have their own models and collision brushes. With audio present, the stager adds one table to the level’s sound configuration and leaves the shared CSV intact. A silent build keeps the original sound configuration.
- The nine stock wood receivers each pair with two outdoor `spawn_location` points via a unique `script_string`. No regular zombie starts on an apartment floor. One dog factory and 31 separate `dog_location` points support the stock pack routine. See [UGX’s spawner guide](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Mapping/Adding-Zombie-Spawners-Risers-and-Window-Barriers). All seven doors use [stock door handling](https://bo3explorer.zeroy.com/__zm__blockers_8gsc_source.html).

The map references the installed `zm_core/barricade_reciever_wood.map` (spelling as shipped). Check for an `exterior_goal` and a board barrier. The receiver should face into the room, with a 35-unit sill and clear landing on each side. The launcher supplies the stock board models, animations and dog actor. No stock prefab or game script is included here.

## 3. Inspect the assets and level

Reopen the Mod Tools Launcher and let the asset database update. Check the Launcher output for GDT errors and duplicate names. Use [Asset Property Editor (APE)](https://wiki.gscode.net/docs/launcher/ape) to filter for `zm_neighbors_props`. Inspect the image `nb_i_planks`, material `nb_planks` and model `nb_sofa_01` in the asset preview. Check that the model’s surfaces have the correct materials. The second sofa piece shares the same pivot. See [custom materials](https://wiki.modme.co/wiki/black_ops_3/basics/Custom-materials.html) and [custom models](https://wiki.ugx-mods.com/Modding/Black-Ops-3-Modtools/Asset-Conversion/Adding-custom-models) for the local workflow.

If the GDT is missing, check that the Launcher and the stager use the same installation and that the file is directly under `source_data`. If an asset fails conversion, check its source path, material slots, image semantics and the first APE error. Keep changes in the project’s [catalogs and converter](ART.md) for repeat builds. Saving the installed GDT in APE may rewrite it and will cause the restore check to flag a local edit.

Open the staged map from the Launcher. The generated file should have a single worldspawn, a sky shell, sun, Umbra and FPS volumes, four initial players and four respawn structs, seven zone groups, two full stair flights, fourteen `zombie_door` triggers paired across seven doors, including the `nb_return` garage shutter. Use the entity list to inspect objects by targeting name.

- Check the two stacked apartments on each wing. Ground floors are at Z 0 and upper floors at Z 192. Each flight has 24 rises of 8 units. Show the collision brushes and check that the continuous slope meets the landing without a ledge. Check the underside of the common landing and the fire escape landing at the garage.
- Confirm `skybox_default_day`, `default_day`, `luts_t7_default` and `t7_glass_plain_translucent` resolve. Walk through 2B’s sideboard turn by the robot vacuum in both directions and check for sudden lighting changes. Check for daylight through the windows, visible grain on the pale planks and walnut, normal map orientation, reflections and exposure in all rooms. Verify that the Umbra volume covers the reachable space.
- Inspect the 283 model placements with clip brushes visible. Check the scale and pivots of the car, chair, foliage and other resized props. Walk around the sofa, the kitchen island, the plant tables and the car. Check for invisible obstacles and shadow seams between model parts.
- Check the Sheiva and Kuda outlines, all four perk machine fronts, power switch, Pack-a-Punch and Mystery Box. Their actual local origins, trigger sizes, facing and collision are installation-dependent. Each should be visible and usable from clear floor. See [local alignment overrides](#local-alignment-overrides) below.
- Verify there is only one starting chest with a matching animated barrier, as required by the [stock box logic](https://bo3explorer.zeroy.com/__zm__magicbox_8gsc_source.html).
- If you save edits in Radiant, the stager will detect the changes. Keep your edits separately before resetting the template.

## 4. Compile and launch

### Build from PowerShell

After **staging**, close the game, Launcher, Radiant and APE. Stay signed into the Windows desktop. The [Windows build helper](../tools/build_windows.py) uses the local asset database, compiler, lighting exporter and linker. Run the first command for a read-only preview, then use the second to build and install.

```powershell
py -3 tools/build_windows.py --bo3 "$BO3" --game "$Game"
py -3 tools/build_windows.py --bo3 "$BO3" --game "$Game" --apply
```

The default is high lighting quality and English. For faster iteration use `--quick`. Use `--language` for another installed game language and repeat any `--prefabs` override used with the stager. If Radiant asks to save the generated map after exporting, choose **No**. Keep the window open until the linker finishes. Logs go in `build/native` in the source checkout. The helper checks the staged inputs, return codes, log errors, fresh map, navmesh, lighting and fastfile outputs, then compares the local package files by SHA-256. See the manual workflow below if a different tools version produces other filenames.

After compilation the helper reads the generated ground mesh before starting lighting. It checks that the four starts, 31 dog locations, both upstairs cabinets’ customer positions and all nine interior dismounts share the main navigation surface. It verifies that the two exterior approaches at each window reach their assigned goal without a walkable bypass, then tests the courtyard and fire escape independently in both directions. This matters because a path through the garage can hide a break in the courtyard stairs while the shutter is closed. It also reports interrupted [entrance centerlines](markers.md#checking-edits). Run the following against a fresh compile to treat those warnings as failures.

```powershell
py -3 tools/check_navmesh.py --require-lanes "$BO3\share\raw\maps\zm\zm_neighbors_navmesh.hkt"
```

The reader supports the static HKT 2014.2 layout produced by the Windows BO3 compiler. A different table layout needs separate inspection. The ground mesh omits moving doors and live enemies. Repeat the chase tests below with the game running.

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

Check the timestamps on the exported lighting, ground mesh and fastfiles. The first conversion can warn about small triangles in the detailed models. Check the actual surface and linker diagnostic before continuing.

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

For a co-op test, first install the same build on each PC. Launch BO3 normally, open **Zombies → Private Game** and look for **Apartment Roulette** or **zm_neighbors** in map selection. Invite the other players after selecting the map. [Treyarch’s guide](https://steamcommunity.com/sharedfiles/filedetails/?id=768774420) describes the separate map list and Mods menu. The local build has no Workshop download.

The playable copy is independent of the staged source when the folders are separate. For manual updates, move the previous local `zm_neighbors` folder to a safe location outside `usermaps` and repeat the copy. To remove that copy, close BO3 and move only that local map folder out of `usermaps`. The [template restore](#restore-or-update) operates in the tools root.

Test first with developer logging enabled if available. Look for undefined functions, missing assets, invalid entities, light leaks, missing probes and navigation errors. The [console reference](https://icegrenade.co.uk/guides?s=console-commands) describes local developer mode. Keep generated fastfiles and other build output on the build machine.

An earlier solo build logged missing lookups for the map-specific media table, vision preset, network baseline and flying navigation volume. The map uses shared template media, local daylight and ground enemies. These messages did not stop the match from loading. Check any script exception, client field mismatch or missing `nb_*` asset separately.

## 5. Playtest checklist

The event update ran in a private Windows map with the V3 geometry, lighting and navigation. Scripted scenes at 1920×1080 showed all 59 results. Crossfire showed its warning only. Testing teammate damage requires a second player.

Two checks used the same starting positions before and after the fixes.

- **Cardio.** An automated keyboard test held **Use**, then **Forward** through the fifth upgrade. The runner stayed on the belt at 100% and recovered 125% movement speed on release. For a manual check, try leaving sideways and jumping off while other speed effects are active.
- **Malik.** With eight stations in 1A, the closest station to a repeated hallway spawn moved from 21 to 109 world units away. Across all 14 arrivals on rounds 6, 12 and 18, the shortest distance to a station center was 56 units. This checks spawn positions only. Watch for enemies crossing the non-solid models as they chase a moving player.

Two solo tests at 1920×1200 used the regular dealer and normal round transitions for 30 waves each. Both produced 41 results, with Malik on waves 6, 12, 18, 24 and 30. The first run showed 35 distinct effects and the second showed 33, covering 45 of the 59 between them. The in-game observer found the expected number of effects each wave and no leftover draw panels or active draw entries afterward.

The tests used invulnerability, open gates, reduced zombie counts, shorter breaks and scripted kills. The test scripts are separate from the map. Survival balance, networking and manual controls still need the playtests below.

1. **Solo start.** Spawn in the lounge of 1A. Verify Quick Revive, the first wall buy, normal score changes, ammunition, power-ups and round progression.
2. **Progression.** Try both first purchases in separate matches. Check insufficient points, the exact debit, simultaneous purchase attempts, panel motion and two-way traversal. Verify that glass blocks movement before purchase, the whole three-panel partition retracts together and ground-floor doors stay clear of the apartments above. The [door table](markers.md) lists the costs.
3. **AI.** Lead groups of three or more zombies through the 1A and 1B entrances in each direction. Watch for queues on both sides and along the 1A bathroom-to-lounge route. Open the courtyard and keep the garage shutter shut. Draw a ground-floor zombie onto the upper landing, then lead an upstairs zombie downstairs. Repeat from inside each upstairs apartment. Try the fire escape separately with the courtyard doors shut. Check both sides of every door, the undercroft, narrow bathroom entries and the car. Watch for stalled or invisible final zombies.
4. **Machines.** Check the second wall buy, garden Juggernog, Speed Cola in 1B, Double Tap and the closet Mystery Box in 2B, garage power and Pack-a-Punch. Confirm purchase/upgrade and re-buy behavior, validation of points and power, and a usable box throughout the match. Test the [four new weapon pairs](WEAPONS.md#validation-status) on the host and another client.
5. **Fire escape.** In separate games, approach the shutter from the garage and from the 2B balcony before switching on power. Check the 1,250-point price, one debit and clear two-way movement for players and zombies after purchase.
6. **Co-op.** Check four distinct spawns, revives, round respawns and teammates on different floors. Repeat without developer settings and confirm a new match resets every door.
7. **Performance.** Profile the view across the gallery, through the windows and down the fire escape with a full wave. Check split models for pop-in, texture streaming, light and probe costs, and native visibility culling. Tune LODs and visibility against measured frame times.
8. **Barricades and dogs.** Watch a zombie approach from outdoors, remove boards, vault and pursue. Repair at each window, including the upper landing and the two entrances to 1A. Check for Malik on rounds 6 and 12. Inspect the [Labrador animations](ART.md#malik), confirm the fire trail clears and verify the last dog drops Max Ammo and the following wave starts. Repeat while leaving the starting doors closed.
9. **Draws and movement.** Check one, two and three simultaneous results. Test a powered and unpowered shop and a temporary effect over a round transition. Jump at the glass coffee table, lounger and desk chairs from the adjacent furniture. Check that teammates can revive beside them.
10. **Wunderfizz.** Before power, check that you can review perks but cannot buy. Turn the power on and test two players holding Use at the same time. Each player should pay once, receive an unowned perk and see its description. Check insufficient funds, a power outage, Quick Revive’s solo limit, downs, revivals and respawn. Use the [field guide](PERKS.md) to check the combat effects.
11. **Jukebox.** Check the [selector](#jukebox) with zero, one and several installed tracks. Verify that the playlist wraps in both directions and controls only the activating player’s sound. Test switching tracks, natural completion, stopping, late joining and ending a match.
12. **Result cards and displays.** Check that the rolling names stay anchored and the wheel settles into a readable card for each draw. Check all three positions with food, water and temperature active and a side game open. Look for missing or overlapping digits, blank panels, and cards that survive a round change. Repeat at a second resolution and on a remote client.
13. **Moving props.** Follow the tram and taxi from the side and check the braking and wheel contact. Try the patrol route after the tracks appear. Check that the slot reels and dice stop on the result shown on the display. Step off the treadmill sideways, then verify that normal movement returns. Try moving the crosshair between nearby stations while holding **Use** and check for duplicate purchases.
14. **Crowded rooms.** With food, water, heat and the other stations installed, approach Quick Revive from both sides. Check the landing inside each window in 1A as zombies climb through. At the laundry, aim at the reels and then the neighboring controls. Verify that the prompt and the purchase follow the machine you chose. During a Malik round, watch the space beside the bed and the sink as dogs appear.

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

## Jukebox

The arched cabinet is against the west wall of **2B’s kitchen** on the upper floor. Tap **Use** (default **E**) for the next title or aim while tapping for the previous one. Hold **Use** to play the selection. Hold again on the same track to stop it. A selection plays once for that player. Use BO3’s Music slider to set the volume.

The [playlist index](../data/jukebox.json) holds 47 title and artist credits in order. The default build is silent. You can browse every credit and the selector says **Audio not installed**. The jukebox never connects to a streaming service. A private test with two silent PCM files confirmed that the linker populated the streamed sound bank. Playback volume and multiplayer isolation still need an in-game check with audio.

For a private audio build, supply local recordings you have permission to use. From the project root, create `.local/jukebox/` and place the files you want under their two-digit slot numbers, such as `01.wav` or `47.wav`. Use 48 kHz stereo, 16-bit uncompressed PCM, up to 30 minutes per file. The folder is ignored by Git. With a partial library, the selector skips empty slots and follows the order of the index.

Run `py -3 tools/stage.py --check` and verify the reported audio count before staging. If you change the files, restore the previous stage, stage again, then rebuild and link the sound banks. BO3 embeds the sound in the build, so adding files to a subscriber’s game directory after linking has no effect. Keep any private audio build off the Workshop. To build without recordings, move the numbered files out of the local library before staging and confirm the audio count is zero.

## Restore or update

Close APE, Radiant, the Launcher and the game. Preview restoration, then restore the five original files and remove the unchanged generated files recorded in the manifest. Backups from versions 1–3 leave previously unmanaged files alone. The next stage saves the original CSC before modifying it.

```powershell
py -3 tools/stage.py --bo3 "$BO3" --restore
py -3 tools/stage.py --bo3 "$BO3" --restore --apply
```

- **Changing builds.** Restore first. Update the repository or the local alignment file, dry run again, then apply. Restoration works without the project art or stock prefabs. It leaves the backup, untracked files, empty directories and native build caches in place. Restart the Launcher to refresh the database.
- **Local edits.** Staging and restoration stop if a managed file has been edited. Preserve the edits separately. For a changed generated asset such as an APE-saved GDT, move the edited file to safety outside the tools tree and retry the restore dry run. For a changed map, GSC, CSC, zone file or sound configuration, preserve it and copy the corresponding verified original from `.zm_neighbors-backup` to the location above before retrying. Keep the manifest intact.
- **Interrupted run.** A stale `.zm_neighbors-stage.lock` directory may remain in the tools root. Once no stager is running, remove only that empty lock directory. Retry the restore dry run. Each live file can still be in its original or staged state.
- **Unexpected template or checksum error.** Verify the root, name and templates. Preserve all copies before any manual recovery. Never use a damaged backup to overwrite edits. Generate a fresh stock template in a separate clean setup if necessary.

The installer never invokes the game, uploads a build or changes account settings.
